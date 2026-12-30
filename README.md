# smithaalbaek.dk — Danske SMV Back-Office & ERP Automationsdemoer

Produktionskørende portefølje og to interaktive danske SMV-demoer bygget af **Calvin Smith Aalbaek**.

Alle demoer anvender **100 % fiktive danske data**, gemmer ikke brugerinput og kører i isolerede, read-only Docker-containere bag Caddy HTTPS.

## Live miljøer

| Tjeneste | URL | Beskrivelse |
| --- | --- | --- |
| **Portefølje & 1-sides PDF** | https://smithaalbaek.dk | Dansk oversigtsside med links til begge demoer og 1-sides Profil & Projekter PDF |
| **Faktura- & Rabataftale-Revisor** | https://faktura.smithaalbaek.dk | OIOUBL 2.02 / Peppol BIS 3.0 XML-fakturakontrol mod grossist-rabataftaler → e-conomic kladde & n8n webhook |
| **Ordre-mail → ERP-kladde & QA** | https://ordre.smithaalbaek.dk | Deterministisk dansk B2B ordre-mail parser (SKU, pakkemultiplikatorer, leveringsdato, QA-flag) → e-conomic / BC / Uniconta & n8n |

## Arkitektur & sikkerhedshygiejne

- **Backend:** Python 3.12 + FastAPI + Pydantic v2 (`Decimal`-regning på finansielle beløb, XXE-sikret XML-parsing via `defusedxml`).
- **Containere:** Non-root bruger (`app`), `read_only: true`, `no-new-privileges:true`, bundet lokalt til `127.0.0.1:8101` / `127.0.0.1:8102`, indbygget `/health` healthcheck.
- **Reverse proxy:** Caddy med automatisk HTTPS (HTTP/2 & HTTP/3), HSTS, CSP og sikkerhedsheadere.
- **Tilgængelighed:** Semantisk HTML (`lang="da"`), skip-links, tastaturnavigation, `aria-live`, høj kontrast (WCAG 2.1 AA).

## Lokal udvikling & test

```bash
# Kør tests for begge tjenester
cd apps/faktura-auditor && pytest -v
cd ../ordre-parser && pytest -v

# Start begge tjenester med Docker Compose
docker compose up -d --build
curl -sf http://127.0.0.1:8101/health
curl -sf http://127.0.0.1:8102/health
```
