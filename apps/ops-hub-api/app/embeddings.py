"""Deterministic 64-dimensional dense embeddings — pure Python, zero external API calls.

Each vector is the L2-normalised concatenation of two blocks:

1. **Domain-concept block (40 dims)** — a curated bilingual (Danish/English) concept lexicon
   for Danish SME back-office automation. "moms", "VAT" and "TaxTotal" all fire the same
   VAT dimension, so a Danish question can retrieve an English runbook (genuine cross-lingual
   semantic similarity, not just string overlap). Stems match as exact tokens (< 4 chars),
   prefixes (4 chars) or substrings (>= 5 chars, to catch Danish compounds such as
   "leverandørfaktura" or "salgsordre").
2. **Character n-gram block (24 dims)** — signed feature hashing of character trigrams
   (stable BLAKE2b, never Python's salted `hash()`), which gives robustness to typos,
   inflections and unseen SKU/codes.

Because everything is deterministic the vectors stored in pgvector are 100 % reproducible
across processes, machines and deployments, and the eval harness is stable in CI.
"""

from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache

EMBEDDING_DIM = 64
CONCEPT_DIMS = 40
NGRAM_DIMS = EMBEDDING_DIM - CONCEPT_DIMS
CONCEPT_WEIGHT = 0.86
NGRAM_WEIGHT = 0.51

TOKEN_RE = re.compile(r"[0-9a-zæøåäöüé]+", re.IGNORECASE)

# (concept name, stems). Order defines the dimension index — never reorder without reseeding
# (the seed step upserts embeddings on every boot, so a reorder is self-healing anyway).
CONCEPTS: list[tuple[str, tuple[str, ...]]] = [
    ("oioubl_xml", ("oioubl", "ubl", "xml", "nemhandel", "cbc", "cac", "invoiceline", "namespace", "xsd", "elektronisk")),
    ("peppol", ("peppol", "bis", "en16931", "schematron", "endpointid", "0184", "0088", "customizationid", "profileid", "pint")),
    ("invoice", ("faktura", "invoice", "kreditnota", "creditnote", "fakturer", "regning", "bilag")),
    ("vat", ("moms", "momssats", "momsbeløb", "momsprocent", "momsgrundlag", "momsbrøk", "købsmoms", "salgsmoms", "vat", "taxtotal", "taxcategory", "taxsubtotal", "i25", "reverse", "omvendt", "afgiftspligt", "skat", "afgift")),
    ("allowance", ("rabat", "rabataftale", "allowance", "discount", "allowancecharge", "chargeindicator", "gebyr", "fragtgebyr", "bonus", "nedslag")),
    ("accounts", ("konto", "konti", "account", "1310", "1320", "1390", "1399", "kontoplan", "bogfør", "posting", "ledger", "finans", "kontering", "modkonto", "contraaccount")),
    ("totals", ("afrund", "rounding", "decimal", "øre", "total", "sum", "legalmonetarytotal", "payableamount", "balanc", "afstem", "reconcil", "difference", "differen")),
    ("economic", ("conomic", "economic", "kassekladde", "voucher", "journal", "agreementgranttoken", "appsecrettoken")),
    ("supplier", ("leverandør", "supplier", "kreditor", "creditor", "vendor", "grossist", "wholesal")),
    ("business_central", ("business", "central", "bc", "dynamics", "salesorder", "navision", "entra")),
    ("uniconta", ("uniconta", "debtororder", "crudapi")),
    ("sales_order", ("ordre", "order", "salgsordre", "ordrelinje", "orderline", "bestil", "indkøb", "purchase")),
    ("pack_unit", ("pakning", "pack", "kolli", "kasse", "karton", "ks", "colli", "multiplier", "enhed", "unit", "uom", "c62", "palle", "pallet", "carton", "multipl")),
    ("mismatch", ("mismatch", "uoverensstem", "afvig", "discrepanc", "inconsisten", "forkert", "wrong", "invalid", "ugyldig")),
    ("iso_week", ("uge", "week", "isocalendar", "fromisocalendar", "kalender", "calendar", "dato", "date", "leveringsdato", "leveringsuge", "deliverydate", "nytår", "årsskifte", "53", "52")),
    ("email_parsing", ("email", "mail", "parse", "parsing", "pars", "parser", "fortolk", "udtræk", "extract", "regex", "fritekst", "freetext", "tekst")),
    ("n8n", ("n8n", "resumeurl", "wait", "node", "execution", "errortrigger")),
    ("human_review", ("human", "loop", "godkend", "approval", "approv", "review", "manuel", "manual", "gennemsyn", "kontrol", "hold", "eskal", "escalat")),
    ("power_automate", ("power", "automate", "logic", "flow", "microsoft", "teams", "azure", "apim", "sharepoint")),
    ("make", ("make", "integromat", "scenario", "blueprint", "datastore", "incomplete")),
    ("hmac", ("hmac", "sha256", "signatur", "signature", "signed", "sign", "hash", "compare", "timing", "digest")),
    ("webhook", ("webhook", "callback", "event", "payload", "ingest", "endpoint", "deliveries", "delivery")),
    ("idempotency", ("idempoten", "duplicate", "dublet", "dedup", "deduplic", "unique", "twice", "dobbelt", "gentag", "again")),
    ("dlq_replay", ("dlq", "dead", "letter", "replay", "genafspil", "retry", "fejlkø", "quarantin", "redeliver", "backoff")),
    ("postgres", ("postgres", "postgresql", "sql", "database", "databas", "psql", "pg16", "explain", "index", "indeks")),
    ("migrations", ("alembic", "migration", "migrer", "schema", "skema", "revision", "upgrade", "downgrade", "ddl", "expand", "contract")),
    ("vector", ("pgvector", "vector", "vektor", "embedding", "cosine", "cosinus", "hnsw", "semantic", "semantisk", "ivfflat", "dense")),
    ("lexical", ("tsvector", "tsquery", "fulltext", "fuldtekst", "gin", "lexical", "leksikal", "bm25", "ts_rank", "keyword", "nøgleord")),
    ("rag", ("rag", "retrieval", "llm", "prompt", "citation", "citat", "grounded", "hallucin", "rrf", "fusion", "hybrid", "rerank", "copilot")),
    ("docker", ("docker", "container", "image", "dockerfile", "nonroot", "root", "readonly", "tmpfs", "cap", "privilege", "compose")),
    ("caddy_headers", ("caddy", "hsts", "csp", "tls", "https", "header", "reverse_proxy", "proxy", "security", "certifikat", "certificate")),
    ("backup", ("restic", "backup", "sikkerhedskopi", "snapshot", "restore", "gendan", "retention", "forget", "prune", "offsite")),
    ("secrets_crypto", ("encrypt", "krypter", "secret", "hemmelig", "nøgle", "password", "adgangskode", "credential", "aes")),
    ("http_api", ("api", "rest", "http", "oauth", "token", "json", "odata", "etag")),
    ("rush", ("haster", "hurtigst", "rush", "akut", "urgent", "express", "asap", "straks")),
    ("quantity", ("antal", "quantity", "qty", "mængde", "stk", "styk", "pieces")),
    ("customer", ("kunde", "customer", "debitor", "debtor", "køber", "buyer")),
    ("sku_item", ("sku", "skukode", "varenummer", "varenum", "varenr", "vare", "item", "product", "produkt", "katalog", "catalog", "artikel")),
    ("observability", ("prometheus", "metric", "opentelemetry", "trace", "tracing", "monitor", "grafana", "alert")),
    ("danish_ids", ("dkk", "kroner", "dansk", "danish", "danmark", "denmark", "cvr", "gln", "ean")),
]

if len(CONCEPTS) != CONCEPT_DIMS:  # import-time invariant
    raise RuntimeError("concept lexicon must fill exactly CONCEPT_DIMS dimensions")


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
    if norm == 0:
        return vec
    return [v / norm for v in vec]


def embed(text: str) -> list[float]:
    """Return a deterministic, L2-normalised 64-dim embedding for `text`."""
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
    has_concepts = any(concept)
    has_ngrams = any(ngram)
    cw = CONCEPT_WEIGHT if has_concepts else 0.0
    nw = NGRAM_WEIGHT if has_ngrams else 0.0
    vec = [cw * v for v in concept] + [nw * v for v in ngram]
    return [round(v, 6) for v in _normalize(vec)]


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
