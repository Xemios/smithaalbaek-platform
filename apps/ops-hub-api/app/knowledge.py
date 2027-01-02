"""Seed knowledge base: 19 synthetic-but-accurate DA/EN technical runbook chunks.

These are written as internal runbook excerpts for Danish SME back-office automation and
the ops-hub platform itself. `keywords` are indexed with tsvector weight A (same as
`section`) to boost exact technical identifiers (OIOUBL, BR-CO-15, UNIT_MISMATCH, 1390 ...).
"""

from __future__ import annotations

KNOWLEDGE_CHUNKS: list[dict] = [
    {
        "id": "oioubl-202-invoice-audit",
        "source": "runbooks/e-invoicing/oioubl-2.02-audit.md",
        "section": "OIOUBL 2.02 XML invoice audit checklist",
        "lang": "en",
        "tags": ["oioubl", "xml", "invoice", "audit", "nemhandel"],
        "keywords": "OIOUBL 2.02 UBL XML NemHandel InvoiceLine LegalMonetaryTotal LineExtensionAmount PayableAmount defusedxml Decimal",
        "content": (
            "OIOUBL 2.02 is the Danish UBL 2.0 profile exchanged over NemHandel. Parse supplier XML with "
            "defusedxml (never the stdlib parser: XXE and billion-laughs attacks) and resolve the cbc/cac "
            "namespaces explicitly. Audit line by line using Python Decimal, never float: for every "
            "cac:InvoiceLine check cbc:InvoicedQuantity x cac:Price/cbc:PriceAmount (divided by cbc:BaseQuantity "
            "when present) against cbc:LineExtensionAmount. Then reconcile the header: the sum of line "
            "LineExtensionAmount must equal cac:LegalMonetaryTotal/cbc:LineExtensionAmount, and "
            "TaxExclusiveAmount = LineExtensionAmount - AllowanceTotalAmount + ChargeTotalAmount. "
            "PayableAmount must equal TaxInclusiveAmount minus PrepaidAmount. Allow at most 0.01 DKK rounding "
            "tolerance per document and report every deviation as an explicit audit finding instead of "
            "silently correcting the supplier's totals."
        ),
    },
    {
        "id": "oioubl-202-dansk-faktura",
        "source": "runbooks/e-invoicing/oioubl-2.02-dansk-faktura.md",
        "section": "OIOUBL 2.02: krav til elektronisk faktura, rabataftaler og 25 % moms",
        "lang": "da",
        "tags": ["oioubl", "xml", "nemhandel", "rabat"],
        "keywords": "OIOUBL 2.02 UBL XML elektronisk faktura NemHandel EndpointID InvoiceLine AllowanceCharge ChargeIndicator rabataftale rabataftaler rabat 25 moms LegalMonetaryTotal PayableAmount",
        "content": (
            "En elektronisk faktura i OIOUBL 2.02 (udvekslet via NemHandel) kræver gyldig "
            "modtager-identifikation (EndpointID med EAN/GLN eller CVR), unik faktura-ID, "
            "udstedelsesdato samt fuldstændige fakturalinjer (cac:InvoiceLine) med antal, enhedspris "
            "og linjebeløb (LineExtensionAmount). Rabataftaler og gebyrer angives eksplicit i "
            "cac:AllowanceCharge med ChargeIndicator false for rabat og true for gebyr, så linje- og "
            "dokumentrabatter fratrækkes før momsgrundlaget (TaxExclusiveAmount). På afgiftspligtige "
            "linjer og i cac:TaxTotal angives 25 % moms (TaxCategory 'S'), og hovedet skal stemme med "
            "LegalMonetaryTotal/PayableAmount inden for 0,01 kr. afrundingstolerance. Ved fejl eller "
            "afvigelser holdes dokumentet til manuel bogholderikontrol i stedet for automatisk bogføring."
        ),
    },
    {
        "id": "peppol-bis3-schematron",
        "source": "runbooks/e-invoicing/peppol-bis-billing-3.md",
        "section": "Peppol BIS Billing 3.0 identifiers and Schematron rules",
        "lang": "en",
        "tags": ["peppol", "bis3", "en16931", "schematron", "validation"],
        "keywords": "Peppol BIS Billing 3.0 EN16931 CustomizationID ProfileID EndpointID schemeID 0184 0088 BR-CO-10 BR-CO-15 Schematron",
        "content": (
            "Peppol BIS Billing 3.0 is the CEN EN 16931 compliant UBL 2.1 invoice. Required header values: "
            "cbc:CustomizationID = urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0 "
            "and cbc:ProfileID = urn:fdc:peppol.eu:2017:poacc:billing:01:1.0. Party endpoints use "
            "cbc:EndpointID with schemeID 0184 for a Danish CVR number or 0088 for a GLN/EAN location number. "
            "Validate with the official Schematron rule sets before posting: BR-CO-10 (sum of invoice line net "
            "amounts = LineExtensionAmount), BR-CO-13 (TaxExclusiveAmount = line total - allowances + charges) "
            "and BR-CO-15 (TaxInclusiveAmount = TaxExclusiveAmount + TaxAmount). A fatal Schematron error means "
            "the document must be rejected back to the sender through the access point, not patched locally."
        ),
    },
    {
        "id": "moms-25-procent-beregning",
        "source": "runbooks/bogholderi/moms-25-procent.md",
        "section": "Dansk moms 25 %: momssats, beregning, momsbrøk og afgiftskoder",
        "lang": "da",
        "tags": ["moms", "vat", "skat", "afgift", "dkk", "dansk", "faktura"],
        "keywords": "moms VAT momssats momssatser momsprocent momsbeløb 25 procent momsbrøk 20 procent dansk danske Danmark DKK fakturaer faktura invoice TaxCategory S Z E AE omvendt betalingspligt I25 momsgrundlag",
        "content": (
            "Standardsatsen (momssatsen) for dansk moms på danske fakturaer er 25 % af momsgrundlaget. "
            "Momsgrundlaget er linjebeløbet efter linjerabatter og eventuelle dokumentrabatter/-gebyrer "
            "(AllowanceCharge). Fra et beløb inkl. moms findes momsen med momsbrøken 20 % (brutto x 0,20), "
            "og nettobeløbet er brutto x 0,80. I OIOUBL og Peppol angives satsen i cac:TaxCategory med "
            "cbc:ID 'S' og cbc:Percent 25; 'Z' bruges til 0-sats, 'E' til momsfritagne ydelser og 'AE' "
            "til omvendt betalingspligt (fx EU-varekøb B2B eller byggeydelser). Kontrollér at "
            "cac:TaxTotal/cbc:TaxAmount = sum af TaxSubtotal, og at hver TaxSubtotal = "
            "TaxableAmount x 25 %, afrundet til hele øre. I e-conomic bogføres købsmoms typisk med "
            "momskoden I25; ved afvigelse sættes fakturaen til manuel momskontrol i stedet for "
            "automatisk bogføring."
        ),
    },
    {
        "id": "rabat-afstemning-konti-1390",
        "source": "runbooks/bogholderi/rabat-og-kontoafstemning.md",
        "section": "Rabatter, gebyrer og afstemning på konto 1310/1320/1390/1399",
        "lang": "da",
        "tags": ["rabat", "allowance", "konto", "afstemning", "e-conomic"],
        "keywords": "AllowanceCharge ChargeIndicator rabat rabatter rabataftale rabataftaler dokumentrabat linjerabat gebyr fragt konto 1310 VVS 1320 El 1390 1399 ukendt afstemning kontering",
        "content": (
            "Dokumentrabatter og -gebyrer ligger i cac:AllowanceCharge: cbc:ChargeIndicator false betyder rabat "
            "(allowance), true betyder gebyr/fragt (charge). Kontoplanen i demoen konterer varekøb pr. varegruppe: "
            "1310 = VVS-varekøb, 1320 = El-varekøb og 1399 = ukendt/uafklaret varegruppe, som altid kræver manuel "
            "kontering. Nettoeffekten af dokumentniveauets rabatter og gebyrer (ChargeTotalAmount minus "
            "AllowanceTotalAmount) bogføres samlet på konto 1390 Rabatter og gebyrer, så summen af "
            "omkostningslinjerne pr. konto stemmer præcist med TaxExclusiveAmount. Afstemningsreglen er: sum(1310 + "
            "1320 + 1399 + 1390) = TaxExclusiveAmount. Afviger summen med mere end 0,01 kr., holdes bilaget til "
            "gennemsyn, og differencen vises i auditrapporten."
        ),
    },
    {
        "id": "economic-supplier-invoice-draft",
        "source": "runbooks/erp/e-conomic-supplier-draft.md",
        "section": "e-conomic REST API: supplier invoice drafts in a journal",
        "lang": "en",
        "tags": ["e-conomic", "erp", "supplier", "journal", "api"],
        "keywords": "e-conomic REST API journals vouchers supplierInvoices X-AppSecretToken X-AgreementGrantToken kassekladde contraAccount draft",
        "content": (
            "Create supplier invoices in e-conomic as drafts in a journal (kassekladde) instead of booking them "
            "directly: POST https://restapi.e-conomic.com/journals/{journalNumber}/vouchers with the headers "
            "X-AppSecretToken and X-AgreementGrantToken (store both in a secret manager, never in the workflow "
            "JSON). Each voucher contains entries.supplierInvoices[] with supplier.supplierNumber, "
            "supplierInvoiceNumber, date, dueDate, currency DKK, amount (incl. VAT) and contraAccount.accountNumber "
            "(for example 1310) plus the VAT code. Use the supplier invoice number + supplier number as a "
            "natural idempotency key and check the journal for an existing voucher before posting, because the "
            "endpoint is not idempotent. A bookkeeper approves and books the journal; the automation only prepares "
            "audited drafts and holds disputed invoices."
        ),
    },
    {
        "id": "business-central-sales-order-api",
        "source": "runbooks/erp/business-central-sales-orders.md",
        "section": "Dynamics 365 Business Central API v2.0: sales orders",
        "lang": "en",
        "tags": ["business-central", "erp", "sales-order", "api", "oauth"],
        "keywords": "Business Central API v2.0 salesOrders salesOrderLines customerNumber externalDocumentNumber lineObjectNumber OAuth2 Entra ID If-Match ETag",
        "content": (
            "Business Central exposes sales orders through the standard API v2.0: POST "
            "/api/v2.0/companies({companyId})/salesOrders with customerNumber, externalDocumentNumber (the "
            "customer's PO reference) and requestedDeliveryDate, then POST each line to "
            ".../salesOrders({id})/salesOrderLines with lineType 'Item', lineObjectNumber (item number), quantity "
            "and unitOfMeasureCode. Authenticate with OAuth 2.0 client credentials from a Microsoft Entra ID app "
            "registration scoped to https://api.businesscentral.dynamics.com/.default. Updates (PATCH) require the "
            "If-Match header with the record's @odata.etag to prevent lost updates. Query by "
            "externalDocumentNumber before creating an order so a re-delivered webhook never creates a duplicate "
            "sales order."
        ),
    },
    {
        "id": "uniconta-salgsordre-api",
        "source": "runbooks/erp/uniconta-salgsordrer.md",
        "section": "Uniconta: oprettelse af salgsordrer via API",
        "lang": "da",
        "tags": ["uniconta", "erp", "salgsordre", "api"],
        "keywords": "Uniconta API CrudAPI DebtorOrderClient DebtorOrderLineClient salgsordre ordrelinje debitor YourRef",
        "content": (
            "I Uniconta oprettes salgsordrer via Uniconta API (.NET) med CrudAPI. Først indsættes en "
            "DebtorOrderClient med debitorkonto (Account), kundens reference (YourRef = kundens PO-nummer) og "
            "ønsket leveringsdato; derefter indsættes DebtorOrderLineClient-rækker med varenummer (Item), antal (Qty) "
            "og enhed, knyttet til ordrehovedet via SetMaster. Brug en dedikeret API-bruger med begrænsede "
            "rettigheder, og gem login uden for koden. Før indsættelse slås ordren op på YourRef for at undgå "
            "dubletter, når samme ordremail eller webhook behandles igen. Linjer med QA-flag som UNIT_MISMATCH "
            "eller ukendt varenummer oprettes ikke automatisk, men sendes til manuel godkendelse."
        ),
    },
    {
        "id": "b2b-pakning-unit-mismatch",
        "source": "runbooks/ordre/pakningsstoerrelser-og-enheder.md",
        "section": "B2B-ordrer: pakningsmultiplikatorer og UNIT_MISMATCH",
        "lang": "da",
        "tags": ["ordre", "pakning", "enhed", "unit_mismatch", "qa"],
        "keywords": "pakningsstørrelse pakning multiplikator kolli kasse ks karton stk UNIT_MISMATCH PACK_SIZE_ASSUMED enhed C62",
        "content": (
            "Danske B2B-ordremails blander enheder: '3 ks à 12 stk' betyder 36 stk, mens '2 kolli' kun kan "
            "omregnes, hvis varekataloget kender pakningsstørrelsen. Parseren normaliserer til katalogets "
            "salgsenhed (UN/ECE-kode C62 = styk) og ganger med pakningsmultiplikatoren. Hvis kunden bestiller i "
            "en anden enhed end den, varen prissættes i (fx 'kasser' af en vare der sælges pr. meter), rejses "
            "flaget UNIT_MISMATCH med severity critical: linjen må aldrig omregnes stiltiende, fordi en forkert "
            "enhed giver fejlprissætning med faktor 10-100. Antages en standardpakning uden eksplicit angivelse, "
            "rejses PACK_SIZE_ASSUMED som advarsel, og ordren går til menneskelig QA før den bliver salgsordre."
        ),
    },
    {
        "id": "iso-uge-53-leveringsdato",
        "source": "runbooks/ordre/iso-uger-og-leveringsdatoer.md",
        "section": "ISO-uge 53 og leveringsdatoer ved årsskiftet",
        "lang": "da",
        "tags": ["iso-uge", "uge 53", "leveringsdato", "kalender"],
        "keywords": "ISO 8601 uge 53 ugenummer leveringsuge date.fromisocalendar årsskifte AMBIGUOUS_DELIVERY_WEEK 2026 2027",
        "content": (
            "Danske kunder skriver ofte 'levering uge 53'. Efter ISO 8601 har et år 53 uger, når 1. januar er en "
            "torsdag (eller en onsdag i et skudår). 2026 har derfor uge 53 (mandag 28. december 2026 til søndag "
            "3. januar 2027), mens 2025 kun har 52 uger. Beregn altid mandagen med date.fromisocalendar(år, uge, 1): "
            "funktionen kaster ValueError for uge 53 i et år med 52 uger, og den fejl skal blive et QA-flag "
            "(AMBIGUOUS_DELIVERY_WEEK) frem for en gættet dato. Brug ISO-året (isocalendar().year), ikke "
            "kalenderåret, ved årsskiftet: 1. januar 2027 ligger i uge 53 af 2026. Leveringsdatoer i weekender eller "
            "på helligdage flages separat."
        ),
    },
    {
        "id": "b2b-ordremail-parsing",
        "source": "runbooks/ordre/ordremail-parsing.md",
        "section": "Parsing af danske B2B-ordremails: SKU-koder, talformater, haste-ordrer og QA-flag",
        "lang": "da",
        "tags": ["ordre", "email", "parsing", "sku", "qa", "regex"],
        "keywords": "ordremail ordremails ordre-parser ordreparser fritekst parsing talformat 1.250,50 haster hurtigst muligt RUSH_DELIVERY_FLAG MISSING_PO_REFERENCE UNKNOWN_OR_AMBIGUOUS_ITEM varenummer varenumre SKU SKU-koder",
        "content": (
            "Fritekst-ordremails parses deterministisk af ordre-parseren med regler, ikke gætværk. Danske "
            "talformater bruger punktum som tusindtalsseparator og komma som decimaltegn ('1.250,50 kr.'), "
            "så normalisér før Decimal-konvertering. Varenumre og SKU-koder (fx alfanumeriske koder som "
            "VVS-1042 eller EL-8820) genkendes med mønstre og matches direkte mod varekataloget; ukendte "
            "eller tvetydige linjer giver UNKNOWN_OR_AMBIGUOUS_ITEM. Ord som 'haster', 'hurtigst muligt' "
            "eller 'senest i morgen' giver RUSH_DELIVERY_FLAG, og manglende kunde-PO giver "
            "MISSING_PO_REFERENCE. Vage mængder som 'ca. 20' eller 'samme som sidst' kræver menneskelig "
            "afklaring. Resultatet er et struktureret ERP-udkast plus en liste af QA-flag med severity, "
            "så kun rene ordrer oprettes automatisk i e-conomic, Business Central eller Uniconta."
        ),
    },
    {
        "id": "n8n-human-in-the-loop-routing",
        "source": "runbooks/automation/n8n-human-in-the-loop.md",
        "section": "n8n human-in-the-loop routing with Wait and IF nodes",
        "lang": "en",
        "tags": ["n8n", "workflow", "approval", "human-in-the-loop"],
        "keywords": "n8n IF node Switch Wait node resumeUrl $execution.resumeUrl approval Error Trigger human-in-the-loop routing",
        "content": (
            "In n8n, route every parsed order or audited invoice through an IF/Switch node on the deterministic "
            "result: clean documents continue to the ERP draft node, while anything with critical QA flags or an "
            "audit discrepancy goes to a human review branch. The review branch posts a summary to Slack/Teams or "
            "e-mail containing approve/reject links built from $execution.resumeUrl, then pauses in a Wait node "
            "set to 'On Webhook Call' with a timeout (for example 24 hours) that escalates instead of auto-approving. "
            "Configure a separate Error Trigger workflow so failed executions alert the on-call person, and keep "
            "credentials in n8n's encrypted credential store, never inline in HTTP Request nodes."
        ),
    },
    {
        "id": "power-automate-hmac-webhook",
        "source": "runbooks/automation/power-automate-webhooks.md",
        "section": "Power Automate / Logic Apps: signed webhook calls",
        "lang": "en",
        "tags": ["power-automate", "logic-apps", "hmac", "webhook", "azure"],
        "keywords": "Power Automate Logic Apps When a HTTP request is received HTTP action HMAC SHA256 Azure Function API Management Key Vault X-Hub-Signature-256",
        "content": (
            "Power Automate and Logic Apps expressions have no built-in HMAC-SHA256 function, so sign outgoing "
            "webhooks in a small Azure Function (or an API Management policy) that reads the shared secret from "
            "Azure Key Vault, computes sha256=<hex> over the exact request body and returns it to the flow. The "
            "flow then calls the HTTP action with headers X-Hub-Signature-256 and X-Idempotency-Key, using a "
            "stable business key (for example invoice number) rather than guid() so retries stay idempotent. For "
            "inbound calls, the 'When a HTTP request is received' trigger's SAS URL is a bearer secret: rotate it, "
            "and validate HMAC signatures in APIM before the flow runs. Configure the HTTP action retry policy "
            "(exponential, 4 attempts) and a 'run after has failed' branch that raises an alert."
        ),
    },
    {
        "id": "make-webhook-idempotency-incomplete",
        "source": "runbooks/automation/make-scenarios.md",
        "section": "Make.com scenarios: HMAC signing, data store idempotency and incomplete executions",
        "lang": "en",
        "tags": ["make", "integromat", "webhook", "idempotency", "error-handling"],
        "keywords": "Make.com scenario custom webhook sha256 HMAC data store incomplete executions Break directive error handler blueprint",
        "content": (
            "In Make.com, sign outbound requests with the built-in sha256(text; encoding; key) function, which "
            "returns an HMAC when a key is supplied, and send it as X-Hub-Signature-256: sha256=<hex>. For inbound "
            "custom webhooks, store each processed idempotency key in a Data store and add a filter that stops "
            "the scenario when the key already exists. Attach a Break error handler with automatic retries to "
            "the HTTP module and enable 'Allow storing of incomplete executions': failed bundles are kept as "
            "incomplete executions, which is Make's equivalent of a dead-letter queue and can be resolved and "
            "re-run later. Export scenarios as blueprint JSON to version them in Git."
        ),
    },
    {
        "id": "webhook-hmac-idempotency-dlq",
        "source": "runbooks/platform/ops-hub-webhooks.md",
        "section": "ops-hub webhook ingestion: HMAC verification, idempotency keys, DLQ and replay",
        "lang": "en",
        "tags": ["webhook", "hmac", "idempotency", "dlq", "replay", "postgresql"],
        "keywords": "X-Hub-Signature-256 hmac.compare_digest raw body X-Idempotency-Key UNIQUE IntegrityError dead-letter queue DLQ replay 409 401",
        "content": (
            "The ops-hub ingest endpoint computes HMAC-SHA256 over the raw request bytes (before any JSON parsing) "
            "and compares it with the X-Hub-Signature-256 header using hmac.compare_digest, a constant-time "
            "comparison that prevents timing attacks; a bad or missing signature returns HTTP 401. Providers retry "
            "on timeouts, so the same event can arrive twice: the X-Idempotency-Key is stored in a PostgreSQL "
            "column with a UNIQUE constraint, and a concurrent duplicate that loses the race raises IntegrityError, "
            "which is caught and answered with 200 'deduplicated' instead of processing the event again. When the "
            "downstream ERP fails, the delivery is persisted with status 'dlq' and the error (HTTP 202) instead of "
            "being lost. An operator can replay it once: replay increments attempt_count, sets status 'replayed' "
            "and returns 409 Conflict if it was already processed or replayed."
        ),
    },
    {
        "id": "postgres-alembic-migrations",
        "source": "runbooks/platform/postgres-alembic.md",
        "section": "PostgreSQL 16 schema migrations with Alembic",
        "lang": "en",
        "tags": ["postgresql", "alembic", "migrations", "sqlalchemy"],
        "keywords": "Alembic alembic upgrade head revision down_revision alembic_version advisory lock SQLAlchemy 2.0 psycopg expand contract",
        "content": (
            "Schema changes are versioned with Alembic on top of SQLAlchemy 2.0 and psycopg 3. Each migration "
            "file has a revision id and a down_revision, forming a linear chain; the alembic_version table records "
            "the current head, so 'alembic upgrade head' only applies what is missing. The service runs migrations "
            "at startup inside a transaction guarded by pg_advisory_xact_lock, so several replicas can boot "
            "simultaneously without racing CREATE TABLE. Review autogenerated migrations by hand, keep DDL "
            "transactional (PostgreSQL supports transactional DDL), and use the expand/contract pattern for "
            "zero-downtime changes: add nullable columns first, backfill, deploy code, then add constraints. "
            "Verify index usage with EXPLAIN (ANALYZE, BUFFERS) before and after."
        ),
    },
    {
        "id": "pgvector-hybrid-rag-rrf",
        "source": "runbooks/platform/hybrid-rag.md",
        "section": "Hybrid RAG in PostgreSQL: tsvector + pgvector fused with RRF",
        "lang": "en",
        "tags": ["rag", "pgvector", "tsvector", "rrf", "embeddings"],
        "keywords": "pgvector vector(768) fastembed ONNX multilingual cosine distance <=> HNSW vector_cosine_ops tsvector GIN ts_rank_cd simple Reciprocal Rank Fusion RRF k=60 hybrid retrieval",
        "content": (
            "Hybrid retrieval runs two rankers inside PostgreSQL. Lexical: a generated tsvector column using the "
            "'simple' text search configuration (no stemming, so Danish and English tokens and codes such as "
            "BR-CO-15 or 1390 match exactly) plus Danish Snowball stemming, indexed with GIN and ranked by "
            "ts_rank_cd. Semantic: a pgvector vector(768) embedding column populated by a quantized multilingual "
            "CPU ONNX model via fastembed (supporting Danish, English and French natively, with a deterministic "
            "768-dim fallback for offline tests), searched with the cosine distance operator <=> and an HNSW index "
            "using vector_cosine_ops. The two ranked lists are fused with Reciprocal Rank Fusion: score(d) = sum "
            "over rankers of 1 / (k + rank), with k = 60, which needs no score normalisation. Exact identifiers "
            "win through the lexical ranker, paraphrases and cross-lingual questions through the vector ranker. "
            "Answers must cite chunk ids, and an automated eval harness tracks Precision@3 and MRR."
        ),
    },
    {
        "id": "docker-caddy-hardening",
        "source": "runbooks/platform/container-and-edge-hardening.md",
        "section": "Container hardening (non-root, read-only) and Caddy HSTS/CSP",
        "lang": "en",
        "tags": ["docker", "caddy", "security", "hsts", "csp"],
        "keywords": "Docker non-root USER read_only tmpfs cap_drop ALL no-new-privileges pids_limit Caddy HSTS Strict-Transport-Security Content-Security-Policy",
        "content": (
            "Every service container runs as a dedicated non-root user with read_only: true, a tmpfs mounted on "
            "/tmp, cap_drop: [ALL], security_opt no-new-privileges:true, pids_limit and memory/CPU limits; "
            "PYTHONDONTWRITEBYTECODE=1 keeps Python from writing .pyc files into the read-only image. Ports bind to "
            "127.0.0.1 only and Caddy is the single public entry point: it obtains and renews TLS certificates "
            "automatically, sends Strict-Transport-Security: max-age=31536000; includeSubDomains, strips the Server "
            "header and enforces a strict Content-Security-Policy (script-src 'self', no unsafe-inline). Internal "
            "endpoints such as /metrics are not routed publicly, and request_body max_size limits upload abuse."
        ),
    },
    {
        "id": "restic-krypteret-backup",
        "source": "runbooks/drift/restic-backup.md",
        "section": "Krypteret backup med Restic og gendannelsestest",
        "lang": "da",
        "tags": ["restic", "backup", "kryptering", "drift", "postgresql"],
        "keywords": "Restic backup snapshot forget prune keep-daily keep-weekly pg_dump kryptering AES-256 gendannelse restore check",
        "content": (
            "Backups tages med Restic, som krypterer alle data på klientsiden (AES-256 med Poly1305-MAC) før de "
            "sendes til et offsite repository, fx S3-kompatibelt objektlager. PostgreSQL dumpes først konsistent "
            "med pg_dump --format=custom, og dumpet sendes direkte til restic backup --stdin. Opbevaringspolitikken "
            "håndhæves med restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune, og restic check "
            "verificerer repositoryets integritet. Repository-adgangskoden ligger i en fil med rettigheder 600 uden "
            "for git. En backup tæller først, når den er gendannet: kør en månedlig gendannelsestest med restic "
            "restore og pg_restore til en midlertidig database, og dokumentér tiden (RTO)."
        ),
    },
]

EXPECTED_CHUNK_COUNT = 19

if len(KNOWLEDGE_CHUNKS) != EXPECTED_CHUNK_COUNT or len({c["id"] for c in KNOWLEDGE_CHUNKS}) != EXPECTED_CHUNK_COUNT:  # import-time invariant
    raise RuntimeError(f"knowledge base must contain exactly {EXPECTED_CHUNK_COUNT} uniquely-identified chunks")


def chunk_embedding_text(chunk: dict) -> str:
    """Natural-language text used for the dense neural embedding (section + content)."""
    return f"{chunk['section']}. {chunk['content']}"
