"""Exportable automation blueprints (Power Automate / Logic Apps, Make.com, n8n).

Each blueprint is valid, importable JSON that sends a signed, idempotent event to
`POST https://hub.smithaalbaek.dk/api/webhooks/ingest` and routes on the response code:
201 processed · 200 deduplicated · 202 parked in DLQ (human follow-up) · 401 signature rejected.
"""

from __future__ import annotations

import copy

HUB = "https://hub.smithaalbaek.dk"
INGEST_URL = f"{HUB}/api/webhooks/ingest"
SIGN_DEMO_URL = f"{HUB}/api/webhooks/sign-demo"

POWER_AUTOMATE = {
    "definition": {
        "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
        "contentVersion": "1.0.0.0",
        "parameters": {
            "opsHubIngestUrl": {"type": "String", "defaultValue": INGEST_URL},
            "signerFunctionUrl": {
                "type": "String",
                "defaultValue": SIGN_DEMO_URL,
                "metadata": {"description": "Sandbox: ops-hub sign-demo. Production: Azure Function that reads the HMAC secret from Key Vault."},
            },
        },
        "triggers": {
            "When_an_invoice_is_audited": {
                "type": "Request",
                "kind": "Http",
                "inputs": {
                    "method": "POST",
                    "schema": {
                        "type": "object",
                        "required": ["invoice_number", "status"],
                        "properties": {
                            "invoice_number": {"type": "string"},
                            "supplier": {"type": "string"},
                            "status": {"type": "string"},
                            "payable_amount_dkk": {"type": "string"},
                        },
                    },
                },
            }
        },
        "actions": {
            "Compose_idempotency_key": {
                "type": "Compose",
                "inputs": "@{concat('pa-economic-', triggerBody()?['invoice_number'])}",
                "runAfter": {},
            },
            "Sign_payload_HMAC_SHA256": {
                "type": "Http",
                "inputs": {
                    "method": "POST",
                    "uri": "@parameters('signerFunctionUrl')",
                    "headers": {"Content-Type": "application/json"},
                    "body": {
                        "event_type": "economic.invoice.audited",
                        "idempotency_key": "@{outputs('Compose_idempotency_key')}",
                        "source_system": "power-automate",
                        "payload": "@triggerBody()",
                    },
                },
                "runAfter": {"Compose_idempotency_key": ["Succeeded"]},
            },
            "Send_signed_webhook_to_ops_hub": {
                "type": "Http",
                "inputs": {
                    "method": "POST",
                    "uri": "@parameters('opsHubIngestUrl')",
                    "headers": {
                        "Content-Type": "application/json",
                        "X-Hub-Signature-256": "@{body('Sign_payload_HMAC_SHA256')?['signature_header']}",
                        "X-Idempotency-Key": "@{outputs('Compose_idempotency_key')}",
                    },
                    "body": "@{body('Sign_payload_HMAC_SHA256')?['canonical_body']}",
                    "retryPolicy": {"type": "exponential", "count": 4, "interval": "PT10S", "maximumInterval": "PT5M"},
                },
                "runAfter": {"Sign_payload_HMAC_SHA256": ["Succeeded"]},
            },
            "Route_on_ops_hub_status": {
                "type": "Switch",
                "expression": "@outputs('Send_signed_webhook_to_ops_hub')['statusCode']",
                "cases": {
                    "Processed_201": {"case": 201, "actions": {"Mark_processed": {"type": "Compose", "inputs": "Processed — e-conomic draft can be booked by the bookkeeper."}}},
                    "Deduplicated_200": {"case": 200, "actions": {"Mark_duplicate": {"type": "Compose", "inputs": "Duplicate delivery safely ignored (idempotency key already stored)."}}},
                    "Parked_in_DLQ_202": {
                        "case": 202,
                        "actions": {
                            "Notify_finance_in_Teams": {
                                "type": "ApiConnection",
                                "inputs": {
                                    "host": {"connection": {"name": "@parameters('$connections')['teams']['connectionId']"}},
                                    "method": "post",
                                    "path": "/v3/beta/teams/conversation/message/poster/Flow bot/location/@{encodeURIComponent('Channel')}",
                                    "body": {
                                        "recipient": {"groupId": "<finance-team-id>", "channelId": "<ops-channel-id>"},
                                        "messageBody": "<p>Invoice @{triggerBody()?['invoice_number']} was parked in the ops-hub DLQ (ERP unavailable). Replay it from hub.smithaalbaek.dk once the ERP is healthy.</p>",
                                    },
                                },
                            }
                        },
                    },
                },
                "default": {"actions": {"Terminate_failed": {"type": "Terminate", "inputs": {"runStatus": "Failed", "runError": {"code": "OPS_HUB_REJECTED", "message": "Webhook rejected (e.g. 401 invalid HMAC signature)."}}}}},
                "runAfter": {"Send_signed_webhook_to_ops_hub": ["Succeeded", "Failed"]},
            },
            "Response": {
                "type": "Response",
                "kind": "Http",
                "inputs": {"statusCode": 200, "body": {"ops_hub_status": "@outputs('Send_signed_webhook_to_ops_hub')['statusCode']"}},
                "runAfter": {"Route_on_ops_hub_status": ["Succeeded", "Failed"]},
            },
        },
        "outputs": {},
    },
    "parameters": {"$connections": {"value": {"teams": {"connectionId": "", "connectionName": "teams", "id": "/providers/Microsoft.PowerApps/apis/shared_teams"}}}},
}

MAKE = {
    "name": "ops-hub — Signed idempotent webhook with DLQ routing",
    "flow": [
        {
            "id": 1,
            "module": "gateway:CustomWebHook",
            "version": 1,
            "parameters": {"hook": None, "maxResults": 1},
            "mapper": {},
            "metadata": {"designer": {"x": 0, "y": 0}, "expect": [{"name": "order_id", "type": "text"}, {"name": "customer", "type": "text"}, {"name": "total_dkk", "type": "text"}]},
        },
        {
            "id": 2,
            "module": "util:SetVariables",
            "version": 1,
            "parameters": {},
            "mapper": {
                "variables": [
                    {"name": "idempotency_key", "value": "make-shopify-{{1.order_id}}"},
                    {
                        "name": "canonical_body",
                        "value": "{\"event_type\":\"shopify.order.created\",\"idempotency_key\":\"make-shopify-{{1.order_id}}\",\"payload\":{\"customer\":\"{{1.customer}}\",\"order_id\":\"{{1.order_id}}\",\"total_dkk\":\"{{1.total_dkk}}\"},\"source_system\":\"make\"}",
                    },
                ],
                "scope": "roundtrip",
            },
            "metadata": {"designer": {"x": 300, "y": 0}},
        },
        {
            "id": 3,
            "module": "http:ActionSendData",
            "version": 3,
            "parameters": {"handleErrors": True, "useNewZLibDeCompress": True},
            "mapper": {
                "url": INGEST_URL,
                "method": "post",
                "headers": [
                    {"name": "Content-Type", "value": "application/json"},
                    {"name": "X-Idempotency-Key", "value": "{{2.idempotency_key}}"},
                    {"name": "X-Hub-Signature-256", "value": "sha256={{sha256(2.canonical_body; \"hex\"; \"REPLACE_WITH_OPS_HUB_HMAC_SECRET\")}}"},
                ],
                "bodyType": "raw",
                "contentType": "application/json",
                "data": "{{2.canonical_body}}",
                "parseResponse": True,
                "timeout": 20,
            },
            "metadata": {"designer": {"x": 600, "y": 0}},
            "onerror": [{"id": 4, "module": "builtin:Break", "version": 1, "parameters": {}, "mapper": {"count": 3, "interval": 15, "retry": True}, "metadata": {"designer": {"x": 600, "y": 300}}}],
        },
        {
            "id": 5,
            "module": "builtin:BasicRouter",
            "version": 1,
            "mapper": None,
            "metadata": {"designer": {"x": 900, "y": 0}},
            "routes": [
                {"flow": [{"id": 6, "module": "util:SetVariable2", "version": 1, "parameters": {}, "filter": {"name": "201 processed / 200 deduplicated", "conditions": [[{"a": "{{3.statusCode}}", "b": "202", "o": "number:less"}]]}, "mapper": {"name": "result", "scope": "roundtrip", "value": "{{3.data.status}}"}, "metadata": {"designer": {"x": 1200, "y": -150}}}]},
                {"flow": [{"id": 7, "module": "email:ActionSendEmail", "version": 7, "parameters": {"account": None}, "filter": {"name": "202 parked in DLQ", "conditions": [[{"a": "{{3.statusCode}}", "b": "202", "o": "number:equal"}]]}, "mapper": {"to": ["ops@example.dk"], "subject": "ops-hub DLQ: order {{1.order_id}} awaits replay", "contentType": "html", "html": "Downstream ERP failed. Replay delivery {{3.data.delivery_id}} at https://hub.smithaalbaek.dk once healthy."}, "metadata": {"designer": {"x": 1200, "y": 150}}}]},
            ],
        },
    ],
    "metadata": {
        "instant": True,
        "version": 1,
        "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True, "sequential": True, "confidential": False, "dataloss": False, "dlq": True, "freshVariables": False},
        "designer": {"orphans": []},
        "zone": "eu2.make.com",
    },
}

N8N = {
    "name": "ops-hub — Signed idempotent webhook with human-in-the-loop DLQ",
    "nodes": [
        {"parameters": {}, "id": "a1f0c6a2-0001-4d5e-9a10-000000000001", "name": "Manual Trigger", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0, 300]},
        {
            "parameters": {
                "mode": "raw",
                "jsonOutput": "={\n  \"event_type\": \"b2b.order.parsed\",\n  \"idempotency_key\": \"n8n-po-{{ $now.toFormat('yyyyMMddHHmmss') }}\",\n  \"source_system\": \"n8n\",\n  \"payload\": {\"po_reference\": \"PO-88412\", \"customer\": \"Jysk El-Installation A/S (fiktiv)\", \"qa_flags\": []}\n}",
                "options": {},
            },
            "id": "a1f0c6a2-0002-4d5e-9a10-000000000002",
            "name": "Build Event",
            "type": "n8n-nodes-base.set",
            "typeVersion": 3.4,
            "position": [220, 300],
        },
        {
            "parameters": {
                "method": "POST",
                "url": SIGN_DEMO_URL,
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify($json) }}",
                "options": {},
            },
            "id": "a1f0c6a2-0003-4d5e-9a10-000000000003",
            "name": "Sign (sandbox) — use Crypto HMAC node in prod",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [440, 300],
            "notes": "Production: replace with n8n Crypto node (action: Hmac, type: SHA256, encoding: hex) using a secret from n8n credentials.",
        },
        {
            "parameters": {
                "method": "POST",
                "url": INGEST_URL,
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [
                        {"name": "X-Hub-Signature-256", "value": "={{ $json.signature_header }}"},
                        {"name": "X-Idempotency-Key", "value": "={{ $json.headers['X-Idempotency-Key'] }}"},
                        {"name": "X-Simulate-Downstream-Failure", "value": "false"},
                    ]
                },
                "sendBody": True,
                "contentType": "raw",
                "rawContentType": "application/json",
                "body": "={{ $json.canonical_body }}",
                "options": {"response": {"response": {"fullResponse": True, "neverError": True}}},
            },
            "id": "a1f0c6a2-0004-4d5e-9a10-000000000004",
            "name": "POST Signed Webhook",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [660, 300],
        },
        {
            "parameters": {
                "rules": {
                    "values": [
                        {"conditions": {"options": {"caseSensitive": True, "typeValidation": "strict"}, "conditions": [{"leftValue": "={{ $json.statusCode }}", "rightValue": 201, "operator": {"type": "number", "operation": "equals"}}], "combinator": "and"}, "renameOutput": True, "outputKey": "processed"},
                        {"conditions": {"options": {"caseSensitive": True, "typeValidation": "strict"}, "conditions": [{"leftValue": "={{ $json.statusCode }}", "rightValue": 200, "operator": {"type": "number", "operation": "equals"}}], "combinator": "and"}, "renameOutput": True, "outputKey": "deduplicated"},
                        {"conditions": {"options": {"caseSensitive": True, "typeValidation": "strict"}, "conditions": [{"leftValue": "={{ $json.statusCode }}", "rightValue": 202, "operator": {"type": "number", "operation": "equals"}}], "combinator": "and"}, "renameOutput": True, "outputKey": "dlq"},
                    ]
                },
                "options": {"fallbackOutput": "extra"},
            },
            "id": "a1f0c6a2-0005-4d5e-9a10-000000000005",
            "name": "Route on Status",
            "type": "n8n-nodes-base.switch",
            "typeVersion": 3.2,
            "position": [880, 300],
        },
        {"parameters": {}, "id": "a1f0c6a2-0006-4d5e-9a10-000000000006", "name": "Processed → Continue", "type": "n8n-nodes-base.noOp", "typeVersion": 1, "position": [1120, 100]},
        {"parameters": {}, "id": "a1f0c6a2-0007-4d5e-9a10-000000000007", "name": "Duplicate → Ignore", "type": "n8n-nodes-base.noOp", "typeVersion": 1, "position": [1120, 260]},
        {
            "parameters": {"resume": "webhook", "options": {}, "limitWaitTime": True, "limitType": "afterTimeInterval", "resumeAmount": 24, "resumeUnit": "hours"},
            "id": "a1f0c6a2-0008-4d5e-9a10-000000000008",
            "name": "DLQ → Wait for Human Approval",
            "type": "n8n-nodes-base.wait",
            "typeVersion": 1.1,
            "position": [1120, 420],
            "webhookId": "5b0c7c2e-2f7d-4d55-9e0b-ops-hub-dlq",
            "notes": "Send $execution.resumeUrl to the on-call person; on approval call POST /api/webhooks/deliveries/{id}/replay.",
        },
        {
            "parameters": {"method": "POST", "url": f"={HUB}/api/webhooks/deliveries/{{{{ $('POST Signed Webhook').item.json.body.delivery_id }}}}/replay", "options": {}},
            "id": "a1f0c6a2-0009-4d5e-9a10-000000000009",
            "name": "Replay from DLQ",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [1340, 420],
        },
        {"parameters": {"errorMessage": "ops-hub rejected the webhook (401 invalid signature or 4xx)."}, "id": "a1f0c6a2-0010-4d5e-9a10-000000000010", "name": "Rejected → Stop and Error", "type": "n8n-nodes-base.stopAndError", "typeVersion": 1, "position": [1120, 580]},
    ],
    "connections": {
        "Manual Trigger": {"main": [[{"node": "Build Event", "type": "main", "index": 0}]]},
        "Build Event": {"main": [[{"node": "Sign (sandbox) — use Crypto HMAC node in prod", "type": "main", "index": 0}]]},
        "Sign (sandbox) — use Crypto HMAC node in prod": {"main": [[{"node": "POST Signed Webhook", "type": "main", "index": 0}]]},
        "POST Signed Webhook": {"main": [[{"node": "Route on Status", "type": "main", "index": 0}]]},
        "Route on Status": {
            "main": [
                [{"node": "Processed → Continue", "type": "main", "index": 0}],
                [{"node": "Duplicate → Ignore", "type": "main", "index": 0}],
                [{"node": "DLQ → Wait for Human Approval", "type": "main", "index": 0}],
                [{"node": "Rejected → Stop and Error", "type": "main", "index": 0}],
            ]
        },
        "DLQ → Wait for Human Approval": {"main": [[{"node": "Replay from DLQ", "type": "main", "index": 0}]]},
    },
    "settings": {"executionOrder": "v1", "saveDataErrorExecution": "all", "saveManualExecutions": True},
    "pinData": {},
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [{"name": "ops-hub"}, {"name": "hmac"}, {"name": "dlq"}],
}

BLUEPRINTS: dict[str, dict] = {
    "power-automate": {
        "id": "ops-hub-power-automate",
        "name": "Power Automate / Logic Apps — signed invoice webhook",
        "platform": "power-automate",
        "filename": "ops-hub-power-automate-flow.json",
        "description": "Logic Apps workflow definition (2016-06-01 schema): HTTP trigger → HMAC signing step → signed, idempotent POST to ops-hub → Switch on 201/200/202 with Teams notification for DLQ items.",
        "setup_steps": [
            "In Azure Portal create a Logic App (Consumption) or in Power Automate choose 'Import package / Logic Apps code view', then paste the 'definition' object.",
            "Set the opsHubIngestUrl parameter (default https://hub.smithaalbaek.dk/api/webhooks/ingest).",
            "Sandbox: signerFunctionUrl points to /api/webhooks/sign-demo. Production: deploy an Azure Function that reads WEBHOOK_HMAC_SECRET from Key Vault and returns {canonical_body, signature_header}.",
            "Authorise the Microsoft Teams connection and replace <finance-team-id>/<ops-channel-id>.",
            "Trigger the flow with {\"invoice_number\": \"INV-2026-0500\", \"status\": \"approved\"} and watch the delivery appear in the ops-hub Webhooks tab; run it twice to see 200 deduplicated.",
        ],
        "blueprint": POWER_AUTOMATE,
    },
    "make": {
        "id": "ops-hub-make",
        "name": "Make.com — HMAC-signed order webhook with DLQ routing",
        "platform": "make",
        "filename": "ops-hub-make-blueprint.json",
        "description": "Make scenario blueprint: Custom webhook → canonical body → HTTP POST signed with sha256(body; hex; key) → Break error handler (retries + incomplete executions) → Router for processed/duplicate vs DLQ e-mail.",
        "setup_steps": [
            "In Make choose Create a new scenario → ⋯ → Import Blueprint and upload ops-hub-make-blueprint.json.",
            "Open module 1 (Custom webhook) and create a new webhook address.",
            "In module 3 replace REPLACE_WITH_OPS_HUB_HMAC_SECRET with your secret (sandbox: sandbox-demo-hmac-secret) — store it in a Make data store or connection in production.",
            "Enable Scenario settings → 'Allow storing of incomplete executions' so failed bundles are kept (Make's DLQ).",
            "Send a test order to the webhook URL; resend the same order_id to see the 200 deduplicated branch.",
        ],
        "blueprint": MAKE,
    },
    "n8n": {
        "id": "ops-hub-n8n",
        "name": "n8n — signed webhook, status routing and human-approved DLQ replay",
        "platform": "n8n",
        "filename": "ops-hub-n8n-workflow.json",
        "description": "n8n workflow: build event → sign → POST with X-Hub-Signature-256 + X-Idempotency-Key → Switch on 201/200/202 → Wait node (human approval via $execution.resumeUrl) → replay from DLQ.",
        "setup_steps": [
            "In n8n choose Workflows → Import from File and select ops-hub-n8n-workflow.json.",
            "Sandbox: the 'Sign' node calls /api/webhooks/sign-demo. Production: replace it with a Crypto node (Hmac, SHA256, hex) using a secret from n8n credentials.",
            "Click Test workflow: a 201 goes to 'Processed', re-running with the same key goes to 'Duplicate'.",
            "Set X-Simulate-Downstream-Failure to true to exercise the DLQ branch; approve via the Wait node's resume URL to trigger the replay call.",
        ],
        "blueprint": N8N,
    },
}


def list_blueprints() -> list[dict]:
    return [{k: v[k] for k in ("id", "name", "platform", "description", "filename")} for v in BLUEPRINTS.values()]


def get_blueprint(platform: str) -> dict | None:
    bp = BLUEPRINTS.get(platform)
    if bp is None:
        return None
    return {
        "platform": bp["platform"],
        "filename": bp["filename"],
        "description": bp["description"],
        "setup_steps": list(bp["setup_steps"]),
        "blueprint": copy.deepcopy(bp["blueprint"]),
    }
