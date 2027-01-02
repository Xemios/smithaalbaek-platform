from __future__ import annotations

from decimal import Decimal
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.catalog import find_customer_by_domain, find_product_by_sku
from app.db import get_connection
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
    assert len(data["samples"]) == 4
    assert len(data["catalog"]) == 10
    assert len(data["customers"]) == 4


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


def test_head_requests_and_static_meta_routes():
    assert client.head("/").status_code == 200
    assert client.head("/health").status_code == 200
    assert client.get("/favicon.svg").status_code == 200
    assert client.get("/favicon.ico").status_code == 200
    assert client.get("/robots.txt").status_code == 200


def test_unit_mismatch_and_pack_sizes_never_misprice():
    # 10 m NOIKLX (catalog unit is RL) -> UNIT_MISMATCH, needs_review, no bogus 8736 kr total
    res_m = client.post(
        "/api/parse",
        json={
            "sender_email": "lager@jyskmontage-demo.dk",
            "subject": "PO-2027-10",
            "reference_date": "2027-01-04",
            "email_body": "- 10 m NOIKLX 5G2,5\nLevering 2027-01-12",
        },
    )
    data_m = res_m.json()
    assert data_m["lines"][0]["status"] == "needs_review"
    assert data_m["lines"][0]["line_total_dkk"] is None
    assert "UNIT_MISMATCH" in {f["code"] for f in data_m["qa_flags"]}

    # 2 æsker à 50 stk IND-604100 (priced per ÆSK = 185 kr) -> 2 ÆSK = 370.00 kr (NOT 18,500 kr!)
    res_box = client.post(
        "/api/parse",
        json={
            "sender_email": "lager@jyskmontage-demo.dk",
            "subject": "PO-2027-11",
            "reference_date": "2027-01-04",
            "email_body": "- 2 æsker à 50 stk IND-604100\nLevering 2027-01-12",
        },
    )
    data_box = res_box.json()
    assert Decimal(data_box["lines"][0]["quantity"]) == Decimal("2")
    assert data_box["lines"][0]["unit"] == "ÆSK"
    assert Decimal(data_box["lines"][0]["line_total_dkk"]) == Decimal("370.00")

    # 2 kasser presfittings 22mm (pack_size=10) -> 20 STK + PACK_SIZE_ASSUMED warning
    res_pack = client.post(
        "/api/parse",
        json={
            "sender_email": "lager@jyskmontage-demo.dk",
            "subject": "PO-2027-12",
            "reference_date": "2027-01-04",
            "email_body": "- 2 kasser presfittings 22mm\nLevering 2027-01-12",
        },
    )
    data_pack = res_pack.json()
    assert Decimal(data_pack["lines"][0]["quantity"]) == Decimal("20")
    assert Decimal(data_pack["lines"][0]["line_total_dkk"]) == Decimal("1140.00")
    assert "PACK_SIZE_ASSUMED" in {f["code"] for f in data_pack["qa_flags"]}


def test_thousands_separator_multiplier_negative_zero_and_multi_sku():
    res = client.post(
        "/api/parse",
        json={
            "sender_email": "lager@jyskmontage-demo.dk",
            "subject": "PO-2027-13",
            "reference_date": "2027-01-04",
            "email_body": (
                "- 1.000 stk VVS-309210\n"
                "- 2 x 10 stk VVS-118450\n"
                "-5 stk VVS-773100\n"
                "- 0 stk VVS-309225\n"
                "- 2 stk VVS-309210 og 3 stk VVS-309225\n"
                "Levering 2027-01-12\n"
                "---\n"
                "- 9 stk EL-305900\n"
            ),
        },
    )
    data = res.json()
    # Signature delimiter "---" must stop parsing EL-305900 below it
    assert len(data["lines"]) == 5
    assert Decimal(data["lines"][0]["quantity"]) == Decimal("1000")
    assert Decimal(data["lines"][1]["quantity"]) == Decimal("20")
    codes = {f["code"] for f in data["qa_flags"]}
    assert "NEGATIVE_QUANTITY" in codes
    assert "INVALID_QUANTITY" in codes
    assert "MULTIPLE_SKUS_ON_LINE" in codes


def test_iso_week_53_rollover_past_date_holiday_discount_and_alle_address():
    # Dec 31, 2026 IS ISO Week 53 — must not return null!
    res_w53 = client.post(
        "/api/parse",
        json={
            "sender_email": "indkoeb@fjordensvvs-demo.dk",
            "subject": "PO-2027-53",
            "reference_date": "2026-12-31",
            "email_body": (
                "Husk 150 % rabat.\n"
                "Adresse: Sønder Allé 12, 8000 Aarhus C\n"
                "- 1 stk VVS-773100\n"
                "Levering i uge 53\n"
            ),
        },
    )
    d53 = res_w53.json()
    assert d53["delivery"]["requested_date"] == "2026-12-31"
    assert d53["delivery"]["delivery_address"] == "Sønder Allé 12, 8000 Aarhus C"
    assert Decimal(d53["summary"]["estimated_subtotal_dkk"]) == Decimal("1888.00")
    codes = {f["code"] for f in d53["qa_flags"]}
    assert "INVALID_DISCOUNT_PERCENT" in codes
    assert "HOLIDAY_DELIVERY_DATE" in codes
    assert d53["bc_uniconta_order_draft"]["totals"]["netAmountAfterHeaderDiscountDkk"] == 1888.0

    # Past date must raise PAST_DELIVERY_DATE, not RUSH_DELIVERY_FLAG
    res_past = client.post(
        "/api/parse",
        json={
            "sender_email": "indkoeb@fjordensvvs-demo.dk",
            "subject": "Ref. 2027",
            "reference_date": "2026-12-31",
            "email_body": "Levering til Håndværkervej 8, 9000 Aalborg\n- 1 stk VVS-773100\nLevering 2026-01-01",
        },
    )
    dp = res_past.json()
    assert dp["po_reference"] is None  # Bare year "2027" rejected
    assert dp["delivery"]["differs_from_default_address"] is False  # "Levering til " stripped cleanly
    p_codes = {f["code"] for f in dp["qa_flags"]}
    assert "PAST_DELIVERY_DATE" in p_codes
    assert "RUSH_DELIVERY_FLAG" not in p_codes


def test_sql_parameterized_lookups_and_injection_safety():
    item = find_product_by_sku("VVS-402190")
    assert item is not None
    assert item.sku == "VVS-402190"
    assert item.unit_price_dkk == Decimal("600.00")
    assert item.aliases == [
        "pex 15mm",
        "pex 15 mm",
        "pex 15",
        "pex-a 15",
        "rør i rør 15",
        "uponor pex",
    ]
    assert find_product_by_sku("' OR '1'='1") is None

    customer = find_customer_by_domain("fjordensvvs-demo.dk")
    assert customer is not None
    assert customer.customer_number == "K-1042"
    assert customer.cvr == "DK10000099"
    assert find_customer_by_domain("' OR '1'='1") is None


def test_sql_database_is_read_only():
    conn = get_connection()
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute(
            "INSERT INTO customers (customer_number, name, cvr, email_domain, default_address, payment_terms) "
            "VALUES ('K-9999', 'Injected', 'DK99999999', 'evil.example', 'Nowhere', 'Netto 0')"
        )


def test_sql_expression_indexes_used_in_query_plan():
    conn = get_connection()
    domain_plan = " | ".join(
        row[3]
        for row in conn.execute(
            "EXPLAIN QUERY PLAN SELECT * FROM customers WHERE lower(email_domain) = lower(?)",
            ("fjordensvvs-demo.dk",),
        ).fetchall()
    )
    assert "SEARCH" in domain_plan
    assert "idx_customers_domain_lower" in domain_plan

    sku_plan = " | ".join(
        row[3]
        for row in conn.execute(
            "EXPLAIN QUERY PLAN SELECT * FROM products WHERE upper(sku) = upper(?)",
            ("VVS-402190",),
        ).fetchall()
    )
    assert "SEARCH" in sku_plan
    assert "idx_products_sku_upper" in sku_plan


def test_catalog_summary_endpoint():
    res = client.get("/api/catalog/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["database"] == "sqlite3 (read-only in-memory reference catalog)"
    assert data["total_products"] == 10
    assert data["total_customers"] == 4
    assert len(data["categories"]) == 9
    assert sum(cat["item_count"] for cat in data["categories"]) == 10
    ventiler = next(c for c in data["categories"] if c["category"] == "VVS — Ventiler")
    assert ventiler["item_count"] == 2
    assert ventiler["min_price_dkk"] == 143.0
    assert ventiler["max_price_dkk"] == 170.5


def test_parse_trilingual_fr_en_export_order_with_ean13_and_pack_multiplier():
    sample = SAMPLE_EMAILS[3]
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

    assert data["customer"]["customer_number"] == "K-1250"
    assert data["customer"]["matched_in_erp"] is True
    assert data["po_reference"] == "PO-FR-2027-0412"
    assert data["delivery"]["requested_date"] == "2027-01-14"
    assert "69002 Lyon, France" in data["delivery"]["delivery_address"]
    assert data["delivery"]["differs_from_default_address"] is False
    assert data["summary"]["status"] == "ready_for_erp"
    assert data["summary"]["critical_flags"] == 0
    assert data["summary"]["lines_matched"] == 3

    # Line 1: EAN-13 5701234773100 -> VVS-773100 (2 STK)
    assert data["lines"][0]["sku"] == "VVS-773100"
    assert Decimal(data["lines"][0]["quantity"]) == Decimal("2")
    # Line 2: 2 cartons de 10 pcs -> 20 STK VVS-118450
    assert data["lines"][1]["sku"] == "VVS-118450"
    assert Decimal(data["lines"][1]["quantity"]) == Decimal("20")
    # Line 3: numeric article code 3092104 -> VVS-309210 (10 STK)
    assert data["lines"][2]["sku"] == "VVS-309210"
    assert Decimal(data["lines"][2]["quantity"]) == Decimal("10")


def test_unknown_ean13_and_english_pack_with_signature_cutoff():
    res = client.post(
        "/api/parse",
        json={
            "sender_email": "achats@lyonthermique-demo.fr",
            "subject": "Purchase Order PO-2027-5555",
            "reference_date": "2027-01-04",
            "email_body": (
                "- 2 cases of 10 pcs copper elbow 22\n"
                "- 5 pcs EAN 5709999999999 unknown widget\n"
                "Requested delivery: 15 January 2027\n"
                "Best regards,\n"
                "- 9 pcs VVS-773100\n"
            ),
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["lines"]) == 2
    assert data["lines"][0]["sku"] == "VVS-118450"
    assert Decimal(data["lines"][0]["quantity"]) == Decimal("20")
    assert data["lines"][1]["status"] == "needs_review"
    assert "UNKNOWN_OR_AMBIGUOUS_ITEM" in {f["code"] for f in data["qa_flags"]}
    assert data["delivery"]["requested_date"] == "2027-01-15"
