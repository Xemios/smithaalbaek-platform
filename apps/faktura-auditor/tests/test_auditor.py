from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient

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
