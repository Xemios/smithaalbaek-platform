from __future__ import annotations

from datetime import UTC, datetime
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


def _fmt_dk(val: Decimal, signed: bool = False) -> str:
    rounded = val.quantize(Decimal("0.01"))
    sign = "+" if (signed and rounded > 0) else ""
    s = f"{rounded:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{sign}{s}"


def _fmt_fr(val: Decimal, signed: bool = False) -> str:
    rounded = val.quantize(Decimal("0.01"))
    sign = "+" if (signed and rounded > 0) else ""
    s = f"{rounded:,.2f}".replace(",", "\u00a0").replace(".", ",")
    return f"{sign}{s}"


def _fallback_account(sku: str) -> int:
    upper = sku.upper()
    if upper.startswith("EL-"):
        return 1320
    if upper.startswith("VVS-"):
        return 1310
    if upper.startswith("FR-ELE-"):
        return 6072
    if upper.startswith("FR-"):
        return 6071
    return 1399


def _csv_safe(value: object) -> str:
    if value is None:
        return ""
    return str(value).replace(";", ",").replace("\r", " ").replace("\n", " ").strip()


def _compute_posting_breakdown(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    agreement: DiscountAgreement,
    findings: list[AuditFinding],
) -> tuple[dict[str, int], dict[int, Decimal], Decimal, str, str, bool, Decimal, str, str]:
    """Deler konto-gruppering, momskode, kreditnota-fortegn og status på tværs af ERP-eksportører."""
    sku_accounts = {item.sku.upper(): item.economic_account for item in agreement.items}

    # Gruppér omkostningslinjer pr. kontonummer (fx 1310 VVS / 1320 El / 1399 ukendt)
    account_totals: dict[int, Decimal] = {}
    for line in lines:
        account = sku_accounts.get(line.sku.upper(), _fallback_account(line.sku))
        account_totals[account] = account_totals.get(account, Decimal("0.00")) + line.invoiced_line_total_dkk

    net_doc_adjustment = invoice.charge_total_dkk - invoice.allowance_total_dkk
    if net_doc_adjustment != Decimal("0.00"):
        account_totals[1390] = account_totals.get(1390, Decimal("0.00")) + net_doc_adjustment

    voucher_status = "ready_for_booking" if summary.status == "approved" else "hold_for_review"
    has_vat_finding = any(f.code in ("LINE_VAT_MISMATCH", "CHARGE_VAT_MISMATCH", "HEADER_VAT_MISMATCH") for f in findings)
    if summary.vat_discrepancy_dkk == Decimal("0.00") and not has_vat_finding:
        line_rates = {ln.invoiced_vat_pct for ln in lines if ln.invoiced_vat_pct is not None}
        if len(line_rates) == 1:
            rate = next(iter(line_rates))
            vat_code = f"I{int(rate)}" if rate == int(rate) else f"I{rate}"
        else:
            exp_rate = agreement.expected_vat_pct
            vat_code = f"I{int(exp_rate)}" if exp_rate == int(exp_rate) else f"I{exp_rate}"
    else:
        vat_code = "MANUAL_VAT_CHECK"

    is_credit = invoice.document_type == "CreditNote"
    sign = Decimal("-1") if is_credit else Decimal("1")
    doc_label = "Kreditnota" if is_credit else "Faktura"
    ref_suffix = f" (ref. {invoice.billing_reference})" if invoice.billing_reference else ""

    return (
        sku_accounts,
        account_totals,
        net_doc_adjustment,
        voucher_status,
        vat_code,
        is_credit,
        sign,
        doc_label,
        ref_suffix,
    )


def _invoice_reference_dict(invoice: InvoiceMetadata, sign: Decimal) -> dict:
    return {
        "documentType": invoice.document_type,
        "invoiceNumber": invoice.invoice_number,
        "billingReference": invoice.billing_reference,
        "standard": invoice.standard,
        "orderReference": invoice.order_reference,
        "issueDate": invoice.issue_date,
        "dueDate": invoice.due_date,
        "currency": invoice.currency,
        "taxExclusiveAmount": _num(sign * invoice.tax_exclusive_total_dkk),
        "vatAmount": _num(sign * invoice.invoiced_vat_total_dkk),
        "payableAmount": _num(sign * invoice.payable_total_dkk),
    }


def _audit_metadata_dict(
    agreement: DiscountAgreement,
    summary: AuditSummary,
    findings: list[AuditFinding],
) -> dict:
    return {
        "agreementId": agreement.agreement_id,
        "auditStatus": summary.status,
        "totalOverchargeExclVatDkk": _num(summary.total_overcharge_excl_vat_dkk),
        "vatDiscrepancyDkk": _num(summary.vat_discrepancy_dkk),
        "findingCodes": [f.code for f in findings],
    }


def build_economic_draft(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    agreement: DiscountAgreement,
    findings: list[AuditFinding],
    journal_number: int = 2,
) -> dict:
    """Bygger et e-conomic-klart kassekladde/leverandørfaktura-draft JSON-objekt."""
    (
        _sku_accounts,
        account_totals,
        _net_doc_adjustment,
        voucher_status,
        vat_code,
        is_credit,
        sign,
        doc_label,
        ref_suffix,
    ) = _compute_posting_breakdown(invoice, summary, lines, agreement, findings)

    cost_entries = []
    for account_no, net_amount in sorted(account_totals.items()):
        if net_amount == Decimal("0.00"):
            continue
        cost_entries.append(
            {
                "entryType": "financeVoucher",
                "account": {"accountNumber": account_no},
                "vatAccount": {"vatCode": vat_code},
                "amount": _num(sign * net_amount),
                "currency": {"code": invoice.currency},
                "text": f"{doc_label} {invoice.invoice_number}{ref_suffix} — {invoice.supplier_name}",
                "project": {"reference": invoice.order_reference} if invoice.order_reference else None,
            }
        )

    supplier_entry = {
        "entryType": "supplierCreditNote" if is_credit else "supplierInvoice",
        "supplier": {
            "name": invoice.supplier_name,
            "corporateIdentificationNumber": invoice.supplier_cvr,
        },
        "supplierInvoiceNumber": invoice.invoice_number,
        "date": invoice.issue_date,
        "dueDate": invoice.due_date,
        "currency": {"code": invoice.currency},
        "amount": _num(-sign * invoice.payable_total_dkk),
        "text": f"Leverandør{'kreditnota' if is_credit else 'faktura'} {invoice.invoice_number}{ref_suffix} ({invoice.standard})",
    }

    return {
        "schema": "dk.smithaalbaek.economic.supplier-invoice-draft.v1",
        "demoData": True,
        "journal": {"journalNumber": journal_number, "name": "Kreditor- og varekladde"},
        "voucherStatus": voucher_status,
        "bookingBlocked": summary.status != "approved",
        "invoiceReference": _invoice_reference_dict(invoice, sign),
        "entries": {
            "supplierInvoices": [supplier_entry],
            "financeVouchers": cost_entries,
        },
        "auditMetadata": _audit_metadata_dict(agreement, summary, findings),
    }


def build_uniconta_draft(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    agreement: DiscountAgreement,
    findings: list[AuditFinding],
    journal_number: int = 2,
) -> dict:
    """Bygger en Uniconta kassekladde/bogføringskladde-draft (JSON + semikolon-CSV preview)."""
    (
        _sku_accounts,
        account_totals,
        _net_doc_adjustment,
        voucher_status,
        vat_code,
        is_credit,
        sign,
        doc_label,
        ref_suffix,
    ) = _compute_posting_breakdown(invoice, summary, lines, agreement, findings)

    uniconta_vat = "MANUAL_VAT_CHECK" if vat_code == "MANUAL_VAT_CHECK" else vat_code.replace("I", "K", 1)
    posting_blocked = summary.status != "approved"
    creditor_amount = -sign * invoice.payable_total_dkk
    creditor_text = f"Leverandør{'kreditnota' if is_credit else 'faktura'} {invoice.invoice_number}{ref_suffix} ({invoice.standard})"

    journal_lines: list[dict] = [
        {
            "accountType": "Creditor",
            "account": invoice.supplier_cvr or invoice.supplier_name,
            "invoice": invoice.invoice_number,
            "date": invoice.issue_date,
            "dueDate": invoice.due_date,
            "currency": invoice.currency,
            "text": creditor_text,
            "vat": None,
            "amount": _num(creditor_amount),
            "debit": _num(creditor_amount) if creditor_amount > Decimal("0.00") else 0.0,
            "credit": _num(-creditor_amount) if creditor_amount < Decimal("0.00") else 0.0,
            "project": invoice.order_reference,
        }
    ]

    for account_no, net_amount in sorted(account_totals.items()):
        if net_amount == Decimal("0.00"):
            continue
        signed_amt = sign * net_amount
        journal_lines.append(
            {
                "accountType": "Ledger",
                "account": str(account_no),
                "invoice": invoice.invoice_number,
                "date": invoice.issue_date,
                "dueDate": invoice.due_date,
                "currency": invoice.currency,
                "text": f"{doc_label} {invoice.invoice_number}{ref_suffix} — {invoice.supplier_name}",
                "vat": uniconta_vat,
                "amount": _num(signed_amt),
                "debit": _num(signed_amt) if signed_amt > Decimal("0.00") else 0.0,
                "credit": _num(-signed_amt) if signed_amt < Decimal("0.00") else 0.0,
                "project": invoice.order_reference,
            }
        )

    csv_rows = ["Dato;Bilag;Faktura;Kontotype;Konto;Tekst;Moms;Valuta;Beloeb;Projekt;Status"]
    for jl in journal_lines:
        csv_rows.append(
            ";".join(
                _csv_safe(col)
                for col in (
                    jl["date"],
                    journal_number,
                    jl["invoice"],
                    jl["accountType"],
                    jl["account"],
                    jl["text"],
                    jl["vat"] or "",
                    jl["currency"],
                    f"{jl['amount']:.2f}",
                    jl["project"] or "",
                    voucher_status,
                )
            )
        )

    return {
        "schema": "dk.smithaalbaek.uniconta.gl-daily-journal-draft.v1",
        "demoData": True,
        "journal": {"journalNumber": journal_number, "name": "Kreditor"},
        "voucherStatus": voucher_status,
        "postingBlocked": posting_blocked,
        "invoiceReference": _invoice_reference_dict(invoice, sign),
        "journalLines": journal_lines,
        "csvPreview": "\n".join(csv_rows),
        "auditMetadata": _audit_metadata_dict(agreement, summary, findings),
    }


def _ekomplet_cost_type(sku: str) -> str:
    upper = sku.upper()
    if upper.startswith("VVS-"):
        return "VVS-materialer"
    if upper.startswith("EL-"):
        return "El-materialer"
    return "Materialer"


def build_bc_ekomplet_draft(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    agreement: DiscountAgreement,
    findings: list[AuditFinding],
) -> dict:
    """Bygger en Business Central / E-Komplet købsfaktura- eller kreditnotakladde (JSON)."""
    (
        sku_accounts,
        _account_totals,
        net_doc_adjustment,
        voucher_status,
        vat_code,
        is_credit,
        sign,
        _doc_label,
        _ref_suffix,
    ) = _compute_posting_breakdown(invoice, summary, lines, agreement, findings)

    purchase_lines: list[dict] = []
    for idx, line in enumerate(lines):
        account_no = sku_accounts.get(line.sku.upper(), _fallback_account(line.sku))
        purchase_lines.append(
            {
                "lineNo": (idx + 1) * 10000,
                "type": "G/L Account",
                "no": str(account_no),
                "vendorItemNo": line.sku,
                "description": line.description,
                "quantity": float(sign * line.quantity),
                "unitOfMeasureCode": line.unit,
                "directUnitCost": _num(line.invoiced_unit_price_dkk),
                "lineAmountExclVat": _num(sign * line.invoiced_line_total_dkk),
                "vatProdPostingGroup": vat_code,
                "jobNo": invoice.order_reference,
                "ekompletCostType": _ekomplet_cost_type(line.sku),
                "requiresApproval": line.status != "ok",
            }
        )

    if net_doc_adjustment != Decimal("0.00"):
        purchase_lines.append(
            {
                "lineNo": (len(lines) + 1) * 10000,
                "type": "G/L Account",
                "no": "1390",
                "vendorItemNo": None,
                "description": "Dokumenttillæg / -fradrag",
                "quantity": float(sign),
                "unitOfMeasureCode": "STK",
                "directUnitCost": _num(net_doc_adjustment),
                "lineAmountExclVat": _num(sign * net_doc_adjustment),
                "vatProdPostingGroup": vat_code,
                "jobNo": invoice.order_reference,
                "ekompletCostType": "Gebyr / tillæg",
                "requiresApproval": summary.status != "approved",
            }
        )

    return {
        "schema": "dk.smithaalbaek.erp.bc-ekomplet-purchase-draft.v1",
        "demoData": True,
        "targetSystems": ["Microsoft Dynamics 365 Business Central", "E-Komplet"],
        "documentType": "PurchaseCreditMemoDraft" if is_credit else "PurchaseInvoiceDraft",
        "voucherStatus": voucher_status,
        "postingHold": summary.status != "approved",
        "vendor": {
            "name": invoice.supplier_name,
            "vatRegistrationNo": invoice.supplier_cvr,
        },
        "externalDocumentNumber": invoice.invoice_number,
        "appliesToDocNo": invoice.billing_reference,
        "jobNo": invoice.order_reference,
        "postingDate": invoice.issue_date,
        "dueDate": invoice.due_date,
        "currencyCode": invoice.currency,
        "totals": {
            "amountExcludingVat": _num(sign * invoice.tax_exclusive_total_dkk),
            "vatAmount": _num(sign * invoice.invoiced_vat_total_dkk),
            "amountIncludingVat": _num(sign * invoice.payable_total_dkk),
        },
        "purchaseLines": purchase_lines,
        "auditMetadata": {
            "agreementId": agreement.agreement_id,
            "auditStatus": summary.status,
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
        "timestamp": datetime.now(UTC).isoformat(),
        "demoData": True,
        "routingAction": routing_action,
        "notifyChannel": "#bogholderi-afvigelser" if summary.status != "approved" else "#bogholderi-auto",
        "invoice": {
            "documentType": invoice.document_type,
            "number": invoice.invoice_number,
            "billingReference": invoice.billing_reference,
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

    curr = "kr." if invoice.currency.upper() == "DKK" else invoice.currency.upper()
    bullets: list[str] = []
    for line in lines:
        if line.overcharge_dkk > Decimal("0.00") and line.agreed_net_price_dkk is not None:
            bullets.append(
                f"- Linje {line.line_id} ({line.sku} — {line.description}): "
                f"faktureret {_fmt_dk(line.invoiced_unit_price_dkk)} {curr}/{line.unit}, "
                f"aftalt nettopris {_fmt_dk(line.agreed_net_price_dkk)} {curr} "
                f"(merpris: {_fmt_dk(line.overcharge_dkk)} {curr} ekskl. moms)"
            )
    for finding in findings:
        if finding.code in ("UNAGREED_CHARGE", "UNAGREED_LINE_CHARGE"):
            bullets.append(f"- Tillæg/gebyr: {finding.detail}")
        elif finding.code == "CREDIT_UNDERPAY":
            bullets.append(f"- Kreditnota-afvigelse: {finding.detail}")
        elif finding.code in ("LINE_MATH_ERROR", "HEADER_PAYABLE_MISMATCH", "HEADER_LINE_SUM_MISMATCH", "HEADER_TAX_EXCL_MISMATCH"):
            bullets.append(f"- Regnekontrol: {finding.detail}")

    line_vat_findings = [f for f in findings if f.code in ("LINE_VAT_MISMATCH", "CHARGE_VAT_MISMATCH")]
    header_vat_findings = [f for f in findings if f.code == "HEADER_VAT_MISMATCH"]
    if line_vat_findings:
        for finding in line_vat_findings:
            bullets.append(f"- Moms: {finding.detail}")
        line_vat_sum = sum((f.financial_impact_dkk for f in line_vat_findings), Decimal("0.00"))
        if header_vat_findings and abs(line_vat_sum - summary.vat_discrepancy_dkk) > Decimal("0.10"):
            for finding in header_vat_findings:
                bullets.append(f"- Moms (hoved): {finding.detail}")
    else:
        for finding in header_vat_findings:
            bullets.append(f"- Moms: {finding.detail}")

    lines_block = "\n".join(bullets) if bullets else "- Se vedhæftet afvigelsesrapport."
    summary_parts = [
        (
            f"Samlet overfakturering ekskl. moms: {_fmt_dk(summary.total_overcharge_excl_vat_dkk)} {curr} "
            f"({_fmt_dk(summary.total_overcharge_incl_vat_dkk)} {curr} inkl. moms)."
        )
    ]
    if abs(summary.vat_discrepancy_dkk) > Decimal("0.10"):
        summary_parts.append(
            f"Samlet momsafvigelse på fakturaen: {_fmt_dk(summary.vat_discrepancy_dkk, signed=True)} {curr}."
        )
    summary_block = "\n".join(summary_parts)

    return (
        f"Emne: Fakturakontrol — anmodning om kreditnota vedr. faktura {invoice.invoice_number}\n\n"
        f"Hej {invoice.supplier_name},\n\n"
        f"Ved gennemgang af faktura {invoice.invoice_number} (dato {invoice.issue_date}"
        f"{f', ref. {invoice.order_reference}' if invoice.order_reference else ''}) "
        f"har vi fundet følgende afvigelser i forhold til vores rabataftale og gældende momssats:\n\n"
        f"{lines_block}\n\n"
        f"{summary_block}\n"
        f"Vi afventer kreditnota / korrigeret bilag før betalingen frigives.\n\n"
        f"Venlig hilsen\n"
        f"Bogholderiet — {invoice.customer_name}"
    )


def build_supplier_dispute_message_fr(
    invoice: InvoiceMetadata,
    summary: AuditSummary,
    lines: list[AuditedLine],
    charges: list[DocumentCharge],
    findings: list[AuditFinding],
) -> str | None:
    """Génère un courriel professionnel de réclamation fournisseur (demande d'avoir Factur-X / B2B)."""
    if summary.critical_count == 0:
        return None

    curr = invoice.currency.upper()
    is_credit = invoice.document_type == "CreditNote"
    doc_word = "l'avoir" if is_credit else "la facture"
    bullets: list[str] = []

    for line in lines:
        if line.overcharge_dkk > Decimal("0.00") and line.agreed_net_price_dkk is not None:
            if is_credit:
                bullets.append(
                    f"- Ligne {line.line_id} ({line.sku} — {line.description}) : "
                    f"crédité {_fmt_fr(line.invoiced_unit_price_dkk)} {curr}/{line.unit} "
                    f"au lieu du tarif net contractuel de {_fmt_fr(line.agreed_net_price_dkk)} {curr} "
                    f"(manque à créditer : {_fmt_fr(line.overcharge_dkk)} {curr} HT)"
                )
            else:
                disc_note = ""
                if line.effective_discount_pct is not None and line.agreed_discount_pct is not None:
                    disc_note = (
                        f" — remise appliquée {_fmt_fr(line.effective_discount_pct)} % "
                        f"contre {_fmt_fr(line.agreed_discount_pct)} % contractuels"
                    )
                bullets.append(
                    f"- Ligne {line.line_id} ({line.sku} — {line.description}) : "
                    f"facturé {_fmt_fr(line.invoiced_unit_price_dkk)} {curr}/{line.unit} "
                    f"au lieu du tarif net contractuel de {_fmt_fr(line.agreed_net_price_dkk)} {curr}"
                    f"{disc_note} (surfacturation : {_fmt_fr(line.overcharge_dkk)} {curr} HT)"
                )

    unagreed_doc_charges = [c for c in charges if c.is_charge]
    has_unagreed_doc = any(f.code == "UNAGREED_CHARGE" for f in findings)
    if has_unagreed_doc and unagreed_doc_charges:
        for chg in unagreed_doc_charges:
            bullets.append(
                f"- Frais non contractuels : « {chg.reason} » — "
                f"{_fmt_fr(chg.amount_dkk)} {curr} HT non prévus au contrat-cadre."
            )
    else:
        for finding in findings:
            if finding.code == "UNAGREED_CHARGE":
                bullets.append(f"- Frais non contractuels : {_fmt_fr(finding.financial_impact_dkk)} {curr} HT.")

    for finding in findings:
        if finding.code == "UNAGREED_LINE_CHARGE":
            bullets.append(
                f"- Surcharge ligne {finding.line_id} ({finding.sku}) : "
                f"{_fmt_fr(finding.financial_impact_dkk)} {curr} HT non prévus au contrat-cadre."
            )
        elif finding.code in (
            "LINE_MATH_ERROR",
            "HEADER_PAYABLE_MISMATCH",
            "HEADER_LINE_SUM_MISMATCH",
            "HEADER_TAX_EXCL_MISMATCH",
        ):
            bullets.append(
                f"- Contrôle arithmétique ({finding.code}) : écart de {_fmt_fr(finding.financial_impact_dkk, signed=True)} {curr}."
            )

    line_vat_findings = [f for f in findings if f.code in ("LINE_VAT_MISMATCH", "CHARGE_VAT_MISMATCH")]
    header_vat_findings = [f for f in findings if f.code == "HEADER_VAT_MISMATCH"]
    if line_vat_findings:
        for finding in line_vat_findings:
            loc = f"ligne {finding.line_id}" if finding.line_id else "frais/remise"
            bullets.append(
                f"- Écart de TVA ({loc}) : impact TVA de {_fmt_fr(finding.financial_impact_dkk, signed=True)} {curr}."
            )
        line_vat_sum = sum((f.financial_impact_dkk for f in line_vat_findings), Decimal("0.00"))
        if header_vat_findings and abs(line_vat_sum - summary.vat_discrepancy_dkk) > Decimal("0.10"):
            bullets.append(
                f"- Écart global de TVA : {_fmt_fr(summary.vat_discrepancy_dkk, signed=True)} {curr}."
            )
    elif header_vat_findings:
        bullets.append(
            f"- Écart global de TVA : {_fmt_fr(summary.vat_discrepancy_dkk, signed=True)} {curr}."
        )

    lines_block = "\n".join(bullets) if bullets else "- Voir le rapport d'audit détaillé ci-joint."
    summary_parts = [
        (
            f"Surfacturation totale hors taxes : {_fmt_fr(summary.total_overcharge_excl_vat_dkk)} {curr} HT "
            f"({_fmt_fr(summary.total_overcharge_incl_vat_dkk)} {curr} TTC)."
        )
    ]
    if abs(summary.vat_discrepancy_dkk) > Decimal("0.10"):
        summary_parts.append(
            f"Écart total de TVA constaté : {_fmt_fr(summary.vat_discrepancy_dkk, signed=True)} {curr}."
        )
    summary_block = "\n".join(summary_parts)

    ref_part = f", réf. commande : {invoice.order_reference}" if invoice.order_reference else ""
    request_line = (
        "Nous suspendons le lettrage dans l'attente d'un avoir rectificatif conforme."
        if is_credit
        else "Nous suspendons la mise en paiement dans l'attente de votre avoir (ou facture rectificative Factur-X) afin de procéder au règlement."
    )

    return (
        f"Objet : Contrôle facture — demande d'avoir concernant {doc_word} {invoice.invoice_number}\n\n"
        f"Bonjour {invoice.supplier_name},\n\n"
        f"Lors du contrôle de votre document {invoice.invoice_number} "
        f"(date d'émission : {invoice.issue_date}{ref_part}), "
        f"nous avons relevé les écarts suivants par rapport à notre contrat-cadre tarifaire et au taux de TVA applicable :\n\n"
        f"{lines_block}\n\n"
        f"{summary_block}\n"
        f"{request_line}\n\n"
        f"Cordialement,\n"
        f"Service Comptabilité Fournisseurs — {invoice.customer_name}"
    )
