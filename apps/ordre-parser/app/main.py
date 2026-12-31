from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .catalog import count_customers, get_catalog, get_catalog_summary, get_customers
from .models import ParseOrderRequest, ParseOrderResponse
from .parser import parse_order_email
from .samples import SAMPLE_EMAILS

APP_VERSION = "1.0.0"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Dansk B2B Ordre-mail → ERP-kladde",
    description="Konverterer ustrukturerede danske B2B ordre-mails til struktureret ERP-kladde JSON (e-conomic / Business Central / Uniconta) med QA-afvigelsesflag.",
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
            "service": "ordre-parser",
            "version": APP_VERSION,
        },
    )


@app.get("/api/samples")
async def list_samples():
    return {
        "samples": SAMPLE_EMAILS,
        "catalog": [item.model_dump(mode="json") for item in get_catalog()],
        "customers": [c.model_dump(mode="json") for c in get_customers()],
    }


@app.get("/api/catalog/summary")
async def catalog_summary():
    categories = get_catalog_summary()
    return {
        "database": "sqlite3 (read-only in-memory reference catalog)",
        "categories": categories,
        "total_products": sum(cat["item_count"] for cat in categories),
        "total_customers": count_customers(),
    }


@app.post("/api/parse", response_model=ParseOrderResponse)
async def parse_email(payload: ParseOrderRequest):
    return parse_order_email(payload)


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
