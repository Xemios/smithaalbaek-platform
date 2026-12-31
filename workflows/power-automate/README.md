# Microsoft Power Automate / Azure Logic Apps Blueprint

Schema-valid **Workflow Definition Language (`2016-06-01`)** automation flow for Danish Microsoft 365 & Azure enterprise environments (Business Central, Outlook, Microsoft Teams, and e-conomic).

## What This Flow Does

1. **HTTP Trigger (`When_a_B2B_Document_Arrives`)**: Receives either an OIOUBL 2.02 XML supplier invoice (`document_type: "invoice_xml"`) or a B2B customer order email (`document_type: "order_email"`), alongside a unique `idempotency_key`.
2. **Deterministic Validation Branch**:
   - **Invoices** → Calls `POST https://faktura.smithaalbaek.dk/api/audit` with exponential retry policy.
   - **Orders** → Calls `POST https://ordre.smithaalbaek.dk/api/parse` with `target_erp: "business_central"`.
3. **Human-in-the-Loop QA Gate (Teams / Outlook)**:
   - When `discrepancy_found` or `qa_review_required` is returned, routes an actionable summary (overcharge DKK, Danish dispute draft, or critical order QA flags) to the configured Teams approval channel & approver before ERP posting.
4. **Signed Webhook Ledger Delivery**:
   - Posts the routing outcome to `POST https://hub.smithaalbaek.dk/api/webhooks/ingest` with `X-Hub-Signature-256` (`SecureString` parameter) and `X-Idempotency-Key` for PostgreSQL-backed deduplication and Dead-Letter Queue (DLQ) safety.

## Import & Configuration

### Azure Logic Apps (Consumption or Standard)
1. In Azure Portal, create a new **Logic App** and open **Logic app code view**.
2. Paste the contents of [`b2b-invoice-and-order-router.json`](./b2b-invoice-and-order-router.json).
3. Supply `webhookHmacSignatureHeader` and `teamsChannelWebhookUrl` via **Azure Key Vault** parameters (never hardcode secrets).

### Microsoft Power Automate
1. Import via a Power Platform Solution (`Workflows/` JSON definition) or recreate the HTTP + Condition + Teams Approval actions directly using the action definitions in [`b2b-invoice-and-order-router.json`](./b2b-invoice-and-order-router.json).
2. In production, swap the Teams webhook HTTP step for the native **Start and wait for an approval** + **Office 365 Outlook — Send an email (V2)** connectors bound to your tenant service account.
3. For dynamic per-body HMAC-SHA256 signing, pair with an Azure Function or Power Automate custom connector that computes `sha256=HMAC_SHA256(rawBody, KeyVaultSecret)` before calling `hub.smithaalbaek.dk/api/webhooks/ingest`.
