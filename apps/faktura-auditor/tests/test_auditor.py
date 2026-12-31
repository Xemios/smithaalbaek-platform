from __future__ import annotations

from decimal import Decimal
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.db import find_agreement_item, get_connection
from app.main import app
from app.samples import (
    SAMPLE_OIOUBL_CLEAN,
    SAMPLE_OIOUBL_OVERCHARGE,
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


def test_samples_endpoint_returns_three_samples_and_agreement():
    res = client.get("/api/samples")
    assert res.status_code == 200
    data = res.json()
    assert len(data["samples"]) == 3
    assert len(data["agreement"]["items"]) >= 8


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
