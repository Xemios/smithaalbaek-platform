"use strict";

(() => {
  const LANG_STORAGE_KEY = "smithaalbaek-demo-lang";

  const I18N = {
    da: {
      docTitle: "Faktura- & Rabataftale-Revisor — OIOUBL / Peppol XML | Calvin Smith Aalbaek",
      skip: "Spring til hovedindhold",
      banner: "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek",
      navHome: "← Oversigt",
      navOrdre: "Ordre-mail demo",
      navHub: "Ops & RAG Hub",
      heroTitle: "Dansk Faktura- & Rabataftale-Revisor",
      heroLead:
        "Kontrollerer elektroniske grossistfakturaer og kreditnotaer mod aftalte nettopriser, linjerabatter (AllowanceCharge), uaftalte gebyrer og 25 % dansk moms — og genererer klar e-conomic leverandørkladde samt n8n webhook-payload.",
      chip1: "Pris-, rabat- & CreditNote-kontrol",
      chip2: "25 % moms- & Decimal-regnekontrol",
      chip3: "XXE-sikret XML-parser (defusedxml)",
      sec1Title: "1. Vælg prøvefaktura eller indlæs egen XML",
      sec1Sub:
        "1-klik syntetiske OIOUBL / Peppol XML-eksempler (inkl. CreditNote & AllowanceCharge) — eller upload din egen XML-fil.",
      agreementNote: "Pristolerance: 0,50 kr. eller 0,5 % · Forventet moms: 25 % · Uaftalte gebyrer afvises.",
      showAgreement: (n) => `Vis aktiv rabataftale (${n} varer)`,
      hideAgreement: (n) => `Skjul aktiv rabataftale (${n} varer)`,
      thSku: "Varenr.",
      thDesc: "Varebeskrivelse",
      thUnit: "Enhed",
      thListPrice: "Listepris",
      thDiscount: "Rabat",
      thNetPrice: "Aftalt netto",
      thAccount: "e-conomic konto",
      lblUpload: "Upload XML-fil (valgfrit, maks. 512 KB)",
      lblJournal: "e-conomic kladdenr.",
      lblProject: "Sags-/projektnr. (overstyr)",
      phProject: "F.eks. SAG-2027-104",
      lblXml: "OIOUBL / Peppol XML-indhold",
      btnRun: "Kør fakturakontrol",
      btnClear: "Ryd felt",
      sec2Title: "2. Kontrolresultat",
      findingsTitle: "Fundne afvigelser & bemærkninger",
      linesTitle: "Linjekontrol mod rabataftale",
      thLine: "Linje",
      thItem: "Varenr. & beskrivelse",
      thQty: "Antal",
      thBilled: "Faktureret pris",
      thAgreed: "Aftalt netto",
      thDiscPair: "Rabat (fakt./aft.)",
      thVat: "Moms",
      thOver: "Overfakturering",
      thStatus: "Status",
      sec3Title: "3. Eksport til e-conomic, n8n & leverandør",
      sec3Sub: "Klar til direkte integration i bogføringsflow eller reklamationsmail.",
      btnCopy: "Kopiér indhold",
      btnCopied: "Kopieret!",
      btnDownload: "Download fil",
      tabEco: "e-conomic kladde (JSON)",
      tabN8n: "n8n Webhook Payload (JSON)",
      tabDispute: "Reklamationsmail (tekst)",
      footerCopy: "Bygget af Calvin Smith Aalbaek · 100 % fiktive danske testdata · Ingen data gemmes på serveren.",
      errEmptyXml: "Indsæt eller upload en gyldig OIOUBL/Peppol XML-faktura først.",
      errJournal: "e-conomic kladdenr. skal være et heltal mellem 1 og 999.",
      statusRunning: "Kontrollerer faktura mod rabataftale og momssatser...",
      statusDone: (num) => `Faktura ${num} kontrolleret.`,
      statusCleared: "Feltet er ryddet.",
      errAudit: "Kunne ikke kontrollere XML-fakturaen.",
      errLoad: "Kunne ikke indlæse prøvefakturaer fra serveren.",
      errFileSize: "XML-filen er for stor (maks. 512 KB).",
      errFileRead: "Kunne ikke læse den valgte XML-fil.",
      errCopy: "Kunne ikke kopiere automatisk — teksten er markeret, tryk Ctrl+C / Cmd+C.",
      kpiOver: "Overfakturering ekskl. moms",
      kpiOverSub: (v) => `${v} inkl. moms`,
      kpiVat: "Momsafvigelse",
      kpiVatSub: (inv, exp) => `Faktureret ${inv} / forventet ${exp}`,
      kpiTotal: "Fakturatotal inkl. moms",
      kpiTotalCredit: "Kreditnotatotal inkl. moms",
      kpiTotalSub: (v) => `${v} ekskl. moms`,
      kpiLines: "Kontrollerede linjer",
      kpiLinesVal: (n) => `${n} linjer`,
      kpiLinesSub: (c, w) => `${c} kritiske · ${w} advarsler`,
      metaSupplier: "Leverandør",
      metaCustomer: "Kunde",
      metaDate: "Fakturadato",
      metaDue: "Forfald",
      metaNone: "Ikke angivet",
      metaRef: "Sags-/ordreref.",
      metaBillingRef: "Krediterer faktura",
      metaNoRef: "Ingen",
      recPrefix: "Anbefalet handling: ",
      noFindingsTitle: "Ingen afvigelser fundet",
      noFindingsDetail: "Alle priser, rabatsatser, momsbeløb og totaler stemmer overens med den aktive rabataftale.",
      sevCritical: "KRITISK",
      sevWarning: "ADVARSEL",
      sevInfo: "INFO",
      vatMissing: "Mangler",
      notInAgreement: "Ikke i aftale",
      stOk: "OK",
      stWarn: "Kontrol",
      stErr: "Afvigelse",
      noDispute: "Ingen kritiske pris- eller momsafvigelser fundet på denne faktura — ingen reklamation nødvendig.",
      docInvoice: "Faktura",
      docCreditNote: "Kreditnota",
      statusLabels: {
        approved: "Godkendt — klar til e-conomic kladde",
        approvedCredit: "Godkendt kreditnota — klar til e-conomic kladde",
        review_required: "Kræver hurtig gennemgang",
        discrepancy_found: "Afvigelse fundet — tilbagehold betaling",
        discrepancyCredit: "Kreditnota-afvigelse fundet — afvent afklaring",
      },
    },
    en: {
      docTitle: "Invoice & Discount Agreement Auditor — OIOUBL / Peppol XML | Calvin Smith Aalbaek",
      skip: "Skip to main content",
      banner: "Interactive demo (synthetic data) — Calvin Smith Aalbaek",
      navHome: "← Portfolio",
      navOrdre: "Order-email demo",
      navHub: "Ops & RAG Hub",
      heroTitle: "OIOUBL / Peppol XML Invoice & Discount Auditor",
      heroLead:
        "Audits electronic B2B supplier invoices and credit notes against contracted net prices, line-level allowances (AllowanceCharge), unagreed fees, and 25% Danish VAT — exporting balanced e-conomic draft JSON and n8n webhook payloads.",
      chip1: "Price, AllowanceCharge & CreditNote checks",
      chip2: "25% VAT & exact Decimal math",
      chip3: "XXE-safe XML parser (defusedxml)",
      sec1Title: "1. Choose a sample XML or upload your own",
      sec1Sub:
        "1-click synthetic OIOUBL / Peppol XML presets (incl. CreditNote & line-level AllowanceCharge) — or upload any UBL XML file.",
      agreementNote: "Price tolerance: 0.50 DKK or 0.5% · Expected VAT: 25% · Unagreed surcharges rejected.",
      showAgreement: (n) => `Show active discount agreement (${n} items)`,
      hideAgreement: (n) => `Hide active discount agreement (${n} items)`,
      thSku: "SKU",
      thDesc: "Item description",
      thUnit: "Unit",
      thListPrice: "List price",
      thDiscount: "Discount",
      thNetPrice: "Agreed net",
      thAccount: "e-conomic acct",
      lblUpload: "Upload XML file (optional, max 512 KB)",
      lblJournal: "e-conomic journal #",
      lblProject: "Project / job ref (override)",
      phProject: "e.g. SAG-2027-104",
      lblXml: "OIOUBL / Peppol XML payload",
      btnRun: "Run invoice audit",
      btnClear: "Clear",
      sec2Title: "2. Audit Result",
      findingsTitle: "Detected Discrepancies & Findings",
      linesTitle: "Line-by-Line Agreement Audit",
      thLine: "Line",
      thItem: "SKU & description",
      thQty: "Qty",
      thBilled: "Billed unit price",
      thAgreed: "Agreed net",
      thDiscPair: "Discount (eff./agr.)",
      thVat: "VAT",
      thOver: "Overcharge",
      thStatus: "Status",
      sec3Title: "3. Export to e-conomic, n8n & Supplier",
      sec3Sub: "Ready for direct ERP draft integration or supplier credit-note dispute routing.",
      btnCopy: "Copy content",
      btnCopied: "Copied!",
      btnDownload: "Download file",
      tabEco: "e-conomic Draft (JSON)",
      tabN8n: "n8n Webhook Payload (JSON)",
      tabDispute: "Supplier Dispute Draft (DA)",
      footerCopy: "Built by Calvin Smith Aalbaek · 100% synthetic Danish test data · Zero server-side data retention.",
      errEmptyXml: "Paste or upload a valid OIOUBL/Peppol XML document first.",
      errJournal: "Journal number must be an integer between 1 and 999.",
      statusRunning: "Auditing XML document against discount agreement and VAT rules...",
      statusDone: (num) => `Document ${num} audited.`,
      statusCleared: "Editor cleared.",
      errAudit: "Failed to audit XML document.",
      errLoad: "Failed to load sample XML documents from server.",
      errFileSize: "XML file exceeds 512 KB limit.",
      errFileRead: "Could not read selected XML file.",
      errCopy: "Auto-copy unavailable — text selected, press Ctrl+C / Cmd+C.",
      kpiOver: "Overcharge excl. VAT",
      kpiOverSub: (v) => `${v} incl. VAT`,
      kpiVat: "VAT discrepancy",
      kpiVatSub: (inv, exp) => `Billed ${inv} / expected ${exp}`,
      kpiTotal: "Invoice total incl. VAT",
      kpiTotalCredit: "Credit note total incl. VAT",
      kpiTotalSub: (v) => `${v} excl. VAT`,
      kpiLines: "Lines audited",
      kpiLinesVal: (n) => `${n} lines`,
      kpiLinesSub: (c, w) => `${c} critical · ${w} warnings`,
      metaSupplier: "Supplier",
      metaCustomer: "Customer",
      metaDate: "Issue date",
      metaDue: "Due date",
      metaNone: "Not specified",
      metaRef: "Order / job ref",
      metaBillingRef: "Credits invoice",
      metaNoRef: "None",
      recPrefix: "Recommended action: ",
      noFindingsTitle: "No discrepancies detected",
      noFindingsDetail: "All unit prices, line allowances, VAT rates, and header totals match the active supplier agreement.",
      sevCritical: "CRITICAL",
      sevWarning: "WARNING",
      sevInfo: "INFO",
      vatMissing: "Missing",
      notInAgreement: "Not in agreement",
      stOk: "OK",
      stWarn: "Review",
      stErr: "Discrepancy",
      noDispute: "No critical price or VAT discrepancies found — no supplier dispute required.",
      docInvoice: "Invoice",
      docCreditNote: "CreditNote",
      statusLabels: {
        approved: "Approved — ready for e-conomic draft",
        approvedCredit: "Approved CreditNote — ready for e-conomic draft",
        review_required: "Quick review required",
        discrepancy_found: "Discrepancy found — hold payment",
        discrepancyCredit: "CreditNote discrepancy — hold reconciliation",
      },
      recommendedEn: {
        approved: "All lines, allowances, and VAT rates match the agreement 100%. Ready for automated e-conomic draft creation.",
        approvedCredit: "CreditNote matches contracted net prices, line allowances, and VAT 100%. Ready for balanced reversal in e-conomic.",
        review_required: "No price or VAT errors on contracted items, but one or more lines require manual confirmation.",
        discrepancy_found: "Hold voucher in e-conomic journal for approval and send supplier dispute requesting a credit note before posting.",
        discrepancyCredit: "Hold CreditNote for review and request a corrected credit amount or VAT rate before reconciliation.",
      },
    },
  };

  function detectInitialLang() {
    const params = new URLSearchParams(window.location.search);
    const q = (params.get("lang") || "").toLowerCase();
    if (q === "en" || q === "da") {
      try {
        window.localStorage.setItem(LANG_STORAGE_KEY, q);
      } catch {
        // ignore storage errors
      }
      return q;
    }
    try {
      const saved = (window.localStorage.getItem(LANG_STORAGE_KEY) || "").toLowerCase();
      if (saved === "en" || saved === "da") return saved;
    } catch {
      // ignore storage errors
    }
    return "da";
  }

  const state = {
    lang: detectInitialLang(),
    samples: [],
    agreement: null,
    selectedSampleId: null,
    lastResult: null,
    activeExport: "economic",
  };

  const els = {
    sampleButtons: document.getElementById("sample-buttons"),
    toggleAgreementBtn: document.getElementById("toggle-agreement-btn"),
    agreementPanel: document.getElementById("agreement-panel"),
    agreementTitle: document.getElementById("agreement-title"),
    agreementTbody: document.getElementById("agreement-tbody"),
    xmlFileInput: document.getElementById("xml-file-input"),
    journalInput: document.getElementById("journal-input"),
    projectInput: document.getElementById("project-input"),
    xmlTextarea: document.getElementById("xml-textarea"),
    xmlSizeHint: document.getElementById("xml-size-hint"),
    auditForm: document.getElementById("audit-form"),
    runAuditBtn: document.getElementById("run-audit-btn"),
    clearXmlBtn: document.getElementById("clear-xml-btn"),
    formStatus: document.getElementById("form-status"),
    resultsSection: document.getElementById("results-section"),
    invoiceStandardLabel: document.getElementById("invoice-standard-label"),
    overallBadge: document.getElementById("overall-badge"),
    kpiGrid: document.getElementById("kpi-grid"),
    invoiceMetaBar: document.getElementById("invoice-meta-bar"),
    recommendedAction: document.getElementById("recommended-action"),
    findingsList: document.getElementById("findings-list"),
    linesTbody: document.getElementById("lines-tbody"),
    exportPreview: document.getElementById("export-preview"),
    exportPanel: document.getElementById("panel-export"),
    copyExportBtn: document.getElementById("copy-export-btn"),
    downloadExportBtn: document.getElementById("download-export-btn"),
    tabs: Array.from(document.querySelectorAll('[role="tab"]')),
    langDaBtn: document.getElementById("lang-da-btn"),
    langEnBtn: document.getElementById("lang-en-btn"),
    navHome: document.getElementById("nav-home"),
    navOrdre: document.getElementById("nav-ordre"),
    navHub: document.getElementById("nav-hub"),
    footerHome: document.getElementById("footer-home"),
    footerOrdre: document.getElementById("footer-ordre"),
  };
  let copyTimerId = null;

  function t() {
    return I18N[state.lang] || I18N.da;
  }

  function applyStaticTranslations() {
    const tr = t();
    document.documentElement.lang = state.lang;
    document.title = tr.docTitle;
    els.langDaBtn.setAttribute("aria-pressed", String(state.lang === "da"));
    els.langEnBtn.setAttribute("aria-pressed", String(state.lang === "en"));

    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (key && typeof tr[key] === "string") {
        node.textContent = tr[key];
      }
    });

    els.projectInput.placeholder = tr.phProject;
    const isEn = state.lang === "en";
    els.navHome.href = isEn ? "https://smithaalbaek.dk/en/" : "https://smithaalbaek.dk";
    els.navOrdre.href = isEn ? "https://ordre.smithaalbaek.dk/?lang=en" : "https://ordre.smithaalbaek.dk";
    els.navHub.href = isEn ? "https://hub.smithaalbaek.dk/?lang=en" : "https://hub.smithaalbaek.dk";
    els.footerHome.href = isEn ? "https://smithaalbaek.dk/en/" : "https://smithaalbaek.dk";
    els.footerOrdre.href = isEn ? "https://ordre.smithaalbaek.dk/?lang=en" : "https://ordre.smithaalbaek.dk";
  }

  function setLang(nextLang) {
    if (nextLang !== "da" && nextLang !== "en") return;
    state.lang = nextLang;
    try {
      window.localStorage.setItem(LANG_STORAGE_KEY, nextLang);
    } catch {
      // ignore
    }
    const url = new URL(window.location.href);
    url.searchParams.set("lang", nextLang);
    window.history.replaceState({}, "", url.toString());
    applyStaticTranslations();
    renderAgreementTable();
    renderSampleButtons();
    if (state.lastResult) {
      renderResults(state.lastResult);
    }
  }

  function formatApiError(detail, fallback) {
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item?.msg || JSON.stringify(item)).join(" · ");
    }
    return fallback;
  }

  function formatDkk(value) {
    const locale = state.lang === "en" ? "en-US" : "da-DK";
    const num = Number(value ?? 0);
    const formatted = new Intl.NumberFormat(locale, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num);
    return state.lang === "en" ? `${formatted} DKK` : `${formatted} kr.`;
  }

  function formatPct(value) {
    if (value === null || value === undefined) return "—";
    const locale = state.lang === "en" ? "en-US" : "da-DK";
    const num = Number(value);
    return `${num.toLocaleString(locale, { maximumFractionDigits: 1 })}${state.lang === "en" ? "%" : " %"}`;
  }

  function createEl(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function setStatus(message, isError = false) {
    els.formStatus.textContent = message;
    els.formStatus.classList.toggle("is-error", isError);
  }

  function updateXmlSizeHint() {
    const bytes = new Blob([els.xmlTextarea.value]).size;
    els.xmlSizeHint.textContent = bytes > 0 ? `${(bytes / 1024).toFixed(1)} KB` : "";
  }

  function badgeClassForSample(badge) {
    const lower = String(badge || "").toLowerCase();
    if (lower.includes("godkendt") || lower.includes("approved")) return "badge badge--ok";
    if (lower.includes("moms") || lower.includes("vat")) return "badge badge--warn";
    return "badge badge--err";
  }

  function renderAgreementTable() {
    if (!state.agreement) return;
    const tr = t();
    els.agreementTitle.textContent = `${state.agreement.agreement_id} — ${state.agreement.name}`;
    els.toggleAgreementBtn.textContent = els.agreementPanel.hidden
      ? tr.showAgreement(state.agreement.items.length)
      : tr.hideAgreement(state.agreement.items.length);

    els.agreementTbody.replaceChildren();
    for (const item of state.agreement.items) {
      const row = document.createElement("tr");
      const skuTd = createEl("td");
      skuTd.appendChild(createEl("span", "sku-code", item.sku));
      row.append(
        skuTd,
        createEl("td", "", item.name),
        createEl("td", "", item.unit),
        createEl("td", "num", formatDkk(item.list_price_dkk)),
        createEl("td", "num", formatPct(item.discount_pct)),
        createEl("td", "num", formatDkk(item.net_price_dkk)),
        createEl("td", "num", String(item.economic_account)),
      );
      els.agreementTbody.appendChild(row);
    }
  }

  function renderSampleButtons() {
    els.sampleButtons.replaceChildren();
    const isEn = state.lang === "en";
    for (const sample of state.samples) {
      const btn = createEl("button", "sample-btn");
      btn.type = "button";
      btn.dataset.sampleId = sample.id;
      const isSelected = state.selectedSampleId === sample.id;
      if (isSelected) btn.classList.add("is-selected");
      btn.setAttribute("aria-pressed", String(isSelected));

      const label = (isEn && sample.label_en) || sample.label;
      const badge = (isEn && sample.badge_en) || sample.badge;
      const description = (isEn && sample.description_en) || sample.description;

      const top = createEl("div", "sample-btn__top");
      top.append(
        createEl("span", "sample-btn__title", label),
        createEl("span", badgeClassForSample(sample.badge), badge),
      );
      const desc = createEl("span", "sample-btn__desc", description);
      btn.append(top, desc);

      btn.addEventListener("click", () => {
        selectSample(sample.id, true);
      });
      els.sampleButtons.appendChild(btn);
    }
  }

  function selectSample(sampleId, autoRun) {
    const sample = state.samples.find((s) => s.id === sampleId);
    if (!sample) return;
    state.selectedSampleId = sample.id;
    els.xmlTextarea.value = sample.xml.trim();
    els.projectInput.value = "";
    updateXmlSizeHint();
    renderSampleButtons();
    if (autoRun) {
      runAudit();
    }
  }

  async function runAudit() {
    const tr = t();
    const xml = els.xmlTextarea.value.trim();
    if (xml.length < 20) {
      setStatus(tr.errEmptyXml, true);
      return;
    }
    const journalNum = Number(els.journalInput.value || 2);
    if (!Number.isInteger(journalNum) || journalNum < 1 || journalNum > 999) {
      setStatus(tr.errJournal, true);
      return;
    }

    els.runAuditBtn.disabled = true;
    setStatus(tr.statusRunning);

    try {
      const payload = {
        xml_content: xml,
        agreement: state.agreement,
        economic_journal_number: journalNum,
        project_reference: els.projectInput.value.trim() || null,
      };
      const res = await fetch("/api/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(formatApiError(data.detail, tr.errAudit));
      }
      state.lastResult = data;
      renderResults(data);
      setStatus(tr.statusDone(data.invoice.invoice_number));
    } catch (err) {
      setStatus(err.message || tr.errAudit, true);
    } finally {
      els.runAuditBtn.disabled = false;
    }
  }

  function renderResults(data) {
    const tr = t();
    const { invoice, summary, lines, findings } = data;
    const isCredit = invoice.document_type === "CreditNote";
    els.resultsSection.hidden = false;

    const docWord = isCredit ? tr.docCreditNote : tr.docInvoice;
    els.invoiceStandardLabel.textContent = `${invoice.standard} · ${docWord} ${invoice.invoice_number}`;

    const pillClass =
      summary.status === "approved"
        ? "status-pill status-pill--ok"
        : summary.status === "review_required"
          ? "status-pill status-pill--warn"
          : "status-pill status-pill--err";
    els.overallBadge.className = pillClass;
    const statusKey =
      summary.status === "approved" && isCredit
        ? "approvedCredit"
        : summary.status === "discrepancy_found" && isCredit
          ? "discrepancyCredit"
          : summary.status;
    els.overallBadge.textContent =
      state.lang === "en" ? tr.statusLabels[statusKey] || summary.status_label_da : summary.status_label_da;

    els.kpiGrid.replaceChildren();
    const kpis = [
      {
        label: tr.kpiOver,
        value: formatDkk(summary.total_overcharge_excl_vat_dkk),
        sub: tr.kpiOverSub(formatDkk(summary.total_overcharge_incl_vat_dkk)),
        tone: Number(summary.total_overcharge_excl_vat_dkk) > 0 ? "err" : "ok",
      },
      {
        label: tr.kpiVat,
        value: formatDkk(summary.vat_discrepancy_dkk),
        sub: tr.kpiVatSub(formatDkk(invoice.invoiced_vat_total_dkk), formatDkk(invoice.expected_vat_total_dkk)),
        tone: Math.abs(Number(summary.vat_discrepancy_dkk)) > 0.1 ? "err" : "ok",
      },
      {
        label: isCredit ? tr.kpiTotalCredit : tr.kpiTotal,
        value: formatDkk(invoice.payable_total_dkk),
        sub: tr.kpiTotalSub(formatDkk(invoice.tax_exclusive_total_dkk)),
        tone: "neutral",
      },
      {
        label: tr.kpiLines,
        value: tr.kpiLinesVal(summary.lines_audited),
        sub: tr.kpiLinesSub(summary.critical_count, summary.warning_count),
        tone: summary.critical_count > 0 ? "err" : summary.warning_count > 0 ? "warn" : "ok",
      },
    ];
    for (const kpi of kpis) {
      const box = createEl("div", `kpi-box${kpi.tone !== "neutral" ? ` kpi-box--${kpi.tone}` : ""}`);
      box.append(
        createEl("div", "kpi-box__label", kpi.label),
        createEl("div", "kpi-box__value", kpi.value),
        createEl("div", "kpi-box__sub", kpi.sub),
      );
      els.kpiGrid.appendChild(box);
    }

    els.invoiceMetaBar.replaceChildren();
    const metaItems = [
      [tr.metaSupplier, `${invoice.supplier_name}${invoice.supplier_cvr ? ` (${invoice.supplier_cvr})` : ""}`],
      [tr.metaCustomer, invoice.customer_name],
      [tr.metaDate, invoice.issue_date],
      [tr.metaDue, invoice.due_date || tr.metaNone],
      [tr.metaRef, invoice.order_reference || tr.metaNoRef],
    ];
    if (invoice.billing_reference) {
      metaItems.push([tr.metaBillingRef, invoice.billing_reference]);
    }
    for (const [k, v] of metaItems) {
      const span = createEl("span");
      span.append(createEl("strong", "", `${k}: `), document.createTextNode(v));
      els.invoiceMetaBar.appendChild(span);
    }

    const recText =
      state.lang === "en" && tr.recommendedEn[statusKey]
        ? tr.recommendedEn[statusKey]
        : summary.recommended_action_da;
    els.recommendedAction.textContent = `${tr.recPrefix}${recText}`;

    els.findingsList.replaceChildren();
    if (!findings.length) {
      const okItem = createEl("div", "finding-item finding-item--ok");
      okItem.append(
        createEl("div", "finding-item__title", tr.noFindingsTitle),
        createEl("p", "finding-item__detail", tr.noFindingsDetail),
      );
      els.findingsList.appendChild(okItem);
    } else {
      for (const f of findings) {
        const item = createEl("div", `finding-item finding-item--${f.severity}`);
        const head = createEl("div", "finding-item__head");
        const sevLabel =
          f.severity === "critical" ? tr.sevCritical : f.severity === "warning" ? tr.sevWarning : tr.sevInfo;
        const sevClass =
          f.severity === "critical"
            ? "badge badge--err"
            : f.severity === "warning"
              ? "badge badge--warn"
              : "badge badge--info";
        head.append(createEl("span", sevClass, sevLabel), createEl("span", "finding-item__title", f.title));
        item.append(head, createEl("p", "finding-item__detail", f.detail));
        els.findingsList.appendChild(item);
      }
    }

    const numLocale = state.lang === "en" ? "en-US" : "da-DK";
    els.linesTbody.replaceChildren();
    for (const line of lines) {
      const row = document.createElement("tr");
      if (line.status === "discrepancy") row.className = "row-discrepancy";
      else if (line.status === "warning") row.className = "row-warning";

      const descTd = document.createElement("td");
      descTd.append(createEl("div", "sku-code", line.sku), createEl("div", "", line.description));
      for (const note of line.notes) {
        descTd.appendChild(
          createEl("div", line.status === "warning" ? "line-note line-note--warn" : "line-note", note),
        );
      }

      const discountText =
        line.agreed_discount_pct !== null
          ? `${formatPct(line.effective_discount_pct)} / ${formatPct(line.agreed_discount_pct)}`
          : "—";

      const vatText = line.invoiced_vat_pct !== null ? `${formatPct(line.invoiced_vat_pct)}` : tr.vatMissing;

      const statusTd = document.createElement("td");
      const statusBadge =
        line.status === "ok"
          ? createEl("span", "badge badge--ok", tr.stOk)
          : line.status === "warning"
            ? createEl("span", "badge badge--warn", tr.stWarn)
            : createEl("span", "badge badge--err", tr.stErr);
      statusTd.appendChild(statusBadge);

      row.append(
        createEl("td", "", line.line_id),
        descTd,
        createEl("td", "num", `${Number(line.quantity).toLocaleString(numLocale)} ${line.unit}`),
        createEl("td", "num", formatDkk(line.invoiced_unit_price_dkk)),
        createEl("td", "num", line.agreed_net_price_dkk !== null ? formatDkk(line.agreed_net_price_dkk) : tr.notInAgreement),
        createEl("td", "num", discountText),
        createEl("td", "num", vatText),
        createEl("td", "num", Number(line.overcharge_dkk) > 0 ? `+${formatDkk(line.overcharge_dkk)}` : formatDkk(0)),
        statusTd,
      );
      els.linesTbody.appendChild(row);
    }

    renderActiveExport();
  }

  function getActiveExportContent() {
    const tr = t();
    if (!state.lastResult) return { text: "", filename: "export.json", mime: "application/json" };
    const invNo = state.lastResult.invoice.invoice_number.replace(/[^a-zA-Z0-9_-]/g, "_");
    if (state.activeExport === "economic") {
      return {
        text: JSON.stringify(state.lastResult.economic_draft, null, 2),
        filename: `economic-kladde-${invNo}.json`,
        mime: "application/json",
      };
    }
    if (state.activeExport === "n8n") {
      return {
        text: JSON.stringify(state.lastResult.n8n_webhook_payload, null, 2),
        filename: `n8n-webhook-${invNo}.json`,
        mime: "application/json",
      };
    }
    const msg = state.lastResult.supplier_dispute_message_da || tr.noDispute;
    return {
      text: msg,
      filename: `reklamation-${invNo}.txt`,
      mime: "text/plain;charset=utf-8",
    };
  }

  function renderActiveExport() {
    let activeTab = null;
    for (const tab of els.tabs) {
      const selected = tab.dataset.export === state.activeExport;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
      tab.classList.toggle("is-active", selected);
      if (selected) activeTab = tab;
    }
    if (activeTab && els.exportPanel) {
      els.exportPanel.setAttribute("aria-labelledby", activeTab.id);
    }
    const { text } = getActiveExportContent();
    els.exportPreview.textContent = text;
  }

  els.langDaBtn.addEventListener("click", () => setLang("da"));
  els.langEnBtn.addEventListener("click", () => setLang("en"));

  els.toggleAgreementBtn.addEventListener("click", () => {
    const nextHidden = !els.agreementPanel.hidden;
    els.agreementPanel.hidden = nextHidden;
    els.toggleAgreementBtn.setAttribute("aria-expanded", String(!nextHidden));
    renderAgreementTable();
  });

  els.xmlTextarea.addEventListener("input", () => {
    state.selectedSampleId = null;
    updateXmlSizeHint();
    renderSampleButtons();
  });

  els.xmlFileInput.addEventListener("change", async (e) => {
    const tr = t();
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 512 * 1024) {
      e.target.value = "";
      setStatus(tr.errFileSize, true);
      return;
    }
    try {
      const text = await file.text();
      state.selectedSampleId = null;
      els.xmlTextarea.value = text;
      updateXmlSizeHint();
      renderSampleButtons();
      await runAudit();
    } catch {
      e.target.value = "";
      setStatus(tr.errFileRead, true);
    }
  });

  els.auditForm.addEventListener("submit", (e) => {
    e.preventDefault();
    runAudit();
  });

  els.clearXmlBtn.addEventListener("click", () => {
    state.selectedSampleId = null;
    state.lastResult = null;
    els.xmlTextarea.value = "";
    els.xmlFileInput.value = "";
    els.resultsSection.hidden = true;
    els.exportPreview.textContent = "";
    updateXmlSizeHint();
    renderSampleButtons();
    setStatus(t().statusCleared);
  });

  els.tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => {
      state.activeExport = tab.dataset.export;
      renderActiveExport();
    });
    tab.addEventListener("keydown", (e) => {
      let nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (index + 1) % els.tabs.length;
      else if (e.key === "ArrowLeft") nextIdx = (index - 1 + els.tabs.length) % els.tabs.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = els.tabs.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        const nextTab = els.tabs[nextIdx];
        state.activeExport = nextTab.dataset.export;
        renderActiveExport();
        nextTab.focus();
      }
    });
  });

  els.copyExportBtn.addEventListener("click", async () => {
    const tr = t();
    const { text } = getActiveExportContent();
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      if (copyTimerId !== null) clearTimeout(copyTimerId);
      els.copyExportBtn.textContent = tr.btnCopied;
      copyTimerId = setTimeout(() => {
        els.copyExportBtn.textContent = t().btnCopy;
        copyTimerId = null;
      }, 1500);
    } catch {
      const range = document.createRange();
      range.selectNodeContents(els.exportPreview);
      const sel = window.getSelection();
      if (sel) {
        sel.removeAllRanges();
        sel.addRange(range);
      }
      setStatus(tr.errCopy, true);
    }
  });

  els.downloadExportBtn.addEventListener("click", () => {
    const { text, filename, mime } = getActiveExportContent();
    if (!text) return;
    const blob = new Blob([text], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  async function init() {
    applyStaticTranslations();
    try {
      const res = await fetch("/api/samples");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.agreement = data.agreement;
      state.samples = data.samples;
      renderAgreementTable();
      renderSampleButtons();
      if (state.samples.length > 0) {
        selectSample(state.samples[0].id, true);
      }
    } catch {
      setStatus(t().errLoad, true);
    }
  }

  init();
})();
