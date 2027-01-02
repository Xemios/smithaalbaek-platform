#!/usr/bin/env bash
# End-to-end verification: throwaway pgvector/pgvector:pg16 on a temp network, alembic upgrade head,
# full pytest in the test image, then the hardened runtime image (read-only, cap_drop ALL) smoke-tested.
set -euo pipefail
NET="opshub-verify-$$"
PG="opshub-verify-pg-$$"
API="opshub-verify-api-$$"
cleanup() { docker rm -f "$API" "$PG" >/dev/null 2>&1 || true; docker network rm "$NET" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker network create "$NET" >/dev/null
docker run -d --name "$PG" --network "$NET" -e POSTGRES_USER=opshub -e POSTGRES_PASSWORD=verifypass -e POSTGRES_DB=opshub pgvector/pgvector:pg16 >/dev/null
for i in $(seq 1 30); do docker exec "$PG" pg_isready -U opshub -d opshub >/dev/null 2>&1 && break; sleep 1; done
sleep 2
URL="postgresql+psycopg://opshub:verifypass@$PG:5432/opshub"

echo "== alembic upgrade head (runtime image, read-only rootfs)"
docker run --rm --network "$NET" --read-only --tmpfs /tmp -e DATABASE_URL="$URL" smithaalbaek-ops-hub-api:latest alembic upgrade head
docker run --rm --network "$NET" --read-only --tmpfs /tmp -e DATABASE_URL="$URL" smithaalbaek-ops-hub-api:latest alembic current

echo "== ruff & bandit (test image)"
docker run --rm --read-only --tmpfs /tmp smithaalbaek-ops-hub-api:test ruff check --no-cache app evals tests
docker run --rm --read-only --tmpfs /tmp smithaalbaek-ops-hub-api:test bandit -r app -ll -q

echo "== pytest -v (test image)"
docker run --rm --network "$NET" --read-only --tmpfs /tmp -e TEST_DATABASE_URL="$URL" smithaalbaek-ops-hub-api:test \
  python -m pytest -v -p no:cacheprovider -p no:warnings 2>&1 | grep -vE '^\{"ts"' | tail -95

echo "== runtime smoke test (read-only, cap_drop ALL, no-new-privileges, 512m memory cap)"
docker run -d --name "$API" --network "$NET" --read-only --tmpfs /tmp --cap-drop ALL \
  --security-opt no-new-privileges:true --pids-limit 128 --memory 512m --memory-swap 512m \
  -e DATABASE_URL="$URL" -e FAKTURA_URL=http://faktura-auditor:8000/health -e ORDRE_URL=http://ordre-parser:8000/health \
  smithaalbaek-ops-hub-api:latest >/dev/null
for i in $(seq 1 30); do docker exec "$API" python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)" >/dev/null 2>&1 && break; sleep 1; done
docker exec "$API" id
docker exec -i "$API" python - <<'PY'
import json, urllib.request
B = "http://127.0.0.1:8000"
def call(method, path, body=None, headers=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(B + path, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), dict(e.headers)
s, b, h = call("GET", "/health"); print("health", s, b)
s2, b2, _ = call("GET", "/api/health"); print("api/health", s2, b2); assert s2 == 200 and b2 == b
s, b, _ = call("POST", "/api/rag/query", {"query": "Hvilken momssats gælder for danske fakturaer?", "top_k": 3}); j = json.loads(b)
print("rag-moms-da", s, j["provider"], [c["chunk_id"] for c in j["citations"]], round(j["latency_ms"], 2), "ms")
assert j["provider"] == "extractive-grounded" and j["citations"][0]["chunk_id"] == "moms-25-procent-beregning"
s, b, _ = call("POST", "/api/rag/query", {"query": "Hvordan håndterer OIOUBL 2.02 rabataftaler og 25% moms?", "top_k": 3}); j = json.loads(b)
print("rag-oioubl-da", s, j["provider"], [c["chunk_id"] for c in j["citations"]], round(j["latency_ms"], 2), "ms")
assert j["citations"][0]["chunk_id"] == "oioubl-202-dansk-faktura"
s, b, _ = call("GET", "/api/rag/evals"); j = json.loads(b)
print("evals", s, {k: j[k] for k in ("precision_at_3", "mrr", "citation_grounding_rate", "injection_block_rate", "passed_cases", "total_cases", "retrieval_backend")})
sd = json.loads(call("POST", "/api/webhooks/sign-demo", {"event_type": "b2b.order.parsed", "idempotency_key": "smoke-1", "payload": {"po": "PO-1"}})[1])
print("ingest", call("POST", "/api/webhooks/ingest", raw=sd["canonical_body"].encode(), headers=sd["headers"])[0],
      "dup", call("POST", "/api/webhooks/ingest", raw=sd["canonical_body"].encode(), headers=sd["headers"])[0],
      "tampered", call("POST", "/api/webhooks/ingest", raw=sd["canonical_body"].replace("PO-1", "PO-2").encode(), headers=sd["headers"])[0])
sd2 = json.loads(call("POST", "/api/webhooks/sign-demo", {"event_type": "b2b.order.parsed", "idempotency_key": "smoke-dlq", "payload": {}})[1])
s, b, _ = call("POST", "/api/webhooks/ingest", raw=sd2["canonical_body"].encode(), headers={**sd2["headers"], "X-Simulate-Downstream-Failure": "true"})
did = json.loads(b)["delivery"]["id"]; print("dlq", s, "replay", call("POST", f"/api/webhooks/deliveries/{did}/replay")[0], "replay-again", call("POST", f"/api/webhooks/deliveries/{did}/replay")[0])
s, b, _ = call("GET", "/api/webhooks/deliveries"); print("deliveries", s, json.loads(b)["summary"])
s, b, h = call("GET", "/api/telemetry/summary"); j = json.loads(b)
print("summary", s, j["database"], [(x["name"], x["status"]) for x in j["services"]], j["metrics"], "cache:", h.get("cache-control"))
print("blueprints", [call("GET", f"/api/blueprints/{p}")[0] for p in ("power-automate", "make", "n8n")])
s, b, _ = call("GET", "/metrics"); print("metrics", s, len([l for l in b.splitlines() if l.startswith("opshub_")]), "opshub_* samples")
PY
echo "== container logs (tail)"
docker logs "$API" 2>&1 | tail -4
echo "== VERIFY OK"
