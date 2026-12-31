# Make.com Scenario Blueprint

Importable **Make.com** (`eu1.make.com`) scenario blueprint implementing the full Danish B2B Invoice Audit + Order QA pipeline with HMAC-SHA256 webhook signing and idempotent delivery to `hub.smithaalbaek.dk`.

## Scenario Flow

```
[1] Custom Webhook Intake
      └── [2] Router (document_type)
            ├── invoice_xml
            │     └── [3] HTTP POST faktura.smithaalbaek.dk/api/audit
            │           └── [4] JSON Parser
            │                 └── [5] Router (summary.status)
            │                       ├── discrepancy_found -> [6] Signed Webhook (HOLD_PAYMENT_AND_DISPUTE)
            │                       └── clean             -> [7] Signed Webhook (AUTO_POST_ECONOMIC_DRAFT)
            └── order_email
                  └── [8] HTTP POST ordre.smithaalbaek.dk/api/parse
                        └── [9] JSON Parser
                              └── [10] Router (summary.status)
                                    ├── qa_review_required -> [11] Signed Webhook (HOLD_FOR_HUMAN_QA)
                                    └── clean              -> [12] Signed Webhook (AUTO_POST_ERP_DRAFT)
```

## Import & Configuration

1. In Make.com (`eu1.make.com`), click **Create a new scenario** → **More (`...`)** → **Import Blueprint** and upload [`b2b-invoice-and-order-blueprint.json`](./b2b-invoice-and-order-blueprint.json).
2. Create an Organization Variable named `OPS_HUB_HMAC_SECRET` containing your shared webhook secret (never paste secrets directly into module fields).
3. Bind Module `[1]` to a new Custom Webhook in your Make.com team and send a test payload matching:
   ```json
   {
     "document_type": "order_email",
     "idempotency_key": "make-ord-2026-0001",
     "sender_email": "indkoeb@nordicbyg.dk",
     "subject": "Ordre uge 14",
     "email_body": "Vi skal bruge 4 kasser af SKU-101 til levering mandag uge 14.",
     "reference_date": "2026-03-25"
   }
   ```
4. Modules `[6]`, `[7]`, `[11]`, and `[12]` compute `X-Hub-Signature-256` using Make's built-in 3-argument `sha256(raw_body; "hex"; key)` HMAC function and send `X-Idempotency-Key` with nested `payload` objects matching `IngestBody` so retries never create duplicate ledger entries.
5. Make's Incomplete Executions (`"dlq": true`) works together with `ops-hub-api`'s PostgreSQL Dead-Letter Queue for end-to-end replayability.
