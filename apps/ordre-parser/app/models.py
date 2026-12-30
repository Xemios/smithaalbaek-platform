from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "warning", "info"]
Confidence = Literal["high", "medium", "low"]
LineStatus = Literal["matched", "needs_review"]
OrderStatus = Literal["ready_for_erp", "qa_review_required"]
TargetErp = Literal["economic", "business_central", "uniconta"]


class CatalogItem(BaseModel):
    sku: str
    name: str
    category: str
    unit: str
    unit_price_dkk: Decimal
    pack_size: int = 1
    aliases: list[str] = Field(default_factory=list)


class CustomerRecord(BaseModel):
    customer_number: str
    name: str
    cvr: str
    email_domain: str
    default_address: str
    payment_terms: str = "Netto 30 dage"


class ParseOrderRequest(BaseModel):
    sender_email: str = Field(default="", max_length=200)
    subject: str = Field(default="", max_length=240)
    email_body: str = Field(..., min_length=5, max_length=65_536)
    reference_date: date = Field(default_factory=lambda: date(2027, 1, 4))
    target_erp: TargetErp = Field(default="economic")


class ParsedCustomer(BaseModel):
    customer_number: str | None = None
    name: str | None = None
    cvr: str | None = None
    sender_email: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    matched_in_erp: bool = False


class ParsedDelivery(BaseModel):
    requested_date: str | None = None
    raw_date_phrase: str | None = None
    date_confidence: Confidence = "low"
    is_rush: bool = False
    delivery_method: Literal["shipping", "pickup"] = "shipping"
    delivery_address: str | None = None
    differs_from_default_address: bool = False


class ParsedOrderLine(BaseModel):
    line_number: int
    sku: str | None = None
    matched_product_name: str | None = None
    raw_description: str
    quantity: Decimal | None = None
    unit: str = "STK"
    unit_price_dkk: Decimal | None = None
    line_total_dkk: Decimal | None = None
    confidence: Confidence
    status: LineStatus
    match_reason: str
    source_line: str


class QaFlag(BaseModel):
    code: str
    severity: Severity
    line_number: int | None = None
    title: str
    detail: str


class OrderSummary(BaseModel):
    status: OrderStatus
    status_label_da: str
    lines_extracted: int
    lines_matched: int
    lines_needing_review: int
    critical_flags: int
    warning_flags: int
    info_flags: int
    estimated_subtotal_dkk: Decimal
    estimated_vat_dkk: Decimal
    estimated_total_incl_vat_dkk: Decimal
    recommended_action_da: str


class ParseOrderResponse(BaseModel):
    demo_notice: str = "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek"
    reference_date: str
    po_reference: str | None = None
    mentioned_discount_pct: Decimal | None = None
    customer: ParsedCustomer
    delivery: ParsedDelivery
    summary: OrderSummary
    lines: list[ParsedOrderLine]
    qa_flags: list[QaFlag]
    economic_order_draft: dict
    bc_uniconta_order_draft: dict
    n8n_webhook_payload: dict
