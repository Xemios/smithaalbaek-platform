from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from .models import (
    AuditedLine,
    AuditFinding,
    AuditSummary,
    DiscountAgreement,
    DocumentCharge,
    InvoiceMetadata,
)


def _num(val: Decimal) -> float:
    return float(val.quantize(Decimal("0.01")))


def build_economic_draft(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    agreement: DiscountAgreement,
    findings: list[AuditFinding],
    journal_number: int = 2,
) -> dict:
    """Bygger et e-conomic-klart kassekladde/leverandørfaktura-draft JSON-objekt."""
    sku_accounts = {item.sku.upper(): item.economic_account for item in agreement.items}

    # Gruppér omkostningslinjer pr. e-conomic kontonummer (fx 1310 VVS / 1320 El)
    account_totals: dict[int, Decimal] = {}
    for line in lines:
        account = sku_accounts.get(line.sku.upper(), 1310)
        account_totals[account] = account_totals.get(account, Decimal("0.00")) + line.invoiced_line_total_dkk

    if invoice.charge_total_dkk > 0:
        account_totals[1390] = account_totals.get(1390, Decimal("0.00")) + invoice.charge_total_dkk

    voucher_status = "ready_for_booking" if summary.status == "approved" else "hold_for_review"

    cost_entries = []
    for account_no, net_amount in sorted(account_totals.items()):
        vat_code = "I25" if summary.vat_discrepancy_dkk == Decimal("0.00") else "MANUAL_VAT_CHECK"
        cost_entries.append(
            {
                "entryType": "financeVoucher",
                "account": {"accountNumber": account_no},
                "vatAccount": {"vatCode": vat_code},
                "amount": _num(net_amount),
                "currency": {"code": invoice.currency},
                "text": f"Faktura {invoice.invoice_number} — {invoice.supplier_name}",
                "project": {"reference": invoice.order_reference} if invoice.order_reference else None,
            }
        )

    supplier_entry = {
        "entryType": "supplierInvoice",
        "supplier": {
            "name": invoice.supplier_name,
            "corporateIdentificationNumber": invoice.supplier_cvr,
        },
        "supplierInvoiceNumber": invoice.invoice_number,
        "date": invoice.issue_date,
        "dueDate": invoice.due_date,
        "currency": {"code": invoice.currency},
        "amount": -_num(invoice.payable_total_dkk),
        "text": f"Leverandørfaktura {invoice.invoice_number} ({invoice.standard})",
    }

    return {
        "schema": "dk.smithaalbaek.economic.supplier-invoice-draft.v1",
        "demoData": True,
        "journal": {"journalNumber": journal_number, "name": "Kreditor- og varekladde"},
        "voucherStatus": voucher_status,
        "bookingBlocked": summary.status != "approved",
        "invoiceReference": {
            "invoiceNumber": invoice.invoice_number,
            "standard": invoice.standard,
            "orderReference": invoice.order_reference,
            "issueDate": invoice.issue_date,
            "dueDate": invoice.due_date,
            "currency": invoice.currency,
            "taxExclusiveAmount": _num(invoice.tax_exclusive_total_dkk),
            "vatAmount": _num(invoice.invoiced_vat_total_dkk),
            "payableAmount": _num(invoice.payable_total_dkk),
        },
        "entries": {
            "supplierInvoices": [supplier_entry],
            "financeVouchers": cost_entries,
        },
        "auditMetadata": {
            "agreementId": agreement.agreement_id,
            "auditStatus": summary.status,
            "totalOverchargeExclVatDkk": _num(summary.total_overcharge_excl_vat_dkk),
            "vatDiscrepancyDkk": _num(summary.vat_discrepancy_dkk),
            "findingCodes": [f.code for f in findings],
        },
    }


def build_n8n_webhook_payload(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    findings: list[AuditFinding],
    economic_draft: dict,
) -> dict:
    """Bygger et n8n-klart webhook payload til automatisk routing (Slack/Teams/mail + e-conomic)."""
    routing_action = (
        "auto_create_economic_draft"
        if summary.status == "approved"
        else "route_to_approval_and_dispute"
    )
    return {
        "event": "dk.invoice.rabataftale_audited",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "demoData": True,
        "routingAction": routing_action,
        "notifyChannel": "#bogholderi-afvigelser" if summary.status != "approved" else "#bogholderi-auto",
        "invoice": {
            "number": invoice.invoice_number,
            "standard": invoice.standard,
            "supplier": invoice.supplier_name,
            "supplierCvr": invoice.supplier_cvr,
            "orderReference": invoice.order_reference,
            "issueDate": invoice.issue_date,
            "dueDate": invoice.due_date,
            "currency": invoice.currency,
            "payableAmountDkk": _num(invoice.payable_total_dkk),
        },
        "auditSummary": {
            "status": summary.status,
            "criticalCount": summary.critical_count,
            "warningCount": summary.warning_count,
            "overchargeExclVatDkk": _num(summary.total_overcharge_excl_vat_dkk),
            "overchargeInclVatDkk": _num(summary.total_overcharge_incl_vat_dkk),
            "vatDiscrepancyDkk": _num(summary.vat_discrepancy_dkk),
        },
        "findings": [
            {
                "code": f.code,
                "severity": f.severity,
                "lineId": f.line_id,
                "sku": f.sku,
                "title": f.title,
                "financialImpactDkk": _num(f.financial_impact_dkk),
            }
            for f in findings
        ],
        "economicDraft": economic_draft,
    }


def build_supplier_dispute_message(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    charges: list[DocumentCharge],
    findings: list[AuditFinding],
) -> str | None:
    """Genererer en kort, professionel dansk reklamationsmail ved pris-/momsafvigelser."""
    if summary.critical_count == 0:
        return None

    bullets: list[str] = []
    for line in lines:
        if line.overcharge_dkk > Decimal("0.00") and line.agreed_net_price_dkk is not None:
            bullets.append(
                f"- Linje {line.line_id} ({line.sku} — {line.description}): "
                f"faktureret {line.invoiced_unit_price_dkk:.2f} kr./{line.unit}, "
                f"aftalt nettopris {line.agreed_net_price_dkk:.2f} kr. "
                f"(merpris: {line.overcharge_dkk:.2f} kr. ekskl. moms)"
            )
    for charge in charges:
        if charge.is_charge:
            bullets.append(
                f"- Tillæg/gebyr ('{charge.reason}'): {charge.amount_dkk:.2f} kr. ekskl. moms er ikke omfattet af rabataftalen"
            )
    for finding in findings:
        if finding.code in ("LINE_VAT_MISMATCH", "HEADER_VAT_MISMATCH"):
            bullets.append(f"- Moms: {finding.detail}")

    lines_block = "\n".join(bullets) if bullets else "- Se vedhæftet afvigelsesrapport."
    return (
        f"Emne: Fakturakontrol — anmodning om kreditnota vedr. faktura {invoice.invoice_number}\n\n"
        f"Hej {invoice.supplier_name},\n\n"
        f"Ved gennemgang af faktura {invoice.invoice_number} (dato {invoice.issue_date}"
        f"{f', ref. {invoice.order_reference}' if invoice.order_reference else ''}) "
        f"har vi fundet følgende afvigelser i forhold til vores rabataftale og gældende momssats:\n\n"
        f"{lines_block}\n\n"
        f"Samlet overfakturering ekskl. moms: {summary.total_overcharge_excl_vat_dkk:.2f} kr. "
        f"({summary.total_overcharge_incl_vat_dkk:.2f} kr. inkl. moms).\n"
        f"Vi afventer kreditnota / korrigeret bilag inden betaling frigives.\n\n"
        f"Venlig hilsen\n"
        f"Bogholderiet — {invoice.customer_name}"
    )
