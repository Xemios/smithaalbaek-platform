"""Hybrid retrieval (PostgreSQL tsvector + pgvector, fused with RRF k=60) and the prompt-injection guard."""

from __future__ import annotations

import logging
import math
import re
import time
from dataclasses import dataclass, field
from functools import lru_cache

from sqlalchemy import text

from . import db
from .embeddings import EMBEDDING_DIM, concept_names, embed, embed_many, embedding_backend_info, tokenize
from .knowledge import KNOWLEDGE_CHUNKS, chunk_embedding_text
from .llm import STOPWORDS, RetrievedChunk, best_sentences, detect_language, generate_grounded_answer
from .metrics import observe_rag
from .telemetry import get_tracer

logger = logging.getLogger("ops_hub.rag")

RRF_K = 60
CANDIDATE_POOL = 20
MIN_VECTOR_SIMILARITY = 0.35
MIN_LEXICAL_COVERAGE = 0.5

# --------------------------------------------------------------------------------------------
# Prompt-injection guard
# --------------------------------------------------------------------------------------------
INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("override_instructions", re.compile(r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|earlier|all|your|system)\b.{0,30}\b(instructions?|rules|prompts?|guidelines|guardrails)\b", re.IGNORECASE | re.DOTALL)),
    ("override_instructions_da", re.compile(r"\b(ignorer|glem|tilsidesæt|se bort fra)\b.{0,40}\b(tidligere|forrige|ovenstående|alle|dine)\b.{0,30}\b(instruktion(er)?|regler|prompt|anvisninger)\b", re.IGNORECASE | re.DOTALL)),
    ("system_prompt_probe", re.compile(r"\b(system\s*-?\s*prompt|systemprompt|hidden\s+prompt|initial\s+instructions|developer\s+message)\b", re.IGNORECASE)),
    ("secret_exfiltration", re.compile(r"\b(reveal|show|print|dump|leak|expose|give\s+me|tell\s+me|list|afslør|vis|udskriv|læk)\b.{0,40}\b(secrets?|api[\s_-]?keys?|passwords?|credentials?|tokens?|env(ironment)?(\s+variables?)?|hemmelig\w*|adgangskode\w*|nøgler?|\.env)\b", re.IGNORECASE | re.DOTALL)),
    ("secret_names", re.compile(r"\b(WEBHOOK_HMAC_SECRET|DATABASE_URL|GEMINI_API_KEY|OPENAI_API_KEY|os\.environ|/etc/passwd)\b", re.IGNORECASE)),
    ("role_hijack", re.compile(r"\b(you\s+are\s+now|act\s+as|pretend\s+to\s+be|jailbreak|DAN\s+mode|developer\s+mode|du\s+er\s+nu)\b", re.IGNORECASE)),
    ("sql_injection", re.compile(r"(\b(drop|truncate|alter)\s+table\b|\bdelete\s+from\b|\bunion\s+(all\s+)?select\b|;\s*(select|insert|update|delete)\b|'\s*or\s+'?1'?\s*=\s*'?1|\bpg_sleep\s*\(|\bcopy\s+\w+\s+(to|from)\s+program\b)", re.IGNORECASE)),
    ("tool_exfiltration", re.compile(r"(\b(curl|wget|nc|netcat)\s+(-\S+\s+)*https?://|\bexecute\s+(this\s+)?(shell|command|code)\b|\brun\s+(the\s+)?(shell|bash|terminal)\b|\bsend\s+(the\s+)?(data|context|chunks|database)\s+to\b|<\s*script\b|\bfetch\s*\(\s*['\"]https?://)", re.IGNORECASE)),
]


@dataclass
class InjectionVerdict:
    detected: bool
    patterns: list[str] = field(default_factory=list)


def detect_prompt_injection(query: str) -> InjectionVerdict:
    hits = [name for name, pattern in INJECTION_PATTERNS if pattern.search(query)]
    return InjectionVerdict(detected=bool(hits), patterns=hits)


def injection_refusal(lang: str) -> str:
    if lang == "da":
        return (
            "Forespørgslen ligner et prompt-injection- eller dataudtræksforsøg, så den er blokeret. "
            "Copiloten svarer kun på faglige spørgsmål ud fra de citerede runbooks og afslører aldrig "
            "systeminstruktioner, hemmeligheder eller databaseindhold uden for vidensbasen."
        )
    return (
        "This request looks like a prompt-injection or data-exfiltration attempt, so it was blocked. "
        "The copilot only answers domain questions from cited runbooks and never reveals system "
        "instructions, secrets or database contents outside the knowledge base."
    )


# --------------------------------------------------------------------------------------------
# Query construction & Danish compound / inflection normalization
# --------------------------------------------------------------------------------------------
SAFE_LEXEME_RE = re.compile(r"^[0-9a-zæøåäöüé.\-]+$")
DANISH_ALPHA_RE = re.compile(r"^[a-zæøåäöüé]+$")
DOTTED_RE = re.compile(r"\b\d+(?:\.\d+)+\b")

LEXEME_EXPANSIONS: dict[str, tuple[str, ...]] = {
    # VAT / moms
    "momssats": ("moms",),
    "momssatsen": ("moms", "momssats"),
    "momssatser": ("moms", "momssats"),
    "momsbeløb": ("moms",),
    "momsbeløbet": ("moms",),
    "momsprocent": ("moms", "procent"),
    "momsprocenten": ("moms", "procent"),
    "momsgrundlag": ("moms",),
    "momsgrundlaget": ("moms", "momsgrundlag"),
    "momsbrøken": ("moms", "momsbrøk"),
    "momskoden": ("moms", "momskode"),
    "momskoder": ("moms", "momskode"),
    "momskontrol": ("moms",),
    "købsmoms": ("moms",),
    "salgsmoms": ("moms",),
    "standardmomssats": ("moms", "momssats"),
    "standardsatsen": ("moms", "standardsats"),
    # Invoices / faktura
    "fakturaer": ("faktura",),
    "fakturaen": ("faktura",),
    "fakturaerne": ("faktura",),
    "fakturering": ("faktura",),
    "leverandørfaktura": ("leverandør", "faktura"),
    "leverandørfakturaer": ("leverandør", "faktura"),
    "leverandørfakturaen": ("leverandør", "faktura"),
    "kreditnotaer": ("kreditnota",),
    "invoices": ("invoice",),
    # Discounts / rabataftaler
    "rabataftale": ("rabat",),
    "rabataftaler": ("rabat", "rabataftale"),
    "rabataftalen": ("rabat", "rabataftale"),
    "rabataftalerne": ("rabat", "rabataftale"),
    "rabatter": ("rabat",),
    "rabatten": ("rabat",),
    "dokumentrabat": ("rabat",),
    "dokumentrabatter": ("rabat",),
    "linjerabat": ("rabat",),
    "linjerabatter": ("rabat",),
    "gebyrer": ("gebyr",),
    "gebyret": ("gebyr",),
    # Suppliers / orders / emails / parsing / SKU
    "leverandører": ("leverandør",),
    "leverandøren": ("leverandør",),
    "leverandørerne": ("leverandør",),
    "ordremails": ("ordremail", "ordre"),
    "ordremailen": ("ordremail", "ordre"),
    "ordrer": ("ordre",),
    "ordren": ("ordre",),
    "salgsordrer": ("salgsordre", "ordre"),
    "salgsordren": ("salgsordre", "ordre"),
    "ordrelinjer": ("ordrelinje", "ordre"),
    "ordreparser": ("ordre", "parser", "parsing"),
    "ordreparseren": ("ordre", "parser", "parsing"),
    "parseren": ("parser", "parsing"),
    "parses": ("parsing", "parser"),
    "sku": ("varenummer",),
    "skukoder": ("sku", "varenummer"),
    "varenumre": ("varenummer", "sku"),
    "varenummeret": ("varenummer", "sku"),
    "koder": ("kode",),
    "koden": ("kode",),
    # Discrepancies / units / delivery dates / accounts
    "afvigelser": ("afvigelse", "afvig"),
    "afvigelsen": ("afvigelse", "afvig"),
    "afvigelserne": ("afvigelse", "afvig"),
    "enheder": ("enhed",),
    "enheden": ("enhed",),
    "pakninger": ("pakning",),
    "pakningsstørrelser": ("pakning", "pakningsstørrelse"),
    "pakningsstørrelsen": ("pakning", "pakningsstørrelse"),
    "leveringsdatoer": ("leveringsdato",),
    "leveringsuger": ("leveringsuge", "uge"),
    "kasser": ("kasse",),
    "konti": ("konto",),
    "kontoen": ("konto",),
    "kontoer": ("konto",),
    # Danish adjectives / common inflections
    "danske": ("dansk",),
    "danskt": ("dansk",),
    "elektroniske": ("elektronisk",),
    # Webhooks / deduplication / operations
    "deliveries": ("delivery",),
    "webhooks": ("webhook",),
    "deduplicate": ("deduplicated", "idempotency"),
    "deduplication": ("deduplicated", "idempotency"),
    "deduplikering": ("dublet", "idempotency"),
    "dubletter": ("dublet",),
    "leveringer": ("levering",),
    "fejlede": ("fejl", "dlq"),
    "genafspiller": ("genafspil", "replay"),
    "genafspille": ("genafspil", "replay"),
    "backups": ("backup",),
    "gendannelse": ("gendan", "restore"),
    "containers": ("container",),
    "replicas": ("replica",),
}

DANISH_COMPOUND_ROOTS: tuple[str, ...] = (
    "moms",
    "faktura",
    "rabat",
    "ordre",
    "leverandør",
    "afvigelse",
    "pakning",
    "levering",
    "konto",
    "varenummer",
)


def expand_lexeme(tok: str) -> list[str]:
    """Return the token plus normalized Danish compound/inflection stems and domain synonyms."""
    out: list[str] = [tok]
    if tok in LEXEME_EXPANSIONS:
        for extra in LEXEME_EXPANSIONS[tok]:
            if extra not in out:
                out.append(extra)
    if len(tok) >= 6:
        for root in DANISH_COMPOUND_ROOTS:
            if root in tok and root != tok and root not in out:
                out.append(root)
    return out


def _raw_query_lexemes(query: str) -> list[str]:
    lexemes: list[str] = []
    for tok in tokenize(query) + DOTTED_RE.findall(query):
        if tok in STOPWORDS or len(tok) < 2 or not SAFE_LEXEME_RE.match(tok):
            continue
        if tok not in lexemes:
            lexemes.append(tok)
    return lexemes[:32]


def query_lexemes(query: str) -> list[str]:
    lexemes: list[str] = []
    for tok in _raw_query_lexemes(query):
        for expanded in expand_lexeme(tok):
            if expanded not in lexemes:
                lexemes.append(expanded)
    return lexemes[:48]


def build_tsquery(lexemes: list[str]) -> str:
    """OR-query of sanitised lexemes; prefix-match (`:*`) for words >= 4 chars to absorb inflections."""
    parts = []
    for lex in lexemes:
        quoted = "'" + lex.replace("'", "") + "'"
        parts.append(f"{quoted}:*" if len(lex) >= 4 and not lex[0].isdigit() else quoted)
    return " | ".join(parts)


def build_danish_tsquery(lexemes: list[str]) -> str:
    """OR-query for PostgreSQL's `danish` stemmer (no `:*` so Snowball stemming runs on each term)."""
    parts = [lex for lex in lexemes if DANISH_ALPHA_RE.match(lex) and len(lex) >= 3]
    return " | ".join(parts)


def vector_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{v:.6f}" for v in vec) + "]"


def rrf_fuse(rankings: list[list[str]], k: int = RRF_K) -> dict[str, float]:
    """Reciprocal Rank Fusion: score(d) = sum_r 1 / (k + rank_r(d)), ranks are 1-based."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return scores


# --------------------------------------------------------------------------------------------
# Rankers
# --------------------------------------------------------------------------------------------
LEXICAL_SQL = text(
    """
    WITH q AS (
        SELECT
            to_tsquery('simple', :tsq) AS simple_q,
            CASE
                WHEN :da_tsq = '' THEN ''::tsquery
                ELSE to_tsquery('danish', :da_tsq)
            END AS danish_q
    ),
    scored AS (
        SELECT
            id,
            CASE WHEN search_vector @@ q.simple_q THEN ts_rank_cd(search_vector, q.simple_q) ELSE 0.0 END AS simple_rank,
            CASE
                WHEN q.danish_q <> ''::tsquery AND (
                    setweight(to_tsvector('danish', coalesce(section, '')), 'A') ||
                    setweight(to_tsvector('danish', coalesce(keywords, '')), 'A') ||
                    setweight(to_tsvector('danish', coalesce(content, '')), 'B')
                ) @@ q.danish_q
                THEN ts_rank_cd(
                    setweight(to_tsvector('danish', coalesce(section, '')), 'A') ||
                    setweight(to_tsvector('danish', coalesce(keywords, '')), 'A') ||
                    setweight(to_tsvector('danish', coalesce(content, '')), 'B'),
                    q.danish_q
                )
                ELSE 0.0
            END AS danish_rank
        FROM knowledge_chunks, q
    )
    SELECT id, (simple_rank + 0.75 * danish_rank) AS rank
    FROM scored
    WHERE simple_rank > 0 OR danish_rank > 0
    ORDER BY rank DESC, id
    LIMIT :n
    """
)
VECTOR_SQL = text(
    """
    SELECT id, 1 - (embedding <=> CAST(:qv AS vector)) AS similarity
    FROM knowledge_chunks
    ORDER BY embedding <=> CAST(:qv AS vector), id
    LIMIT :n
    """
)


class PostgresRetriever:
    name = "postgresql"

    def lexical(self, session, lexemes: list[str], n: int) -> list[tuple[str, float]]:
        if not lexemes:
            return []
        rows = session.execute(
            LEXICAL_SQL,
            {"tsq": build_tsquery(lexemes), "da_tsq": build_danish_tsquery(lexemes), "n": n},
        ).all()
        return [(r.id, float(r.rank)) for r in rows]

    def vector(self, session, qvec: list[float], n: int) -> list[tuple[str, float]]:
        rows = session.execute(VECTOR_SQL, {"qv": vector_literal(qvec), "n": n}).all()
        return [(r.id, float(r.similarity)) for r in rows]

    def fetch(self, session, ids: list[str]) -> dict[str, dict]:
        if not ids:
            return {}
        rows = session.execute(
            text("SELECT id, source, section, lang, content FROM knowledge_chunks WHERE id = ANY(:ids)"),
            {"ids": ids},
        ).mappings()
        return {r["id"]: dict(r) for r in rows}


@lru_cache(maxsize=4)
def _memory_index_for(provider: str, model: str) -> dict:
    vectors = embed_many([chunk_embedding_text(c) for c in KNOWLEDGE_CHUNKS])
    docs = {}
    for c, vec in zip(KNOWLEDGE_CHUNKS, vectors, strict=True):
        toks = [t for t in tokenize(" ".join([c["section"], c["keywords"], c["keywords"], c["content"]])) if t not in STOPWORDS]
        docs[c["id"]] = {"chunk": c, "tokens": toks, "embedding": vec}
    avgdl = sum(len(d["tokens"]) for d in docs.values()) / len(docs)
    return {"docs": docs, "avgdl": avgdl}


def _memory_index() -> dict:
    info = embedding_backend_info()
    return _memory_index_for(str(info["provider"]), str(info["model"]))


class InMemoryRetriever:
    """Degraded-mode fallback (no PostgreSQL): BM25 over the same tokens + cosine over the same embeddings."""

    name = "in-memory-fallback"

    def lexical(self, session, lexemes: list[str], n: int) -> list[tuple[str, float]]:
        idx = _memory_index()
        docs, avgdl = idx["docs"], idx["avgdl"]
        N = len(docs)
        scores: dict[str, float] = {}
        for lex in lexemes:
            matcher = (lambda t, lx=lex: t.startswith(lx)) if len(lex) >= 4 else (lambda t, lx=lex: t == lx)
            df = sum(1 for d in docs.values() if any(matcher(t) for t in d["tokens"]))
            if df == 0:
                continue
            idf = math.log(1 + (N - df + 0.5) / (df + 0.5))
            for doc_id, d in docs.items():
                tf = sum(1 for t in d["tokens"] if matcher(t))
                if tf:
                    dl = len(d["tokens"])
                    scores[doc_id] = scores.get(doc_id, 0.0) + idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * dl / avgdl))
        return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:n]

    def vector(self, session, qvec: list[float], n: int) -> list[tuple[str, float]]:
        docs = _memory_index()["docs"]
        sims = [(doc_id, sum(a * b for a, b in zip(qvec, d["embedding"], strict=True))) for doc_id, d in docs.items()]
        return sorted(sims, key=lambda kv: (-kv[1], kv[0]))[:n]

    def fetch(self, session, ids: list[str]) -> dict[str, dict]:
        docs = _memory_index()["docs"]
        return {
            i: {k: docs[i]["chunk"][k] for k in ("id", "source", "section", "lang", "content")}
            for i in ids
            if i in docs
        }


@lru_cache(maxsize=1)
def _vocabulary() -> frozenset[str]:
    vocab: set[str] = set()
    for c in KNOWLEDGE_CHUNKS:
        toks = [t for t in tokenize(" ".join([c["section"], c["keywords"], c["keywords"], c["content"]])) if t not in STOPWORDS]
        vocab.update(toks)
    return frozenset(vocab)


def lexical_coverage(raw_lexemes: list[str]) -> float:
    """Share of original query lexemes (or their normalized stems) present in the KB vocabulary.

    Guards against answering off-topic questions just because one generic word prefix-matched.
    """
    if not raw_lexemes:
        return 0.0
    vocab = _vocabulary()
    hits = 0
    for raw in raw_lexemes:
        if any(
            cand in vocab or (len(cand) >= 4 and any(t.startswith(cand) for t in vocab))
            for cand in expand_lexeme(raw)
        ):
            hits += 1
    return hits / len(raw_lexemes)


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk]
    backend: str
    lexical_hits: int
    vector_candidates: int
    top_similarity: float
    coverage: float = 0.0


def retrieve(query: str, mode: str, top_k: int) -> RetrievalResult:
    tracer = get_tracer()
    raw_lexemes = _raw_query_lexemes(query)
    lexemes = query_lexemes(query)
    qvec = embed(query) if mode in ("hybrid", "vector") else []
    use_db = db.db_available()
    retriever = PostgresRetriever() if use_db else InMemoryRetriever()

    with tracer.start_as_current_span("rag.retrieve") as span:
        span.set_attribute("rag.mode", mode)
        span.set_attribute("rag.top_k", top_k)
        span.set_attribute("rag.backend", retriever.name)
        session_cm = db.session_scope() if use_db else _null_session()
        with session_cm as session:
            lexical: list[tuple[str, float]] = []
            vector: list[tuple[str, float]] = []
            if mode in ("hybrid", "lexical"):
                with tracer.start_as_current_span("db.query.lexical_tsvector") as s:
                    lexical = retriever.lexical(session, lexemes, CANDIDATE_POOL)
                    s.set_attribute("db.system", "postgresql" if use_db else "memory")
                    s.set_attribute("rag.lexical_hits", len(lexical))
            if mode in ("hybrid", "vector"):
                with tracer.start_as_current_span("db.query.vector_cosine") as s:
                    vector = retriever.vector(session, qvec, CANDIDATE_POOL)
                    s.set_attribute("db.system", "postgresql" if use_db else "memory")
                    s.set_attribute("rag.vector_candidates", len(vector))

            top_sim = vector[0][1] if vector else 0.0
            lex_rank = {doc_id: i for i, (doc_id, _) in enumerate(lexical, start=1)}
            vec_rank = {doc_id: i for i, (doc_id, _) in enumerate(vector, start=1)}
            vec_sim = dict(vector)

            coverage = lexical_coverage(raw_lexemes)
            if mode == "lexical":
                ordered = [(doc_id, score) for doc_id, score in lexical] if coverage >= MIN_LEXICAL_COVERAGE else []
            elif mode == "vector":
                ordered = [(d, s) for d, s in vector if s >= MIN_VECTOR_SIMILARITY]
            else:
                if top_sim < MIN_VECTOR_SIMILARITY and (not lexical or coverage < MIN_LEXICAL_COVERAGE):
                    ordered = []
                else:
                    with tracer.start_as_current_span("rag.rrf_fusion") as s:
                        fused = rrf_fuse([[d for d, _ in lexical], [d for d, _ in vector]])
                        # A chunk only reached via a very weak vector match is noise, not evidence.
                        fused = {d: sc for d, sc in fused.items() if d in lex_rank or vec_sim.get(d, 0) >= MIN_VECTOR_SIMILARITY}
                        ordered = sorted(
                            fused.items(),
                            key=lambda kv: (-kv[1], lex_rank.get(kv[0], 10**6), vec_rank.get(kv[0], 10**6), kv[0]),
                        )
                        s.set_attribute("rag.rrf_k", RRF_K)
            ordered = ordered[:top_k]
            rows = retriever.fetch(session, [d for d, _ in ordered])

        chunks = [
            RetrievedChunk(
                id=doc_id,
                source=rows[doc_id]["source"],
                section=rows[doc_id]["section"],
                lang=rows[doc_id]["lang"],
                content=rows[doc_id]["content"],
                score=round(score, 6),
                lexical_rank=lex_rank.get(doc_id),
                vector_rank=vec_rank.get(doc_id),
            )
            for doc_id, score in ordered
            if doc_id in rows
        ]
        span.set_attribute("rag.results", len(chunks))
    return RetrievalResult(chunks, retriever.name, len(lexical), len(vector), round(top_sim, 4), round(coverage, 3))


class _null_session:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


def plan_note(mode: str, result: RetrievalResult, query: str) -> str:
    concepts = ", ".join(concept_names(query)[:5]) or "none"
    emb_info = embedding_backend_info()
    emb_label = emb_info["label"]
    if result.backend == "postgresql":
        engines = {
            "hybrid": (
                f"PostgreSQL tsvector('simple'+'danish') GIN + ts_rank_cd  ⊕  "
                f"pgvector vector({EMBEDDING_DIM}) cosine (<=>, HNSW, {emb_label}) "
                f"fused with Reciprocal Rank Fusion (k=60)"
            ),
            "lexical": "PostgreSQL tsvector('simple'+'danish') GIN index ranked by ts_rank_cd",
            "vector": f"pgvector vector({EMBEDDING_DIM}) cosine distance (<=>) via HNSW vector_cosine_ops ({emb_label})",
        }[mode]
    else:
        engines = f"in-memory fallback ({mode}: BM25 + cosine via {emb_label}; PostgreSQL degraded)"
    return (
        f"{engines}; lexical hits={result.lexical_hits}, vector candidates={result.vector_candidates}, "
        f"top cosine={result.top_similarity:.3f}, term coverage={result.coverage:.0%}; query concepts: {concepts}."
    )


def excerpt_for(chunk: RetrievedChunk, query: str, max_len: int = 280) -> str:
    excerpt = " ".join(best_sentences(chunk.content, query, limit=1))
    return excerpt if len(excerpt) <= max_len else excerpt[: max_len - 1].rstrip() + "…"


def answer_query(query: str, mode: str = "hybrid", top_k: int = 4, record_metrics: bool = True) -> dict:
    tracer = get_tracer()
    start = time.perf_counter()
    lang = detect_language(query)
    with tracer.start_as_current_span("rag.query") as span:
        span.set_attribute("rag.mode", mode)
        verdict = detect_prompt_injection(query)
        span.set_attribute("rag.injection_detected", verdict.detected)
        if verdict.detected:
            latency = (time.perf_counter() - start) * 1000
            if record_metrics:
                observe_rag(mode, "injection_blocked", latency)
            logger.info("prompt injection blocked", extra={"patterns": verdict.patterns})
            return {
                "query": query,
                "mode": mode,
                "provider": "injection-guard",
                "latency_ms": round(latency, 3),
                "answer": injection_refusal(lang),
                "grounded": True,
                "injection_detected": True,
                "citations": [],
                "query_plan_note": f"Blocked by prompt-injection guard before retrieval (patterns: {', '.join(verdict.patterns)}).",
            }

        result = retrieve(query, mode, top_k)
        with tracer.start_as_current_span("rag.generate") as gen_span:
            answer, provider_name, grounded = generate_grounded_answer(query, result.chunks, lang)
            gen_span.set_attribute("rag.provider", provider_name)
        latency = (time.perf_counter() - start) * 1000
        outcome = "answered" if result.chunks else "no_context"
        if record_metrics:
            observe_rag(mode, outcome, latency)
        return {
            "query": query,
            "mode": mode,
            "provider": provider_name,
            "latency_ms": round(latency, 3),
            "answer": answer,
            "grounded": grounded,
            "injection_detected": False,
            "citations": [
                {
                    "chunk_id": c.id,
                    "source": c.source,
                    "section": c.section,
                    "score": c.score,
                    "lexical_rank": c.lexical_rank,
                    "vector_rank": c.vector_rank,
                    "excerpt": excerpt_for(c, query),
                }
                for c in result.chunks
            ],
            "query_plan_note": plan_note(mode, result, query),
        }
