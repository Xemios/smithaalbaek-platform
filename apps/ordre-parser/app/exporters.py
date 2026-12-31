from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from .models import (
    OrderSummary,
    ParsedCustomer,
    ParsedDelivery,
    ParsedOrderLine,
    QaFlag,
)


def _num(val: Decimal | None) -> float | None:
    if val is None:
        return None
    return float(val.quantize(Decimal("0.01")))


def build_economic_order_draft(
    customer: ParsedCustomer,
    delivery: ParsedDelivery,
    po_reference: str | None,
    mentioned_discount_pct: Decimal | None,
    summary: OrderSummary,
    lines: list[ParsedOrderLine],
    qa_flags: list[QaFlag],
    reference_date: str,
) -> dict:
    """e-conomic salgsordre-kladde JSON (klargjort til REST API / n8n)."""
    effective_discount = (
        float(mentioned_discount_pct)
        if (mentioned_discount_pct is not None and Decimal("0") < mentioned_discount_pct <= Decimal("100"))
        else 0.0
    )
    draft_lines = []
    for line in lines:
        is_item = line.sku is not None
        draft_lines.append(
            {
                "lineNumber": line.line_number,
                "product": {"productNumber": line.sku} if is_item else None,
                "description": line.matched_product_name or line.raw_description,
                "quantity": float(line.quantity) if (is_item and line.quantity is not None) else None,
                "unit": {"name": line.unit} if is_item else None,
                "unitNetPrice": _num(line.unit_price_dkk) if is_item else None,
                "discountPercentage": effective_discount if is_item else None,
                "qaStatus": line.status,
                "parseConfidence": line.confidence,
            }
        )

    return {
        "schema": "dk.smithaalbaek.economic.sales-order-draft.v1",
        "demoData": True,
        "draftStatus": "ready_for_auto_create" if summary.status == "ready_for_erp" else "hold_for_sales_qa",
        "date": reference_date,
        "currency": "DKK",
        "customer": {
            "customerNumber": customer.customer_number,
            "name": customer.name,
            "corporateIdentificationNumber": customer.cvr,
        },
        "references": {
            "other": po_reference,
            "customerContactName": customer.contact_name,
            "customerPhone": customer.contact_phone,
        },
        "delivery": {
            "deliveryDate": delivery.requested_date,
            "deliveryTerms": "Afhentning på lager" if delivery.delivery_method == "pickup" else "Levering til adresse",
            "address": delivery.delivery_address,
            "isRushOrder": delivery.is_rush,
        },
        "lines": draft_lines,
        "totals": {
            "netAmountDkk": _num(summary.estimated_subtotal_dkk),
            "vatAmountDkk": _num(summary.estimated_vat_dkk),
            "grossAmountDkk": _num(summary.estimated_total_incl_vat_dkk),
        },
        "qaSummary": {
            "criticalFlags": summary.critical_flags,
            "warningFlags": summary.warning_flags,
            "flagCodes": [f.code for f in qa_flags],
        },
    }


def build_bc_uniconta_order_draft(
    customer: ParsedCustomer,
    delivery: ParsedDelivery,
    po_reference: str | None,
    mentioned_discount_pct: Decimal | None,
    summary: OrderSummary,
    lines: list[ParsedOrderLine],
    reference_date: str,
) -> dict:
    """Microsoft Business Central / Uniconta salgsordre-kladde JSON."""
    effective_discount = (
        float(mentioned_discount_pct)
        if (mentioned_discount_pct is not None and Decimal("0") < mentioned_discount_pct <= Decimal("100"))
        else 0.0
    )
    return {
        "schema": "dk.smithaalbaek.erp.bc-uniconta-sales-order.v1",
        "demoData": True,
        "documentType": "SalesOrderDraft",
        "postingHold": summary.status != "ready_for_erp",
        "orderDate": reference_date,
        "requestedDeliveryDate": delivery.requested_date,
        "externalDocumentNumber": po_reference,
        "currencyCode": "DKK",
        "sellToCustomerNumber": customer.customer_number,
        "sellToCustomerName": customer.name,
        "shipToAddress": delivery.delivery_address,
        "shipmentMethodCode": "AFHENT" if delivery.delivery_method == "pickup" else "FRAGT",
        "headerDiscountPercent": effective_discount,
        "totals": {
            "netAmountAfterHeaderDiscountDkk": _num(summary.estimated_subtotal_dkk),
            "vatAmountDkk": _num(summary.estimated_vat_dkk),
            "grossAmountDkk": _num(summary.estimated_total_incl_vat_dkk),
        },
        "salesOrderLines": [
            {
                "sequence": line.line_number * 10000,
                "lineType": "Item" if line.sku else "Comment",
                "itemNumber": line.sku,
                "description": line.matched_product_name or line.raw_description,
                "quantity": float(line.quantity) if (line.sku and line.quantity is not None) else None,
                "unitOfMeasureCode": line.unit if line.sku else None,
                "unitPrice": _num(line.unit_price_dkk) if line.sku else None,
                "lineAmountExclVat": _num(line.line_total_dkk) if line.sku else None,
                "requiresManualCheck": line.status != "matched",
            }
            for line in lines
        ],
    }


def build_n8n_webhook_payload(
    customer: ParsedCustomer,
    delivery: ParsedDelivery,
    po_reference: str | None,
    summary: OrderSummary,
    qa_flags: list[QaFlag],
    economic_draft: dict,
    bc_uniconta_draft: dict,
    target_erp: str,
) -> dict:
    """n8n webhook payload til automatisk oprettelse i ERP eller routing til salgs-QA."""
    routing_decision = (
        "auto_create_erp_draft" if summary.status == "ready_for_erp" else "route_to_sales_qa_queue"
    )
    return {
        "event": "dk.b2b_order_email.parsed",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "demoData": True,
        "targetErp": target_erp,
        "routingDecision": routing_decision,
        "notifyChannel": "#ordre-qa" if summary.status != "ready_for_erp" else "#ordre-auto",
        "orderMeta": {
            "customerNumber": customer.customer_number,
            "customerName": customer.name,
            "poReference": po_reference,
            "requestedDeliveryDate": delivery.requested_date,
            "isRush": delivery.is_rush,
            "estimatedNetDkk": _num(summary.estimated_subtotal_dkk),
        },
        "qaFlags": [
            {
                "code": f.code,
                "severity": f.severity,
                "lineNumber": f.line_number,
                "title": f.title,
            }
            for f in qa_flags
        ],
        "selectedErpDraft": economic_draft if target_erp == "economic" else bc_uniconta_draft,
    }
