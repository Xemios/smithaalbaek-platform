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
    "cn": "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}

Q2 = Decimal("0.01")


class InvoiceParseError(ValueError):
    """Fejl ved læsning eller validering af OIOUBL/Peppol XML."""


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Q2, rounding=ROUND_HALF_UP)


def _fmt_dk(value: Decimal, decimals: int = 2, signed: bool = False) -> str:
    q = Decimal("1") if decimals == 0 else Decimal(f"0.{'0' * (decimals - 1)}1")
    rounded = value.quantize(q, rounding=ROUND_HALF_UP)
    sign = "+" if (signed and rounded > 0) else ""
    formatted = f"{rounded:,.{decimals}f}"
    # Swap US grouping/decimal separators to Danish (1.234,56)
    formatted = formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{sign}{formatted}"


def _unit_currency(currency: str) -> str:
    return "kr." if currency.upper() == "DKK" else currency.upper()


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
        val = Decimal(cleaned)
    except InvalidOperation as exc:
        raise InvoiceParseError(f"Ugyldigt tal i '{field_name}': {raw!r}") from exc
    if not val.is_finite() or abs(val.adjusted()) > 15:
        raise InvoiceParseError(f"Ugyldigt tal i '{field_name}': {raw!r}")
    return val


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
    if local_tag not in ("Invoice", "CreditNote"):
        raise InvoiceParseError(
            f"Forventede et UBL <Invoice>- eller <CreditNote>-dokument, men modtog <{local_tag}>."
        )
    is_credit_note = local_tag == "CreditNote"
    document_type = "CreditNote" if is_credit_note else "Invoice"

    standard = _detect_standard(
        _find_text(root, "cbc:CustomizationID"),
        _find_text(root, "cbc:ProfileID"),
    )
    invoice_number = _find_text(root, "cbc:ID")
    issue_date = _find_text(root, "cbc:IssueDate")
    if not invoice_number or not issue_date:
        raise InvoiceParseError("Dokumentet mangler obligatorisk cbc:ID eller cbc:IssueDate.")

    due_date = _find_text(root, "cbc:DueDate")
    order_reference = project_reference or _find_text(root, "cac:OrderReference/cbc:ID")
    billing_reference = _find_text(root, "cac:BillingReference/cac:InvoiceDocumentReference/cbc:ID")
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

    tax_amount_raw: str | None = None
    for tax_total_node in root.findall("cac:TaxTotal", NS):
        tax_amt_node = tax_total_node.find("cbc:TaxAmount", NS)
        if tax_amt_node is None or not tax_amt_node.text:
            continue
        node_curr = (tax_amt_node.attrib.get("currencyID") or "").upper()
        if node_curr == currency:
            tax_amount_raw = tax_amt_node.text.strip()
            break
        if tax_amount_raw is None:
            tax_amount_raw = tax_amt_node.text.strip()

    invoiced_vat_total = _q2(
        _to_decimal(tax_amount_raw, "TaxTotal/TaxAmount", default=Decimal("0.00"))
    )
    curr_label = _unit_currency(currency)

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
                            f"Leverandøren har pålagt {_fmt_dk(amount)} {curr_label} ekskl. moms ('{reason}'), "
                            "som ikke er godkendt i rabataftalen."
                        ),
                        financial_impact_dkk=amount,
                    )
                )
        else:
            parsed_allowances_sum += amount

        if vat_pct is not None and abs(vat_pct - agreement.expected_vat_pct) > Decimal("0.01"):
            charge_sign = Decimal("1") if is_charge else Decimal("-1")
            vat_delta = _q2(
                charge_sign * amount * ((vat_pct - agreement.expected_vat_pct) / Decimal("100"))
            )
            findings.append(
                AuditFinding(
                    code="CHARGE_VAT_MISMATCH",
                    severity="critical",
                    title=f"Forkert momssats på tillæg/fradrag ('{reason}')",
                    detail=(
                        f"Tillæg/fradrag '{reason}' ({_fmt_dk(amount)} {curr_label}) har {_fmt_dk(vat_pct, 0)} % moms, "
                        f"men forventet {_fmt_dk(agreement.expected_vat_pct, 0)} % dansk moms (difference {_fmt_dk(vat_delta, signed=True)} {curr_label})."
                    ),
                    financial_impact_dkk=vat_delta,
                )
            )

    if charge_total_header > Decimal("0.00") and abs(charge_total_header - parsed_charges_sum) > Decimal("0.05"):
        diff_charge = _q2(charge_total_header - parsed_charges_sum)
        if not agreement.allow_unagreed_charges and diff_charge > Decimal("0.00"):
            unagreed_charges_total += diff_charge
        findings.append(
            AuditFinding(
                code="UNAGREED_CHARGE" if (not agreement.allow_unagreed_charges and parsed_charges_sum == Decimal("0.00")) else "HEADER_CHARGE_MISMATCH",
                severity="critical",
                title="Afvigelse mellem fakturahovedets tillæg og gebyrlinjer",
                detail=(
                    f"ChargeTotalAmount angiver {_fmt_dk(charge_total_header)} {curr_label}, men specificerede "
                    f"AllowanceCharge-tillæg summerer til {_fmt_dk(parsed_charges_sum)} {curr_label}."
                ),
                financial_impact_dkk=diff_charge,
            )
        )

    line_tag = "cac:CreditNoteLine" if is_credit_note else "cac:InvoiceLine"
    qty_tag = "cbc:CreditedQuantity" if is_credit_note else "cbc:InvoicedQuantity"
    invoice_lines = root.findall(line_tag, NS)
    if not invoice_lines:
        raise InvoiceParseError(f"Dokumentet indeholder ingen <{line_tag}>-elementer.")

    line_overcharge_total = Decimal("0.00")
    sum_line_extensions = Decimal("0.00")
    expected_vat_total = Decimal("0.00")

    for idx, line in enumerate(invoice_lines, start=1):
        line_id = _find_text(line, "cbc:ID", str(idx)) or str(idx)
        qty_node = line.find(qty_tag, NS)
        if qty_node is None or not qty_node.text:
            raise InvoiceParseError(f"Linje {line_id} mangler {qty_tag}.")
        quantity = _to_decimal(qty_node.text, f"Line {line_id} {qty_tag}")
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
            if base_qty <= Decimal("0"):
                raise InvoiceParseError(
                    f"Linje {line_id} har ugyldig BaseQuantity ({base_qty_raw!r}) — skal være større end 0."
                )
            if base_qty != Decimal("1"):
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

        # 0. Linjeniveau AllowanceCharge (linjerabat / linjetillæg iht. UBL / Peppol BIS 3.0 BT-131)
        line_allowance_sum = Decimal("0.00")
        line_charge_sum = Decimal("0.00")
        for line_ac in line.findall("cac:AllowanceCharge", NS):
            ac_is_charge = (_find_text(line_ac, "cbc:ChargeIndicator", "false") or "false").lower() == "true"
            ac_reason = _find_text(line_ac, "cbc:AllowanceChargeReason", "Linjetillæg/rabat") or "Linjetillæg/rabat"
            ac_amount = _q2(
                _to_decimal(_find_text(line_ac, "cbc:Amount"), f"Line {line_id} AllowanceCharge/Amount")
            )
            if ac_is_charge:
                line_charge_sum += ac_amount
                if not agreement.allow_unagreed_charges:
                    unagreed_charges_total += ac_amount
                    line_status = "discrepancy"
                    msg = (
                        f"Uaftalt linjetillæg ('{ac_reason}'): +{_fmt_dk(ac_amount)} {curr_label} ekskl. moms."
                    )
                    line_notes.append(msg)
                    findings.append(
                        AuditFinding(
                            code="UNAGREED_LINE_CHARGE",
                            severity="critical",
                            line_id=line_id,
                            sku=sku,
                            title=f"Uaftalt linjetillæg på linje {line_id} ({sku}): {ac_reason}",
                            detail=msg,
                            financial_impact_dkk=ac_amount,
                        )
                    )
            else:
                line_allowance_sum += ac_amount
                line_notes.append(
                    f"Linjerabat ('{ac_reason}'): -{_fmt_dk(ac_amount)} {curr_label} indregnet i nettobeløb."
                )

        # 1. Linjeregning: (antal * enhedspris) + linjetillæg - linjerabat == LineExtensionAmount?
        calc_line_total = _q2(quantity * invoiced_unit_price + line_charge_sum - line_allowance_sum)
        if abs(calc_line_total - invoiced_line_total) > Decimal("0.05"):
            line_status = "discrepancy"
            adj_hint = ""
            if line_allowance_sum > 0 or line_charge_sum > 0:
                adj_hint = (
                    f" (+ {_fmt_dk(line_charge_sum)} tillæg - {_fmt_dk(line_allowance_sum)} rabat)"
                )
            msg = (
                f"Linjesum {_fmt_dk(invoiced_line_total)} {curr_label} matcher ikke "
                f"{quantity} × {_fmt_dk(invoiced_unit_price)}{adj_hint} = {_fmt_dk(calc_line_total)} {curr_label}."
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

        # Effektiv nettopris pr. enhed efter evt. linjerabat (f.eks. listepris i PriceAmount + AllowanceCharge rabat)
        effective_unit_price = invoiced_unit_price
        if line_allowance_sum > Decimal("0.00") and quantity > Decimal("0"):
            effective_unit_price = _q2((quantity * invoiced_unit_price - line_allowance_sum) / quantity)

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
                effective_discount = _q2(((list_price - effective_unit_price) / list_price) * Decimal("100"))

            unit_diff = _q2(effective_unit_price - agreed_net_price)
            pct_diff = (
                ((abs(unit_diff) / agreed_net_price) * Decimal("100"))
                if agreed_net_price > 0
                else Decimal("0")
            )
            if is_credit_note:
                # På en kreditnota er for lav enhedspris (under-kreditering) en afvigelse til kundens ugunst
                if (-unit_diff) > agreement.price_tolerance_dkk or (unit_diff < 0 and pct_diff > agreement.price_tolerance_pct):
                    line_overcharge = _q2((-unit_diff) * quantity)
                    line_overcharge_total += line_overcharge
                    line_status = "discrepancy"
                    msg = (
                        f"For lav kreditering: krediteret {_fmt_dk(effective_unit_price)} {curr_label}/{unit} mod aftalt "
                        f"nettopris {_fmt_dk(agreed_net_price)} {curr_label}. "
                        f"Manglende kreditering: {_fmt_dk(line_overcharge)} {curr_label} ekskl. moms."
                    )
                    line_notes.append(msg)
                    findings.append(
                        AuditFinding(
                            code="CREDIT_UNDERPAY",
                            severity="critical",
                            line_id=line_id,
                            sku=sku,
                            title=f"For lav kreditering på linje {line_id} ({sku}): -{_fmt_dk(line_overcharge)} {curr_label}",
                            detail=msg,
                            financial_impact_dkk=line_overcharge,
                        )
                    )
            else:
                if unit_diff > agreement.price_tolerance_dkk or (unit_diff > 0 and pct_diff > agreement.price_tolerance_pct):
                    line_overcharge = _q2(unit_diff * quantity)
                    line_overcharge_total += line_overcharge
                    line_status = "discrepancy"
                    discount_hint = ""
                    if effective_discount is not None:
                        discount_hint = (
                            f" (effektiv rabat {_fmt_dk(effective_discount, 1)} % mod aftalte {_fmt_dk(agreed_discount, 1)} %)"
                        )
                    msg = (
                        f"Overfakturering: faktureret {_fmt_dk(effective_unit_price)} {curr_label}/{unit} mod aftalt "
                        f"nettopris {_fmt_dk(agreed_net_price)} {curr_label}{discount_hint}. "
                        f"Merpris: +{_fmt_dk(line_overcharge)} {curr_label} ekskl. moms."
                    )
                    line_notes.append(msg)
                    findings.append(
                        AuditFinding(
                            code="PRICE_OVERCHARGE",
                            severity="critical",
                            line_id=line_id,
                            sku=sku,
                            title=f"Overfakturering på linje {line_id} ({sku}): +{_fmt_dk(line_overcharge)} {curr_label}",
                            detail=msg,
                            financial_impact_dkk=line_overcharge,
                        )
                    )
                elif unit_diff < -agreement.price_tolerance_dkk:
                    line_notes.append(
                        f"Under aftalepris ({_fmt_dk(effective_unit_price)} {curr_label} mod aftalt {_fmt_dk(agreed_net_price)} {curr_label})."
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
                f"Momsafvigelse på linje {line_id}: faktureret {_fmt_dk(invoiced_vat_pct, 0)} % moms, "
                f"men forventet {_fmt_dk(expected_vat_pct, 0)} % dansk moms (difference {_fmt_dk(vat_delta, signed=True)} {curr_label})."
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_VAT_MISMATCH",
                    severity="critical",
                    line_id=line_id,
                    sku=sku,
                    title=f"Forkert momssats på linje {line_id} ({_fmt_dk(invoiced_vat_pct, 0)} % vs. {_fmt_dk(expected_vat_pct, 0)} %)",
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
                invoiced_unit_price_dkk=effective_unit_price,
                agreed_net_price_dkk=agreed_net_price,
                list_price_dkk=list_price,
                agreed_discount_pct=agreed_discount,
                effective_discount_pct=effective_discount,
                invoiced_line_total_dkk=invoiced_line_total,
                expected_line_total_dkk=expected_line_total,
                line_allowance_dkk=_q2(line_allowance_sum),
                line_charge_dkk=_q2(line_charge_sum),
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
                    f"Sum af linjer ({_fmt_dk(sum_line_extensions)} {curr_label}) stemmer ikke med "
                    f"LineExtensionAmount ({_fmt_dk(line_ext_header)} {curr_label})."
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
                    f"Beregnet grundlag ekskl. moms er {_fmt_dk(expected_tax_excl)} {curr_label}, "
                    f"men faktura angiver {_fmt_dk(tax_excl_header)} {curr_label}."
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
                title=f"Samlet momsafvigelse: {_fmt_dk(vat_discrepancy, signed=True)} {curr_label}",
                detail=(
                    f"Fakturaens samlede moms ({_fmt_dk(invoiced_vat_total)} {curr_label}) afviger fra forventet "
                    f"{_fmt_dk(agreement.expected_vat_pct, 0)} % dansk moms ({_fmt_dk(expected_vat_total)} {curr_label})."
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
                    f"Ekskl. moms ({_fmt_dk(tax_excl_header)}) + moms ({_fmt_dk(invoiced_vat_total)}) = "
                    f"{_fmt_dk(expected_payable)} {curr_label}, men PayableAmount er {_fmt_dk(payable_header)} {curr_label}."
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
        status_label_da = (
            "Kreditnota-afvigelse fundet — afvent afklaring"
            if is_credit_note
            else "Afvigelse fundet — tilbagehold betaling"
        )
        recommended_action_da = (
            "Parker kreditnotaen til godkendelse og bed leverandøren korrigere kreditbeløb eller moms før udligning."
            if is_credit_note
            else "Parker bilaget i e-conomic kassekladde til godkendelse og send reklamation til leverandøren for kreditnota før bogføring."
        )
    elif warning_count > 0:
        status = "review_required"
        status_label_da = "Kræver hurtig gennemgang"
        recommended_action_da = (
            "Ingen pris- eller momsfejl på kendte varer, men én eller flere linjer kræver manuel kontrol."
        )
    else:
        status = "approved"
        status_label_da = (
            "Godkendt kreditnota — klar til e-conomic kladde"
            if is_credit_note
            else "Godkendt — klar til e-conomic kladde"
        )
        recommended_action_da = (
            "Kreditnotaen stemmer 100 % med aftalepriser, linjerabatter og moms. Klar til modpostering i bogføringskladde."
            if is_credit_note
            else "Alle varelinjer, rabatter og moms stemmer 100 % med aftalen. Kan sendes direkte til bogføringskladde."
        )

    invoice_meta = InvoiceMetadata(
        document_type=document_type,
        standard=standard,
        invoice_number=invoice_number,
        billing_reference=billing_reference,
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
