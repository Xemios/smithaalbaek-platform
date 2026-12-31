"""Playwright headless Chromium end-to-end tests for smithaalbaek-platform.

Modes:
  - Default (CI / local): launches ephemeral-port background servers for
    landing/ (static HTTP), apps/faktura-auditor (uvicorn subprocess), and
    apps/ordre-parser (uvicorn subprocess). Using subprocesses avoids
    sys.modules["app"] collisions because both FastAPI services share the
    top-level package name ``app``.
  - Live (E2E_LIVE=1): skips local servers and runs the exact same browser
    checks against https://smithaalbaek.dk, https://faktura.smithaalbaek.dk,
    and https://ordre.smithaalbaek.dk.
"""

from __future__ import annotations

import functools
import http.server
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

# In production these static assets are served from the landing web root.
EXTRA_LANDING_ASSETS = {
    "/n8n-workflow-screenshot.png": REPO_ROOT / "workflows" / "n8n-workflow-screenshot.png",
    "/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf": REPO_ROOT / "pdf" / "Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf",
    "/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf": REPO_ROOT / "pdf" / "Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf",
}

LIVE_MODE = os.getenv("E2E_LIVE", "").strip().lower() in {"1", "true", "yes"}
LIVE_URLS = {
    "landing": "https://smithaalbaek.dk",
    "faktura": "https://faktura.smithaalbaek.dk",
    "ordre": "https://ordre.smithaalbaek.dk",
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
    timeout: float = 20.0,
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


def _start_landing_server() -> tuple[http.server.ThreadingHTTPServer, threading.Thread, str]:
    handler = functools.partial(_LandingHandler, directory=str(LANDING_DIR))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    _wait_for_health(f"{base_url}/")
    return server, thread, base_url


def _start_uvicorn_service(app_dir: Path) -> tuple[subprocess.Popen[bytes], IO[str], str]:
    port = _find_free_port()
    log_file = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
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
    """Return base URLs for landing, faktura-auditor, and ordre-parser."""
    if LIVE_MODE:
        yield dict(LIVE_URLS)
        return

    landing_server, landing_thread, landing_url = _start_landing_server()
    faktura_proc: subprocess.Popen[bytes] | None = None
    faktura_log: IO[str] | None = None
    ordre_proc: subprocess.Popen[bytes] | None = None
    ordre_log: IO[str] | None = None
    try:
        faktura_proc, faktura_log, faktura_url = _start_uvicorn_service(FAKTURA_DIR)
        ordre_proc, ordre_log, ordre_url = _start_uvicorn_service(ORDRE_DIR)
        yield {
            "landing": landing_url,
            "faktura": faktura_url,
            "ordre": ordre_url,
        }
    finally:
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

            assert page.locator('a[href*="faktura.smithaalbaek.dk"]').count() >= 1
            assert page.locator('a[href*="ordre.smithaalbaek.dk"]').count() >= 1
            assert page.locator('a[href*="github.com/Xemios/smithaalbaek-platform"]').count() >= 1
            assert page.locator(f'a[href="{expected_pdf_href}"]').count() >= 1

    # Verify both PDFs resolve with HTTP 200.
    for pdf_path in (
        "/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf",
        "/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf",
    ):
        pdf_resp = page.request.get(f"{base_url}{pdf_path}")
        assert pdf_resp.status == 200, f"Expected HTTP 200 for {pdf_path}, got {pdf_resp.status}"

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

    page.locator("#tab-economic").click()
    expect(page.locator("#tab-economic")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#panel-export")).to_have_attribute("aria-labelledby", "tab-economic")
    expect(page.locator("#export-preview")).to_contain_text("financeVouchers")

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
