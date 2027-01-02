from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .auditor import InvoiceParseError, audit_invoice_xml, resolve_agreement_for_xml
from .db import (
    DEFAULT_AGREEMENT_ID,
    FRENCH_AGREEMENT_ID,
    fetch_agreement,
    get_agreement_summary,
)
from .models import AuditRequest, AuditResponse, DiscountAgreement
from .pdf_extractor import PdfExtractionError, extract_facturx_xml_from_pdf
from .samples import (
    SAMPLE_INVOICES,
    get_agreement_map,
    get_default_agreement,
    get_french_agreement,
)

APP_VERSION = "1.1.0"
MAX_XML_BYTES = 512 * 1024  # 512 KB
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Dansk & Europæisk Faktura-Revisor — OIOUBL / Peppol / Factur-X",
    description=(
        "OIOUBL 2.02, Peppol BIS 3.0 og fransk Factur-X EN 16931 (CII XML + hybrid PDF/A-3) "
        "fakturakontrol mod grossist-rabataftaler med eksport til e-conomic, Uniconta, Business Central / E-Komplet og n8n."
    ),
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
async def list_samples(lang: str = Query(default="da", pattern="^(da|en|fr)$")):
    agreements = get_agreement_map()
    primary_agreement = (
        get_french_agreement() if lang == "fr" else get_default_agreement()
    )
    default_sample_id = (
        "facturx-fr-pa-audit" if lang == "fr" else SAMPLE_INVOICES[0]["id"]
    )
    return {
        "lang": lang,
        "default_sample_id": default_sample_id,
        "agreement": primary_agreement.model_dump(mode="json"),
        "agreements": {aid: agr.model_dump(mode="json") for aid, agr in agreements.items()},
        "samples": SAMPLE_INVOICES,
    }


@app.get("/api/agreement/summary")
async def agreement_summary(agreement_id: str = Query(default=DEFAULT_AGREEMENT_ID)):
    if agreement_id not in (DEFAULT_AGREEMENT_ID, FRENCH_AGREEMENT_ID):
        raise HTTPException(status_code=404, detail=f"Ukendt rabataftale: {agreement_id}")
    return {
        "database": "sqlite3 (read-only in-memory reference agreement)",
        "agreement_id": agreement_id,
        "groups": get_agreement_summary(agreement_id),
    }


@app.post("/api/audit", response_model=AuditResponse)
async def audit_invoice(
    payload: AuditRequest,
    lang: str | None = Query(default=None, pattern="^(da|en|fr)$"),
):
    effective_lang = payload.lang or lang or "da"
    if payload.agreement is not None:
        agreement = payload.agreement
    elif payload.agreement_id:
        try:
            agreement = fetch_agreement(payload.agreement_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    else:
        agreement = resolve_agreement_for_xml(
            payload.xml_content,
            get_agreement_map(),
            DEFAULT_AGREEMENT_ID,
        )

    try:
        return audit_invoice_xml(
            xml_content=payload.xml_content,
            agreement=agreement,
            economic_journal_number=payload.economic_journal_number,
            project_reference=payload.project_reference,
            lang=effective_lang,
        )
    except InvoiceParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/audit/upload", response_model=AuditResponse)
async def audit_invoice_upload(
    file: Annotated[UploadFile, File(...)],
    agreement_json: Annotated[str | None, Form()] = None,
    agreement_id: Annotated[str | None, Form()] = None,
    economic_journal_number: Annotated[int, Form(ge=1, le=999)] = 2,
    project_reference: Annotated[str | None, Form(max_length=80)] = None,
    lang: Annotated[str | None, Form()] = None,
):
    effective_lang = lang if lang in ("da", "en", "fr") else "da"
    raw = await file.read(MAX_XML_BYTES + 1)
    if len(raw) > MAX_XML_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Filen overstiger grænsen på 512 KB.",
        )

    filename = (file.filename or "").strip()
    content_type = (file.content_type or "").lower()
    is_pdf = (
        raw.lstrip().startswith(b"%PDF-")
        or filename.lower().endswith(".pdf")
        or content_type == "application/pdf"
    )

    source_filename: str | None = filename or None
    if is_pdf:
        try:
            xml_text, embedded_name = extract_facturx_xml_from_pdf(
                raw,
                max_xml_bytes=MAX_XML_BYTES,
            )
            source_filename = f"{filename} ({embedded_name})" if filename else embedded_name
        except PdfExtractionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    else:
        try:
            xml_text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=400, detail="Filen skal være gyldig UTF-8 XML eller Factur-X PDF/A-3.") from exc

    if agreement_json:
        try:
            agreement = DiscountAgreement.model_validate(json.loads(agreement_json))
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Ugyldig rabataftale JSON: {exc}") from exc
    elif agreement_id:
        try:
            agreement = fetch_agreement(agreement_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    else:
        agreement = resolve_agreement_for_xml(
            xml_text,
            get_agreement_map(),
            DEFAULT_AGREEMENT_ID,
        )

    try:
        return audit_invoice_xml(
            xml_content=xml_text,
            agreement=agreement,
            economic_journal_number=economic_journal_number,
            project_reference=project_reference,
            lang=effective_lang,
            source_filename=source_filename,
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
