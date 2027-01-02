from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException

from .exporters import (
    build_bc_ekomplet_draft,
    build_economic_draft,
    build_n8n_webhook_payload,
    build_supplier_dispute_message,
    build_supplier_dispute_message_fr,
    build_uniconta_draft,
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

UBL_NS = {
    "inv": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cn": "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}

CII_NS = {
    "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
    "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
    "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
    "qdt": "urn:un:unece:uncefact:data:standard:QualifiedDataType:100",
}

# Backwards-compatible alias
NS = UBL_NS

Q2 = Decimal("0.01")
CII_CREDIT_NOTE_TYPE_CODES = {"381", "396", "261", "262"}


class InvoiceParseError(ValueError):
    """Fejl ved læsning eller validering af OIOUBL/Peppol/Factur-X CII XML."""


@dataclass
class _ParsedAllowanceCharge:
    is_charge: bool
    reason: str
    amount: Decimal
    vat_pct: Decimal | None = None


@dataclass
class _ParsedLine:
    line_id: str
    sku: str
    description: str
    quantity: Decimal
    unit: str
    invoiced_unit_price: Decimal
    invoiced_line_total: Decimal
    invoiced_vat_pct: Decimal | None
    allowances_charges: list[_ParsedAllowanceCharge] = field(default_factory=list)


@dataclass
class _ParsedDocument:
    document_type: str
    is_credit_note: bool
    standard: str
    invoice_number: str
    issue_date: str
    due_date: str | None
    order_reference: str | None
    billing_reference: str | None
    currency: str
    supplier_name: str
    supplier_cvr: str | None
    customer_name: str
    customer_cvr: str | None
    line_ext_header: Decimal
    tax_excl_header: Decimal
    charge_total_header: Decimal
    allowance_total_header: Decimal
    invoiced_vat_total: Decimal
    grand_total_header: Decimal
    payable_header: Decimal
    declared_standard_vat_pct: Decimal | None
    doc_allowances_charges: list[_ParsedAllowanceCharge]
    lines: list[_ParsedLine]


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Q2, rounding=ROUND_HALF_UP)


def _fmt_dk(value: Decimal, decimals: int = 2, signed: bool = False) -> str:
    q = Decimal("1") if decimals == 0 else Decimal(f"0.{'0' * (decimals - 1)}1")
    rounded = value.quantize(q, rounding=ROUND_HALF_UP)
    sign = "+" if (signed and rounded > 0) else ""
    formatted = f"{rounded:,.{decimals}f}"
    formatted = formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{sign}{formatted}"


def _fmt_fr(value: Decimal, decimals: int = 2, signed: bool = False) -> str:
    q = Decimal("1") if decimals == 0 else Decimal(f"0.{'0' * (decimals - 1)}1")
    rounded = value.quantize(q, rounding=ROUND_HALF_UP)
    sign = "+" if (signed and rounded > 0) else ""
    formatted = f"{rounded:,.{decimals}f}"
    formatted = formatted.replace(",", "\u00a0").replace(".", ",")
    return f"{sign}{formatted}"


def _fmt_num(value: Decimal, lang: str, decimals: int = 2, signed: bool = False) -> str:
    if lang == "fr":
        return _fmt_fr(value, decimals=decimals, signed=signed)
    return _fmt_dk(value, decimals=decimals, signed=signed)


def _unit_currency(currency: str, lang: str = "da") -> str:
    upper = currency.upper()
    if upper == "DKK":
        return "kr." if lang == "da" else "DKK"
    return upper


def _find_text(node: Element, path: str, default: str | None = None, ns: dict[str, str] = UBL_NS) -> str | None:
    found = node.find(path, ns)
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


def _normalize_date(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = raw.strip()
    if len(cleaned) == 8 and cleaned.isdigit():
        return f"{cleaned[0:4]}-{cleaned[4:6]}-{cleaned[6:8]}"
    return cleaned


def _detect_ubl_standard(customization_id: str | None, profile_id: str | None) -> str:
    combined = f"{customization_id or ''} {profile_id or ''}".lower()
    if "oioubl" in combined:
        return "OIOUBL 2.02"
    if "peppol" in combined or "en16931" in combined:
        return "Peppol BIS 3.0"
    return "UBL 2.1"


def _detect_cii_standard(guideline_id: str | None) -> str:
    lowered = (guideline_id or "").lower()
    if any(token in lowered for token in ("factur-x", "zugferd", "en16931", "xrechnung")):
        return "Factur-X EN 16931"
    return "UN/CEFACT CII"


def _extract_ubl_party(root: Element, party_path: str) -> tuple[str, str | None]:
    party = root.find(f"{party_path}/cac:Party", UBL_NS)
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


def _extract_ubl_sku(item_node: Element | None) -> str:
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


def _extract_cii_party(agreement_node: Element | None, party_tag: str) -> tuple[str, str | None]:
    if agreement_node is None:
        return ("Partie inconnue", None)
    party = agreement_node.find(party_tag, CII_NS)
    if party is None:
        return ("Partie inconnue", None)
    name = _find_text(party, "ram:Name", "Partie inconnue", ns=CII_NS) or "Partie inconnue"

    vat_id: str | None = None
    fallback_tax_id: str | None = None
    for tax_reg in party.findall("ram:SpecifiedTaxRegistration", CII_NS):
        id_node = tax_reg.find("ram:ID", CII_NS)
        if id_node is None or not id_node.text:
            continue
        text = id_node.text.strip()
        if not text:
            continue
        if (id_node.attrib.get("schemeID") or "").upper() == "VA":
            vat_id = text
            break
        if fallback_tax_id is None:
            fallback_tax_id = text

    legal_id = _find_text(party, "ram:SpecifiedLegalOrganization/ram:ID", ns=CII_NS)
    party_id = _find_text(party, "ram:ID", ns=CII_NS)
    return (name, vat_id or legal_id or fallback_tax_id or party_id)


def _extract_cii_sku(product_node: Element | None) -> str:
    if product_node is None:
        return "UKENDT"
    for path in ("ram:SellerAssignedID", "ram:GlobalID", "ram:BuyerAssignedID"):
        sku = _find_text(product_node, path, ns=CII_NS)
        if sku:
            return sku
    return "UKENDT"


def _parse_ubl_document(root: Element, local_tag: str, project_reference: str | None) -> _ParsedDocument:
    is_credit_note = local_tag == "CreditNote"
    document_type = "CreditNote" if is_credit_note else "Invoice"
    standard = _detect_ubl_standard(
        _find_text(root, "cbc:CustomizationID"),
        _find_text(root, "cbc:ProfileID"),
    )
    invoice_number = _find_text(root, "cbc:ID")
    issue_date = _normalize_date(_find_text(root, "cbc:IssueDate"))
    if not invoice_number or not issue_date:
        raise InvoiceParseError("Dokumentet mangler obligatorisk cbc:ID eller cbc:IssueDate.")

    due_date = _normalize_date(_find_text(root, "cbc:DueDate"))
    order_reference = project_reference or _find_text(root, "cac:OrderReference/cbc:ID")
    billing_reference = _find_text(root, "cac:BillingReference/cac:InvoiceDocumentReference/cbc:ID")
    currency = (_find_text(root, "cbc:DocumentCurrencyCode", "DKK") or "DKK").upper()
    supplier_name, supplier_cvr = _extract_ubl_party(root, "cac:AccountingSupplierParty")
    customer_name, customer_cvr = _extract_ubl_party(root, "cac:AccountingCustomerParty")

    monetary = root.find("cac:LegalMonetaryTotal", UBL_NS)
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
    grand_total_header = payable_header

    tax_amount_raw: str | None = None
    declared_standard_vat_pct: Decimal | None = None
    for tax_total_node in root.findall("cac:TaxTotal", UBL_NS):
        tax_amt_node = tax_total_node.find("cbc:TaxAmount", UBL_NS)
        if tax_amt_node is not None and tax_amt_node.text:
            node_curr = (tax_amt_node.attrib.get("currencyID") or "").upper()
            if node_curr == currency or tax_amount_raw is None:
                tax_amount_raw = tax_amt_node.text.strip()
        for sub in tax_total_node.findall("cac:TaxSubtotal", UBL_NS):
            cat_id = (_find_text(sub, "cac:TaxCategory/cbc:ID") or "").upper()
            pct_raw = _find_text(sub, "cac:TaxCategory/cbc:Percent")
            if cat_id == "S" and pct_raw is not None and declared_standard_vat_pct is None:
                declared_standard_vat_pct = _to_decimal(pct_raw, "TaxSubtotal/Percent")

    invoiced_vat_total = _q2(_to_decimal(tax_amount_raw, "TaxTotal/TaxAmount", default=Decimal("0.00")))

    doc_acs: list[_ParsedAllowanceCharge] = []
    for ac in root.findall("cac:AllowanceCharge", UBL_NS):
        is_charge = (_find_text(ac, "cbc:ChargeIndicator", "false") or "false").lower() == "true"
        reason = _find_text(ac, "cbc:AllowanceChargeReason", "Tillæg/fradrag") or "Tillæg/fradrag"
        amount = _q2(_to_decimal(_find_text(ac, "cbc:Amount"), "AllowanceCharge/Amount"))
        vat_raw = _find_text(ac, "cac:TaxCategory/cbc:Percent")
        vat_pct = _to_decimal(vat_raw, "AllowanceCharge/TaxPercent") if vat_raw is not None else None
        doc_acs.append(_ParsedAllowanceCharge(is_charge=is_charge, reason=reason, amount=amount, vat_pct=vat_pct))

    line_tag = "cac:CreditNoteLine" if is_credit_note else "cac:InvoiceLine"
    qty_tag = "cbc:CreditedQuantity" if is_credit_note else "cbc:InvoicedQuantity"
    invoice_lines = root.findall(line_tag, UBL_NS)
    if not invoice_lines:
        raise InvoiceParseError(f"Dokumentet indeholder ingen <{line_tag}>-elementer.")

    parsed_lines: list[_ParsedLine] = []
    for idx, line in enumerate(invoice_lines, start=1):
        line_id = _find_text(line, "cbc:ID", str(idx)) or str(idx)
        qty_node = line.find(qty_tag, UBL_NS)
        if qty_node is None or not qty_node.text:
            raise InvoiceParseError(f"Linje {line_id} mangler {qty_tag}.")
        quantity = _to_decimal(qty_node.text, f"Line {line_id} {qty_tag}")
        unit = qty_node.attrib.get("unitCode", "STK")

        invoiced_line_total = _q2(
            _to_decimal(_find_text(line, "cbc:LineExtensionAmount"), f"Line {line_id} LineExtensionAmount")
        )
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

        item_node = line.find("cac:Item", UBL_NS)
        sku = _extract_ubl_sku(item_node)
        description = _find_text(item_node, "cbc:Name", "Uden varetekst") if item_node is not None else "Uden varetekst"
        vat_raw = (
            _find_text(item_node, "cac:ClassifiedTaxCategory/cbc:Percent")
            if item_node is not None
            else None
        )
        invoiced_vat_pct = _to_decimal(vat_raw, f"Line {line_id} VAT") if vat_raw is not None else None

        line_acs: list[_ParsedAllowanceCharge] = []
        for line_ac in line.findall("cac:AllowanceCharge", UBL_NS):
            ac_is_charge = (_find_text(line_ac, "cbc:ChargeIndicator", "false") or "false").lower() == "true"
            ac_reason = _find_text(line_ac, "cbc:AllowanceChargeReason", "Linjetillæg/rabat") or "Linjetillæg/rabat"
            ac_amount = _q2(
                _to_decimal(_find_text(line_ac, "cbc:Amount"), f"Line {line_id} AllowanceCharge/Amount")
            )
            line_acs.append(_ParsedAllowanceCharge(is_charge=ac_is_charge, reason=ac_reason, amount=ac_amount))

        parsed_lines.append(
            _ParsedLine(
                line_id=line_id,
                sku=sku,
                description=description,
                quantity=quantity,
                unit=unit,
                invoiced_unit_price=invoiced_unit_price,
                invoiced_line_total=invoiced_line_total,
                invoiced_vat_pct=invoiced_vat_pct,
                allowances_charges=line_acs,
            )
        )

    return _ParsedDocument(
        document_type=document_type,
        is_credit_note=is_credit_note,
        standard=standard,
        invoice_number=invoice_number,
        issue_date=issue_date,
        due_date=due_date,
        order_reference=order_reference,
        billing_reference=billing_reference,
        currency=currency,
        supplier_name=supplier_name,
        supplier_cvr=supplier_cvr,
        customer_name=customer_name,
        customer_cvr=customer_cvr,
        line_ext_header=line_ext_header,
        tax_excl_header=tax_excl_header,
        charge_total_header=charge_total_header,
        allowance_total_header=allowance_total_header,
        invoiced_vat_total=invoiced_vat_total,
        grand_total_header=grand_total_header,
        payable_header=payable_header,
        declared_standard_vat_pct=declared_standard_vat_pct,
        doc_allowances_charges=doc_acs,
        lines=parsed_lines,
    )


def _parse_cii_document(root: Element, project_reference: str | None) -> _ParsedDocument:
    guideline_id = _find_text(
        root,
        "rsm:ExchangedDocumentContext/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID",
        ns=CII_NS,
    )
    standard = _detect_cii_standard(guideline_id)

    doc_node = root.find("rsm:ExchangedDocument", CII_NS)
    if doc_node is None:
        raise InvoiceParseError("CII-dokumentet mangler rsm:ExchangedDocument.")

    invoice_number = _find_text(doc_node, "ram:ID", ns=CII_NS)
    issue_date = _normalize_date(_find_text(doc_node, "ram:IssueDateTime/udt:DateTimeString", ns=CII_NS))
    if not invoice_number or not issue_date:
        raise InvoiceParseError("CII-dokumentet mangler obligatorisk ram:ID eller ram:IssueDateTime.")

    type_code = (_find_text(doc_node, "ram:TypeCode", "380", ns=CII_NS) or "380").strip()
    is_credit_note = type_code in CII_CREDIT_NOTE_TYPE_CODES
    document_type = "CreditNote" if is_credit_note else "Invoice"

    tx_node = root.find("rsm:SupplyChainTradeTransaction", CII_NS)
    if tx_node is None:
        raise InvoiceParseError("CII-dokumentet mangler rsm:SupplyChainTradeTransaction.")

    hdr_agreement = tx_node.find("ram:ApplicableHeaderTradeAgreement", CII_NS)
    supplier_name, supplier_cvr = _extract_cii_party(hdr_agreement, "ram:SellerTradeParty")
    customer_name, customer_cvr = _extract_cii_party(hdr_agreement, "ram:BuyerTradeParty")
    order_reference = project_reference
    if not order_reference and hdr_agreement is not None:
        order_reference = (
            _find_text(hdr_agreement, "ram:BuyerOrderReferencedDocument/ram:IssuerAssignedID", ns=CII_NS)
            or _find_text(hdr_agreement, "ram:BuyerReference", ns=CII_NS)
        )

    hdr_settlement = tx_node.find("ram:ApplicableHeaderTradeSettlement", CII_NS)
    if hdr_settlement is None:
        raise InvoiceParseError("CII-dokumentet mangler ram:ApplicableHeaderTradeSettlement.")

    currency = (_find_text(hdr_settlement, "ram:InvoiceCurrencyCode", "EUR", ns=CII_NS) or "EUR").upper()
    billing_reference = _find_text(
        hdr_settlement,
        "ram:InvoiceReferencedDocument/ram:IssuerAssignedID",
        ns=CII_NS,
    )
    due_date = _normalize_date(
        _find_text(
            hdr_settlement,
            "ram:SpecifiedTradePaymentTerms/ram:DueDateDateTime/udt:DateTimeString",
            ns=CII_NS,
        )
    )

    monetary = hdr_settlement.find("ram:SpecifiedTradeSettlementHeaderMonetarySummation", CII_NS)
    if monetary is None:
        raise InvoiceParseError(
            "CII-dokumentet mangler ram:SpecifiedTradeSettlementHeaderMonetarySummation."
        )

    line_ext_header = _q2(
        _to_decimal(_find_text(monetary, "ram:LineTotalAmount", ns=CII_NS), "LineTotalAmount")
    )
    charge_total_header = _q2(
        _to_decimal(
            _find_text(monetary, "ram:ChargeTotalAmount", ns=CII_NS),
            "ChargeTotalAmount",
            default=Decimal("0.00"),
        )
    )
    allowance_total_header = _q2(
        _to_decimal(
            _find_text(monetary, "ram:AllowanceTotalAmount", ns=CII_NS),
            "AllowanceTotalAmount",
            default=Decimal("0.00"),
        )
    )
    tax_excl_header = _q2(
        _to_decimal(
            _find_text(monetary, "ram:TaxBasisTotalAmount", ns=CII_NS),
            "TaxBasisTotalAmount",
            default=line_ext_header,
        )
    )

    declared_standard_vat_pct: Decimal | None = None
    fallback_tax_sum = Decimal("0.00")
    has_tax_breakdown = False
    for tax_node in hdr_settlement.findall("ram:ApplicableTradeTax", CII_NS):
        has_tax_breakdown = True
        cat_code = (_find_text(tax_node, "ram:CategoryCode", ns=CII_NS) or "").upper()
        pct_raw = _find_text(tax_node, "ram:RateApplicablePercent", ns=CII_NS)
        if cat_code == "S" and pct_raw is not None and declared_standard_vat_pct is None:
            declared_standard_vat_pct = _to_decimal(pct_raw, "ApplicableTradeTax/RateApplicablePercent")
        calc_raw = _find_text(tax_node, "ram:CalculatedAmount", ns=CII_NS)
        if calc_raw is not None:
            fallback_tax_sum += _q2(_to_decimal(calc_raw, "ApplicableTradeTax/CalculatedAmount"))

    tax_amount_raw: str | None = None
    for tax_total_node in monetary.findall("ram:TaxTotalAmount", CII_NS):
        if not tax_total_node.text:
            continue
        node_curr = (tax_total_node.attrib.get("currencyID") or "").upper()
        if node_curr == currency:
            tax_amount_raw = tax_total_node.text.strip()
            break
        if tax_amount_raw is None:
            tax_amount_raw = tax_total_node.text.strip()

    if tax_amount_raw is not None:
        invoiced_vat_total = _q2(_to_decimal(tax_amount_raw, "TaxTotalAmount"))
    elif has_tax_breakdown:
        invoiced_vat_total = _q2(fallback_tax_sum)
    else:
        invoiced_vat_total = Decimal("0.00")

    grand_total_raw = _find_text(monetary, "ram:GrandTotalAmount", ns=CII_NS)
    due_payable_raw = _find_text(monetary, "ram:DuePayableAmount", ns=CII_NS)
    if grand_total_raw is None and due_payable_raw is None:
        raise InvoiceParseError("CII-dokumentet mangler ram:GrandTotalAmount / ram:DuePayableAmount.")
    grand_total_header = _q2(
        _to_decimal(grand_total_raw or due_payable_raw, "GrandTotalAmount")
    )
    payable_header = _q2(
        _to_decimal(due_payable_raw or grand_total_raw, "DuePayableAmount")
    )

    doc_acs: list[_ParsedAllowanceCharge] = []
    for ac in hdr_settlement.findall("ram:SpecifiedTradeAllowanceCharge", CII_NS):
        ind_raw = _find_text(ac, "ram:ChargeIndicator/udt:Indicator", "false", ns=CII_NS) or "false"
        is_charge = ind_raw.lower() == "true"
        reason = (
            _find_text(ac, "ram:Reason", ns=CII_NS)
            or _find_text(ac, "ram:ReasonCode", ns=CII_NS)
            or "Frais/remise"
        )
        amount = _q2(
            _to_decimal(_find_text(ac, "ram:ActualAmount", ns=CII_NS), "SpecifiedTradeAllowanceCharge/ActualAmount")
        )
        vat_raw = _find_text(ac, "ram:CategoryTradeTax/ram:RateApplicablePercent", ns=CII_NS)
        vat_pct = _to_decimal(vat_raw, "SpecifiedTradeAllowanceCharge/RateApplicablePercent") if vat_raw is not None else None
        doc_acs.append(_ParsedAllowanceCharge(is_charge=is_charge, reason=reason, amount=amount, vat_pct=vat_pct))

    cii_lines = tx_node.findall("ram:IncludedSupplyChainTradeLineItem", CII_NS)
    if not cii_lines:
        raise InvoiceParseError("CII-dokumentet indeholder ingen <ram:IncludedSupplyChainTradeLineItem>-elementer.")

    parsed_lines: list[_ParsedLine] = []
    for idx, line in enumerate(cii_lines, start=1):
        line_id = (
            _find_text(line, "ram:AssociatedDocumentLineDocument/ram:LineID", str(idx), ns=CII_NS)
            or str(idx)
        )
        product_node = line.find("ram:SpecifiedTradeProduct", CII_NS)
        sku = _extract_cii_sku(product_node)
        description = (
            _find_text(product_node, "ram:Name", "Sans désignation", ns=CII_NS)
            if product_node is not None
            else "Sans désignation"
        ) or "Sans désignation"

        delivery_node = line.find("ram:SpecifiedLineTradeDelivery", CII_NS)
        qty_node = delivery_node.find("ram:BilledQuantity", CII_NS) if delivery_node is not None else None
        if qty_node is None or not qty_node.text:
            raise InvoiceParseError(f"CII-linje {line_id} mangler ram:BilledQuantity.")
        quantity = _to_decimal(qty_node.text, f"Line {line_id} BilledQuantity")
        unit = qty_node.attrib.get("unitCode", "C62")

        line_agreement = line.find("ram:SpecifiedLineTradeAgreement", CII_NS)
        net_price_node = (
            line_agreement.find("ram:NetPriceProductTradePrice", CII_NS)
            if line_agreement is not None
            else None
        )
        if net_price_node is None:
            raise InvoiceParseError(f"CII-linje {line_id} mangler ram:NetPriceProductTradePrice.")
        invoiced_unit_price = _q2(
            _to_decimal(_find_text(net_price_node, "ram:ChargeAmount", ns=CII_NS), f"Line {line_id} ChargeAmount")
        )
        basis_qty_raw = _find_text(net_price_node, "ram:BasisQuantity", ns=CII_NS)
        if basis_qty_raw is not None:
            basis_qty = _to_decimal(basis_qty_raw, f"Line {line_id} BasisQuantity")
            if basis_qty <= Decimal("0"):
                raise InvoiceParseError(
                    f"CII-linje {line_id} har ugyldig BasisQuantity ({basis_qty_raw!r}) — skal være større end 0."
                )
            if basis_qty != Decimal("1"):
                invoiced_unit_price = _q2(invoiced_unit_price / basis_qty)

        line_settlement = line.find("ram:SpecifiedLineTradeSettlement", CII_NS)
        if line_settlement is None:
            raise InvoiceParseError(f"CII-linje {line_id} mangler ram:SpecifiedLineTradeSettlement.")

        invoiced_line_total = _q2(
            _to_decimal(
                _find_text(
                    line_settlement,
                    "ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount",
                    ns=CII_NS,
                ),
                f"Line {line_id} LineTotalAmount",
            )
        )
        vat_raw = _find_text(line_settlement, "ram:ApplicableTradeTax/ram:RateApplicablePercent", ns=CII_NS)
        invoiced_vat_pct = _to_decimal(vat_raw, f"Line {line_id} VAT") if vat_raw is not None else None

        line_acs: list[_ParsedAllowanceCharge] = []
        for line_ac in line_settlement.findall("ram:SpecifiedTradeAllowanceCharge", CII_NS):
            ac_ind = _find_text(line_ac, "ram:ChargeIndicator/udt:Indicator", "false", ns=CII_NS) or "false"
            ac_is_charge = ac_ind.lower() == "true"
            ac_reason = (
                _find_text(line_ac, "ram:Reason", ns=CII_NS)
                or _find_text(line_ac, "ram:ReasonCode", ns=CII_NS)
                or "Remise/frais ligne"
            )
            ac_amount = _q2(
                _to_decimal(
                    _find_text(line_ac, "ram:ActualAmount", ns=CII_NS),
                    f"Line {line_id} SpecifiedTradeAllowanceCharge/ActualAmount",
                )
            )
            line_acs.append(_ParsedAllowanceCharge(is_charge=ac_is_charge, reason=ac_reason, amount=ac_amount))

        parsed_lines.append(
            _ParsedLine(
                line_id=line_id,
                sku=sku,
                description=description,
                quantity=quantity,
                unit=unit,
                invoiced_unit_price=invoiced_unit_price,
                invoiced_line_total=invoiced_line_total,
                invoiced_vat_pct=invoiced_vat_pct,
                allowances_charges=line_acs,
            )
        )

    return _ParsedDocument(
        document_type=document_type,
        is_credit_note=is_credit_note,
        standard=standard,
        invoice_number=invoice_number,
        issue_date=issue_date,
        due_date=due_date,
        order_reference=order_reference,
        billing_reference=billing_reference,
        currency=currency,
        supplier_name=supplier_name,
        supplier_cvr=supplier_cvr,
        customer_name=customer_name,
        customer_cvr=customer_cvr,
        line_ext_header=line_ext_header,
        tax_excl_header=tax_excl_header,
        charge_total_header=charge_total_header,
        allowance_total_header=allowance_total_header,
        invoiced_vat_total=invoiced_vat_total,
        grand_total_header=grand_total_header,
        payable_header=payable_header,
        declared_standard_vat_pct=declared_standard_vat_pct,
        doc_allowances_charges=doc_acs,
        lines=parsed_lines,
    )


def resolve_agreement_for_xml(
    xml_content: str,
    agreements: dict[str, DiscountAgreement],
    default_agreement_id: str,
) -> DiscountAgreement:
    """Pick the best matching seeded agreement based on invoice SKUs and currency."""
    fallback = agreements[default_agreement_id]
    try:
        root = DefusedET.fromstring(xml_content.encode("utf-8"))
    except (DefusedXmlException, DefusedET.ParseError):
        return fallback

    local_tag = root.tag.split("}")[-1] if "}" in root.tag else root.tag
    currency: str | None = None
    skus: set[str] = set()

    if local_tag in ("Invoice", "CreditNote"):
        currency = (_find_text(root, "cbc:DocumentCurrencyCode", "DKK") or "DKK").upper()
        line_tag = "cac:CreditNoteLine" if local_tag == "CreditNote" else "cac:InvoiceLine"
        for line in root.findall(line_tag, UBL_NS):
            sku = _extract_ubl_sku(line.find("cac:Item", UBL_NS))
            if sku != "UKENDT":
                skus.add(sku.upper())
    elif local_tag == "CrossIndustryInvoice":
        currency = (
            _find_text(
                root,
                "rsm:SupplyChainTradeTransaction/ram:ApplicableHeaderTradeSettlement/ram:InvoiceCurrencyCode",
                "EUR",
                ns=CII_NS,
            )
            or "EUR"
        ).upper()
        for line in root.findall("rsm:SupplyChainTradeTransaction/ram:IncludedSupplyChainTradeLineItem", CII_NS):
            sku = _extract_cii_sku(line.find("ram:SpecifiedTradeProduct", CII_NS))
            if sku != "UKENDT":
                skus.add(sku.upper())
    else:
        return fallback

    best_agreement = fallback
    best_score = (-1, -1)
    for aid, agr in agreements.items():
        agr_skus = {item.sku.strip().upper() for item in agr.items}
        sku_hits = len(skus & agr_skus)
        curr_match = 1 if (currency and agr.currency.upper() == currency) else 0
        default_tiebreak = 1 if aid == default_agreement_id else 0
        score = (sku_hits, curr_match, default_tiebreak)
        if score[:2] > best_score:
            best_score = score[:2]
            best_agreement = agr
        elif score[:2] == best_score and default_tiebreak == 1:
            best_agreement = agr

    return best_agreement


def audit_invoice_xml(
    xml_content: str,
    agreement: DiscountAgreement,
    economic_journal_number: int = 2,
    project_reference: str | None = None,
    lang: str = "da",
    source_filename: str | None = None,
) -> AuditResponse:
    """Parser og kontrollerer en OIOUBL / Peppol UBL eller Factur-X CII XML-faktura mod rabataftale."""
    active_lang = lang if lang in ("da", "en", "fr") else "da"
    is_fr = active_lang == "fr"

    try:
        root = DefusedET.fromstring(xml_content.encode("utf-8"))
    except (DefusedXmlException, DefusedET.ParseError) as exc:
        raise InvoiceParseError(f"XML kunne ikke læses sikkert: {exc}") from exc

    local_tag = root.tag.split("}")[-1] if "}" in root.tag else root.tag
    if local_tag in ("Invoice", "CreditNote"):
        parsed = _parse_ubl_document(root, local_tag, project_reference)
    elif local_tag == "CrossIndustryInvoice":
        parsed = _parse_cii_document(root, project_reference)
    else:
        raise InvoiceParseError(
            "Forventede et UBL <Invoice>/<CreditNote>- eller UN/CEFACT CII "
            f"<CrossIndustryInvoice>-dokument, men modtog <{local_tag}>."
        )

    is_credit_note = parsed.is_credit_note
    currency = parsed.currency
    curr_label = _unit_currency(currency, active_lang)
    currency_matches = currency == agreement.currency.upper()

    # Validate against the agreement's expected VAT % when currencies match, or against the
    # invoice's own declared standard VAT % for cross-border currency documents (e.g. 20% FR / 21% BE / 19% DE).
    if currency_matches:
        base_expected_vat_pct = agreement.expected_vat_pct
    elif parsed.declared_standard_vat_pct is not None:
        base_expected_vat_pct = parsed.declared_standard_vat_pct
    else:
        base_expected_vat_pct = agreement.expected_vat_pct

    vat_label_da = (
        "dansk moms"
        if (currency == "DKK" and base_expected_vat_pct == Decimal("25.0"))
        else "moms/TVA"
    )

    agreement_by_sku: dict[str, AgreementItem] = {
        item.sku.strip().upper(): item for item in agreement.items
    }

    findings: list[AuditFinding] = []
    audited_lines: list[AuditedLine] = []
    charges: list[DocumentCharge] = []

    if not currency_matches:
        findings.append(
            AuditFinding(
                code="CURRENCY_MISMATCH",
                severity="warning",
                title=(
                    "Devise différente du contrat-cadre"
                    if is_fr
                    else "Valuta afviger fra rabataftale"
                ),
                detail=(
                    f"La facture est libellée en {currency}, alors que le contrat-cadre est en {agreement.currency}."
                    if is_fr
                    else f"Faktura er i {currency}, men rabataftalen er angivet i {agreement.currency}."
                ),
            )
        )

    # Document-level AllowanceCharge (fx miljøtillæg, ekspeditionsgebyr, frais PA)
    unagreed_charges_total = Decimal("0.00")
    parsed_charges_sum = Decimal("0.00")
    parsed_allowances_sum = Decimal("0.00")

    for ac in parsed.doc_allowances_charges:
        charges.append(
            DocumentCharge(
                is_charge=ac.is_charge,
                reason=ac.reason,
                amount_dkk=ac.amount,
                vat_pct=ac.vat_pct,
            )
        )
        if ac.is_charge:
            parsed_charges_sum += ac.amount
            if not agreement.allow_unagreed_charges:
                unagreed_charges_total += ac.amount
                findings.append(
                    AuditFinding(
                        code="UNAGREED_CHARGE",
                        severity="critical",
                        title=(
                            f"Frais non contractuels : {ac.reason}"
                            if is_fr
                            else f"Uaftalt gebyr/tillæg: {ac.reason}"
                        ),
                        detail=(
                            f"Le fournisseur a facturé {_fmt_num(ac.amount, active_lang)} {curr_label} HT (« {ac.reason} »), "
                            "non prévus au contrat-cadre."
                            if is_fr
                            else (
                                f"Leverandøren har pålagt {_fmt_num(ac.amount, active_lang)} {curr_label} ekskl. moms ('{ac.reason}'), "
                                "som ikke er godkendt i rabataftalen."
                            )
                        ),
                        financial_impact_dkk=ac.amount,
                    )
                )
        else:
            parsed_allowances_sum += ac.amount

        if ac.vat_pct is not None and abs(ac.vat_pct - base_expected_vat_pct) > Decimal("0.01"):
            charge_sign = Decimal("1") if ac.is_charge else Decimal("-1")
            vat_delta = _q2(
                charge_sign * ac.amount * ((ac.vat_pct - base_expected_vat_pct) / Decimal("100"))
            )
            findings.append(
                AuditFinding(
                    code="CHARGE_VAT_MISMATCH",
                    severity="critical",
                    title=(
                        f"Taux de TVA erroné sur frais/remise (« {ac.reason} »)"
                        if is_fr
                        else f"Forkert momssats på tillæg/fradrag ('{ac.reason}')"
                    ),
                    detail=(
                        f"Frais/remise « {ac.reason} » ({_fmt_num(ac.amount, active_lang)} {curr_label}) porte une TVA de "
                        f"{_fmt_num(ac.vat_pct, active_lang, 0)} % au lieu de {_fmt_num(base_expected_vat_pct, active_lang, 0)} % "
                        f"(écart {_fmt_num(vat_delta, active_lang, signed=True)} {curr_label})."
                        if is_fr
                        else (
                            f"Tillæg/fradrag '{ac.reason}' ({_fmt_num(ac.amount, active_lang)} {curr_label}) har {_fmt_num(ac.vat_pct, active_lang, 0)} % moms, "
                            f"men forventet {_fmt_num(base_expected_vat_pct, active_lang, 0)} % {vat_label_da} (difference {_fmt_num(vat_delta, active_lang, signed=True)} {curr_label})."
                        )
                    ),
                    financial_impact_dkk=vat_delta,
                )
            )

    if parsed.charge_total_header > Decimal("0.00") and abs(parsed.charge_total_header - parsed_charges_sum) > Decimal("0.05"):
        diff_charge = _q2(parsed.charge_total_header - parsed_charges_sum)
        if not agreement.allow_unagreed_charges and diff_charge > Decimal("0.00"):
            unagreed_charges_total += diff_charge
        findings.append(
            AuditFinding(
                code=(
                    "UNAGREED_CHARGE"
                    if (not agreement.allow_unagreed_charges and parsed_charges_sum == Decimal("0.00"))
                    else "HEADER_CHARGE_MISMATCH"
                ),
                severity="critical",
                title=(
                    "Écart entre le total des frais en-tête et le détail"
                    if is_fr
                    else "Afvigelse mellem fakturahovedets tillæg og gebyrlinjer"
                ),
                detail=(
                    f"ChargeTotalAmount indique {_fmt_num(parsed.charge_total_header, active_lang)} {curr_label}, "
                    f"alors que les frais détaillés totalisent {_fmt_num(parsed_charges_sum, active_lang)} {curr_label}."
                    if is_fr
                    else (
                        f"ChargeTotalAmount angiver {_fmt_num(parsed.charge_total_header, active_lang)} {curr_label}, men specificerede "
                        f"AllowanceCharge-tillæg summerer til {_fmt_num(parsed_charges_sum, active_lang)} {curr_label}."
                    )
                ),
                financial_impact_dkk=diff_charge,
            )
        )

    line_overcharge_total = Decimal("0.00")
    sum_line_extensions = Decimal("0.00")
    expected_vat_total = Decimal("0.00")

    for ln in parsed.lines:
        line_id = ln.line_id
        sku = ln.sku
        description = ln.description
        quantity = ln.quantity
        unit = ln.unit
        invoiced_unit_price = ln.invoiced_unit_price
        invoiced_line_total = ln.invoiced_line_total
        invoiced_vat_pct = ln.invoiced_vat_pct
        sum_line_extensions += invoiced_line_total

        line_notes: list[str] = []
        line_status: str = "ok"
        line_overcharge = Decimal("0.00")

        # 0. Line-level AllowanceCharge (UBL AllowanceCharge / CII SpecifiedTradeAllowanceCharge)
        line_allowance_sum = Decimal("0.00")
        line_charge_sum = Decimal("0.00")
        for line_ac in ln.allowances_charges:
            if line_ac.is_charge:
                line_charge_sum += line_ac.amount
                if not agreement.allow_unagreed_charges:
                    unagreed_charges_total += line_ac.amount
                    line_status = "discrepancy"
                    msg = (
                        f"Surcharge ligne non contractuelle (« {line_ac.reason} ») : +{_fmt_num(line_ac.amount, active_lang)} {curr_label} HT."
                        if is_fr
                        else f"Uaftalt linjetillæg ('{line_ac.reason}'): +{_fmt_num(line_ac.amount, active_lang)} {curr_label} ekskl. moms."
                    )
                    line_notes.append(msg)
                    findings.append(
                        AuditFinding(
                            code="UNAGREED_LINE_CHARGE",
                            severity="critical",
                            line_id=line_id,
                            sku=sku,
                            title=(
                                f"Surcharge ligne non contractuelle sur ligne {line_id} ({sku}) : {line_ac.reason}"
                                if is_fr
                                else f"Uaftalt linjetillæg på linje {line_id} ({sku}): {line_ac.reason}"
                            ),
                            detail=msg,
                            financial_impact_dkk=line_ac.amount,
                        )
                    )
            else:
                line_allowance_sum += line_ac.amount
                line_notes.append(
                    f"Remise ligne (« {line_ac.reason} ») : -{_fmt_num(line_ac.amount, active_lang)} {curr_label} déduite du net."
                    if is_fr
                    else f"Linjerabat ('{line_ac.reason}'): -{_fmt_num(line_ac.amount, active_lang)} {curr_label} indregnet i nettobeløb."
                )

        # 1. Line arithmetic: (qty * unit_price) + line_charges - line_allowances == LineTotalAmount
        calc_line_total = _q2(quantity * invoiced_unit_price + line_charge_sum - line_allowance_sum)
        if abs(calc_line_total - invoiced_line_total) > Decimal("0.05"):
            line_status = "discrepancy"
            adj_hint = ""
            if line_allowance_sum > 0 or line_charge_sum > 0:
                if is_fr:
                    adj_hint = (
                        f" (+ {_fmt_num(line_charge_sum, active_lang)} frais - {_fmt_num(line_allowance_sum, active_lang)} remise)"
                    )
                else:
                    adj_hint = (
                        f" (+ {_fmt_num(line_charge_sum, active_lang)} tillæg - {_fmt_num(line_allowance_sum, active_lang)} rabat)"
                    )
            msg = (
                f"Total ligne {_fmt_num(invoiced_line_total, active_lang)} {curr_label} ne correspond pas à "
                f"{quantity} × {_fmt_num(invoiced_unit_price, active_lang)}{adj_hint} = {_fmt_num(calc_line_total, active_lang)} {curr_label}."
                if is_fr
                else (
                    f"Linjesum {_fmt_num(invoiced_line_total, active_lang)} {curr_label} matcher ikke "
                    f"{quantity} × {_fmt_num(invoiced_unit_price, active_lang)}{adj_hint} = {_fmt_num(calc_line_total, active_lang)} {curr_label}."
                )
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_MATH_ERROR",
                    severity="critical",
                    line_id=line_id,
                    sku=sku,
                    title=(
                        f"Erreur de calcul sur ligne {line_id} ({sku})"
                        if is_fr
                        else f"Regnefejl på linje {line_id} ({sku})"
                    ),
                    detail=msg,
                    financial_impact_dkk=_q2(invoiced_line_total - calc_line_total),
                )
            )

        effective_unit_price = invoiced_unit_price
        if line_allowance_sum > Decimal("0.00") and quantity > Decimal("0"):
            effective_unit_price = _q2((quantity * invoiced_unit_price - line_allowance_sum) / quantity)

        # 2. Match against contracted agreement
        agreed = agreement_by_sku.get(sku.upper())
        expected_vat_pct = (
            agreed.expected_vat_pct
            if (agreed is not None and currency_matches)
            else base_expected_vat_pct
        )
        expected_vat_total += invoiced_line_total * (expected_vat_pct / Decimal("100"))

        agreed_net_price: Decimal | None = None
        list_price: Decimal | None = None
        agreed_discount: Decimal | None = None
        effective_discount: Decimal | None = None
        expected_line_total: Decimal | None = None

        if agreed is None:
            if line_status == "ok":
                line_status = "warning"
            msg = (
                f"La référence {sku} ne figure pas dans le contrat-cadre actif — validation manuelle requise."
                if is_fr
                else f"Varenummer {sku} findes ikke i den aktive rabataftale — kræver manuel prisgodkendelse."
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="SKU_NOT_IN_AGREEMENT",
                    severity="warning",
                    line_id=line_id,
                    sku=sku,
                    title=(
                        f"Référence hors contrat sur ligne {line_id} : {sku}"
                        if is_fr
                        else f"Ukendt varenummer på linje {line_id}: {sku}"
                    ),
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
                if (-unit_diff) > agreement.price_tolerance_dkk or (unit_diff < 0 and pct_diff > agreement.price_tolerance_pct):
                    line_overcharge = _q2((-unit_diff) * quantity)
                    line_overcharge_total += line_overcharge
                    line_status = "discrepancy"
                    msg = (
                        f"Avoir insuffisant : crédité {_fmt_num(effective_unit_price, active_lang)} {curr_label}/{unit} "
                        f"contre tarif net contractuel {_fmt_num(agreed_net_price, active_lang)} {curr_label}. "
                        f"Manque à créditer : {_fmt_num(line_overcharge, active_lang)} {curr_label} HT."
                        if is_fr
                        else (
                            f"For lav kreditering: krediteret {_fmt_num(effective_unit_price, active_lang)} {curr_label}/{unit} mod aftalt "
                            f"nettopris {_fmt_num(agreed_net_price, active_lang)} {curr_label}. "
                            f"Manglende kreditering: {_fmt_num(line_overcharge, active_lang)} {curr_label} ekskl. moms."
                        )
                    )
                    line_notes.append(msg)
                    findings.append(
                        AuditFinding(
                            code="CREDIT_UNDERPAY",
                            severity="critical",
                            line_id=line_id,
                            sku=sku,
                            title=(
                                f"Avoir insuffisant sur ligne {line_id} ({sku}) : -{_fmt_num(line_overcharge, active_lang)} {curr_label}"
                                if is_fr
                                else f"For lav kreditering på linje {line_id} ({sku}): -{_fmt_num(line_overcharge, active_lang)} {curr_label}"
                            ),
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
                            f" (remise effective {_fmt_num(effective_discount, active_lang, 1)} % vs {_fmt_num(agreed_discount, active_lang, 1)} % contractuels)"
                            if is_fr
                            else f" (effektiv rabat {_fmt_num(effective_discount, active_lang, 1)} % mod aftalte {_fmt_num(agreed_discount, active_lang, 1)} %)"
                        )
                    msg = (
                        f"Surfacturation : facturé {_fmt_num(effective_unit_price, active_lang)} {curr_label}/{unit} "
                        f"contre tarif net contractuel {_fmt_num(agreed_net_price, active_lang)} {curr_label}{discount_hint}. "
                        f"Surcoût : +{_fmt_num(line_overcharge, active_lang)} {curr_label} HT."
                        if is_fr
                        else (
                            f"Overfakturering: faktureret {_fmt_num(effective_unit_price, active_lang)} {curr_label}/{unit} mod aftalt "
                            f"nettopris {_fmt_num(agreed_net_price, active_lang)} {curr_label}{discount_hint}. "
                            f"Merpris: +{_fmt_num(line_overcharge, active_lang)} {curr_label} ekskl. moms."
                        )
                    )
                    line_notes.append(msg)
                    findings.append(
                        AuditFinding(
                            code="PRICE_OVERCHARGE",
                            severity="critical",
                            line_id=line_id,
                            sku=sku,
                            title=(
                                f"Surfacturation sur ligne {line_id} ({sku}) : +{_fmt_num(line_overcharge, active_lang)} {curr_label}"
                                if is_fr
                                else f"Overfakturering på linje {line_id} ({sku}): +{_fmt_num(line_overcharge, active_lang)} {curr_label}"
                            ),
                            detail=msg,
                            financial_impact_dkk=line_overcharge,
                        )
                    )
                elif unit_diff < -agreement.price_tolerance_dkk:
                    line_notes.append(
                        f"Inférieur au tarif contractuel ({_fmt_num(effective_unit_price, active_lang)} {curr_label} vs {_fmt_num(agreed_net_price, active_lang)} {curr_label})."
                        if is_fr
                        else f"Under aftalepris ({_fmt_num(effective_unit_price, active_lang)} {curr_label} mod aftalt {_fmt_num(agreed_net_price, active_lang)} {curr_label})."
                    )

        # 3. Line-level VAT/TVA verification
        if invoiced_vat_pct is None:
            if line_status == "ok":
                line_status = "warning"
            msg = (
                f"La ligne {line_id} ({sku}) ne précise pas de taux de TVA dans le XML."
                if is_fr
                else f"Linje {line_id} ({sku}) mangler eksplicit momssats i XML."
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_VAT_MISSING",
                    severity="warning",
                    line_id=line_id,
                    sku=sku,
                    title=(
                        f"Taux de TVA manquant sur ligne {line_id}"
                        if is_fr
                        else f"Manglende momssats på linje {line_id}"
                    ),
                    detail=msg,
                )
            )
        elif abs(invoiced_vat_pct - expected_vat_pct) > Decimal("0.01"):
            line_status = "discrepancy"
            vat_delta = _q2(invoiced_line_total * ((invoiced_vat_pct - expected_vat_pct) / Decimal("100")))
            msg = (
                f"Écart de TVA sur ligne {line_id} : facturé {_fmt_num(invoiced_vat_pct, active_lang, 0)} % TVA, "
                f"attendu {_fmt_num(expected_vat_pct, active_lang, 0)} % TVA (écart {_fmt_num(vat_delta, active_lang, signed=True)} {curr_label})."
                if is_fr
                else (
                    f"Momsafvigelse på linje {line_id}: faktureret {_fmt_num(invoiced_vat_pct, active_lang, 0)} % moms, "
                    f"men forventet {_fmt_num(expected_vat_pct, active_lang, 0)} % {vat_label_da} (difference {_fmt_num(vat_delta, active_lang, signed=True)} {curr_label})."
                )
            )
            line_notes.append(msg)
            findings.append(
                AuditFinding(
                    code="LINE_VAT_MISMATCH",
                    severity="critical",
                    line_id=line_id,
                    sku=sku,
                    title=(
                        f"Taux de TVA erroné sur ligne {line_id} ({_fmt_num(invoiced_vat_pct, active_lang, 0)} % vs {_fmt_num(expected_vat_pct, active_lang, 0)} %)"
                        if is_fr
                        else f"Forkert momssats på linje {line_id} ({_fmt_num(invoiced_vat_pct, active_lang, 0)} % vs. {_fmt_num(expected_vat_pct, active_lang, 0)} %)"
                    ),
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

    # Add VAT on document-level charges/allowances
    net_doc_charges = parsed_charges_sum - parsed_allowances_sum
    expected_vat_total = _q2(expected_vat_total + net_doc_charges * (base_expected_vat_pct / Decimal("100")))

    # 4. Header-level integrity checks
    if abs(sum_line_extensions - parsed.line_ext_header) > Decimal("0.05"):
        findings.append(
            AuditFinding(
                code="HEADER_LINE_SUM_MISMATCH",
                severity="critical",
                title=(
                    "Écart entre la somme des lignes et l'en-tête"
                    if is_fr
                    else "Afvigelse mellem varelinjer og fakturahoved"
                ),
                detail=(
                    f"La somme des lignes ({_fmt_num(sum_line_extensions, active_lang)} {curr_label}) diffère du "
                    f"total lignes en-tête ({_fmt_num(parsed.line_ext_header, active_lang)} {curr_label})."
                    if is_fr
                    else (
                        f"Sum af linjer ({_fmt_num(sum_line_extensions, active_lang)} {curr_label}) stemmer ikke med "
                        f"LineExtensionAmount ({_fmt_num(parsed.line_ext_header, active_lang)} {curr_label})."
                    )
                ),
                financial_impact_dkk=_q2(parsed.line_ext_header - sum_line_extensions),
            )
        )

    expected_tax_excl = _q2(sum_line_extensions + parsed_charges_sum - parsed_allowances_sum)
    if abs(expected_tax_excl - parsed.tax_excl_header) > Decimal("0.05"):
        findings.append(
            AuditFinding(
                code="HEADER_TAX_EXCL_MISMATCH",
                severity="critical",
                title=(
                    "Écart sur le montant hors taxes"
                    if is_fr
                    else "Afvigelse i beløb ekskl. moms"
                ),
                detail=(
                    f"La base HT calculée est {_fmt_num(expected_tax_excl, active_lang)} {curr_label}, "
                    f"mais le document indique {_fmt_num(parsed.tax_excl_header, active_lang)} {curr_label}."
                    if is_fr
                    else (
                        f"Beregnet grundlag ekskl. moms er {_fmt_num(expected_tax_excl, active_lang)} {curr_label}, "
                        f"men faktura angiver {_fmt_num(parsed.tax_excl_header, active_lang)} {curr_label}."
                    )
                ),
                financial_impact_dkk=_q2(parsed.tax_excl_header - expected_tax_excl),
            )
        )

    vat_discrepancy = _q2(parsed.invoiced_vat_total - expected_vat_total)
    if abs(vat_discrepancy) > Decimal("0.10"):
        findings.append(
            AuditFinding(
                code="HEADER_VAT_MISMATCH",
                severity="critical",
                title=(
                    f"Écart global de TVA : {_fmt_num(vat_discrepancy, active_lang, signed=True)} {curr_label}"
                    if is_fr
                    else f"Samlet momsafvigelse: {_fmt_num(vat_discrepancy, active_lang, signed=True)} {curr_label}"
                ),
                detail=(
                    f"La TVA totale facturée ({_fmt_num(parsed.invoiced_vat_total, active_lang)} {curr_label}) diffère de la TVA attendue "
                    f"à {_fmt_num(base_expected_vat_pct, active_lang, 0)} % ({_fmt_num(expected_vat_total, active_lang)} {curr_label})."
                    if is_fr
                    else (
                        f"Fakturaens samlede moms ({_fmt_num(parsed.invoiced_vat_total, active_lang)} {curr_label}) afviger fra forventet "
                        f"{_fmt_num(base_expected_vat_pct, active_lang, 0)} % {vat_label_da} ({_fmt_num(expected_vat_total, active_lang)} {curr_label})."
                    )
                ),
                financial_impact_dkk=vat_discrepancy,
            )
        )

    expected_grand_total = _q2(parsed.tax_excl_header + parsed.invoiced_vat_total)
    if abs(expected_grand_total - parsed.grand_total_header) > Decimal("0.05"):
        findings.append(
            AuditFinding(
                code="HEADER_PAYABLE_MISMATCH",
                severity="critical",
                title=(
                    "Écart sur le montant total TTC"
                    if is_fr
                    else "Totalbeløb til betaling stemmer ikke"
                ),
                detail=(
                    f"HT ({_fmt_num(parsed.tax_excl_header, active_lang)}) + TVA ({_fmt_num(parsed.invoiced_vat_total, active_lang)}) = "
                    f"{_fmt_num(expected_grand_total, active_lang)} {curr_label}, mais le total TTC indiqué est {_fmt_num(parsed.grand_total_header, active_lang)} {curr_label}."
                    if is_fr
                    else (
                        f"Ekskl. moms ({_fmt_num(parsed.tax_excl_header, active_lang)}) + moms ({_fmt_num(parsed.invoiced_vat_total, active_lang)}) = "
                        f"{_fmt_num(expected_grand_total, active_lang)} {curr_label}, men PayableAmount er {_fmt_num(parsed.grand_total_header, active_lang)} {curr_label}."
                    )
                ),
                financial_impact_dkk=_q2(parsed.grand_total_header - expected_grand_total),
            )
        )

    total_overcharge_excl = _q2(line_overcharge_total + unagreed_charges_total)
    total_overcharge_incl = _q2(
        total_overcharge_excl * (Decimal("1") + (base_expected_vat_pct / Decimal("100")))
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
        status_label_fr = (
            "Écart sur avoir — suspendre le lettrage"
            if is_credit_note
            else "Écart détecté — bloquer le règlement"
        )
        recommended_action_fr = (
            "Bloquer l'avoir en attente de validation et demander au fournisseur un avoir rectificatif avant lettrage."
            if is_credit_note
            else "Bloquer la pièce dans le brouillard comptable et transmettre le courriel de réclamation fournisseur pour obtenir un avoir avant paiement."
        )
    elif warning_count > 0:
        status = "review_required"
        status_label_da = "Kræver hurtig gennemgang"
        recommended_action_da = (
            "Ingen pris- eller momsfejl på kendte varer, men én eller flere linjer kræver manuel kontrol."
        )
        status_label_fr = "Vérification rapide requise"
        recommended_action_fr = (
            "Aucun écart de prix ou de TVA sur les références connues, mais une ou plusieurs lignes nécessitent une validation manuelle."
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
        status_label_fr = (
            "Avoir conforme — prêt pour écriture ERP"
            if is_credit_note
            else "Conforme — prêt pour écriture ERP"
        )
        recommended_action_fr = (
            "L'avoir correspond à 100 % aux tarifs contractuels, remises et taux de TVA. Prêt pour comptabilisation."
            if is_credit_note
            else "Toutes les lignes, remises et taux de TVA correspondent à 100 % au contrat-cadre. Prêt pour export ERP."
        )

    invoice_meta = InvoiceMetadata(
        document_type=parsed.document_type,
        standard=parsed.standard,
        source_filename=source_filename,
        invoice_number=parsed.invoice_number,
        billing_reference=parsed.billing_reference,
        issue_date=parsed.issue_date,
        due_date=parsed.due_date,
        order_reference=parsed.order_reference,
        currency=currency,
        supplier_name=parsed.supplier_name,
        supplier_cvr=parsed.supplier_cvr,
        customer_name=parsed.customer_name,
        customer_cvr=parsed.customer_cvr,
        line_extension_total_dkk=parsed.line_ext_header,
        charge_total_dkk=parsed.charge_total_header if parsed.charge_total_header > 0 else _q2(parsed_charges_sum),
        allowance_total_dkk=parsed.allowance_total_header if parsed.allowance_total_header > 0 else _q2(parsed_allowances_sum),
        tax_exclusive_total_dkk=parsed.tax_excl_header,
        invoiced_vat_total_dkk=parsed.invoiced_vat_total,
        expected_vat_total_dkk=expected_vat_total,
        payable_total_dkk=parsed.payable_header,
    )

    summary = AuditSummary(
        status=status,
        status_label_da=status_label_da,
        status_label_fr=status_label_fr,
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
        recommended_action_fr=recommended_action_fr,
    )

    economic_draft = build_economic_draft(
        invoice=invoice_meta,
        summary=summary,
        lines=audited_lines,
        agreement=agreement,
        findings=findings,
        journal_number=economic_journal_number,
    )
    uniconta_draft = build_uniconta_draft(
        invoice=invoice_meta,
        summary=summary,
        lines=audited_lines,
        agreement=agreement,
        findings=findings,
        journal_number=economic_journal_number,
    )
    bc_ekomplet_draft = build_bc_ekomplet_draft(
        invoice=invoice_meta,
        summary=summary,
        lines=audited_lines,
        agreement=agreement,
        findings=findings,
    )
    n8n_payload = build_n8n_webhook_payload(
        invoice=invoice_meta,
        summary=summary,
        findings=findings,
        economic_draft=economic_draft,
    )
    dispute_msg_da = build_supplier_dispute_message(
        invoice=invoice_meta,
        summary=summary,
        lines=audited_lines,
        charges=charges,
        findings=findings,
    )
    dispute_msg_fr = build_supplier_dispute_message_fr(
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
        uniconta_draft=uniconta_draft,
        bc_ekomplet_draft=bc_ekomplet_draft,
        n8n_webhook_payload=n8n_payload,
        supplier_dispute_message_da=dispute_msg_da,
        supplier_dispute_message_fr=dispute_msg_fr,
    )
