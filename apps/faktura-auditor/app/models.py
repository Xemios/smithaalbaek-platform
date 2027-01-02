from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "warning", "info"]
AuditStatus = Literal["approved", "review_required", "discrepancy_found"]


class AgreementItem(BaseModel):
    sku: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="Generelt", max_length=80)
    unit: str = Field(default="STK", max_length=16)
    list_price_dkk: Decimal = Field(..., ge=0)
    discount_pct: Decimal = Field(..., ge=0, le=100)
    net_price_dkk: Decimal = Field(..., ge=0)
    expected_vat_pct: Decimal = Field(default=Decimal("25.0"), ge=0, le=100)
    economic_account: int = Field(default=1310, ge=1000, le=99999)


class DiscountAgreement(BaseModel):
    agreement_id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=160)
    supplier_group: str = Field(default="Engros (Fiktiv)", max_length=120)
    currency: str = Field(default="DKK", max_length=8)
    expected_vat_pct: Decimal = Field(default=Decimal("25.0"), ge=0, le=100)
    price_tolerance_dkk: Decimal = Field(default=Decimal("0.50"), ge=0)
    price_tolerance_pct: Decimal = Field(default=Decimal("0.5"), ge=0, le=100)
    allow_unagreed_charges: bool = Field(default=False)
    items: list[AgreementItem] = Field(default_factory=list)


class AuditRequest(BaseModel):
    xml_content: str = Field(..., min_length=20, max_length=524_288)
    agreement: DiscountAgreement | None = None
    agreement_id: str | None = Field(default=None, max_length=64)
    economic_journal_number: int = Field(default=2, ge=1, le=999)
    project_reference: str | None = Field(default=None, max_length=80)
    lang: Literal["da", "en", "fr"] | None = None


class DocumentCharge(BaseModel):
    is_charge: bool
    reason: str
    amount_dkk: Decimal
    vat_pct: Decimal | None = None


class AuditedLine(BaseModel):
    line_id: str
    sku: str
    description: str
    quantity: Decimal
    unit: str
    invoiced_unit_price_dkk: Decimal
    agreed_net_price_dkk: Decimal | None = None
    list_price_dkk: Decimal | None = None
    agreed_discount_pct: Decimal | None = None
    effective_discount_pct: Decimal | None = None
    invoiced_line_total_dkk: Decimal
    expected_line_total_dkk: Decimal | None = None
    line_allowance_dkk: Decimal = Decimal("0.00")
    line_charge_dkk: Decimal = Decimal("0.00")
    overcharge_dkk: Decimal = Decimal("0.00")
    invoiced_vat_pct: Decimal | None = None
    expected_vat_pct: Decimal = Decimal("25.0")
    status: Literal["ok", "warning", "discrepancy"]
    notes: list[str] = Field(default_factory=list)


class AuditFinding(BaseModel):
    code: str
    severity: Severity
    line_id: str | None = None
    sku: str | None = None
    title: str
    detail: str
    financial_impact_dkk: Decimal = Decimal("0.00")


class InvoiceMetadata(BaseModel):
    document_type: Literal["Invoice", "CreditNote"] = "Invoice"
    standard: Literal[
        "OIOUBL 2.02",
        "Peppol BIS 3.0",
        "UBL 2.1",
        "Factur-X EN 16931",
        "UN/CEFACT CII",
    ]
    source_filename: str | None = None
    invoice_number: str
    billing_reference: str | None = None
    issue_date: str
    due_date: str | None = None
    order_reference: str | None = None
    currency: str
    supplier_name: str
    supplier_cvr: str | None = None
    customer_name: str
    customer_cvr: str | None = None
    line_extension_total_dkk: Decimal
    charge_total_dkk: Decimal
    allowance_total_dkk: Decimal
    tax_exclusive_total_dkk: Decimal
    invoiced_vat_total_dkk: Decimal
    expected_vat_total_dkk: Decimal
    payable_total_dkk: Decimal


class AuditSummary(BaseModel):
    status: AuditStatus
    status_label_da: str
    status_label_fr: str | None = None
    lines_audited: int
    lines_with_issues: int
    critical_count: int
    warning_count: int
    info_count: int
    line_overcharge_dkk: Decimal
    unagreed_charges_dkk: Decimal
    total_overcharge_excl_vat_dkk: Decimal
    total_overcharge_incl_vat_dkk: Decimal
    vat_discrepancy_dkk: Decimal
    recommended_action_da: str
    recommended_action_fr: str | None = None


class AuditResponse(BaseModel):
    demo_notice: str = "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek"
    invoice: InvoiceMetadata
    agreement_used: str
    summary: AuditSummary
    lines: list[AuditedLine]
    charges: list[DocumentCharge]
    findings: list[AuditFinding]
    economic_draft: dict
    uniconta_draft: dict
    bc_ekomplet_draft: dict
    n8n_webhook_payload: dict
    supplier_dispute_message_da: str | None = None
    supplier_dispute_message_fr: str | None = None
