"""768-dimensional multilingual dense embeddings with two interchangeable providers.

1. **`EMBEDDING_PROVIDER=onnx` (production default)** — lightweight CPU ONNX neural embeddings
   via `fastembed` (`sentence-transformers/distiluse-base-multilingual-cased-v2`, INT8 quantized,
   768-dim, 50+ languages including Danish, English, and French; no PyTorch/CUDA).
   - At Docker image build time `prefetch_onnx_model("/opt/fastembed_cache")` bakes the resolved
     quantized ONNX snapshot into `/opt/fastembed_cache/model` so hardened `read_only: true`
     containers load directly via `specific_model_path` with zero runtime downloads and zero
     filesystem writes outside `/tmp`.
   - Chosen specifically over 250k-vocab XLM-R models (whose Rust Unigram trie alone consumes
     ~350 MB RSS) so total container memory stays comfortably inside `mem_limit: 512m`.

2. **`EMBEDDING_PROVIDER=deterministic` (zero-network offline/CI fallback)** — pure-Python
   L2-normalised 768-dim vector combining a 40-dim DA/EN domain-concept block with 728 dims of
   signed BLAKE2b character-trigram feature hashing. Shares the exact same `vector(768)` schema
   and pgvector HNSW index as the ONNX provider.
"""

from __future__ import annotations

import hashlib
import logging
import math
import os
import re
import shutil
import tempfile
import threading
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

from .config import get_settings

logger = logging.getLogger("ops_hub.embeddings")

EMBEDDING_DIM = 768
CONCEPT_DIMS = 40
NGRAM_DIMS = EMBEDDING_DIM - CONCEPT_DIMS
CONCEPT_WEIGHT = 0.86
NGRAM_WEIGHT = 0.51

DEFAULT_ONNX_MODEL = "sentence-transformers/distiluse-base-multilingual-cased-v2"
DEFAULT_ONNX_HF_REPO = "Xenova/distiluse-base-multilingual-cased-v2"
DEFAULT_ONNX_MODEL_FILE = "onnx/model_quantized.onnx"
BAKED_MODEL_SUBDIR = "model"

VALID_PROVIDERS = frozenset({"onnx", "deterministic"})

TOKEN_RE = re.compile(r"[0-9a-zæøåäöüéèêëàâçîïôùû]+", re.IGNORECASE)

# (concept name, stems). Used both for the deterministic fallback and query_plan_note inspection.
CONCEPTS: list[tuple[str, tuple[str, ...]]] = [
    ("oioubl_xml", ("oioubl", "ubl", "xml", "nemhandel", "cbc", "cac", "invoiceline", "namespace", "xsd", "elektronisk")),
    ("peppol", ("peppol", "bis", "en16931", "schematron", "endpointid", "0184", "0088", "customizationid", "profileid", "pint")),
    ("invoice", ("faktura", "invoice", "facture", "kreditnota", "creditnote", "fakturer", "regning", "bilag")),
    ("vat", ("moms", "momssats", "momsbeløb", "momsprocent", "momsgrundlag", "momsbrøk", "købsmoms", "salgsmoms", "vat", "tva", "taxtotal", "taxcategory", "taxsubtotal", "i25", "reverse", "omvendt", "afgiftspligt", "skat", "afgift")),
    ("allowance", ("rabat", "rabataftale", "allowance", "discount", "remise", "allowancecharge", "chargeindicator", "gebyr", "fragtgebyr", "bonus", "nedslag")),
    ("accounts", ("konto", "konti", "account", "compte", "1310", "1320", "1390", "1399", "kontoplan", "bogfør", "posting", "ledger", "finans", "kontering", "modkonto", "contraaccount")),
    ("totals", ("afrund", "rounding", "decimal", "øre", "total", "sum", "legalmonetarytotal", "payableamount", "balanc", "afstem", "reconcil", "difference", "differen")),
    ("economic", ("conomic", "economic", "kassekladde", "voucher", "journal", "agreementgranttoken", "appsecrettoken")),
    ("supplier", ("leverandør", "supplier", "fournisseur", "kreditor", "creditor", "vendor", "grossist", "wholesal")),
    ("business_central", ("business", "central", "bc", "dynamics", "salesorder", "navision", "entra")),
    ("uniconta", ("uniconta", "debtororder", "crudapi")),
    ("sales_order", ("ordre", "order", "commande", "salgsordre", "ordrelinje", "orderline", "bestil", "indkøb", "purchase")),
    ("pack_unit", ("pakning", "pack", "kolli", "kasse", "karton", "ks", "colli", "multiplier", "enhed", "unit", "uom", "c62", "palle", "pallet", "carton", "multipl")),
    ("mismatch", ("mismatch", "uoverensstem", "afvig", "discrepanc", "inconsisten", "forkert", "wrong", "invalid", "ugyldig")),
    ("iso_week", ("uge", "week", "semaine", "isocalendar", "fromisocalendar", "kalender", "calendar", "dato", "date", "leveringsdato", "leveringsuge", "deliverydate", "nytår", "årsskifte", "53", "52")),
    ("email_parsing", ("email", "mail", "parse", "parsing", "pars", "parser", "fortolk", "udtræk", "extract", "regex", "fritekst", "freetext", "tekst")),
    ("n8n", ("n8n", "resumeurl", "wait", "node", "execution", "errortrigger")),
    ("human_review", ("human", "loop", "godkend", "approval", "approv", "review", "manuel", "manual", "gennemsyn", "kontrol", "hold", "eskal", "escalat")),
    ("power_automate", ("power", "automate", "logic", "flow", "microsoft", "teams", "azure", "apim", "sharepoint")),
    ("make", ("make", "integromat", "scenario", "blueprint", "datastore", "incomplete")),
    ("hmac", ("hmac", "sha256", "signatur", "signature", "signed", "sign", "hash", "compare", "timing", "digest")),
    ("webhook", ("webhook", "callback", "event", "payload", "ingest", "endpoint", "deliveries", "delivery")),
    ("idempotency", ("idempoten", "duplicate", "dublet", "doublon", "dedup", "deduplic", "unique", "twice", "dobbelt", "gentag", "again")),
    ("dlq_replay", ("dlq", "dead", "letter", "replay", "genafspil", "retry", "fejlkø", "quarantin", "redeliver", "backoff")),
    ("postgres", ("postgres", "postgresql", "sql", "database", "databas", "psql", "pg16", "explain", "index", "indeks")),
    ("migrations", ("alembic", "migration", "migrer", "schema", "skema", "revision", "upgrade", "downgrade", "ddl", "expand", "contract")),
    ("vector", ("pgvector", "vector", "vektor", "embedding", "cosine", "cosinus", "hnsw", "semantic", "semantisk", "ivfflat", "dense")),
    ("lexical", ("tsvector", "tsquery", "fulltext", "fuldtekst", "gin", "lexical", "leksikal", "bm25", "ts_rank", "keyword", "nøgleord")),
    ("rag", ("rag", "retrieval", "llm", "prompt", "citation", "citat", "grounded", "hallucin", "rrf", "fusion", "hybrid", "rerank", "copilot")),
    ("docker", ("docker", "container", "image", "dockerfile", "nonroot", "root", "readonly", "tmpfs", "cap", "privilege", "compose")),
    ("caddy_headers", ("caddy", "hsts", "csp", "tls", "https", "header", "reverse_proxy", "proxy", "security", "certifikat", "certificate")),
    ("backup", ("restic", "backup", "sauvegard", "sikkerhedskopi", "snapshot", "restore", "restaur", "gendan", "retention", "forget", "prune", "offsite")),
    ("secrets_crypto", ("encrypt", "krypter", "chiffr", "secret", "hemmelig", "nøgle", "password", "adgangskode", "credential", "aes")),
    ("http_api", ("api", "rest", "http", "oauth", "token", "json", "odata", "etag")),
    ("rush", ("haster", "hurtigst", "rush", "akut", "urgent", "express", "asap", "straks")),
    ("quantity", ("antal", "quantity", "qty", "mængde", "stk", "styk", "pieces")),
    ("customer", ("kunde", "customer", "client", "debitor", "debtor", "køber", "buyer")),
    ("sku_item", ("sku", "skukode", "varenummer", "varenum", "varenr", "vare", "item", "product", "produkt", "katalog", "catalog", "artikel")),
    ("observability", ("prometheus", "metric", "opentelemetry", "trace", "tracing", "monitor", "grafana", "alert")),
    ("danish_ids", ("dkk", "kroner", "dansk", "danish", "danois", "danmark", "denmark", "cvr", "gln", "ean")),
]

if len(CONCEPTS) != CONCEPT_DIMS:  # import-time invariant
    raise RuntimeError("concept lexicon must fill exactly CONCEPT_DIMS dimensions")

_onnx_lock = threading.Lock()
_onnx_infer_lock = threading.Lock()
_onnx_models: dict[tuple[str, str], object] = {}
_custom_registered = False


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "")]


def _stem_matches(token: str, stem: str) -> bool:
    if len(stem) < 4:
        return token == stem
    if stem == "moms":
        return stem in token
    if len(stem) == 4:
        return token.startswith(stem)
    return stem in token


@lru_cache(maxsize=8192)
def concept_hits(token: str) -> tuple[int, ...]:
    return tuple(i for i, (_, stems) in enumerate(CONCEPTS) if any(_stem_matches(token, s) for s in stems))


def _hash_feature(feature: str) -> tuple[int, float]:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    bucket = int.from_bytes(digest[:4], "big") % NGRAM_DIMS
    sign = 1.0 if digest[4] & 1 else -1.0
    return bucket, sign


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [v / norm for v in vec]


def embed_deterministic(text: str) -> list[float]:
    """Return a deterministic, zero-network, L2-normalised 768-dim embedding for `text`."""
    tokens = tokenize(text)
    concept = [0.0] * CONCEPT_DIMS
    ngram = [0.0] * NGRAM_DIMS

    concept_counts: dict[int, int] = {}
    for tok in tokens:
        for idx in concept_hits(tok):
            concept_counts[idx] = concept_counts.get(idx, 0) + 1
        padded = f"#{tok}#"
        for i in range(len(padded) - 2):
            bucket, sign = _hash_feature(padded[i : i + 3])
            ngram[bucket] += sign
    for idx, count in concept_counts.items():
        concept[idx] = 1.0 + math.log(count)  # sub-linear term frequency

    concept = _normalize(concept)
    ngram = _normalize(ngram)
    cw = CONCEPT_WEIGHT if any(concept) else 0.0
    nw = NGRAM_WEIGHT if any(ngram) else 0.0
    vec = [cw * v for v in concept] + [nw * v for v in ngram]
    return [round(v, 6) for v in _normalize(vec)]


def _register_default_onnx_model() -> None:
    """Register the INT8 quantized multilingual WordPiece model with fastembed once."""
    global _custom_registered
    if _custom_registered:
        return
    from fastembed import TextEmbedding
    from fastembed.common.model_description import ModelSource, PoolingType

    existing = {m["model"] for m in TextEmbedding.list_supported_models()}
    if DEFAULT_ONNX_MODEL not in existing:
        TextEmbedding.add_custom_model(
            model=DEFAULT_ONNX_MODEL,
            pooling=PoolingType.MEAN,
            normalization=True,
            sources=ModelSource(hf=DEFAULT_ONNX_HF_REPO),
            dim=EMBEDDING_DIM,
            model_file=DEFAULT_ONNX_MODEL_FILE,
            description=(
                "Multilingual DistilUSE v2 (INT8 quantized CPU ONNX, 768-dim, 50+ languages "
                "including DA/EN/FR, compact 2.8 MB WordPiece tokenizer)"
            ),
            license="apache-2.0",
            size_in_gb=0.13,
        )
    _custom_registered = True


def _resolve_baked_model_dir(cache_path: str, model_name: str) -> Path | None:
    """Locate a pre-baked ONNX model snapshot inside `cache_path` for read-only containers."""
    base = Path(cache_path)
    if not base.is_dir():
        return None
    direct = base / BAKED_MODEL_SUBDIR
    if (direct / "tokenizer.json").is_file() and (direct / DEFAULT_ONNX_MODEL_FILE).is_file():
        return direct
    if (base / "tokenizer.json").is_file() and (base / DEFAULT_ONNX_MODEL_FILE).is_file():
        return base
    # Also detect a standard huggingface_hub snapshot directory if already populated on disk.
    repo_slug = DEFAULT_ONNX_HF_REPO.replace("/", "--") if model_name == DEFAULT_ONNX_MODEL else model_name.replace("/", "--")
    snapshots_dir = base / f"models--{repo_slug}" / "snapshots"
    if snapshots_dir.is_dir():
        for snap in sorted(snapshots_dir.iterdir()):
            if (snap / "tokenizer.json").is_file():
                return snap
    return None


def _get_onnx_model(model_name: str, cache_path: str):
    key = (model_name, cache_path)
    cached = _onnx_models.get(key)
    if cached is not None:
        return cached
    with _onnx_lock:
        cached = _onnx_models.get(key)
        if cached is not None:
            return cached
        from fastembed import TextEmbedding

        _register_default_onnx_model()
        baked_dir = _resolve_baked_model_dir(cache_path, model_name)
        if baked_dir is not None:
            logger.info("loading pre-baked ONNX embedding model", extra={"model": model_name, "path": str(baked_dir)})
            model = TextEmbedding(
                model_name=model_name,
                specific_model_path=str(baked_dir),
                threads=1,
                providers=["CPUExecutionProvider"],
                enable_cpu_mem_arena=False,
            )
        else:
            os.makedirs(cache_path, exist_ok=True)
            logger.info("loading ONNX embedding model via cache", extra={"model": model_name, "cache_dir": cache_path})
            model = TextEmbedding(
                model_name=model_name,
                cache_dir=cache_path,
                threads=1,
                providers=["CPUExecutionProvider"],
                enable_cpu_mem_arena=False,
            )
        _onnx_models[key] = model
        return model


def prefetch_onnx_model(cache_dir: str, model_name: str = DEFAULT_ONNX_MODEL) -> Path:
    """Download and flatten the quantized ONNX model into `<cache_dir>/model` at image build time.

    Flattening symlinks into regular files removes huggingface_hub lock/blob clutter so the
    resulting directory can be mounted completely read-only (`read_only: true`, non-root user)
    with zero runtime network calls and zero write attempts.
    """
    from fastembed import TextEmbedding

    _register_default_onnx_model()
    dest = Path(cache_dir) / BAKED_MODEL_SUBDIR
    if (dest / "tokenizer.json").is_file() and (dest / DEFAULT_ONNX_MODEL_FILE).is_file():
        return dest

    with tempfile.TemporaryDirectory(prefix="fastembed-prefetch-") as staging:
        embedder = TextEmbedding(
            model_name=model_name,
            cache_dir=staging,
            threads=1,
            providers=["CPUExecutionProvider"],
            enable_cpu_mem_arena=False,
        )
        # Smoke-test one embedding during build so broken artifacts fail docker build immediately.
        probe = next(embedder.embed(["Dansk moms 25 % / English VAT / TVA française"]))
        if len(probe) != EMBEDDING_DIM:
            raise RuntimeError(f"Expected {EMBEDDING_DIM}-dim embedding, got {len(probe)}")
        src_dir = Path(embedder.model._model_dir)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src_dir, dest, symlinks=False)
    return dest


def active_provider() -> str:
    provider = get_settings().embedding_provider
    if provider not in VALID_PROVIDERS:
        raise ValueError(f"Unsupported EMBEDDING_PROVIDER={provider!r}; expected one of {sorted(VALID_PROVIDERS)}")
    return provider


def embedding_backend_info() -> dict[str, object]:
    settings = get_settings()
    provider = active_provider()
    if provider == "onnx":
        return {
            "provider": "onnx",
            "model": settings.embedding_model,
            "dim": EMBEDDING_DIM,
            "label": f"fastembed INT8 CPU ONNX ({settings.embedding_model})",
        }
    return {
        "provider": "deterministic",
        "model": "deterministic-concept-trigram-768",
        "dim": EMBEDDING_DIM,
        "label": "deterministic 768-dim fallback (concept + BLAKE2b trigrams)",
    }


def embed_many(texts: Sequence[str]) -> list[list[float]]:
    """Embed a batch of texts using the configured provider (`onnx` or `deterministic`)."""
    if not texts:
        return []
    provider = active_provider()
    if provider == "deterministic":
        return [embed_deterministic(t) for t in texts]

    settings = get_settings()
    model = _get_onnx_model(settings.embedding_model, settings.fastembed_cache_path)
    out: list[list[float]] = [[0.0] * EMBEDDING_DIM for _ in texts]
    non_empty_indices = [i for i, t in enumerate(texts) if t and t.strip()]
    if not non_empty_indices:
        return out
    non_empty_texts = [texts[i] for i in non_empty_indices]
    # Serialize ONNX Runtime inference across FastAPI threadpool workers to avoid
    # concurrent arena spikes and thread-safety races inside the shared session.
    with _onnx_infer_lock:
        raw_vecs = list(model.embed(non_empty_texts))
    for idx, raw_vec in zip(non_empty_indices, raw_vecs, strict=True):
        vec = [float(x) for x in raw_vec]
        if len(vec) != EMBEDDING_DIM:
            raise RuntimeError(f"ONNX model {settings.embedding_model} returned {len(vec)} dims, expected {EMBEDDING_DIM}")
        out[idx] = [round(v, 6) for v in _normalize(vec)]
    return out


def embed(text: str) -> list[float]:
    """Return an L2-normalised 768-dim embedding for `text`."""
    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIM
    return embed_many([text])[0]


def cosine(a: list[float], b: list[float]) -> float:
    return float(sum(x * y for x, y in zip(a, b, strict=True)))


def concept_names(text: str) -> list[str]:
    """Human-readable list of concepts a text activates (used in `query_plan_note`)."""
    seen: list[str] = []
    for tok in tokenize(text):
        for idx in concept_hits(tok):
            name = CONCEPTS[idx][0]
            if name not in seen:
                seen.append(name)
    return seen


def reset_embedding_cache() -> None:
    """Test helper: clear cached ONNX model handles."""
    with _onnx_lock:
        _onnx_models.clear()
