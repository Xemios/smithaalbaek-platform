from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException

from .exporters import (
    build_economic_draft,
    build_n8n_webhook_payload,
    build_supplier_dispute_message,
)
from .models import (
    AgreementItem,
    AuditedLine,
    AuditFinding,
    AuditResponse,
    AuditSummary,
    DiscountAgreement,
    DocumentCharge,
    InvoiceMetadata,
)

NS = {
    "inv": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}

Q2 = Decimal("0.01")


class InvoiceParseError(ValueError):
    """Fejl ved læsning eller validering af OIOUBL/Peppol XML."""


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Q2, rounding=ROUND_HALF_UP)


def _find_text(node: Element, path: str, default: str | None = None) -> str | None:
    found = node.find(path, NS)
    if found is None or found.text is None:
        return default
    text = found.text.strip()
    return text if text else default


def _to_decimal(raw: str | None, field_name: str, default: Decimal | None = None) -> Decimal:
    if raw is None:
        if default is not None:
            return default
        raise InvoiceParseError(f"Mangler numerisk felt: {field_name}")
    cleaned = raw.strip().replace(",", ".")
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise InvoiceParseError(f"Ugyldigt tal i '{field_name}': {raw!r}") from exc


def _detect_standard(customization_id: str | None, profile_id: str | None) -> str:
    combined = f"{customization_id or ''} {profile_id or ''}".lower()
    if "oioubl" in combined:
        return "OIOUBL 2.02"
    if "peppol" in combined or "en16931" in combined:
        return "Peppol BIS 3.0"
    return "UBL 2.1"


def _extract_party(root: Element, party_path: str) -> tuple[str, str | None]:
    party = root.find(f"{party_path}/cac:Party", NS)
    if party is None:
        return ("Ukendt part", None)
    name = (
        _find_text(party, "cac:PartyLegalEntity/cbc:RegistrationName")
        or _find_text(party, "cac:PartyName/cbc:Name")
        or "Ukendt part"
    )
    cvr = (
        _find_text(party, "cac:PartyLegalEntity/cbc:CompanyID")
        or _find_text(party, "cbc:EndpointID")
        or _find_text(party, "cac:PartyTaxScheme/cbc:CompanyID")
    )
    return (name, cvr)


def _extract_sku(item_node: Element | None) -> str:
    if item_node is None:
        return "UKENDT"
    for path in (
        "cac:SellersItemIdentification/cbc:ID",
        "cac:StandardItemIdentification/cbc:ID",
        "cac:BuyersItemIdentification/cbc:ID",
    ):
        sku = _find_text(item_node, path)
        if sku:
            return sku
    return "UKENDT"


def audit_invoice_xml(
    xml_content: str,
    agreement: DiscountAgreement,
    economic_journal_number: int = 2,
    project_reference: str | None = None,
) -> AuditResponse:
    """Parser og kontrollerer en dansk OIOUBL / Peppol XML-faktura mod rabataftale."""
    try:
        root = DefusedET.fromstring(xml_content.encode("utf-8"))
    except (DefusedXmlException, DefusedET.ParseError) as exc:
        raise InvoiceParseError(f"XML kunne ikke læses sikkert: {exc}") from exc

    local_tag = root.tag.split("}")[-1] if "}" in root.tag else root.tag
    if local_tag != "Invoice":
        raise InvoiceParseError(
            f"Forventede et UBL <Invoice>-dokument, men modtog <{local_tag}>."
        )

    standard = _detect_standard(
        _find_text(root, "cbc:CustomizationID"),
        _find_text(root, "cbc:ProfileID"),
    )
    invoice_number = _find_text(root, "cbc:ID")
    issue_date = _find_text(root, "cbc:IssueDate")
    if not invoice_number or not issue_date:
        raise InvoiceParseError("Fakturaen mangler obligatorisk cbc:ID eller cbc:IssueDate.")

    due_date = _find_text(root, "cbc:DueDate")
    order_reference = project_reference or _find_text(root, "cac:OrderReference/cbc:ID")
    currency = (_find_text(root, "cbc:DocumentCurrencyCode", "DKK") or "DKK").upper()
    supplier_name, supplier_cvr = _extract_party(root, "cac:AccountingSupplierParty")
    customer_name, customer_cvr = _extract_party(root, "cac:AccountingCustomerParty")

    monetary = root.find("cac:LegalMonetaryTotal", NS)
    if monetary is None:
        raise InvoiceParseError("Fakturaen mangler cac:LegalMonetaryTotal.")

    line_ext_header = _q2(_to_decimal(_find_text(monetary, "cbc:LineExtensionAmount"), "LineExtensionAmount"))
    tax_excl_header = _q2(
        _to_decimal(_find_text(monetary, "cbc:TaxExclusiveAmount"), "TaxExclusiveAmount", default=line_ext_header)
    )
    charge_total_header = _q2(
        _to_decimal(_find_text(monetary, "cbc:ChargeTotalAmount"), "ChargeTotalAmount", default=Decimal("0.00"))
    )
    allowance_total_header = _q2(
        _to_decimal(_find_text(monetary, "cbc:AllowanceTotalAmount"), "AllowanceTotalAmount", default=Decimal("0.00"))
    )
    payable_header = _q2(_to_decimal(_find_text(monetary, "cbc:PayableAmount"), "PayableAmount"))

    invoiced_vat_total = _q2(
        _to_decimal(_find_text(root, "cac:TaxTotal/cbc:TaxAmount"), "TaxTotal/TaxAmount", default=Decimal("0.00"))
    )

    agreement_by_sku: dict[str, AgreementItem] = {
        item.sku.strip().upper(): item for item in agreement.items
    }

    findings: list[AuditFinding] = []
    audited_lines: list[AuditedLine] = []
    charges: list[DocumentCharge] = []

    if currency != agreement.currency.upper():
        findings.append(
            AuditFinding(
                code="CURRENCY_MISMATCH",
                severity="warning",
                title="Valuta afviger fra rabataftale",
                detail=f"Faktura er i {currency}, men rabataftalen er angivet i {agreement.currency}.",
            )
        )

    # Document-level AllowanceCharge (fx miljøtillæg, ekspeditionsgebyr, fragt)
    unagreed_charges_total = Decimal("0.00")
    parsed_charges_sum = Decimal("0.00")
    parsed_allowances_sum = Decimal("0.00")

    for ac in root.findall("cac:AllowanceCharge", NS):
        is_charge = (_find_text(ac, "cbc:ChargeIndicator", "false") or "false").lower() == "true"
        reason = _find_text(ac, "cbc:AllowanceChargeReason", "Tillæg/fradrag") or "Tillæg/fradrag"
        amount = _q2(_to_decimal(_find_text(ac, "cbc:Amount"), "AllowanceCharge/Amount"))
        vat_raw = _find_text(ac, "cac:TaxCategory/cbc:Percent")
        vat_pct = _to_decimal(vat_raw, "AllowanceCharge/TaxPercent") if vat_raw is not None else None
        charges.append(DocumentCharge(is_charge=is_charge, reason=reason, amount_dkk=amount, vat_pct=vat_pct))
        if is_charge:
            parsed_charges_sum += amount
            if not agreement.allow_unagreed_charges:
                unagreed_charges_total += amount
                findings.append(
                    AuditFinding(
                        code="UNAGREED_CHARGE",
                        severity="critical",
                        title=f"Uaftalt gebyr/tillæg: {reason}",
                        detail=(
                            f"Leverandøren har pålagt {amount:.2f} {currency} ekskl. moms ('{reason}'), "
                            "som ikke er godkendt i rabataftalen."
                        ),
                        financial_impact_dkk=amount,
                    )
                )
        else:
            parsed_allowances_sum += amount

    invoice_lines = root.findall("cac:InvoiceLine", NS)
    if not invoice_lines:
        raise InvoiceParseError("Fakturaen indeholder ingen <cac:InvoiceLine>-elementer.")

    line_overcharge_total = Decimal("0.00")
    sum_line_extensions = Decimal("0.00")
    expected_vat_total = Decimal("0.00")

    for idx, line in enumerate(invoice_lines, start=1):
        line_id = _find_text(line, "cbc:ID", str(idx)) or str(idx)
        qty_node = line.find("cbc:InvoicedQuantity", NS)
        if qty_node is None or not qty_node.text:
            raise InvoiceParseError(f"Linje {line_id} mangler cbc:InvoicedQuantity.")
        quantity = _to_decimal(qty_node.text, f"Line {line_id} InvoicedQuantity")
        unit = qty_node.attrib.get("unitCode", "STK")

        invoiced_line_total = _q2(
            _to_decimal(_find_text(line, "cbc:LineExtensionAmount"), f"Line {line_id} LineExtensionAmount")
        )
        sum_line_extensions += invoiced_line_total

        invoiced_unit_price = _q2(
            _to_decimal(_find_text(line, "cac:Price/cbc:PriceAmount"), f"Line {line_id} PriceAmount")
        )
        base_qty_raw = _find_text(line, "cac:Price/cbc:BaseQuantity")
        if base_qty_raw is not None:
            base_qty = _to_decimal(base_qty_raw, f"Line {line_id} BaseQuantity")
            if base_qty > 0 and base_qty != Decimal("1"):
                invoiced_unit_price = _q2(invoiced_unit_price / base_qty)

        item_node = line.find("cac:Item", NS)
        sku = _extract_sku(item_node)
        description = _find_text(item_node, "cbc:Name", "Uden varetekst") if item_node is not None else "Uden varetekst"
        vat_raw = (
            _find_text(item_node, "cac:ClassifiedTaxCategory/cbc:Percent")
            if item_node is not None
            else None
        )
        invoiced_vat_pct = _to_decimal(vat_raw, f"Line {line_id} VAT") if vat_raw is not None else None

        line_notes: list[str] = []
        line_status: str = "ok"
        line_overcharge = Decimal("0.00")

        # 1. Linjeregning: antal * enhedspris == LineExtensionAmount?
        calc_line_total = _q2(quantity * invoiced_unit_price)
        if abs(calc_line_total - invoiced_line_total) > Decimal("0.05"):
            line_status = "discrepancy"
            msg = (
                f"Linjesum {invoiced_line_total:.2f} {currency} matcher ikke "
                f"{quantity} × {invoiced_unit_price:.2f} = {calc_line_total:.2f} {currency}."
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_MATH_ERROR",
                    severity="critical",
                    line_id=line_id,
                    sku=sku,
                    title=f"Regnefejl på linje {line_id} ({sku})",
                    detail=msg,
                    financial_impact_dkk=_q2(invoiced_line_total - calc_line_total),
                )
            )

        # 2. Match mod rabataftale
        agreed = agreement_by_sku.get(sku.upper())
        expected_vat_pct = agreed.expected_vat_pct if agreed else agreement.expected_vat_pct
        expected_vat_total += invoiced_line_total * (expected_vat_pct / Decimal("100"))

        agreed_net_price: Decimal | None = None
        list_price: Decimal | None = None
        agreed_discount: Decimal | None = None
        effective_discount: Decimal | None = None
        expected_line_total: Decimal | None = None

        if agreed is None:
            if line_status == "ok":
                line_status = "warning"
            msg = f"Varenummer {sku} findes ikke i den aktive rabataftale — kræver manuel prisgodkendelse."
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="SKU_NOT_IN_AGREEMENT",
                    severity="warning",
                    line_id=line_id,
                    sku=sku,
                    title=f"Ukendt varenummer på linje {line_id}: {sku}",
                    detail=msg,
                )
            )
        else:
            agreed_net_price = _q2(agreed.net_price_dkk)
            list_price = _q2(agreed.list_price_dkk)
            agreed_discount = agreed.discount_pct
            expected_line_total = _q2(quantity * agreed_net_price)
            if list_price > 0:
                effective_discount = _q2(((list_price - invoiced_unit_price) / list_price) * Decimal("100"))

            unit_diff = _q2(invoiced_unit_price - agreed_net_price)
            pct_diff = (
                ((unit_diff / agreed_net_price) * Decimal("100"))
                if agreed_net_price > 0
                else Decimal("0")
            )
            if unit_diff > agreement.price_tolerance_dkk and pct_diff > agreement.price_tolerance_pct:
                line_overcharge = _q2(unit_diff * quantity)
                line_overcharge_total += line_overcharge
                line_status = "discrepancy"
                discount_hint = ""
                if effective_discount is not None:
                    discount_hint = (
                        f" (effektiv rabat {effective_discount:.1f} % mod aftalte {agreed_discount:.1f} %)"
                    )
                msg = (
                    f"Overfakturering: faktureret {invoiced_unit_price:.2f} kr./{unit} mod aftalt "
                    f"nettopris {agreed_net_price:.2f} kr.{discount_hint}. "
                    f"Merpris: +{line_overcharge:.2f} kr. ekskl. moms."
                )
                line_notes.append(msg)
                findings.append(
                    AuditFinding(
                        code="PRICE_OVERCHARGE",
                        severity="critical",
                        line_id=line_id,
                        sku=sku,
                        title=f"Overfakturering på linje {line_id} ({sku}): +{line_overcharge:.2f} kr.",
                        detail=msg,
                        financial_impact_dkk=line_overcharge,
                    )
                )
            elif unit_diff < -agreement.price_tolerance_dkk:
                line_notes.append(
                    f"Under aftalepris ({invoiced_unit_price:.2f} kr. mod aftalt {agreed_net_price:.2f} kr.)."
                )

        # 3. Momskontrol på linjeniveau
        if invoiced_vat_pct is None:
            if line_status == "ok":
                line_status = "warning"
            msg = f"Linje {line_id} ({sku}) mangler eksplicit momssats i XML."
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_VAT_MISSING",
                    severity="warning",
                    line_id=line_id,
                    sku=sku,
                    title=f"Manglende momssats på linje {line_id}",
                    detail=msg,
                )
            )
        elif abs(invoiced_vat_pct - expected_vat_pct) > Decimal("0.01"):
            line_status = "discrepancy"
            vat_delta = _q2(invoiced_line_total * ((invoiced_vat_pct - expected_vat_pct) / Decimal("100")))
            msg = (
                f"Momsafvigelse på linje {line_id}: faktureret {invoiced_vat_pct:.0f} % moms, "
                f"men forventet {expected_vat_pct:.0f} % dansk moms (difference {vat_delta:+.2f} kr.)."
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_VAT_MISMATCH",
                    severity="critical",
                    line_id=line_id,
                    sku=sku,
                    title=f"Forkert momssats på linje {line_id} ({invoiced_vat_pct:.0f} % vs. {expected_vat_pct:.0f} %)",
                    detail=msg,
                    financial_impact_dkk=vat_delta,
                )
            )

        audited_lines.append(
            AuditedLine(
                line_id=line_id,
                sku=sku,
                description=description,
                quantity=quantity,
                unit=unit,
                invoiced_unit_price_dkk=invoiced_unit_price,
                agreed_net_price_dkk=agreed_net_price,
                list_price_dkk=list_price,
                agreed_discount_pct=agreed_discount,
                effective_discount_pct=effective_discount,
                invoiced_line_total_dkk=invoiced_line_total,
                expected_line_total_dkk=expected_line_total,
                overcharge_dkk=line_overcharge,
                invoiced_vat_pct=invoiced_vat_pct,
                expected_vat_pct=expected_vat_pct,
                status=line_status,
                notes=line_notes,
            )
        )

    # Tilføj moms på dokumentsniveau tillæg/fradrag
    net_doc_charges = parsed_charges_sum - parsed_allowances_sum
    expected_vat_total = _q2(expected_vat_total + net_doc_charges * (agreement.expected_vat_pct / Decimal("100")))

    # 4. Header-kontroller (linjesum, total ekskl. moms, samlet moms, total inkl. moms)
    if abs(sum_line_extensions - line_ext_header) > Decimal("0.05"):
        findings.append(
            AuditFinding(
                code="HEADER_LINE_SUM_MISMATCH",
                severity="critical",
                title="Afvigelse mellem varelinjer og fakturahoved",
                detail=(
                    f"Sum af linjer ({sum_line_extensions:.2f} kr.) stemmer ikke med "
                    f"LineExtensionAmount ({line_ext_header:.2f} kr.)."
                ),
                financial_impact_dkk=_q2(line_ext_header - sum_line_extensions),
            )
        )

    expected_tax_excl = _q2(sum_line_extensions + parsed_charges_sum - parsed_allowances_sum)
    if abs(expected_tax_excl - tax_excl_header) > Decimal("0.05"):
        findings.append(
            AuditFinding(
                code="HEADER_TAX_EXCL_MISMATCH",
                severity="critical",
                title="Afvigelse i beløb ekskl. moms",
                detail=(
                    f"Beregnet grundlag ekskl. moms er {expected_tax_excl:.2f} kr., "
                    f"men faktura angiver {tax_excl_header:.2f} kr."
                ),
                financial_impact_dkk=_q2(tax_excl_header - expected_tax_excl),
            )
        )

    vat_discrepancy = _q2(invoiced_vat_total - expected_vat_total)
    if abs(vat_discrepancy) > Decimal("0.10"):
        findings.append(
            AuditFinding(
                code="HEADER_VAT_MISMATCH",
                severity="critical",
                title=f"Samlet momsafvigelse: {vat_discrepancy:+.2f} kr.",
                detail=(
                    f"Fakturaens samlede moms ({invoiced_vat_total:.2f} kr.) afviger fra forventet "
                    f"{agreement.expected_vat_pct:.0f} % dansk moms ({expected_vat_total:.2f} kr.)."
                ),
                financial_impact_dkk=vat_discrepancy,
            )
        )

    expected_payable = _q2(tax_excl_header + invoiced_vat_total)
    if abs(expected_payable - payable_header) > Decimal("0.05"):
        findings.append(
            AuditFinding(
                code="HEADER_PAYABLE_MISMATCH",
                severity="critical",
                title="Totalbeløb til betaling stemmer ikke",
                detail=(
                    f"Ekskl. moms ({tax_excl_header:.2f}) + moms ({invoiced_vat_total:.2f}) = "
                    f"{expected_payable:.2f} kr., men PayableAmount er {payable_header:.2f} kr."
                ),
                financial_impact_dkk=_q2(payable_header - expected_payable),
            )
        )

    total_overcharge_excl = _q2(line_overcharge_total + unagreed_charges_total)
    total_overcharge_incl = _q2(
        total_overcharge_excl * (Decimal("1") + (agreement.expected_vat_pct / Decimal("100")))
    )

    critical_count = sum(1 for f in findings if f.severity == "critical")
    warning_count = sum(1 for f in findings if f.severity == "warning")
    info_count = sum(1 for f in findings if f.severity == "info")
    lines_with_issues = sum(1 for ln in audited_lines if ln.status != "ok")

    if critical_count > 0:
        status = "discrepancy_found"
        status_label_da = "Afvigelse fundet — tilbagehold betaling"
        recommended_action_da = (
            "Parker bilaget i e-conomic kassekladde til godkendelse og send reklamation "
            "til leverandøren for kreditnota før bogføring."
        )
    elif warning_count > 0:
        status = "review_required"
        status_label_da = "Kræver hurtig gennemgang"
        recommended_action_da = (
            "Ingen pris- eller momsfejl på kendte varer, men én eller flere linjer kræver manuel kontrol."
        )
    else:
        status = "approved"
        status_label_da = "Godkendt — klar til e-conomic kladde"
        recommended_action_da = (
            "Alle varelinjer, rabatter og moms stemmer 100 % med aftalen. Kan sendes direkte til bogføringskladde."
        )

    invoice_meta = InvoiceMetadata(
        standard=standard,
        invoice_number=invoice_number,
        issue_date=issue_date,
        due_date=due_date,
        order_reference=order_reference,
        currency=currency,
        supplier_name=supplier_name,
        supplier_cvr=supplier_cvr,
        customer_name=customer_name,
        customer_cvr=customer_cvr,
        line_extension_total_dkk=line_ext_header,
        charge_total_dkk=charge_total_header if charge_total_header > 0 else _q2(parsed_charges_sum),
        allowance_total_dkk=allowance_total_header if allowance_total_header > 0 else _q2(parsed_allowances_sum),
        tax_exclusive_total_dkk=tax_excl_header,
        invoiced_vat_total_dkk=invoiced_vat_total,
        expected_vat_total_dkk=expected_vat_total,
        payable_total_dkk=payable_header,
    )

    summary = AuditSummary(
        status=status,
        status_label_da=status_label_da,
        lines_audited=len(audited_lines),
        lines_with_issues=lines_with_issues,
        critical_count=critical_count,
        warning_count=warning_count,
        info_count=info_count,
        line_overcharge_dkk=_q2(line_overcharge_total),
        unagreed_charges_dkk=_q2(unagreed_charges_total),
        total_overcharge_excl_vat_dkk=total_overcharge_excl,
        total_overcharge_incl_vat_dkk=total_overcharge_incl,
        vat_discrepancy_dkk=vat_discrepancy,
        recommended_action_da=recommended_action_da,
    )

    economic_draft = build_economic_draft(
        invoice=invoice_meta,
        summary=summary,
        lines=audited_lines,
        agreement=agreement,
        findings=findings,
        journal_number=economic_journal_number,
    )
    n8n_payload = build_n8n_webhook_payload(
        invoice=invoice_meta,
        summary=summary,
        findings=findings,
        economic_draft=economic_draft,
    )
    dispute_msg = build_supplier_dispute_message(
        invoice=invoice_meta,
        summary=summary,
        lines=audited_lines,
        charges=charges,
        findings=findings,
    )

    return AuditResponse(
        invoice=invoice_meta,
        agreement_used=f"{agreement.agreement_id} — {agreement.name}",
        summary=summary,
        lines=audited_lines,
        charges=charges,
        findings=findings,
        economic_draft=economic_draft,
        n8n_webhook_payload=n8n_payload,
        supplier_dispute_message_da=dispute_msg,
    )
