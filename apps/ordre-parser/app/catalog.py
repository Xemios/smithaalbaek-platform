from __future__ import annotations

from .db import (
    count_customers,
    fetch_catalog_items,
    fetch_customers,
    find_customer_by_domain,
    find_product_by_sku,
    get_catalog_summary,
)
from .models import CatalogItem, CustomerRecord


def get_catalog() -> list[CatalogItem]:
    """100 % syntetisk dansk B2B varekatalog til ordreparsing-demo (fra read-only SQLite)."""
    return fetch_catalog_items()


def get_customers() -> list[CustomerRecord]:
    """100 % syntetisk dansk B2B kundekartotek (fra read-only SQLite)."""
    return fetch_customers()


__all__ = [
    "get_catalog",
    "get_customers",
    "count_customers",
    "find_product_by_sku",
    "find_customer_by_domain",
    "get_catalog_summary",
]
