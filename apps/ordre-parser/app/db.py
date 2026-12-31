from __future__ import annotations

import sqlite3
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

from .models import CatalogItem, CustomerRecord

SQL_DIR = Path(__file__).parent / "sql"


@lru_cache(maxsize=1)
def get_connection() -> sqlite3.Connection:
    """Return a read-only in-memory SQLite connection seeded from checked-in SQL files."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (SQL_DIR / "seed.sql").read_text(encoding="utf-8")

    conn.executescript(schema_sql)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(seed_sql)
    conn.commit()
    conn.execute("PRAGMA query_only = ON;")
    return conn


def fetch_catalog_items() -> list[CatalogItem]:
    """Load all products and their ordered aliases via a SQL LEFT JOIN."""
    rows = get_connection().execute(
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
    ).fetchall()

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
    rows = get_connection().execute(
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
    ).fetchall()

    return [CustomerRecord(**dict(row)) for row in rows]


def find_product_by_sku(sku: str) -> CatalogItem | None:
    """Case-insensitive parameterized lookup for a single catalog item and its aliases."""
    rows = get_connection().execute(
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
    ).fetchall()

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
    row = get_connection().execute(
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
    ).fetchone()

    if row is None:
        return None
    return CustomerRecord(**dict(row))


def get_catalog_summary() -> list[dict[str, Any]]:
    """Aggregate product count and min/max unit price per category using SQL GROUP BY."""
    rows = get_connection().execute(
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
    ).fetchall()

    return [dict(row) for row in rows]
