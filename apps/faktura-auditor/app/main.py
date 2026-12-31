from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .auditor import InvoiceParseError, audit_invoice_xml
from .db import DEFAULT_AGREEMENT_ID, get_agreement_summary
from .models import AuditRequest, AuditResponse, DiscountAgreement
from .samples import SAMPLE_INVOICES, get_default_agreement

APP_VERSION = "1.0.0"
MAX_XML_BYTES = 512 * 1024  # 512 KB
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Dansk Faktura- & Rabataftale-Revisor",
    description="OIOUBL 2.02 / Peppol BIS 3.0 fakturakontrol mod grossist-rabataftaler med eksport til e-conomic og n8n.",
    version=APP_VERSION,
    docs_url="/api/docs",
    redoc_url=None,
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
        )
    else:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'self'"
        )
    return response


@app.api_route("/health", methods=["GET", "HEAD"])
async def health():
    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "service": "faktura-auditor",
            "version": APP_VERSION,
        },
    )


@app.get("/api/samples")
async def list_samples():
    return {
        "agreement": get_default_agreement().model_dump(mode="json"),
        "samples": SAMPLE_INVOICES,
    }


@app.get("/api/agreement/summary")
async def agreement_summary():
    return {
        "database": "sqlite3 (read-only in-memory reference agreement)",
        "agreement_id": DEFAULT_AGREEMENT_ID,
        "groups": get_agreement_summary(),
    }


@app.post("/api/audit", response_model=AuditResponse)
async def audit_invoice(payload: AuditRequest):
    agreement = payload.agreement or get_default_agreement()
    try:
        return audit_invoice_xml(
            xml_content=payload.xml_content,
            agreement=agreement,
            economic_journal_number=payload.economic_journal_number,
            project_reference=payload.project_reference,
        )
    except InvoiceParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/audit/upload", response_model=AuditResponse)
async def audit_invoice_upload(
    file: UploadFile = File(...),
    agreement_json: str | None = Form(default=None),
    economic_journal_number: int = Form(default=2, ge=1, le=999),
):
    raw = await file.read(MAX_XML_BYTES + 1)
    if len(raw) > MAX_XML_BYTES:
        raise HTTPException(status_code=413, detail="XML-filen overstiger grænsen på 512 KB.")
    try:
        xml_text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Filen skal være gyldig UTF-8 XML.") from exc

    if agreement_json:
        try:
            agreement = DiscountAgreement.model_validate(json.loads(agreement_json))
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Ugyldig rabataftale JSON: {exc}") from exc
    else:
        agreement = get_default_agreement()

    try:
        return audit_invoice_xml(
            xml_content=xml_text,
            agreement=agreement,
            economic_journal_number=economic_journal_number,
        )
    except InvoiceParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.api_route("/favicon.svg", methods=["GET", "HEAD"], include_in_schema=False)
async def favicon_svg():
    return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


@app.api_route("/favicon.ico", methods=["GET", "HEAD"], include_in_schema=False)
async def favicon_ico():
    return FileResponse(STATIC_DIR / "favicon.ico", media_type="image/x-icon")


@app.api_route("/robots.txt", methods=["GET", "HEAD"], include_in_schema=False)
async def robots_txt():
    return PlainTextResponse("User-agent: *\nAllow: /\n")


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html")
