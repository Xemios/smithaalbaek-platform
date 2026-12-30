# n8n Workflow — Danish SME Back-Office Router

Import [b2b-order-and-invoice-router.json](./b2b-order-and-invoice-router.json) into any n8n instance (`Workflows → Import from File`) and click **Test workflow** — no credentials are required because both tracks call the live synthetic-data APIs directly:

1. **Order-Email QA Track (`https://ordre.smithaalbaek.dk/api/parse`):**
   - Fetches a messy Danish B2B rush order email, extracts SKUs/pack multipliers/delivery dates into a Business Central draft, and routes orders with QA flags to a **Human-in-the-Loop QA Gate** instead of silently posting bad ERP data.
2. **OIOUBL XML Invoice Audit Track (`https://faktura.smithaalbaek.dk/api/audit`):**
   - Fetches an OIOUBL 2.02 XML supplier invoice, audits every line with deterministic `Decimal` arithmetic against wholesale discount agreements, and holds overbilled invoices while preparing a supplier dispute message.

![Executed n8n workflow screenshot](./n8n-workflow-screenshot.png)
