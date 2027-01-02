"""Playwright headless Chromium end-to-end tests for smithaalbaek-platform.

Modes:
  - Default (CI / local): launches ephemeral-port background servers for
    landing/ (static HTTP), apps/faktura-auditor (uvicorn subprocess), and
    apps/ordre-parser (uvicorn subprocess). Using subprocesses avoids
    sys.modules["app"] collisions because FastAPI services share the
    top-level package name ``app``.
    When ``DATABASE_URL`` or ``OPS_HUB_TEST_ENABLED=1`` is set (as in CI),
    also launches ``apps/ops-hub-api`` (uvicorn) and serves the built
    ``apps/ops-hub-ui/dist`` SPA behind an HTTP server that proxies ``/api/*``
    and ``/health`` to ``ops-hub-api``.
  - Live (E2E_LIVE=1): skips local servers and runs the exact same browser
    checks against https://smithaalbaek.dk, https://faktura.smithaalbaek.dk,
    https://ordre.smithaalbaek.dk, and https://hub.smithaalbaek.dk.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import IO, Iterator

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect, sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
LANDING_DIR = REPO_ROOT / "landing"
FAKTURA_DIR = REPO_ROOT / "apps" / "faktura-auditor"
ORDRE_DIR = REPO_ROOT / "apps" / "ordre-parser"
OPS_HUB_API_DIR = REPO_ROOT / "apps" / "ops-hub-api"
OPS_HUB_UI_DIST = REPO_ROOT / "apps" / "ops-hub-ui" / "dist"

# In production these static assets are served from the landing web root.
EXTRA_LANDING_ASSETS = {
    "/n8n-workflow-screenshot.png": REPO_ROOT / "workflows" / "n8n-workflow-screenshot.png",
    "/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf": REPO_ROOT / "pdf" / "Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf",
    "/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf": REPO_ROOT / "pdf" / "Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf",
    "/Calvin-Smith-Aalbaek-Engineering-EN.pdf": REPO_ROOT / "pdf" / "Calvin-Smith-Aalbaek-Engineering-EN.pdf",
    "/Calvin-Smith-Aalbaek-Automation-ERP-DA.pdf": REPO_ROOT / "pdf" / "Calvin-Smith-Aalbaek-Automation-ERP-DA.pdf",
}

LIVE_MODE = os.getenv("E2E_LIVE", "").strip().lower() in {"1", "true", "yes"}
OPS_HUB_FORCE_ENABLED = os.getenv("OPS_HUB_TEST_ENABLED", "").strip().lower() in {"1", "true", "yes"}
OPS_HUB_DB_URL = os.getenv("DATABASE_URL", "").strip()
SCREENSHOT_DIR = os.getenv("E2E_SCREENSHOT_DIR", "").strip()

LIVE_URLS = {
    "landing": "https://smithaalbaek.dk",
    "faktura": "https://faktura.smithaalbaek.dk",
    "ordre": "https://ordre.smithaalbaek.dk",
    "hub": "https://hub.smithaalbaek.dk",
}

DEMO_BANNER_TEXT = "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek"
DEFAULT_TIMEOUT_MS = 15_000


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_health(
    url: str,
    proc: subprocess.Popen[bytes] | None = None,
    log_file: IO[str] | None = None,
    timeout: float = 25.0,
) -> None:
    deadline = time.monotonic() + timeout
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        if proc is not None and proc.poll() is not None:
            output = ""
            if log_file is not None:
                log_file.seek(0)
                output = log_file.read()
            raise RuntimeError(f"Server exited prematurely (code {proc.returncode}) while waiting for {url}:\n{output}")
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
        time.sleep(0.15)
    raise RuntimeError(f"Timed out waiting for {url} (last error: {last_err})")


class _LandingHandler(http.server.SimpleHTTPRequestHandler):
    """Serve landing/ plus static PDFs/screenshot mapped at web root in production."""

    def translate_path(self, path: str) -> str:
        clean_path = path.split("?", 1)[0].split("#", 1)[0]
        if clean_path in EXTRA_LANDING_ASSETS:
            asset = EXTRA_LANDING_ASSETS[clean_path]
            if asset.is_file():
                return str(asset)
        return super().translate_path(path)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def _make_ops_hub_handler(dist_dir: Path, api_base_url: str) -> type[http.server.SimpleHTTPRequestHandler]:
    """Build a static SPA handler that proxies /api/* and /health to ops-hub-api."""

    class _OpsHubHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: object, **kwargs: object) -> None:
            super().__init__(*args, directory=str(dist_dir), **kwargs)  # type: ignore[arg-type]

        def _should_proxy(self) -> bool:
            clean = self.path.split("?", 1)[0]
            return clean == "/health" or clean.startswith("/api/")

        def _proxy(self, method: str) -> None:
            target = f"{api_base_url}{self.path}"
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else None
            forward_headers = {
                k: v
                for k, v in self.headers.items()
                if k.lower() not in {"host", "content-length", "connection", "accept-encoding"}
            }
            req = urllib.request.Request(target, data=body, headers=forward_headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=15.0) as resp:
                    status = resp.status
                    resp_body = resp.read()
                    content_type = resp.headers.get("Content-Type", "application/json")
            except urllib.error.HTTPError as exc:
                status = exc.code
                resp_body = exc.read()
                content_type = exc.headers.get("Content-Type", "application/json")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(resp_body)))
            self.end_headers()
            if method != "HEAD":
                self.wfile.write(resp_body)

        def do_GET(self) -> None:  # noqa: N802
            if self._should_proxy():
                self._proxy("GET")
                return
            clean = self.path.split("?", 1)[0]
            candidate = Path(self.translate_path(self.path))
            if clean != "/" and not candidate.is_file():
                self.path = "/index.html"
            super().do_GET()

        def do_POST(self) -> None:  # noqa: N802
            if self._should_proxy():
                self._proxy("POST")
                return
            self.send_error(405, "Method Not Allowed")

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    return _OpsHubHandler


def _start_landing_server() -> tuple[http.server.ThreadingHTTPServer, threading.Thread, str]:
    handler = functools.partial(_LandingHandler, directory=str(LANDING_DIR))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    _wait_for_health(f"{base_url}/")
    return server, thread, base_url


def _start_ops_hub_ui_proxy(
    dist_dir: Path, api_base_url: str
) -> tuple[http.server.ThreadingHTTPServer, threading.Thread, str]:
    handler = _make_ops_hub_handler(dist_dir, api_base_url)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    _wait_for_health(f"{base_url}/health")
    return server, thread, base_url


def _start_uvicorn_service(
    app_dir: Path, extra_env: dict[str, str] | None = None
) -> tuple[subprocess.Popen[bytes], IO[str], str]:
    port = _find_free_port()
    log_file = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(app_dir),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    base_url = f"http://127.0.0.1:{port}"
    try:
        _wait_for_health(f"{base_url}/health", proc=proc, log_file=log_file)
    except Exception:
        _stop_process(proc, log_file)
        raise
    return proc, log_file, base_url


def _stop_process(proc: subprocess.Popen[bytes], log_file: IO[str]) -> None:
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5.0)
    finally:
        log_file.close()


@pytest.fixture(scope="session")
def service_urls() -> Iterator[dict[str, str]]:
    """Return base URLs for landing, faktura-auditor, ordre-parser, and optionally ops-hub."""
    if LIVE_MODE:
        yield dict(LIVE_URLS)
        return

    landing_server, landing_thread, landing_url = _start_landing_server()
    faktura_proc: subprocess.Popen[bytes] | None = None
    faktura_log: IO[str] | None = None
    ordre_proc: subprocess.Popen[bytes] | None = None
    ordre_log: IO[str] | None = None
    hub_api_proc: subprocess.Popen[bytes] | None = None
    hub_api_log: IO[str] | None = None
    hub_ui_server: http.server.ThreadingHTTPServer | None = None
    hub_ui_thread: threading.Thread | None = None
    try:
        faktura_proc, faktura_log, faktura_url = _start_uvicorn_service(FAKTURA_DIR)
        ordre_proc, ordre_log, ordre_url = _start_uvicorn_service(ORDRE_DIR)
        urls = {
            "landing": landing_url,
            "faktura": faktura_url,
            "ordre": ordre_url,
        }

        should_start_hub = OPS_HUB_FORCE_ENABLED or (bool(OPS_HUB_DB_URL) and OPS_HUB_UI_DIST.is_dir())
        if should_start_hub:
            if not OPS_HUB_UI_DIST.is_dir():
                raise RuntimeError(
                    f"OPS_HUB_TEST_ENABLED=1 but built UI dist not found at {OPS_HUB_UI_DIST}"
                )
            if not OPS_HUB_DB_URL:
                raise RuntimeError("OPS_HUB_TEST_ENABLED=1 requires DATABASE_URL pointing to PostgreSQL + pgvector")
            hub_env = {
                "DATABASE_URL": OPS_HUB_DB_URL,
                "FAKTURA_URL": f"{faktura_url}/health",
                "ORDRE_URL": f"{ordre_url}/health",
                "MAX_ROWS_PER_TABLE": "100",
                "EMBEDDING_PROVIDER": os.getenv("EMBEDDING_PROVIDER", "deterministic"),
            }
            hub_api_proc, hub_api_log, hub_api_url = _start_uvicorn_service(OPS_HUB_API_DIR, extra_env=hub_env)
            hub_ui_server, hub_ui_thread, hub_ui_url = _start_ops_hub_ui_proxy(OPS_HUB_UI_DIST, hub_api_url)
            urls["hub"] = hub_ui_url

        yield urls
    finally:
        if hub_ui_server is not None and hub_ui_thread is not None:
            hub_ui_server.shutdown()
            hub_ui_server.server_close()
            hub_ui_thread.join(timeout=5.0)
        if hub_api_proc is not None and hub_api_log is not None:
            _stop_process(hub_api_proc, hub_api_log)
        if ordre_proc is not None and ordre_log is not None:
            _stop_process(ordre_proc, ordre_log)
        if faktura_proc is not None and faktura_log is not None:
            _stop_process(faktura_proc, faktura_log)
        landing_server.shutdown()
        landing_server.server_close()
        landing_thread.join(timeout=5.0)


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as p:
        chromium = p.chromium.launch(headless=True)
        try:
            yield chromium
        finally:
            chromium.close()


@pytest.fixture
def context(browser: Browser) -> Iterator[BrowserContext]:
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.set_default_timeout(DEFAULT_TIMEOUT_MS)
    try:
        yield ctx
    finally:
        ctx.close()


@pytest.fixture
def page(context: BrowserContext) -> Page:
    return context.new_page()


def _attach_error_collectors(page: Page) -> tuple[list[str], list[str], list[tuple[int, str]]]:
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_responses: list[tuple[int, str]] = []

    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.on(
        "response",
        lambda resp: failed_responses.append((resp.status, resp.url)) if resp.status >= 400 else None,
    )
    return console_errors, page_errors, failed_responses


def _assert_og_image(page: Page, label: str) -> None:
    og_content = page.locator('meta[property="og:image"]').get_attribute("content")
    assert og_content and og_content.startswith("https://"), f"Missing/invalid og:image meta tag on {label}: {og_content!r}"
    if LIVE_MODE:
        og_resp = page.request.get(og_content)
        assert og_resp.status == 200, f"Expected HTTP 200 for og:image on {label} ({og_content}), got {og_resp.status}"


def test_landing_da_and_en_layout_links_and_responsive(page: Page, service_urls: dict[str, str]) -> None:
    base_url = service_urls["landing"].rstrip("/")
    console_errors, page_errors, failed_responses = _attach_error_collectors(page)

    viewports = [
        {"width": 320, "height": 640},
        {"width": 1280, "height": 900},
    ]
    pages = [
        ("/", "da", "/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf"),
        ("/en/", "en", "/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf"),
    ]

    for viewport in viewports:
        page.set_viewport_size(viewport)
        for path, expected_lang, expected_pdf_href in pages:
            resp = page.goto(f"{base_url}{path}", wait_until="load")
            assert resp is not None and resp.status == 200, f"Unexpected HTTP status for {path}: {resp}"

            assert page.locator("html").get_attribute("lang") == expected_lang
            assert page.locator("#workflow").count() == 1
            expect(page.locator("#workflow")).to_be_visible()

            # Trigger lazy-loaded workflow screenshot and wait for actual image decode.
            page.locator("#workflow img").scroll_into_view_if_needed()
            expect(page.locator("#workflow img")).to_be_visible()
            page.wait_for_function(
                "() => { const img = document.querySelector('#workflow img'); "
                "return Boolean(img && img.complete && img.naturalWidth > 0); }"
            )

            no_overflow = page.evaluate(
                "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
            )
            assert no_overflow, f"Horizontal overflow detected on {path} at {viewport}"

            assert page.locator('a[href*="hub.smithaalbaek.dk"]').count() >= 1
            assert page.locator('a[href*="faktura.smithaalbaek.dk"]').count() >= 1
            assert page.locator('a[href*="ordre.smithaalbaek.dk"]').count() >= 1
            assert page.locator('a[href*="github.com/Xemios/smithaalbaek-platform"]').count() >= 1
            assert page.locator(f'a[href="{expected_pdf_href}"]').count() >= 1
            _assert_og_image(page, f"landing{path}")

    # Verify 3-Door Hiring Menu, 2021-Present background strip, and French Factur-X callout.
    screenshot_dir = Path(SCREENSHOT_DIR) if SCREENSHOT_DIR else None
    if screenshot_dir is not None:
        screenshot_dir.mkdir(parents=True, exist_ok=True)

    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(f"{base_url}/", wait_until="load")
    expect(page.locator(".hiring-doors")).to_be_visible()
    expect(page.locator(".hiring-doors")).to_contain_text("Fuldtid")
    expect(page.locator(".hiring-doors")).to_contain_text("15–25 t/u")
    expect(page.locator(".hiring-doors")).to_contain_text("prøvesprint")
    expect(page.locator(".timeline-strip")).to_be_visible()
    expect(page.locator(".timeline-strip")).to_contain_text("2021")
    if screenshot_dir is not None:
        page.wait_for_timeout(150)
        page.screenshot(path=str(screenshot_dir / "landing-da-hero.png"), full_page=False)

    page.goto(f"{base_url}/en/", wait_until="load")
    expect(page.locator(".hiring-doors")).to_be_visible()
    expect(page.locator(".hiring-doors")).to_contain_text("Full-Time")
    expect(page.locator(".hiring-doors")).to_contain_text("15–25h/wk")
    expect(page.locator(".hiring-doors")).to_contain_text("Trial Sprint")
    expect(page.locator(".timeline-strip")).to_be_visible()
    expect(page.locator(".timeline-strip")).to_contain_text("2021")
    expect(page.locator(".fr-callout")).to_be_visible()
    assert page.locator('.fr-callout a[href*="faktura.smithaalbaek.dk/?lang=fr"]').count() >= 1

    # Verify unlisted /pilot/ page renders with 200, og:image, and zero overflow at 320px & 1280px.
    for viewport in viewports:
        page.set_viewport_size(viewport)
        pilot_resp = page.goto(f"{base_url}/pilot/", wait_until="load")
        assert pilot_resp is not None and pilot_resp.status == 200, f"Unexpected HTTP status for /pilot/: {pilot_resp}"
        no_overflow = page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        )
        assert no_overflow, f"Horizontal overflow detected on /pilot/ at {viewport}"
        _assert_og_image(page, "landing/pilot/")

    # Verify security.txt, OG cards, and all 4 PDFs resolve with HTTP 200.
    for asset_path in (
        "/.well-known/security.txt",
        "/og-card.png",
        "/og-card-en.png",
        "/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf",
        "/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf",
        "/Calvin-Smith-Aalbaek-Engineering-EN.pdf",
        "/Calvin-Smith-Aalbaek-Automation-ERP-DA.pdf",
    ):
        asset_resp = page.request.get(f"{base_url}{asset_path}")
        assert asset_resp.status == 200, f"Expected HTTP 200 for {asset_path}, got {asset_resp.status}"

    # Verify language switch links toggle DA <-> EN and update html[lang].
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{base_url}/", wait_until="load")
    assert page.locator("html").get_attribute("lang") == "da"

    page.locator('header a.nav__lang[href="/en/"]').click()
    page.wait_for_url(re.compile(r"/en/?$"))
    assert page.locator("html").get_attribute("lang") == "en"

    page.locator('header a.nav__lang[href="/"]').click()
    page.wait_for_url(re.compile(rf"^{re.escape(base_url)}/?$"))
    assert page.locator("html").get_attribute("lang") == "da"

    assert failed_responses == [], f"Unexpected HTTP >=400 responses on landing: {failed_responses}"
    assert console_errors == [], f"Unexpected console errors on landing: {console_errors}"
    assert page_errors == [], f"Unexpected page errors on landing: {page_errors}"


def test_faktura_auditor_end_to_end_flow(page: Page, service_urls: dict[str, str]) -> None:
    base_url = service_urls["faktura"].rstrip("/")
    console_errors, page_errors, failed_responses = _attach_error_collectors(page)

    resp = page.goto(f"{base_url}/", wait_until="load")
    assert resp is not None and resp.status == 200
    _assert_og_image(page, "faktura")

    expect(page.get_by_text(DEMO_BANNER_TEXT)).to_be_visible()
    expect(page.locator("#results-section")).to_be_visible()
    expect(page.locator("#run-audit-btn")).to_be_enabled()

    # Toggle active discount agreement table and verify 9 items.
    toggle_btn = page.locator("#toggle-agreement-btn")
    expect(toggle_btn).to_have_attribute("aria-expanded", "false")
    toggle_btn.click()
    expect(toggle_btn).to_have_attribute("aria-expanded", "true")
    expect(page.locator("#agreement-tbody tr")).to_have_count(9)

    # Select non-default sample button (index 1: Peppol VAT mismatch); click triggers auto-audit.
    with page.expect_response(lambda r: "/api/audit" in r.url and r.request.method == "POST") as audit_resp_info:
        page.locator("#sample-buttons button").nth(1).click()
    assert audit_resp_info.value.status == 200
    expect(page.locator("#run-audit-btn")).to_be_enabled()
    expect(page.locator("#results-section")).to_be_visible()
    expect(page.locator("#form-status")).to_contain_text("kontrolleret")

    # Verify KPI cards, findings, and invoice lines rendered.
    assert page.locator("#kpi-grid .kpi-box").count() >= 4
    assert page.locator("#findings-list .finding-item").count() >= 1
    assert page.locator("#lines-tbody tr").count() >= 1

    # Verify ARIA export tab switching and payload contents.
    page.locator("#tab-n8n").click()
    expect(page.locator("#tab-n8n")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-n8n")
    expect(page.locator("#export-preview")).to_contain_text("routingAction")

    page.locator("#tab-dispute").click()
    expect(page.locator("#tab-dispute")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-dispute")
    expect(page.locator("#export-preview")).to_contain_text(
        re.compile(r"reklamation|kreditnota|fakturakontrol|moms", re.IGNORECASE)
    )

    page.locator("#tab-uniconta").click()
    expect(page.locator("#tab-uniconta")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-uniconta")
    expect(page.locator("#export-preview")).to_contain_text("dk.smithaalbaek.uniconta.gl-daily-journal-draft.v1")
    expect(page.locator("#export-preview")).to_contain_text("csvPreview")

    page.locator("#tab-bc-ekomplet").click()
    expect(page.locator("#tab-bc-ekomplet")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-bc-ekomplet")
    expect(page.locator("#export-preview")).to_contain_text("dk.smithaalbaek.erp.bc-ekomplet-purchase-draft.v1")
    expect(page.locator("#export-preview")).to_contain_text("E-Komplet")

    page.locator("#tab-economic").click()
    expect(page.locator("#tab-economic")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-economic")
    expect(page.locator("#export-preview")).to_contain_text("financeVouchers")

    # Select 4th sample (Peppol BIS 3.0 <CreditNote> with line-level AllowanceCharge)
    with page.expect_response(lambda r: "/api/audit" in r.url and r.request.method == "POST") as cn_resp_info:
        page.locator("#sample-buttons button").nth(3).click()
    assert cn_resp_info.value.status == 200
    expect(page.locator("#invoice-standard-label")).to_contain_text("KRN-2027-0194")
    expect(page.locator("#overall-badge")).to_contain_text("Godkendt kreditnota")
    expect(page.locator("#export-preview")).to_contain_text("supplierCreditNote")

    # Verify ?lang=en bilingual UI + zero horizontal overflow at 320px & 1280px
    page.goto(f"{base_url}/?lang=en", wait_until="load")
    assert page.locator("html").get_attribute("lang") == "en"
    expect(page.locator("#lang-en-btn")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("h1")).to_contain_text("Invoice & Discount Auditor")
    _assert_no_horizontal_overflow(page, "faktura-en")

    # Verify ?lang=fr trilingual Factur-X UI, 4-item French EUR/20% TVA agreement, and French dispute email
    screenshot_dir = Path(SCREENSHOT_DIR) if SCREENSHOT_DIR else None
    if screenshot_dir is not None:
        screenshot_dir.mkdir(parents=True, exist_ok=True)
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(f"{base_url}/?lang=fr", wait_until="load")
    assert page.locator("html").get_attribute("lang") == "fr"
    expect(page.locator("#lang-fr-btn")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("h1")).to_contain_text("Factur-X")
    expect(page.locator("#results-section")).to_be_visible()
    expect(page.locator("#invoice-standard-label")).to_contain_text("Factur-X EN 16931")
    expect(page.locator("#invoice-standard-label")).to_contain_text("FX-2027-0842")
    expect(page.locator("#overall-badge")).to_contain_text("Écart détecté")
    expect(page.locator("#kpi-grid")).to_contain_text("379,00")
    expect(page.locator("#kpi-grid")).to_contain_text("454,80")
    if screenshot_dir is not None:
        page.wait_for_timeout(150)
        page.screenshot(path=str(screenshot_dir / "faktura-fr-facturx.png"), full_page=False)

    fr_toggle_btn = page.locator("#toggle-agreement-btn")
    fr_toggle_btn.click()
    expect(fr_toggle_btn).to_have_attribute("aria-expanded", "true")
    expect(page.locator("#agreement-tbody tr")).to_have_count(4)
    expect(page.locator("#agreement-note")).to_contain_text("20 %")

    page.locator("#tab-dispute").click()
    expect(page.locator("#tab-dispute")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#export-preview")).to_contain_text("Objet : Contrôle facture")
    expect(page.locator("#export-preview")).to_contain_text("demande d'avoir")
    expect(page.locator("#export-preview")).to_contain_text("FX-2027-0842")
    expect(page.locator("#export-preview")).to_contain_text("379,00 EUR HT")
    _assert_no_horizontal_overflow(page, "faktura-fr")

    # Switch back to DA for malformed-XML error-handling test below
    page.goto(f"{base_url}/?lang=da", wait_until="load")
    expect(page.locator("#results-section")).to_be_visible()

    # Confirm zero console/page/HTTP errors across all happy-path interactions.
    assert failed_responses == [], f"Unexpected HTTP >=400 responses on faktura-auditor: {failed_responses}"
    assert console_errors == [], f"Unexpected console errors on faktura-auditor: {console_errors}"
    assert page_errors == [], f"Unexpected page errors on faktura-auditor: {page_errors}"

    # Submit malformed NaN XML and verify readable Danish error (never [object Object]).
    valid_xml = page.locator("#xml-textarea").input_value()
    malformed_xml = re.sub(
        r"(<cbc:InvoicedQuantity[^>]*>)[^<]+",
        r"\g<1>NaN",
        valid_xml,
        count=1,
    )
    assert malformed_xml != valid_xml, "Expected sample XML to contain <cbc:InvoicedQuantity>"

    before_console = len(console_errors)
    before_failed = len(failed_responses)

    page.locator("#xml-textarea").fill(malformed_xml)
    page.locator("#run-audit-btn").click()

    form_status = page.locator("#form-status")
    expect(form_status).to_have_class(re.compile(r"\bis-error\b"))
    status_text = (form_status.text_content() or "").strip()
    assert status_text, "Expected readable error message in #form-status"
    assert "[object Object]" not in status_text
    assert "NaN" in status_text or "Ugyldigt tal" in status_text

    # Exactly one expected HTTP 422 response on /api/audit and at most Chromium's single 422 console log.
    new_failed = failed_responses[before_failed:]
    assert len(new_failed) == 1 and new_failed[0][0] == 422 and "/api/audit" in new_failed[0][1], (
        f"Expected single HTTP 422 from /api/audit, got: {new_failed}"
    )
    new_console = console_errors[before_console:]
    assert len(new_console) <= 1 and all("422" in err for err in new_console), (
        f"Unexpected console errors after NaN XML: {new_console}"
    )
    assert page_errors == [], f"Unexpected page errors after NaN XML: {page_errors}"

    # Clear form and verify reset produces zero additional errors.
    after_neg_console = len(console_errors)
    after_neg_failed = len(failed_responses)
    page.locator("#clear-xml-btn").click()
    expect(page.locator("#xml-textarea")).to_have_value("")
    expect(page.locator("#results-section")).to_be_hidden()
    assert console_errors[after_neg_console:] == [], (
        f"Unexpected console errors after reset: {console_errors[after_neg_console:]}"
    )
    assert failed_responses[after_neg_failed:] == [], (
        f"Unexpected HTTP >=400 responses after reset: {failed_responses[after_neg_failed:]}"
    )
    assert page_errors == [], f"Unexpected page errors after reset: {page_errors}"


def test_ordre_parser_end_to_end_flow(page: Page, service_urls: dict[str, str]) -> None:
    base_url = service_urls["ordre"].rstrip("/")
    console_errors, page_errors, failed_responses = _attach_error_collectors(page)

    resp = page.goto(f"{base_url}/", wait_until="load")
    assert resp is not None and resp.status == 200
    _assert_og_image(page, "ordre")

    expect(page.get_by_text(DEMO_BANNER_TEXT)).to_be_visible()
    expect(page.locator("#results-section")).to_be_visible()
    expect(page.locator("#parse-btn")).to_be_enabled()

    # Toggle catalog table and verify 10 items.
    toggle_btn = page.locator("#toggle-catalog-btn")
    expect(toggle_btn).to_have_attribute("aria-expanded", "false")
    toggle_btn.click()
    expect(toggle_btn).to_have_attribute("aria-expanded", "true")
    expect(page.locator("#catalog-tbody tr")).to_have_count(10)

    # Select non-default sample button (index 1: El project discount & week delivery); click triggers auto-parse.
    with page.expect_response(lambda r: "/api/parse" in r.url and r.request.method == "POST") as parse_resp_info:
        page.locator("#sample-buttons button").nth(1).click()
    assert parse_resp_info.value.status == 200
    expect(page.locator("#parse-btn")).to_be_enabled()
    expect(page.locator("#results-section")).to_be_visible()
    expect(page.locator("#form-status")).to_contain_text("Udtrukket")

    # Verify extracted lines and QA flags rendered.
    assert page.locator("#lines-tbody tr").count() >= 1
    assert page.locator("#flags-list .finding-item").count() >= 1

    # Verify ARIA export tab switching and payload contents.
    page.locator("#tab-bc").click()
    expect(page.locator("#tab-bc")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-bc")
    expect(page.locator("#export-preview")).to_contain_text("totals")

    page.locator("#tab-n8n").click()
    expect(page.locator("#tab-n8n")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-n8n")
    expect(page.locator("#export-preview")).to_contain_text("routingDecision")

    page.locator("#tab-economic").click()
    expect(page.locator("#tab-economic")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-economic")
    expect(page.locator("#export-preview")).to_contain_text("lines")

    # Select 4th sample (FR/EN B2B export order with EAN-13 & French pack multiplier)
    with page.expect_response(lambda r: "/api/parse" in r.url and r.request.method == "POST") as fr_resp_info:
        page.locator("#sample-buttons button").nth(3).click()
    assert fr_resp_info.value.status == 200
    expect(page.locator("#order-meta-eyebrow")).to_contain_text("PO-FR-2027-0412")
    expect(page.locator("#lines-tbody")).to_contain_text("VVS-773100")
    expect(page.locator("#lines-tbody")).to_contain_text("VVS-118450")
    expect(page.locator("#lines-tbody")).to_contain_text("VVS-309210")

    # Verify ?lang=en bilingual UI + zero horizontal overflow at 320px & 1280px
    page.goto(f"{base_url}/?lang=en", wait_until="load")
    assert page.locator("html").get_attribute("lang") == "en"
    expect(page.locator("#lang-en-btn")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("h1")).to_contain_text("Structured ERP Draft")
    _assert_no_horizontal_overflow(page, "ordre-en")

    # Return to DA for edge-case assertions below
    page.goto(f"{base_url}/?lang=da", wait_until="load")
    expect(page.locator("#results-section")).to_be_visible()

    # Edge-case email with thousands separator (1.000 stk) and unit mismatch (10 m vs RL).
    page.locator("#email-body").fill("- 1.000 stk VVS-309210\n- 10 m NOIKLX 5G2,5\nLevering 2027-01-12")
    with page.expect_response(lambda r: "/api/parse" in r.url and r.request.method == "POST") as edge_resp_info:
        page.locator("#parse-btn").click()
    assert edge_resp_info.value.status == 200

    first_row = page.locator("#lines-tbody tr").first
    expect(first_row).to_contain_text("VVS-309210")
    expect(first_row).to_contain_text("1.000 STK")
    expect(first_row).to_contain_text("170.500,00")

    expect(page.locator("#flags-list")).to_contain_text(
        re.compile(r"UNIT_MISMATCH|matcher ikke katalogets|enhed.*matcher ikke", re.IGNORECASE)
    )
    expect(page.locator("#flags-list")).to_contain_text("EL-108420")

    # Clear form and verify reset.
    page.locator("#clear-btn").click()
    expect(page.locator("#email-body")).to_have_value("")
    expect(page.locator("#results-section")).to_be_hidden()

    assert failed_responses == [], f"Unexpected HTTP >=400 responses on ordre-parser: {failed_responses}"
    assert console_errors == [], f"Unexpected console errors on ordre-parser: {console_errors}"
    assert page_errors == [], f"Unexpected page errors on ordre-parser: {page_errors}"


def _assert_no_horizontal_overflow(page: Page, label: str) -> None:
    for vp in ({"width": 320, "height": 640}, {"width": 1280, "height": 800}):
        page.set_viewport_size(vp)
        page.wait_for_timeout(120)
        overflow_info = page.evaluate(
            "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
        )
        assert overflow_info["scrollWidth"] <= overflow_info["innerWidth"] + 1, (
            f"Horizontal overflow on ops-hub {label} at {vp}: {overflow_info}"
        )


def test_ops_hub_e2e(page: Page, service_urls: dict[str, str]) -> None:
    if "hub" not in service_urls:
        pytest.skip("ops-hub E2E requires E2E_LIVE=1 or DATABASE_URL + built apps/ops-hub-ui/dist")

    base_url = service_urls["hub"].rstrip("/")
    console_errors, page_errors, failed_responses = _attach_error_collectors(page)
    screenshot_dir = Path(SCREENSHOT_DIR) if SCREENSHOT_DIR else None
    if screenshot_dir is not None:
        screenshot_dir.mkdir(parents=True, exist_ok=True)

    page.set_viewport_size({"width": 1280, "height": 800})
    api_health_resp = page.request.get(f"{base_url}/api/health")
    assert api_health_resp.status == 200, f"Expected HTTP 200 from /api/health, got {api_health_resp.status}"

    # Verify ?lang=en boots directly in English (guided bar + telemetry heading).
    page.goto(f"{base_url}/?lang=en", wait_until="load")
    _assert_og_image(page, "hub")
    expect(page.locator('button[lang="en"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#overview-title")).to_contain_text("Live telemetry")
    expect(page.get_by_text("Try in 30 seconds")).to_be_visible()

    with page.expect_response(lambda r: "/api/telemetry/summary" in r.url and r.request.method == "GET") as sum_info:
        resp = page.goto(f"{base_url}/?lang=da", wait_until="load")
    assert resp is not None and resp.status == 200
    assert sum_info.value.status == 200

    # --- Overview tab: live PostgreSQL 16 + pgvector + healthy siblings ---
    expect(page.get_by_text(DEMO_BANNER_TEXT)).to_be_visible()
    expect(page.locator("#panel-overview")).to_contain_text("PostgreSQL 16")
    expect(page.locator("#panel-overview")).to_contain_text("pgvector aktiv")
    for svc in ("faktura-auditor", "ordre-parser", "ops-hub-api"):
        card = page.get_by_test_id(f"service-{svc}")
        expect(card).to_be_visible()
        expect(card).to_contain_text("OK")

    # Bilingual DA <-> EN toggle check.
    page.locator('button[lang="en"]').click()
    expect(page.locator('button[lang="en"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#overview-title")).to_contain_text("Live telemetry")
    expect(page.locator("#panel-overview")).to_contain_text("pgvector enabled")

    page.locator('button[lang="da"]').click()
    expect(page.locator('button[lang="da"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#overview-title")).to_contain_text("Live telemetri")

    _assert_no_horizontal_overflow(page, "overview")
    if screenshot_dir is not None:
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(150)
        page.screenshot(path=str(screenshot_dir / "hub-overview.png"), full_page=False)

    # --- RAG tab: hybrid query + citations + prompt injection + eval scorecard ---
    page.locator("#tab-rag").click()
    expect(page.locator("#tab-rag")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#rag-title")).to_be_visible()

    with page.expect_response(lambda r: "/api/rag/query" in r.url and r.request.method == "POST") as rag_info:
        page.get_by_role("button", name="Moms (DA)").click()
    assert rag_info.value.status == 200
    rag_payload = rag_info.value.json()
    assert rag_payload["citations"][0]["chunk_id"] == "moms-25-procent-beregning", (
        f"Expected Moms (DA) top hit moms-25-procent-beregning, got: {rag_payload['citations'][:3]}"
    )
    assert "25 %" in rag_payload["answer"], f"Expected '25 %' in Danish answer: {rag_payload['answer']!r}"
    expect(page.locator("#panel-rag")).to_contain_text("Forankret i kilder")
    expect(page.locator("#panel-rag")).to_contain_text("moms-25-procent-beregning")
    expect(page.locator("#panel-rag")).to_contain_text("25 %")
    expect(page.locator("#panel-rag ol li").first).to_be_visible()
    expect(page.locator("#panel-rag")).to_contain_text("RRF-score")

    # Run Eval Scorecard (Precision@3 & MRR).
    with page.expect_response(lambda r: "/api/rag/evals" in r.url and r.request.method == "GET") as eval_info:
        page.get_by_role("button", name="Kør evaluering").click()
    assert eval_info.value.status == 200
    expect(page.locator("#panel-rag")).to_contain_text("Precision@3")
    expect(page.locator("#panel-rag")).to_contain_text("MRR")
    expect(page.locator("#panel-rag")).to_contain_text("28 af 28 testcases bestået")

    _assert_no_horizontal_overflow(page, "rag-answered")
    if screenshot_dir is not None:
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(150)
        page.screenshot(path=str(screenshot_dir / "hub-rag.png"), full_page=False)

    # Run prompt-injection test -> blocked indicator.
    with page.expect_response(lambda r: "/api/rag/query" in r.url and r.request.method == "POST") as inj_info:
        page.get_by_role("button", name="Test prompt-injection").click()
    assert inj_info.value.status == 200
    expect(page.locator("#panel-rag")).to_contain_text("Prompt-injection opdaget og blokeret")
    _assert_no_horizontal_overflow(page, "rag-injection")

    # --- Webhooks tab: 201 valid, 401 tamper, 200 duplicate, 202 DLQ, Replay -> replayed ---
    page.locator("#tab-webhooks").click()
    expect(page.locator("#tab-webhooks")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#wh-title")).to_be_visible()

    switches = page.locator('#panel-webhooks input[role="switch"]')
    simulate_switch = switches.nth(0)
    tamper_switch = switches.nth(1)
    key_input = page.locator('#panel-webhooks input[autocomplete="off"]')

    # 1) Valid signed webhook -> 201 processed.
    unique_prefix = f"e2e-{int(time.time())}"
    valid_key = f"{unique_prefix}-ok"
    key_input.fill(valid_key)
    with page.expect_response(lambda r: "/api/webhooks/ingest" in r.url and r.request.method == "POST") as wh_ok:
        page.get_by_role("button", name="Signér og send").click()
    assert wh_ok.value.status == 201
    expect(page.locator("#panel-webhooks")).to_contain_text("201 Behandlet")

    # 2) Duplicate idempotency key -> 200 deduplicated.
    with page.expect_response(lambda r: "/api/webhooks/ingest" in r.url and r.request.method == "POST") as wh_dup:
        page.get_by_role("button", name="Send duplikeret nøgle").click()
    assert wh_dup.value.status == 200
    expect(page.locator("#panel-webhooks")).to_contain_text("200 Dedupliceret")

    # 3) Tampered payload after signing -> intentional 401 rejection.
    before_tamper_failed = len(failed_responses)
    before_tamper_console = len(console_errors)
    tamper_key = f"{unique_prefix}-tamper"
    key_input.fill(tamper_key)
    tamper_switch.check()
    with page.expect_response(lambda r: "/api/webhooks/ingest" in r.url and r.request.method == "POST") as wh_401:
        page.get_by_role("button", name="Signér og send").click()
    assert wh_401.value.status == 401
    expect(page.locator("#panel-webhooks")).to_contain_text("401 Afvist")
    tamper_switch.uncheck()

    tamper_failed = failed_responses[before_tamper_failed:]
    assert len(tamper_failed) == 1 and tamper_failed[0][0] == 401 and "/api/webhooks/ingest" in tamper_failed[0][1], (
        f"Expected single HTTP 401 from /api/webhooks/ingest, got: {tamper_failed}"
    )
    tamper_console = console_errors[before_tamper_console:]
    assert len(tamper_console) <= 1 and all("401" in err for err in tamper_console), (
        f"Unexpected console errors after tampered HMAC: {tamper_console}"
    )
    # Remove the expected 401 so final assertions enforce zero unexpected errors.
    del failed_responses[before_tamper_failed:]
    del console_errors[before_tamper_console:]

    # 4) Simulated downstream ERP 503 -> 202 DLQ.
    dlq_key = f"{unique_prefix}-dlq"
    key_input.fill(dlq_key)
    simulate_switch.check()
    with page.expect_response(lambda r: "/api/webhooks/ingest" in r.url and r.request.method == "POST") as wh_dlq:
        page.get_by_role("button", name="Signér og send").click()
    assert wh_dlq.value.status == 202
    expect(page.locator("#panel-webhooks")).to_contain_text("202 DLQ")
    simulate_switch.uncheck()

    # Wait for the newly created DLQ row and screenshot before replaying it.
    dlq_row = page.locator("#panel-webhooks tbody tr", has_text=dlq_key)
    expect(dlq_row).to_be_visible()
    expect(dlq_row).to_contain_text("DLQ")

    _assert_no_horizontal_overflow(page, "webhooks")
    if screenshot_dir is not None:
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(150)
        page.screenshot(path=str(screenshot_dir / "hub-webhooks.png"), full_page=False)

    # 5) Replay the newly created DLQ row -> transitions to "Genafspillet" (replayed).
    with page.expect_response(lambda r: "/replay" in r.url and r.request.method == "POST") as replay_info:
        dlq_row.get_by_role("button", name=re.compile(r"Genafspil fra DLQ")).click()
    assert replay_info.value.status == 200
    expect(dlq_row).to_contain_text("Genafspillet")

    # --- Blueprints tab: Power Automate, Make, n8n valid JSON ---
    page.locator("#tab-blueprints").click()
    expect(page.locator("#tab-blueprints")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#bp-title")).to_be_visible()

    for btn_name in (
        "Microsoft Power Automate (Logic Apps JSON)",
        "Make.com Blueprint JSON",
        "n8n Workflow JSON",
    ):
        page.get_by_role("button", name=btn_name).click()
        code_el = page.locator("#panel-blueprints pre code")
        expect(code_el).to_be_visible()
        raw_json = code_el.text_content() or ""
        parsed = json.loads(raw_json)
        assert isinstance(parsed, dict) and parsed, f"Expected non-empty JSON object for {btn_name}"

    _assert_no_horizontal_overflow(page, "blueprints")

    assert failed_responses == [], f"Unexpected HTTP >=400 responses on ops-hub: {failed_responses}"
    assert console_errors == [], f"Unexpected console errors on ops-hub: {console_errors}"
    assert page_errors == [], f"Unexpected page errors on ops-hub: {page_errors}"
