from __future__ import annotations

import io
import re
import sqlite3
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.db import FRENCH_AGREEMENT_ID, find_agreement_item, get_connection
from app.main import app
from app.samples import (
    SAMPLE_FACTURX_FR,
    SAMPLE_OIOUBL_CLEAN,
    SAMPLE_OIOUBL_OVERCHARGE,
    SAMPLE_PEPPOL_CREDIT_NOTE,
    SAMPLE_PEPPOL_VAT_MISMATCH,
)

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "faktura-auditor"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" in res.headers


def test_index_contains_required_danish_demo_banner():
    res = client.get("/")
    assert res.status_code == 200
    assert "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek" in res.text
    assert 'lang="da"' in res.text


def test_samples_endpoint_returns_five_samples_and_agreement():
    res = client.get("/api/samples")
    assert res.status_code == 200
    data = res.json()
    assert data["lang"] == "da"
    assert len(data["samples"]) == 5
    assert len(data["agreement"]["items"]) == 9
    assert FRENCH_AGREEMENT_ID in data["agreements"]
    assert any(s["id"] == "facturx-fr-pa-audit" for s in data["samples"])


def test_samples_endpoint_lang_fr_returns_french_agreement_and_labels():
    res = client.get("/api/samples?lang=fr")
    assert res.status_code == 200
    data = res.json()
    assert data["lang"] == "fr"
    assert data["default_sample_id"] == "facturx-fr-pa-audit"
    assert data["agreement"]["agreement_id"] == FRENCH_AGREEMENT_ID
    assert data["agreement"]["currency"] == "EUR"
    assert Decimal(data["agreement"]["expected_vat_pct"]) == Decimal("20.0")
    assert len(data["agreement"]["items"]) == 4
    for sample in data["samples"]:
        assert sample.get("label_fr")
        assert sample.get("badge_fr")
        assert sample.get("description_fr")


def test_audit_oioubl_overcharge_detects_exact_overcharges_and_unagreed_fee():
    res = client.post("/api/audit", json={"xml_content": SAMPLE_OIOUBL_OVERCHARGE})
    assert res.status_code == 200
    data = res.json()

    assert data["invoice"]["standard"] == "OIOUBL 2.02"
    assert data["invoice"]["invoice_number"] == "FAK-2027-4812"
    assert data["summary"]["status"] == "discrepancy_found"
    # Line 1 overcharge: (775 - 600) * 4 = 700.00
    # Line 3 overcharge: (2190 - 1888) * 2 = 604.00
    # Unagreed charge: 145.00 -> total excl VAT = 1449.00, incl VAT = 1811.25
    assert Decimal(data["summary"]["line_overcharge_dkk"]) == Decimal("1304.00")
    assert Decimal(data["summary"]["unagreed_charges_dkk"]) == Decimal("145.00")
    assert Decimal(data["summary"]["total_overcharge_excl_vat_dkk"]) == Decimal("1449.00")
    assert Decimal(data["summary"]["total_overcharge_incl_vat_dkk"]) == Decimal("1811.25")
    assert data["economic_draft"]["voucherStatus"] == "hold_for_review"
    assert data["n8n_webhook_payload"]["routingAction"] == "route_to_approval_and_dispute"
    assert data["supplier_dispute_message_da"] is not None
    assert "FAK-2027-4812" in data["supplier_dispute_message_da"]


def test_audit_peppol_vat_mismatch_detects_vat_overcharge_and_unknown_sku():
    res = client.post("/api/audit", json={"xml_content": SAMPLE_PEPPOL_VAT_MISMATCH})
    assert res.status_code == 200
    data = res.json()

    assert data["invoice"]["standard"] == "Peppol BIS 3.0"
    assert data["summary"]["status"] == "discrepancy_found"
    finding_codes = {f["code"] for f in data["findings"]}
    assert "PRICE_OVERCHARGE" in finding_codes
    assert "LINE_VAT_MISMATCH" in finding_codes
    assert "HEADER_VAT_MISMATCH" in finding_codes
    assert "SKU_NOT_IN_AGREEMENT" in finding_codes
    assert Decimal(data["summary"]["vat_discrepancy_dkk"]) == Decimal("-352.00")
    assert Decimal(data["summary"]["line_overcharge_dkk"]) == Decimal("244.50")


def test_audit_clean_invoice_approved_for_economic_draft():
    res = client.post("/api/audit", json={"xml_content": SAMPLE_OIOUBL_CLEAN})
    assert res.status_code == 200
    data = res.json()

    assert data["summary"]["status"] == "approved"
    assert data["summary"]["critical_count"] == 0
    assert data["summary"]["warning_count"] == 0
    assert Decimal(data["summary"]["total_overcharge_excl_vat_dkk"]) == Decimal("0.00")
    assert data["economic_draft"]["voucherStatus"] == "ready_for_booking"
    assert data["economic_draft"]["bookingBlocked"] is False
    assert data["n8n_webhook_payload"]["routingAction"] == "auto_create_economic_draft"
    assert data["supplier_dispute_message_da"] is None


def test_upload_endpoint_handles_xml_file():
    res = client.post(
        "/api/audit/upload",
        files={"file": ("faktura.xml", SAMPLE_OIOUBL_CLEAN.encode("utf-8"), "application/xml")},
    )
    assert res.status_code == 200
    assert res.json()["summary"]["status"] == "approved"


def test_rejects_xxe_payload_safely():
    xxe = """<?xml version="1.0" encoding="UTF-8"?>
    <!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]>
    <Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2">
      <ID>&xxe;</ID>
    </Invoice>"""
    res = client.post("/api/audit", json={"xml_content": xxe})
    assert res.status_code == 422


def test_rejects_non_invoice_xml():
    res = client.post("/api/audit", json={"xml_content": "<Order><ID>123</ID></Order>"})
    assert res.status_code == 422


def test_head_requests_and_static_meta_routes():
    assert client.head("/").status_code == 200
    assert client.head("/health").status_code == 200
    assert client.get("/favicon.svg").status_code == 200
    assert client.get("/favicon.ico").status_code == 200
    assert client.get("/robots.txt").status_code == 200


def test_rejects_nan_infinity_and_huge_exponents_with_422():
    for bad in ("NaN", "Infinity", "-Infinity", "1e99999999"):
        xml = SAMPLE_OIOUBL_CLEAN.replace("<cbc:TaxAmount currencyID=\"DKK\">912.75</cbc:TaxAmount>", f"<cbc:TaxAmount currencyID=\"DKK\">{bad}</cbc:TaxAmount>")
        res = client.post("/api/audit", json={"xml_content": xml})
        assert res.status_code == 422, f"Expected 422 for {bad}, got {res.status_code}"


def test_rejects_zero_or_negative_base_quantity():
    for bad_bq in ("0", "-2"):
        xml = SAMPLE_OIOUBL_CLEAN.replace(
            "<cbc:PriceAmount currencyID=\"DKK\">600.00</cbc:PriceAmount>",
            f"<cbc:PriceAmount currencyID=\"DKK\">600.00</cbc:PriceAmount><cbc:BaseQuantity unitCode=\"RL\">{bad_bq}</cbc:BaseQuantity>",
            1,
        )
        res = client.post("/api/audit", json={"xml_content": xml})
        assert res.status_code == 422


def test_upload_validates_journal_number_bounds():
    res = client.post(
        "/api/audit/upload",
        files={"file": ("faktura.xml", SAMPLE_OIOUBL_CLEAN.encode("utf-8"), "application/xml")},
        data={"economic_journal_number": "-5"},
    )
    assert res.status_code == 422


def test_document_allowance_keeps_economic_draft_balanced():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
             xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
             xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
      <cbc:CustomizationID>OIOUBL-2.02</cbc:CustomizationID>
      <cbc:ID>FAK-ALLOW-1</cbc:ID>
      <cbc:IssueDate>2027-01-05</cbc:IssueDate>
      <cbc:DocumentCurrencyCode>DKK</cbc:DocumentCurrencyCode>
      <cac:AccountingSupplierParty><cac:Party><cac:PartyName><cbc:Name>Test Grossist</cbc:Name></cac:PartyName></cac:Party></cac:AccountingSupplierParty>
      <cac:AccountingCustomerParty><cac:Party><cac:PartyName><cbc:Name>Test Kunde</cbc:Name></cac:PartyName></cac:Party></cac:AccountingCustomerParty>
      <cac:AllowanceCharge>
        <cbc:ChargeIndicator>false</cbc:ChargeIndicator>
        <cbc:AllowanceChargeReason>Kontantrabat</cbc:AllowanceChargeReason>
        <cbc:Amount currencyID="DKK">50.00</cbc:Amount>
        <cac:TaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>25</cbc:Percent></cac:TaxCategory>
      </cac:AllowanceCharge>
      <cac:TaxTotal><cbc:TaxAmount currencyID="DKK">137.50</cbc:TaxAmount></cac:TaxTotal>
      <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="DKK">600.00</cbc:LineExtensionAmount>
        <cbc:TaxExclusiveAmount currencyID="DKK">550.00</cbc:TaxExclusiveAmount>
        <cbc:AllowanceTotalAmount currencyID="DKK">50.00</cbc:AllowanceTotalAmount>
        <cbc:PayableAmount currencyID="DKK">687.50</cbc:PayableAmount>
      </cac:LegalMonetaryTotal>
      <cac:InvoiceLine>
        <cbc:ID>1</cbc:ID>
        <cbc:InvoicedQuantity unitCode="RL">1</cbc:InvoicedQuantity>
        <cbc:LineExtensionAmount currencyID="DKK">600.00</cbc:LineExtensionAmount>
        <cac:Item>
          <cbc:Name>PEX</cbc:Name>
          <cac:SellersItemIdentification><cbc:ID>VVS-402190</cbc:ID></cac:SellersItemIdentification>
          <cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>25</cbc:Percent></cac:ClassifiedTaxCategory>
        </cac:Item>
        <cac:Price><cbc:PriceAmount currencyID="DKK">600.00</cbc:PriceAmount></cac:Price>
      </cac:InvoiceLine>
    </Invoice>"""
    res = client.post("/api/audit", json={"xml_content": xml})
    assert res.status_code == 200
    data = res.json()
    assert data["summary"]["status"] == "approved"
    vouchers_sum = sum(Decimal(str(v["amount"])) for v in data["economic_draft"]["entries"]["financeVouchers"])
    vat_amt = Decimal(str(data["economic_draft"]["invoiceReference"]["vatAmount"]))
    supplier_amt = Decimal(str(data["economic_draft"]["entries"]["supplierInvoices"][0]["amount"]))
    assert vouchers_sum + vat_amt + supplier_amt == Decimal("0.00")


def test_dispute_message_formats_danish_numbers_and_deduplicates_vat():
    res = client.post("/api/audit", json={"xml_content": SAMPLE_PEPPOL_VAT_MISMATCH})
    assert res.status_code == 200
    msg = res.json()["supplier_dispute_message_da"]
    assert "244,50 kr." in msg
    assert "-352,00 kr." in msg
    # Should not repeat the exact same VAT line twice
    assert msg.count("- Moms:") == 1
    assert "før betalingen frigives" in msg


def test_dispute_message_respects_allow_unagreed_charges_and_el_account_fallback():
    from app.samples import get_default_agreement

    agreement = get_default_agreement().model_dump(mode="json")
    agreement["allow_unagreed_charges"] = True
    res = client.post("/api/audit", json={"xml_content": SAMPLE_OIOUBL_OVERCHARGE, "agreement": agreement})
    assert res.status_code == 200
    msg = res.json()["supplier_dispute_message_da"]
    assert "Tillæg/gebyr:" not in msg
    assert "1.304,00 kr." in msg

    # Unknown EL SKU in Peppol sample should map to 1320 (El), not 1310 (VVS)
    res_el = client.post("/api/audit", json={"xml_content": SAMPLE_PEPPOL_VAT_MISMATCH})
    accts = {v["account"]["accountNumber"] for v in res_el.json()["economic_draft"]["entries"]["financeVouchers"]}
    assert 1310 not in accts
    assert 1320 in accts


def test_sql_parameterized_agreement_lookup_and_injection_safety():
    item = find_agreement_item("VVS-402190")
    assert item is not None
    assert item.sku == "VVS-402190"
    assert item.net_price_dkk == Decimal("600.00")
    assert item.list_price_dkk == Decimal("1250.00")
    assert item.discount_pct == Decimal("52.0")
    assert item.economic_account == 1310
    assert find_agreement_item("' OR 1=1 --") is None


def test_sql_agreement_database_is_read_only():
    conn = get_connection()
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute("DELETE FROM agreement_items WHERE sku = 'VVS-402190'")
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute(
            "INSERT INTO agreements (agreement_id, name, supplier_group, currency, expected_vat_pct, "
            "price_tolerance_dkk, price_tolerance_pct, allow_unagreed_charges) "
            "VALUES ('FAKE', 'Fake', 'Fake', 'DKK', '25.0', '0.50', '0.5', 0)"
        )


def test_sql_expression_index_used_in_query_plan():
    conn = get_connection()
    plan = " | ".join(
        row[3]
        for row in conn.execute(
            """
            EXPLAIN QUERY PLAN
            SELECT i.sku, i.name, i.net_price_dkk
            FROM agreements a
            JOIN agreement_items i ON i.agreement_id = a.agreement_id
            WHERE a.agreement_id = ? AND upper(i.sku) = upper(?)
            """,
            ("AFT-2027-NORD-01", "VVS-402190"),
        ).fetchall()
    )
    assert "SEARCH" in plan
    assert "idx_agreement_items_upper_sku" in plan


def test_agreement_summary_endpoint():
    res = client.get("/api/agreement/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["database"] == "sqlite3 (read-only in-memory reference agreement)"
    assert data["agreement_id"] == "AFT-2027-NORD-01"
    groups = data["groups"]
    assert sum(g["sku_count"] for g in groups) == 9
    assert {g["economic_account"] for g in groups} == {1310, 1320}
    assert sum(g["sku_count"] for g in groups if g["economic_account"] == 1310) == 5
    assert sum(g["sku_count"] for g in groups if g["economic_account"] == 1320) == 4


def test_audit_peppol_creditnote_with_line_allowance_approved_and_balanced():
    res = client.post("/api/audit", json={"xml_content": SAMPLE_PEPPOL_CREDIT_NOTE})
    assert res.status_code == 200
    data = res.json()

    assert data["invoice"]["document_type"] == "CreditNote"
    assert data["invoice"]["standard"] == "Peppol BIS 3.0"
    assert data["invoice"]["invoice_number"] == "KRN-2027-0194"
    assert data["invoice"]["billing_reference"] == "FAK-2027-4812"
    assert data["summary"]["status"] == "approved"
    assert data["summary"]["critical_count"] == 0
    assert Decimal(data["lines"][0]["line_allowance_dkk"]) == Decimal("1300.00")
    assert Decimal(data["lines"][0]["invoiced_unit_price_dkk"]) == Decimal("600.00")

    # CreditNote double-entry signs must be reversed and balance cleanly to 0.00
    draft = data["economic_draft"]
    assert draft["invoiceReference"]["documentType"] == "CreditNote"
    assert draft["entries"]["supplierInvoices"][0]["entryType"] == "supplierCreditNote"
    assert Decimal(str(draft["entries"]["supplierInvoices"][0]["amount"])) == Decimal("1500.00")
    assert Decimal(str(draft["entries"]["financeVouchers"][0]["amount"])) == Decimal("-1200.00")
    assert Decimal(str(draft["invoiceReference"]["vatAmount"])) == Decimal("-300.00")
    vouchers_sum = sum(Decimal(str(v["amount"])) for v in draft["entries"]["financeVouchers"])
    vat_amt = Decimal(str(draft["invoiceReference"]["vatAmount"]))
    supplier_amt = Decimal(str(draft["entries"]["supplierInvoices"][0]["amount"]))
    assert vouchers_sum + vat_amt + supplier_amt == Decimal("0.00")


def test_audit_creditnote_detects_short_credit_discrepancy():
    short_cn = (
        SAMPLE_PEPPOL_CREDIT_NOTE
        .replace("<cbc:Amount currencyID=\"DKK\">1300.00</cbc:Amount>", "<cbc:Amount currencyID=\"DKK\">1500.00</cbc:Amount>")
        .replace("<cbc:LineExtensionAmount currencyID=\"DKK\">1200.00</cbc:LineExtensionAmount>", "<cbc:LineExtensionAmount currencyID=\"DKK\">1000.00</cbc:LineExtensionAmount>")
        .replace("<cbc:TaxableAmount currencyID=\"DKK\">1200.00</cbc:TaxableAmount>", "<cbc:TaxableAmount currencyID=\"DKK\">1000.00</cbc:TaxableAmount>")
        .replace("<cbc:TaxExclusiveAmount currencyID=\"DKK\">1200.00</cbc:TaxExclusiveAmount>", "<cbc:TaxExclusiveAmount currencyID=\"DKK\">1000.00</cbc:TaxExclusiveAmount>")
        .replace("<cbc:TaxAmount currencyID=\"DKK\">300.00</cbc:TaxAmount>", "<cbc:TaxAmount currencyID=\"DKK\">250.00</cbc:TaxAmount>")
        .replace("<cbc:TaxInclusiveAmount currencyID=\"DKK\">1500.00</cbc:TaxInclusiveAmount>", "<cbc:TaxInclusiveAmount currencyID=\"DKK\">1250.00</cbc:TaxInclusiveAmount>")
        .replace("<cbc:PayableAmount currencyID=\"DKK\">1500.00</cbc:PayableAmount>", "<cbc:PayableAmount currencyID=\"DKK\">1250.00</cbc:PayableAmount>")
    )
    res = client.post("/api/audit", json={"xml_content": short_cn})
    assert res.status_code == 200
    data = res.json()
    assert data["summary"]["status"] == "discrepancy_found"
    assert "CREDIT_UNDERPAY" in {f["code"] for f in data["findings"]}
    assert Decimal(data["summary"]["line_overcharge_dkk"]) == Decimal("200.00")


def test_audit_invoice_line_level_allowance_and_unagreed_line_charge():
    # 1. Invoice using list price (1250) + line-level 52% allowance (650) = 600 net -> Approved!
    xml_allow = """<?xml version="1.0" encoding="UTF-8"?>
    <Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
             xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
             xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
      <cbc:CustomizationID>OIOUBL-2.02</cbc:CustomizationID>
      <cbc:ID>FAK-LINE-ALLOW-1</cbc:ID>
      <cbc:IssueDate>2027-01-08</cbc:IssueDate>
      <cbc:DocumentCurrencyCode>DKK</cbc:DocumentCurrencyCode>
      <cac:AccountingSupplierParty><cac:Party><cac:PartyName><cbc:Name>Test Grossist</cbc:Name></cac:PartyName></cac:Party></cac:AccountingSupplierParty>
      <cac:AccountingCustomerParty><cac:Party><cac:PartyName><cbc:Name>Test Kunde</cbc:Name></cac:PartyName></cac:Party></cac:AccountingCustomerParty>
      <cac:TaxTotal><cbc:TaxAmount currencyID="DKK">150.00</cbc:TaxAmount></cac:TaxTotal>
      <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="DKK">600.00</cbc:LineExtensionAmount>
        <cbc:TaxExclusiveAmount currencyID="DKK">600.00</cbc:TaxExclusiveAmount>
        <cbc:PayableAmount currencyID="DKK">750.00</cbc:PayableAmount>
      </cac:LegalMonetaryTotal>
      <cac:InvoiceLine>
        <cbc:ID>1</cbc:ID>
        <cbc:InvoicedQuantity unitCode="RL">1</cbc:InvoicedQuantity>
        <cbc:LineExtensionAmount currencyID="DKK">600.00</cbc:LineExtensionAmount>
        <cac:AllowanceCharge>
          <cbc:ChargeIndicator>false</cbc:ChargeIndicator>
          <cbc:AllowanceChargeReason>Linjerabat 52 %</cbc:AllowanceChargeReason>
          <cbc:Amount currencyID="DKK">650.00</cbc:Amount>
        </cac:AllowanceCharge>
        <cac:Item>
          <cbc:Name>Uponor PEX</cbc:Name>
          <cac:SellersItemIdentification><cbc:ID>VVS-402190</cbc:ID></cac:SellersItemIdentification>
          <cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>25</cbc:Percent></cac:ClassifiedTaxCategory>
        </cac:Item>
        <cac:Price><cbc:PriceAmount currencyID="DKK">1250.00</cbc:PriceAmount></cac:Price>
      </cac:InvoiceLine>
    </Invoice>"""
    res_ok = client.post("/api/audit", json={"xml_content": xml_allow})
    assert res_ok.status_code == 200
    assert res_ok.json()["summary"]["status"] == "approved"
    assert Decimal(res_ok.json()["lines"][0]["line_allowance_dkk"]) == Decimal("650.00")

    # 2. Invoice with unagreed line-level surcharge (ChargeIndicator=true) -> UNAGREED_LINE_CHARGE!
    xml_charge = xml_allow.replace(
        "<cbc:TaxAmount currencyID=\"DKK\">150.00</cbc:TaxAmount>",
        "<cbc:TaxAmount currencyID=\"DKK\">172.50</cbc:TaxAmount>",
    ).replace(
        "<cbc:LineExtensionAmount currencyID=\"DKK\">600.00</cbc:LineExtensionAmount>",
        "<cbc:LineExtensionAmount currencyID=\"DKK\">690.00</cbc:LineExtensionAmount>",
    ).replace(
        "<cbc:TaxExclusiveAmount currencyID=\"DKK\">600.00</cbc:TaxExclusiveAmount>",
        "<cbc:TaxExclusiveAmount currencyID=\"DKK\">690.00</cbc:TaxExclusiveAmount>",
    ).replace(
        "<cbc:PayableAmount currencyID=\"DKK\">750.00</cbc:PayableAmount>",
        "<cbc:PayableAmount currencyID=\"DKK\">862.50</cbc:PayableAmount>",
    ).replace(
        "<cbc:ChargeIndicator>false</cbc:ChargeIndicator>",
        "<cbc:ChargeIndicator>true</cbc:ChargeIndicator>",
    ).replace(
        "<cbc:AllowanceChargeReason>Linjerabat 52 %</cbc:AllowanceChargeReason>",
        "<cbc:AllowanceChargeReason>Klippegebyr</cbc:AllowanceChargeReason>",
    ).replace(
        "<cbc:Amount currencyID=\"DKK\">650.00</cbc:Amount>",
        "<cbc:Amount currencyID=\"DKK\">90.00</cbc:Amount>",
    ).replace(
        "<cbc:PriceAmount currencyID=\"DKK\">1250.00</cbc:PriceAmount>",
        "<cbc:PriceAmount currencyID=\"DKK\">600.00</cbc:PriceAmount>",
    )
    res_chg = client.post("/api/audit", json={"xml_content": xml_charge})
    assert res_chg.status_code == 200
    d_chg = res_chg.json()
    assert d_chg["summary"]["status"] == "discrepancy_found"
    assert "UNAGREED_LINE_CHARGE" in {f["code"] for f in d_chg["findings"]}
    assert Decimal(d_chg["summary"]["unagreed_charges_dkk"]) == Decimal("90.00")


def _build_pdf_with_attachment(filename: str | None, payload: bytes | None) -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    if filename is not None and payload is not None:
        writer.add_attachment(filename, payload)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_audit_facturx_cii_fr_detects_overcharge_discount_gap_fee_and_20pct_tva():
    res = client.post("/api/audit", json={"xml_content": SAMPLE_FACTURX_FR, "lang": "fr"})
    assert res.status_code == 200
    data = res.json()

    assert data["invoice"]["standard"] == "Factur-X EN 16931"
    assert data["invoice"]["document_type"] == "Invoice"
    assert data["invoice"]["invoice_number"] == "FX-2027-0842"
    assert data["invoice"]["currency"] == "EUR"
    assert data["invoice"]["issue_date"] == "2027-01-09"
    assert data["invoice"]["due_date"] == "2027-02-08"
    assert data["invoice"]["order_reference"] == "CMD-FR-2027-318"
    assert data["invoice"]["supplier_cvr"] == "FR12900000112"
    assert FRENCH_AGREEMENT_ID in data["agreement_used"]

    # Line 1: (119 - 99) * 5 = 100.00 EUR
    # Line 2: (3 * 390 - 175.50) / 3 = 331.50 vs 253.50 -> 78 * 3 = 234.00 EUR
    # Unagreed PA fee: 45.00 EUR -> total HT = 379.00 EUR, TTC (20% TVA) = 454.80 EUR
    assert data["summary"]["status"] == "discrepancy_found"
    assert Decimal(data["summary"]["line_overcharge_dkk"]) == Decimal("334.00")
    assert Decimal(data["summary"]["unagreed_charges_dkk"]) == Decimal("45.00")
    assert Decimal(data["summary"]["total_overcharge_excl_vat_dkk"]) == Decimal("379.00")
    assert Decimal(data["summary"]["total_overcharge_incl_vat_dkk"]) == Decimal("454.80")
    assert Decimal(data["summary"]["vat_discrepancy_dkk"]) == Decimal("0.00")
    assert Decimal(data["invoice"]["invoiced_vat_total_dkk"]) == Decimal("487.70")
    assert Decimal(data["invoice"]["expected_vat_total_dkk"]) == Decimal("487.70")
    assert Decimal(data["lines"][1]["line_allowance_dkk"]) == Decimal("175.50")

    # Verify French localization and French supplier dispute email
    assert "Écart détecté" in data["summary"]["status_label_fr"]
    assert any("Surfacturation" in f["title"] for f in data["findings"])
    msg_fr = data["supplier_dispute_message_fr"]
    assert msg_fr is not None
    assert "Objet : Contrôle facture" in msg_fr
    assert "demande d'avoir" in msg_fr
    assert "FX-2027-0842" in msg_fr
    assert "379,00 EUR HT" in msg_fr
    assert "454,80 EUR TTC" in msg_fr
    assert "FR-CVC-4021" in msg_fr
    assert "FR-CVC-7730" in msg_fr

    # Verify balanced double-entry ERP draft with 20% VAT code
    draft = data["economic_draft"]
    assert draft["voucherStatus"] == "hold_for_review"
    vouchers = draft["entries"]["financeVouchers"]
    assert all(v["vatAccount"]["vatCode"] == "I20" for v in vouchers)
    vouchers_sum = sum(Decimal(str(v["amount"])) for v in vouchers)
    vat_amt = Decimal(str(draft["invoiceReference"]["vatAmount"]))
    supplier_amt = Decimal(str(draft["entries"]["supplierInvoices"][0]["amount"]))
    assert vouchers_sum + vat_amt + supplier_amt == Decimal("0.00")


def test_audit_cii_credit_note_typecode_381_approved_and_underpay_detected():
    cii_cn = """<?xml version="1.0" encoding="UTF-8"?>
    <rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
                              xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
                              xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
      <rsm:ExchangedDocumentContext>
        <ram:GuidelineSpecifiedDocumentContextParameter>
          <ram:ID>urn:cen.eu:en16931:2017#compliant#urn:factur-x.eu:1p0:en16931</ram:ID>
        </ram:GuidelineSpecifiedDocumentContextParameter>
      </rsm:ExchangedDocumentContext>
      <rsm:ExchangedDocument>
        <ram:ID>AV-2027-0091</ram:ID>
        <ram:TypeCode>381</ram:TypeCode>
        <ram:IssueDateTime><udt:DateTimeString format="102">20270110</udt:DateTimeString></ram:IssueDateTime>
      </rsm:ExchangedDocument>
      <rsm:SupplyChainTradeTransaction>
        <ram:IncludedSupplyChainTradeLineItem>
          <ram:AssociatedDocumentLineDocument><ram:LineID>1</ram:LineID></ram:AssociatedDocumentLineDocument>
          <ram:SpecifiedTradeProduct>
            <ram:SellerAssignedID>FR-CVC-4021</ram:SellerAssignedID>
            <ram:Name>Tube PER multicouche isolé Ø16 mm</ram:Name>
          </ram:SpecifiedTradeProduct>
          <ram:SpecifiedLineTradeAgreement>
            <ram:NetPriceProductTradePrice><ram:ChargeAmount>99.00</ram:ChargeAmount></ram:NetPriceProductTradePrice>
          </ram:SpecifiedLineTradeAgreement>
          <ram:SpecifiedLineTradeDelivery>
            <ram:BilledQuantity unitCode="C62">2</ram:BilledQuantity>
          </ram:SpecifiedLineTradeDelivery>
          <ram:SpecifiedLineTradeSettlement>
            <ram:ApplicableTradeTax>
              <ram:TypeCode>VAT</ram:TypeCode>
              <ram:CategoryCode>S</ram:CategoryCode>
              <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
            </ram:ApplicableTradeTax>
            <ram:SpecifiedTradeSettlementLineMonetarySummation>
              <ram:LineTotalAmount>198.00</ram:LineTotalAmount>
            </ram:SpecifiedTradeSettlementLineMonetarySummation>
          </ram:SpecifiedLineTradeSettlement>
        </ram:IncludedSupplyChainTradeLineItem>
        <ram:ApplicableHeaderTradeAgreement>
          <ram:SellerTradeParty><ram:Name>Hexagone Génie Climatique SAS</ram:Name></ram:SellerTradeParty>
          <ram:BuyerTradeParty><ram:Name>Ateliers Thermiques de Lyon SARL</ram:Name></ram:BuyerTradeParty>
        </ram:ApplicableHeaderTradeAgreement>
        <ram:ApplicableHeaderTradeDelivery/>
        <ram:ApplicableHeaderTradeSettlement>
          <ram:InvoiceCurrencyCode>EUR</ram:InvoiceCurrencyCode>
          <ram:InvoiceReferencedDocument><ram:IssuerAssignedID>FX-2027-0842</ram:IssuerAssignedID></ram:InvoiceReferencedDocument>
          <ram:ApplicableTradeTax>
            <ram:CalculatedAmount>39.60</ram:CalculatedAmount>
            <ram:TypeCode>VAT</ram:TypeCode>
            <ram:BasisAmount>198.00</ram:BasisAmount>
            <ram:CategoryCode>S</ram:CategoryCode>
            <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
          </ram:ApplicableTradeTax>
          <ram:SpecifiedTradeSettlementHeaderMonetarySummation>
            <ram:LineTotalAmount>198.00</ram:LineTotalAmount>
            <ram:TaxBasisTotalAmount>198.00</ram:TaxBasisTotalAmount>
            <ram:TaxTotalAmount currencyID="EUR">39.60</ram:TaxTotalAmount>
            <ram:GrandTotalAmount>237.60</ram:GrandTotalAmount>
            <ram:DuePayableAmount>237.60</ram:DuePayableAmount>
          </ram:SpecifiedTradeSettlementHeaderMonetarySummation>
        </ram:ApplicableHeaderTradeSettlement>
      </rsm:SupplyChainTradeTransaction>
    </rsm:CrossIndustryInvoice>"""

    res_ok = client.post("/api/audit", json={"xml_content": cii_cn, "lang": "fr"})
    assert res_ok.status_code == 200
    d_ok = res_ok.json()
    assert d_ok["invoice"]["document_type"] == "CreditNote"
    assert d_ok["invoice"]["billing_reference"] == "FX-2027-0842"
    assert d_ok["summary"]["status"] == "approved"
    assert d_ok["supplier_dispute_message_fr"] is None
    draft = d_ok["economic_draft"]
    assert draft["entries"]["supplierInvoices"][0]["entryType"] == "supplierCreditNote"
    vouchers_sum = sum(Decimal(str(v["amount"])) for v in draft["entries"]["financeVouchers"])
    vat_amt = Decimal(str(draft["invoiceReference"]["vatAmount"]))
    supplier_amt = Decimal(str(draft["entries"]["supplierInvoices"][0]["amount"]))
    assert vouchers_sum + vat_amt + supplier_amt == Decimal("0.00")

    # Under-crediting by 19 EUR/unit (80 vs 99) -> CREDIT_UNDERPAY of 38.00 EUR HT
    short_cn = (
        cii_cn.replace("<ram:ChargeAmount>99.00</ram:ChargeAmount>", "<ram:ChargeAmount>80.00</ram:ChargeAmount>")
        .replace("<ram:LineTotalAmount>198.00</ram:LineTotalAmount>", "<ram:LineTotalAmount>160.00</ram:LineTotalAmount>")
        .replace("<ram:BasisAmount>198.00</ram:BasisAmount>", "<ram:BasisAmount>160.00</ram:BasisAmount>")
        .replace("<ram:TaxBasisTotalAmount>198.00</ram:TaxBasisTotalAmount>", "<ram:TaxBasisTotalAmount>160.00</ram:TaxBasisTotalAmount>")
        .replace("<ram:CalculatedAmount>39.60</ram:CalculatedAmount>", "<ram:CalculatedAmount>32.00</ram:CalculatedAmount>")
        .replace("<ram:TaxTotalAmount currencyID=\"EUR\">39.60</ram:TaxTotalAmount>", "<ram:TaxTotalAmount currencyID=\"EUR\">32.00</ram:TaxTotalAmount>")
        .replace("<ram:GrandTotalAmount>237.60</ram:GrandTotalAmount>", "<ram:GrandTotalAmount>192.00</ram:GrandTotalAmount>")
        .replace("<ram:DuePayableAmount>237.60</ram:DuePayableAmount>", "<ram:DuePayableAmount>192.00</ram:DuePayableAmount>")
    )
    res_bad = client.post("/api/audit", json={"xml_content": short_cn, "lang": "fr"})
    assert res_bad.status_code == 200
    d_bad = res_bad.json()
    assert d_bad["summary"]["status"] == "discrepancy_found"
    assert "CREDIT_UNDERPAY" in {f["code"] for f in d_bad["findings"]}
    assert Decimal(d_bad["summary"]["line_overcharge_dkk"]) == Decimal("38.00")


def test_audit_belgian_peppol_21pct_vat_respects_declared_tax_rate():
    # Belgian Peppol BIS 3.0 EUR invoice at 21% VAT audited against Danish 25% DKK agreement
    # must NOT falsely flag 21% Belgian VAT as wrong 25% Danish moms!
    from app.samples import get_default_agreement

    be_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
             xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
             xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
      <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
      <cbc:ID>BE-2027-5501</cbc:ID>
      <cbc:IssueDate>2027-01-11</cbc:IssueDate>
      <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
      <cac:AccountingSupplierParty><cac:Party><cac:PartyName><cbc:Name>Bruxelles Distribution SA</cbc:Name></cac:PartyName></cac:Party></cac:AccountingSupplierParty>
      <cac:AccountingCustomerParty><cac:Party><cac:PartyName><cbc:Name>Client Belgique SRL</cbc:Name></cac:PartyName></cac:Party></cac:AccountingCustomerParty>
      <cac:TaxTotal>
        <cbc:TaxAmount currencyID="EUR">210.00</cbc:TaxAmount>
        <cac:TaxSubtotal>
          <cbc:TaxableAmount currencyID="EUR">1000.00</cbc:TaxableAmount>
          <cbc:TaxAmount currencyID="EUR">210.00</cbc:TaxAmount>
          <cac:TaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>21</cbc:Percent></cac:TaxCategory>
        </cac:TaxSubtotal>
      </cac:TaxTotal>
      <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="EUR">1000.00</cbc:LineExtensionAmount>
        <cbc:TaxExclusiveAmount currencyID="EUR">1000.00</cbc:TaxExclusiveAmount>
        <cbc:PayableAmount currencyID="EUR">1210.00</cbc:PayableAmount>
      </cac:LegalMonetaryTotal>
      <cac:InvoiceLine>
        <cbc:ID>1</cbc:ID>
        <cbc:InvoicedQuantity unitCode="C62">10</cbc:InvoicedQuantity>
        <cbc:LineExtensionAmount currencyID="EUR">1000.00</cbc:LineExtensionAmount>
        <cac:Item>
          <cbc:Name>Module industriel BE</cbc:Name>
          <cac:SellersItemIdentification><cbc:ID>BE-IND-100</cbc:ID></cac:SellersItemIdentification>
          <cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>21</cbc:Percent></cac:ClassifiedTaxCategory>
        </cac:Item>
        <cac:Price><cbc:PriceAmount currencyID="EUR">100.00</cbc:PriceAmount></cac:Price>
      </cac:InvoiceLine>
    </Invoice>"""
    res = client.post(
        "/api/audit",
        json={
            "xml_content": be_xml,
            "agreement": get_default_agreement().model_dump(mode="json"),
        },
    )
    assert res.status_code == 200
    data = res.json()
    codes = {f["code"] for f in data["findings"]}
    assert "LINE_VAT_MISMATCH" not in codes
    assert "HEADER_VAT_MISMATCH" not in codes
    assert Decimal(data["summary"]["vat_discrepancy_dkk"]) == Decimal("0.00")
    assert Decimal(data["invoice"]["expected_vat_total_dkk"]) == Decimal("210.00")
    assert data["summary"]["status"] == "review_required"


def test_upload_hybrid_facturx_pdf_extracts_embedded_xml_and_audits():
    pdf_bytes = _build_pdf_with_attachment("factur-x.xml", SAMPLE_FACTURX_FR.encode("utf-8"))
    res = client.post(
        "/api/audit/upload",
        files={"file": ("facture-FX-2027-0842.pdf", pdf_bytes, "application/pdf")},
        data={"lang": "fr"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["invoice"]["standard"] == "Factur-X EN 16931"
    assert data["invoice"]["invoice_number"] == "FX-2027-0842"
    assert "factur-x.xml" in (data["invoice"]["source_filename"] or "")
    assert Decimal(data["summary"]["total_overcharge_excl_vat_dkk"]) == Decimal("379.00")
    assert Decimal(data["summary"]["total_overcharge_incl_vat_dkk"]) == Decimal("454.80")
    assert data["supplier_dispute_message_fr"] is not None


def test_upload_zugferd_and_xrechnung_pdf_attachments_supported():
    for att_name in ("zugferd-invoice.xml", "xrechnung.xml"):
        pdf_bytes = _build_pdf_with_attachment(att_name, SAMPLE_FACTURX_FR.encode("utf-8"))
        res = client.post(
            "/api/audit/upload",
            files={"file": ("hybrid.pdf", pdf_bytes, "application/pdf")},
        )
        assert res.status_code == 200, f"Failed for {att_name}: {res.text}"
        assert res.json()["invoice"]["invoice_number"] == "FX-2027-0842"


def test_upload_pdf_without_facturx_xml_or_corrupt_or_xxe_rejected():
    # 1. Valid PDF with no attachments -> 422
    plain_pdf = _build_pdf_with_attachment(None, None)
    res_plain = client.post(
        "/api/audit/upload",
        files={"file": ("plain-invoice.pdf", plain_pdf, "application/pdf")},
    )
    assert res_plain.status_code == 422
    assert "Factur-X" in res_plain.json()["detail"]

    # 2. Valid PDF with unrelated attachment -> 422
    other_pdf = _build_pdf_with_attachment("notes.txt", b"hello")
    res_other = client.post(
        "/api/audit/upload",
        files={"file": ("other.pdf", other_pdf, "application/pdf")},
    )
    assert res_other.status_code == 422

    # 3. Corrupt PDF bytes -> 422
    res_corrupt = client.post(
        "/api/audit/upload",
        files={"file": ("broken.pdf", b"%PDF-1.7\nnot-a-valid-xref", "application/pdf")},
    )
    assert res_corrupt.status_code == 422

    # 4. Hybrid PDF embedding an XXE payload -> safely blocked with 422
    xxe_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]>
    <rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100">
      <rsm:ExchangedDocument><ID>&xxe;</ID></rsm:ExchangedDocument>
    </rsm:CrossIndustryInvoice>"""
    xxe_pdf = _build_pdf_with_attachment("factur-x.xml", xxe_xml)
    res_xxe = client.post(
        "/api/audit/upload",
        files={"file": ("xxe.pdf", xxe_pdf, "application/pdf")},
    )
    assert res_xxe.status_code == 422

    # 5. Oversized PDF (> 512 KB) -> 413
    oversized = b"%PDF-1.7\n" + (b"0" * (512 * 1024 + 100))
    res_big = client.post(
        "/api/audit/upload",
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert res_big.status_code == 413


def test_agreement_summary_supports_french_agreement_id():
    res = client.get(f"/api/agreement/summary?agreement_id={FRENCH_AGREEMENT_ID}")
    assert res.status_code == 200
    data = res.json()
    assert data["agreement_id"] == FRENCH_AGREEMENT_ID
    assert sum(g["sku_count"] for g in data["groups"]) == 4
    assert {g["economic_account"] for g in data["groups"]} == {6071, 6072}


def test_index_html_trilingual_toggle_pdf_accept_and_strict_csp():
    res = client.get("/")
    assert res.status_code == 200
    html = res.text
    assert 'id="lang-da-btn"' in html
    assert 'id="lang-en-btn"' in html
    assert 'id="lang-fr-btn"' in html
    assert 'id="tab-uniconta"' in html
    assert 'id="tab-bc-ekomplet"' in html
    assert 'accept=".xml,.pdf' in html
    # Strict CSP: zero inline scripts, zero inline event handlers, zero inline style attributes
    assert not re.search(r"<script(?![^>]*\bsrc=)", html, re.IGNORECASE)
    assert not re.search(r"\bon[a-z]+\s*=", html, re.IGNORECASE)
    assert not re.search(r"\bstyle\s*=", html, re.IGNORECASE)


def test_uniconta_and_bc_ekomplet_drafts_are_balanced_and_preserve_hold_and_job_ref():
    res = client.post(
        "/api/audit",
        json={
            "xml_content": SAMPLE_OIOUBL_OVERCHARGE,
            "project_reference": "SAG-2027-402",
        },
    )
    assert res.status_code == 200
    data = res.json()

    uni = data["uniconta_draft"]
    assert uni["schema"] == "dk.smithaalbaek.uniconta.gl-daily-journal-draft.v1"
    assert uni["postingBlocked"] is True
    assert uni["voucherStatus"] == "hold_for_review"
    csv_lines = uni["csvPreview"].splitlines()
    assert csv_lines[0] == "Dato;Bilag;Faktura;Kontotype;Konto;Tekst;Moms;Valuta;Beloeb;Projekt;Status"
    assert len(csv_lines) == len(uni["journalLines"]) + 1
    assert all("SAG-2027-402" in line for line in csv_lines[1:])
    ledger_sum = sum(
        (Decimal(str(jl["amount"])) for jl in uni["journalLines"] if jl["accountType"] == "Ledger"),
        Decimal("0.00"),
    )
    creditor_sum = sum(
        (Decimal(str(jl["amount"])) for jl in uni["journalLines"] if jl["accountType"] == "Creditor"),
        Decimal("0.00"),
    )
    uni_vat = Decimal(str(uni["invoiceReference"]["vatAmount"]))
    assert ledger_sum + uni_vat + creditor_sum == Decimal("0.00")

    bc = data["bc_ekomplet_draft"]
    assert bc["schema"] == "dk.smithaalbaek.erp.bc-ekomplet-purchase-draft.v1"
    assert "E-Komplet" in bc["targetSystems"]
    assert bc["documentType"] == "PurchaseInvoiceDraft"
    assert bc["postingHold"] is True
    assert bc["jobNo"] == "SAG-2027-402"
    assert any(pl["ekompletCostType"] == "VVS-materialer" for pl in bc["purchaseLines"])
    bc_lines_sum = sum(
        (Decimal(str(pl["lineAmountExclVat"])) for pl in bc["purchaseLines"]),
        Decimal("0.00"),
    )
    bc_vat = Decimal(str(bc["totals"]["vatAmount"]))
    bc_incl = Decimal(str(bc["totals"]["amountIncludingVat"]))
    assert bc_lines_sum == Decimal(str(bc["totals"]["amountExcludingVat"]))
    assert bc_lines_sum + bc_vat == bc_incl


def test_uniconta_and_bc_ekomplet_drafts_handle_credit_notes_and_french_facturx():
    res_cn = client.post("/api/audit", json={"xml_content": SAMPLE_PEPPOL_CREDIT_NOTE})
    assert res_cn.status_code == 200
    d_cn = res_cn.json()
    assert d_cn["invoice"]["invoice_number"] == "KRN-2027-0194"

    uni_cn = d_cn["uniconta_draft"]
    assert uni_cn["postingBlocked"] is False
    assert uni_cn["voucherStatus"] == "ready_for_booking"
    assert (
        sum((Decimal(str(jl["amount"])) for jl in uni_cn["journalLines"]), Decimal("0.00"))
        + Decimal(str(uni_cn["invoiceReference"]["vatAmount"]))
        == Decimal("0.00")
    )

    bc_cn = d_cn["bc_ekomplet_draft"]
    assert bc_cn["documentType"] == "PurchaseCreditMemoDraft"
    assert bc_cn["postingHold"] is False
    assert bc_cn["appliesToDocNo"] is not None
    bc_cn_sum = sum(
        (Decimal(str(pl["lineAmountExclVat"])) for pl in bc_cn["purchaseLines"]),
        Decimal("0.00"),
    )
    assert bc_cn_sum + Decimal(str(bc_cn["totals"]["vatAmount"])) == Decimal(
        str(bc_cn["totals"]["amountIncludingVat"])
    )

    res_fr = client.post("/api/audit", json={"xml_content": SAMPLE_FACTURX_FR, "lang": "fr"})
    assert res_fr.status_code == 200
    d_fr = res_fr.json()
    assert d_fr["invoice"]["invoice_number"] == "FX-2027-0842"

    uni_fr = d_fr["uniconta_draft"]
    assert uni_fr["invoiceReference"]["currency"] == "EUR"
    assert all(jl["vat"] == "K20" for jl in uni_fr["journalLines"] if jl["accountType"] == "Ledger")
    assert (
        sum((Decimal(str(jl["amount"])) for jl in uni_fr["journalLines"]), Decimal("0.00"))
        + Decimal(str(uni_fr["invoiceReference"]["vatAmount"]))
        == Decimal("0.00")
    )

    bc_fr = d_fr["bc_ekomplet_draft"]
    assert bc_fr["currencyCode"] == "EUR"
    assert all(pl["vatProdPostingGroup"] == "I20" for pl in bc_fr["purchaseLines"])
    bc_fr_sum = sum(
        (Decimal(str(pl["lineAmountExclVat"])) for pl in bc_fr["purchaseLines"]),
        Decimal("0.00"),
    )
    assert bc_fr_sum + Decimal(str(bc_fr["totals"]["vatAmount"])) == Decimal(
        str(bc_fr["totals"]["amountIncludingVat"])
    )
