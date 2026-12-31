PRAGMA foreign_keys = ON;

CREATE TABLE agreements (
    agreement_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    supplier_group TEXT NOT NULL,
    currency TEXT NOT NULL,
    expected_vat_pct TEXT NOT NULL,
    price_tolerance_dkk TEXT NOT NULL,
    price_tolerance_pct TEXT NOT NULL,
    allow_unagreed_charges INTEGER NOT NULL DEFAULT 0 CHECK (allow_unagreed_charges IN (0, 1))
);

CREATE TABLE agreement_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agreement_id TEXT NOT NULL REFERENCES agreements(agreement_id) ON DELETE CASCADE,
    sku TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit TEXT NOT NULL,
    list_price_dkk TEXT NOT NULL,
    discount_pct TEXT NOT NULL,
    net_price_dkk TEXT NOT NULL,
    expected_vat_pct TEXT NOT NULL,
    economic_account INTEGER NOT NULL,
    UNIQUE(agreement_id, sku)
);

CREATE INDEX idx_agreement_items_account ON agreement_items(economic_account);
CREATE INDEX idx_agreement_items_upper_sku ON agreement_items(agreement_id, upper(sku));
