from __future__ import annotations

import sqlite3
import threading
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

from .models import CatalogItem, CustomerRecord

SQL_DIR = Path(__file__).parent / "sql"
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


def fetch_catalog_items() -> list[CatalogItem]:
    """Load all products and their ordered aliases via a SQL LEFT JOIN."""
    with closing(
        get_connection().execute(
            """
            SELECT
                p.id AS product_id,
                p.sku,
                p.name,
                p.category,
                p.unit,
                p.unit_price_dkk,
                p.pack_size,
                pa.alias
            FROM products p
            LEFT JOIN product_aliases pa ON pa.product_sku = p.sku
            ORDER BY p.id, pa.id
            """
        )
    ) as cur:
        rows = cur.fetchall()

    items_by_id: dict[int, dict[str, Any]] = {}
    for row in rows:
        product_id = row["product_id"]
        entry = items_by_id.get(product_id)
        if entry is None:
            entry = {
                "sku": row["sku"],
                "name": row["name"],
                "category": row["category"],
                "unit": row["unit"],
                "unit_price_dkk": Decimal(row["unit_price_dkk"]),
                "pack_size": row["pack_size"],
                "aliases": [],
            }
            items_by_id[product_id] = entry
        if row["alias"] is not None:
            entry["aliases"].append(row["alias"])

    return [CatalogItem(**entry) for entry in items_by_id.values()]


def fetch_customers() -> list[CustomerRecord]:
    """Load all synthetic B2B customers ordered by customer number."""
    with closing(
        get_connection().execute(
            """
            SELECT
                customer_number,
                name,
                cvr,
                email_domain,
                default_address,
                payment_terms
            FROM customers
            ORDER BY customer_number
            """
        )
    ) as cur:
        rows = cur.fetchall()

    return [CustomerRecord(**dict(row)) for row in rows]


def count_customers() -> int:
    """Return total customer count via SQL COUNT(*)."""
    with closing(get_connection().execute("SELECT COUNT(*) FROM customers")) as cur:
        row = cur.fetchone()
        return int(row[0]) if row is not None else 0


def find_product_by_sku(sku: str) -> CatalogItem | None:
    """Case-insensitive parameterized lookup for a single catalog item and its aliases."""
    with closing(
        get_connection().execute(
            """
            SELECT
                p.sku,
                p.name,
                p.category,
                p.unit,
                p.unit_price_dkk,
                p.pack_size,
                pa.alias
            FROM products p
            LEFT JOIN product_aliases pa ON pa.product_sku = p.sku
            WHERE upper(p.sku) = upper(?)
            ORDER BY pa.id
            """,
            (sku,),
        )
    ) as cur:
        rows = cur.fetchall()

    if not rows:
        return None

    first = rows[0]
    aliases = [row["alias"] for row in rows if row["alias"] is not None]
    return CatalogItem(
        sku=first["sku"],
        name=first["name"],
        category=first["category"],
        unit=first["unit"],
        unit_price_dkk=Decimal(first["unit_price_dkk"]),
        pack_size=first["pack_size"],
        aliases=aliases,
    )


def find_customer_by_domain(domain: str) -> CustomerRecord | None:
    """Case-insensitive parameterized lookup for a customer by email domain."""
    with closing(
        get_connection().execute(
            """
            SELECT
                customer_number,
                name,
                cvr,
                email_domain,
                default_address,
                payment_terms
            FROM customers
            WHERE lower(email_domain) = lower(?)
            """,
            (domain,),
        )
    ) as cur:
        row = cur.fetchone()

    if row is None:
        return None
    return CustomerRecord(**dict(row))


def get_catalog_summary() -> list[dict[str, Any]]:
    """Aggregate product count and min/max unit price per category using SQL GROUP BY."""
    with closing(
        get_connection().execute(
            """
            SELECT
                category,
                COUNT(*) AS item_count,
                MIN(CAST(unit_price_dkk AS REAL)) AS min_price_dkk,
                MAX(CAST(unit_price_dkk AS REAL)) AS max_price_dkk
            FROM products
            GROUP BY category
            ORDER BY category
            """
        )
    ) as cur:
        rows = cur.fetchall()

    return [dict(row) for row in rows]
