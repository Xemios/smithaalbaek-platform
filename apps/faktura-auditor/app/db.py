from __future__ import annotations

import sqlite3
import threading
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

from .models import AgreementItem, DiscountAgreement

SQL_DIR = Path(__file__).parent / "sql"
DEFAULT_AGREEMENT_ID = "AFT-2027-NORD-01"
FRENCH_AGREEMENT_ID = "AFT-2027-FR-PA-01"
_thread_local = threading.local()


def get_connection() -> sqlite3.Connection:
    """Return a per-thread read-only in-memory SQLite connection seeded from checked-in SQL files."""
    conn: sqlite3.Connection | None = getattr(_thread_local, "conn", None)
    if conn is not None:
        return conn

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (SQL_DIR / "seed.sql").read_text(encoding="utf-8")

    conn.executescript(schema_sql)
    conn.executescript(seed_sql)
    conn.execute("PRAGMA query_only = ON;")
    _thread_local.conn = conn
    return conn


def _row_to_agreement_item(row: sqlite3.Row) -> AgreementItem:
    return AgreementItem(
        sku=row["sku"],
        name=row["name"],
        category=row["category"],
        unit=row["unit"],
        list_price_dkk=Decimal(row["list_price_dkk"]),
        discount_pct=Decimal(row["discount_pct"]),
        net_price_dkk=Decimal(row["net_price_dkk"]),
        expected_vat_pct=Decimal(row["expected_vat_pct"]),
        economic_account=row["economic_account"],
    )


def fetch_agreement(agreement_id: str = DEFAULT_AGREEMENT_ID) -> DiscountAgreement:
    """Load a discount agreement and its ordered line items via parameterized SQL."""
    conn = get_connection()
    with closing(
        conn.execute(
            """
            SELECT
                agreement_id,
                name,
                supplier_group,
                currency,
                expected_vat_pct,
                price_tolerance_dkk,
                price_tolerance_pct,
                allow_unagreed_charges
            FROM agreements
            WHERE agreement_id = ?
            """,
            (agreement_id,),
        )
    ) as cur:
        header = cur.fetchone()

    if header is None:
        raise LookupError(f"Ukendt rabataftale: {agreement_id}")

    with closing(
        conn.execute(
            """
            SELECT
                sku,
                name,
                category,
                unit,
                list_price_dkk,
                discount_pct,
                net_price_dkk,
                expected_vat_pct,
                economic_account
            FROM agreement_items
            WHERE agreement_id = ?
            ORDER BY id
            """,
            (agreement_id,),
        )
    ) as cur:
        item_rows = cur.fetchall()

    return DiscountAgreement(
        agreement_id=header["agreement_id"],
        name=header["name"],
        supplier_group=header["supplier_group"],
        currency=header["currency"],
        expected_vat_pct=Decimal(header["expected_vat_pct"]),
        price_tolerance_dkk=Decimal(header["price_tolerance_dkk"]),
        price_tolerance_pct=Decimal(header["price_tolerance_pct"]),
        allow_unagreed_charges=bool(header["allow_unagreed_charges"]),
        items=[_row_to_agreement_item(row) for row in item_rows],
    )


def fetch_all_agreements() -> dict[str, DiscountAgreement]:
    """Load all seeded read-only discount agreements keyed by agreement_id."""
    conn = get_connection()
    with closing(conn.execute("SELECT agreement_id FROM agreements ORDER BY agreement_id")) as cur:
        ids = [row["agreement_id"] for row in cur.fetchall()]
    return {aid: fetch_agreement(aid) for aid in ids}


def find_agreement_item(
    sku: str,
    agreement_id: str = DEFAULT_AGREEMENT_ID,
) -> AgreementItem | None:
    """Case-insensitive parameterized JOIN lookup for an agreed SKU."""
    with closing(
        get_connection().execute(
            """
            SELECT
                i.sku,
                i.name,
                i.category,
                i.unit,
                i.list_price_dkk,
                i.discount_pct,
                i.net_price_dkk,
                i.expected_vat_pct,
                i.economic_account
            FROM agreements a
            JOIN agreement_items i ON i.agreement_id = a.agreement_id
            WHERE a.agreement_id = ? AND upper(i.sku) = upper(?)
            """,
            (agreement_id, sku),
        )
    ) as cur:
        row = cur.fetchone()

    if row is None:
        return None
    return _row_to_agreement_item(row)


def get_agreement_summary(
    agreement_id: str = DEFAULT_AGREEMENT_ID,
) -> list[dict[str, Any]]:
    """Aggregate SKU counts and average discount percentage by account and category."""
    with closing(
        get_connection().execute(
            """
            SELECT
                a.agreement_id,
                i.economic_account,
                i.category,
                COUNT(*) AS sku_count,
                ROUND(AVG(CAST(i.discount_pct AS REAL)), 1) AS avg_discount_pct
            FROM agreements a
            JOIN agreement_items i ON i.agreement_id = a.agreement_id
            WHERE a.agreement_id = ?
            GROUP BY a.agreement_id, i.economic_account, i.category
            ORDER BY i.economic_account, i.category
            """,
            (agreement_id,),
        )
    ) as cur:
        rows = cur.fetchall()

    return [dict(row) for row in rows]
