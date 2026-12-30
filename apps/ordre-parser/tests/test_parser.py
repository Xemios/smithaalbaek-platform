from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.samples import SAMPLE_EMAILS

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "ordre-parser"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" in res.headers


def test_index_contains_required_danish_demo_banner():
    res = client.get("/")
    assert res.status_code == 200
    assert "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek" in res.text
    assert 'lang="da"' in res.text


def test_samples_endpoint():
    res = client.get("/api/samples")
    assert res.status_code == 200
    data = res.json()
    assert len(data["samples"]) == 3
    assert len(data["catalog"]) == 10
    assert len(data["customers"]) == 3


def test_parse_messy_vvs_rush_email():
    sample = SAMPLE_EMAILS[0]
    res = client.post(
        "/api/parse",
        json={
            "sender_email": sample["sender_email"],
            "subject": sample["subject"],
            "email_body": sample["email_body"],
            "reference_date": sample["reference_date"],
            "target_erp": "economic",
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["customer"]["customer_number"] == "K-1042"
    assert data["customer"]["matched_in_erp"] is True
    assert data["delivery"]["requested_date"] == "2027-01-07"  # Thursday after Mon 2027-01-04
    assert data["delivery"]["is_rush"] is True
    assert "Industrivej 14, 9000 Aalborg" in data["delivery"]["delivery_address"]
    assert data["delivery"]["differs_from_default_address"] is True
    assert data["summary"]["status"] == "qa_review_required"
    assert data["summary"]["lines_extracted"] == 4
    assert data["summary"]["lines_matched"] == 3
    assert data["summary"]["lines_needing_review"] == 1

    # Pack multiplier check: 2 kasser à 10 stk = 20 STK VVS-118450
    line2 = data["lines"][1]
    assert line2["sku"] == "VVS-118450"
    assert Decimal(line2["quantity"]) == Decimal("20")

    flag_codes = {f["code"] for f in data["qa_flags"]}
    assert "UNKNOWN_OR_AMBIGUOUS_ITEM" in flag_codes
    assert "MISSING_QUANTITY" in flag_codes
    assert "MISSING_PO_REFERENCE" in flag_codes
    assert "RUSH_DELIVERY_FLAG" in flag_codes
    assert "ALTERNATE_DELIVERY_ADDRESS" in flag_codes
    assert data["n8n_webhook_payload"]["routingDecision"] == "route_to_sales_qa_queue"


def test_parse_el_project_discount_and_week_delivery():
    sample = SAMPLE_EMAILS[1]
    res = client.post(
        "/api/parse",
        json={
            "sender_email": sample["sender_email"],
            "subject": sample["subject"],
            "email_body": sample["email_body"],
            "reference_date": sample["reference_date"],
            "target_erp": "business_central",
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["customer"]["customer_number"] == "K-1088"
    assert data["po_reference"] == "SAG-2027-014"
    assert Decimal(data["mentioned_discount_pct"]) == Decimal("12")
    assert data["delivery"]["requested_date"] == "2027-01-18"  # Monday of ISO week 3, 2027
    assert data["summary"]["lines_extracted"] == 5
    assert data["summary"]["lines_matched"] == 4
    flag_codes = {f["code"] for f in data["qa_flags"]}
    assert "SPECIAL_DISCOUNT_MENTIONED" in flag_codes
    assert "AMBIGUOUS_DELIVERY_WEEK" in flag_codes
    assert "UNKNOWN_OR_AMBIGUOUS_ITEM" in flag_codes


def test_parse_clean_b2b_reorder_ready_for_erp():
    sample = SAMPLE_EMAILS[2]
    res = client.post(
        "/api/parse",
        json={
            "sender_email": sample["sender_email"],
            "subject": sample["subject"],
            "email_body": sample["email_body"],
            "reference_date": sample["reference_date"],
            "target_erp": "economic",
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["customer"]["customer_number"] == "K-1120"
    assert data["po_reference"] == "PO-2027-8841"
    assert data["delivery"]["requested_date"] == "2027-01-12"
    assert data["summary"]["status"] == "ready_for_erp"
    assert data["summary"]["critical_flags"] == 0
    assert data["summary"]["warning_flags"] == 0
    assert data["summary"]["lines_matched"] == 3
    assert Decimal(data["summary"]["estimated_subtotal_dkk"]) == Decimal("3875.00")
    assert Decimal(data["summary"]["estimated_vat_dkk"]) == Decimal("968.75")
    assert data["economic_order_draft"]["draftStatus"] == "ready_for_auto_create"
    assert data["n8n_webhook_payload"]["routingDecision"] == "auto_create_erp_draft"


def test_duplicate_sku_and_weekend_date_flagged():
    res = client.post(
        "/api/parse",
        json={
            "sender_email": "lager@jyskmontage-demo.dk",
            "subject": "Ordre PO-2027-9001",
            "reference_date": "2027-01-04",
            "email_body": (
                "Hej,\n"
                "- 2 stk VVS-773100\n"
                "- 1 stk VVS-773100\n"
                "Leveres 2027-01-09.\n"  # Saturday!
            ),
        },
    )
    assert res.status_code == 200
    codes = {f["code"] for f in res.json()["qa_flags"]}
    assert "DUPLICATE_SKU" in codes
    assert "WEEKEND_DELIVERY_DATE" in codes
