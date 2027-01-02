"use strict";

(() => {
  const LANG_STORAGE_KEY = "smithaalbaek-demo-lang";

  const I18N = {
    da: {
      docTitle: "Dansk B2B Ordre-mail → ERP-kladde & QA-kontrol | Calvin Smith Aalbaek",
      skip: "Spring til hovedindhold",
      banner: "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek",
      navHome: "← Oversigt",
      navFaktura: "Fakturarevisor demo",
      navHub: "Ops & RAG Hub",
      heroTitle: "Dansk B2B Ordre-mail til ERP-kladde & QA",
      heroLead:
        "Udtrækker varenumre (SKU / EAN-13), antal, pakkemultiplikatorer, leveringsdato, adresse og PO-reference fra ustrukturerede B2B-bestillingsmails (DA / EN / FR) — og markerer automatisk usikre linjer før ERP-oprettelse.",
      chip1: "Deterministisk parsing (DA / EN / FR)",
      chip2: "EAN-13, pakkemultiplikator & QA-flag",
      chip3: "Eksport til e-conomic, BC/Uniconta & n8n",
      sec1Title: "1. Vælg prøve-mail eller indtast egen bestilling",
      sec1Sub:
        "1-klik realistiske B2B-eksempler (dansk + international FR/EN eksportordre) — test også gerne din egen mailtekst.",
      showCatalog: (n) => `Vis fiktivt varekatalog (${n} varer)`,
      hideCatalog: (n) => `Skjul fiktivt varekatalog (${n} varer)`,
      catTitle: "Syntetisk ERP-varekatalog & kunder (til opslag i demoen)",
      catCustomers:
        "Kendte kunder: K-1042 (@fjordensvvs-demo.dk), K-1088 (@limfjordel-demo.dk), K-1120 (@jyskmontage-demo.dk), K-1250 (@lyonthermique-demo.fr)",
      thDesc: "Varebeskrivelse",
      thUnit: "Enhed",
      thPrice: "Enhedspris",
      thAliases: "Genkendte søgeord / EAN-13 / aliaser",
      lblSender: "Afsender-mail",
      phSender: "f.eks. indkoeb@fjordensvvs-demo.dk",
      lblSubject: "Emnefelt",
      phSubject: "f.eks. Bestilling til pladsen",
      lblRefDate: "Modtagelsesdato",
      lblErp: "Mål-ERP",
      lblBody: "B2B ordre-mail (brødtekst)",
      phBody: "Indsæt ordre-mail her...",
      btnParse: "Udtræk ordre & kør QA-kontrol",
      btnClear: "Ryd felter",
      sec2Title: "2. Struktureret ordreoverblik & QA-status",
      flagsTitle: "QA-afvigelsesflag & undtagelser",
      linesTitle: "Udtrukne ordrelinjer",
      thSkuMatch: "SKU & katalogmatch",
      thQty: "Antal",
      thUnitPrice: "Enhedspris",
      thTotal: "Linjetotal",
      thConf: "Sikkerhed",
      thStatus: "Status",
      sec3Title: "3. ERP-kladde & n8n Webhook JSON",
      sec3Sub: "Klar til direkte opslag/oprettelse i ERP eller routing til salgs-QA i n8n.",
      btnCopy: "Kopiér JSON",
      btnCopied: "Kopieret!",
      btnDownload: "Download JSON",
      tabEco: "e-conomic Ordrekladde",
      tabN8n: "n8n Webhook Payload",
      footerCopy: "Bygget af Calvin Smith Aalbaek · 100 % fiktive danske testdata · Ingen data gemmes på serveren.",
      errEmpty: "Indsæt en ordre-mail før du kører analysen.",
      statusRunning: "Udtrækker ordrelinjer, leveringsdato og QA-flag...",
      statusDone: (l, f) => `Udtrukket ${l} linjer med ${f} QA-flag.`,
      statusCleared: "Felterne er ryddet.",
      errParse: "Kunne ikke behandle ordremailen.",
      errLoad: "Kunne ikke hente prøve-mails fra serveren.",
      errCopy: "Kunne ikke kopiere automatisk — JSON er markeret, tryk Ctrl+C / Cmd+C.",
      eyebrow: (po, dt) => `Reference: ${po || "Ingen PO"} · Modtaget ${dt}`,
      kpiMatched: "Matchede varelinjer",
      kpiMatchedSub: (n) => `${n} linje(r) til manuel afklaring`,
      kpiFlags: "QA-afvigelsesflag",
      kpiFlagsVal: (c) => `${c} kritiske`,
      kpiFlagsSub: (w, i) => `${w} advarsler · ${i} info`,
      kpiDate: "Ønsket leveringsdato",
      kpiDateMissing: "Mangler",
      kpiDateFrom: (p, rush) => `Fra mail: "${p}"${rush ? " (HASTER)" : ""}`,
      kpiDateNone: "Ingen dato fundet",
      kpiValue: "Estimeret ordreværdi",
      kpiValueSub: (v) => `${v} inkl. 25 % moms`,
      boxCust: "Kunde & reference",
      lblCust: "Kunde",
      unknownCust: "Ukendt (ikke i ERP)",
      lblCvr: "CVR / moms-nr.",
      lblContact: "Kontakt",
      lblPo: "PO / sagsnr.",
      missing: "Mangler",
      notSpecified: "Ikke angivet",
      boxDeliv: "Levering & betingelser",
      lblMethod: "Leveringsform",
      methodPickup: "Afhentning på lager",
      methodShip: "Levering til adresse",
      lblAddr: "Adresse",
      lblDelivDate: "Leveringsdato",
      confDate: { high: "høj sikkerhed", medium: "mellem sikkerhed", low: "lav sikkerhed" },
      lblDisc: "Nævnt særrabat",
      discVal: (p) => `${p} % (kræver godkendelse)`,
      discNone: "Ingen",
      recPrefix: "Anbefalet handling: ",
      noFlagsTitle: "0 QA-afvigelser — ordren er klar til automatisk ERP-kladde",
      noFlagsDetail: "Kunde, PO-nr., SKU'er, mængder, leveringsdato og adresse er fuldt valideret.",
      sevCritical: "KRITISK",
      sevWarning: "ADVARSEL",
      sevInfo: "INFO",
      unknownSku: "UKENDT SKU",
      mailLinePrefix: "Mail-linje: ",
      confMap: { high: "Høj", medium: "Mellem", low: "Lav" },
      stMatched: "Matchet",
      stReview: "QA-kontrol",
    },
    en: {
      docTitle: "B2B Order-Email → ERP Draft & QA Engine | Calvin Smith Aalbaek",
      skip: "Skip to main content",
      banner: "Interactive demo (synthetic data) — Calvin Smith Aalbaek",
      navHome: "← Portfolio",
      navFaktura: "Invoice Auditor demo",
      navHub: "Ops & RAG Hub",
      heroTitle: "B2B Order-Email → Structured ERP Draft & QA",
      heroLead:
        "Extracts SKUs / EAN-13 codes, quantities, pack multipliers, delivery dates, addresses, and PO references from messy B2B order emails (DA / EN / FR) — halting ambiguous lines for human QA before ERP draft creation.",
      chip1: "Deterministic parser (DA / EN / FR)",
      chip2: "EAN-13, pack multipliers & QA flags",
      chip3: "e-conomic, BC/Uniconta & n8n JSON",
      sec1Title: "1. Choose a sample order email or enter your own",
      sec1Sub:
        "1-click realistic B2B presets (Danish jobsites + French/English export order with EAN-13) — or paste any unstructured order email.",
      showCatalog: (n) => `Show synthetic product catalog (${n} items)`,
      hideCatalog: (n) => `Hide synthetic product catalog (${n} items)`,
      catTitle: "Synthetic ERP Product Catalog & Customers (Read-Only SQLite)",
      catCustomers:
        "Known customers: K-1042 (@fjordensvvs-demo.dk), K-1088 (@limfjordel-demo.dk), K-1120 (@jyskmontage-demo.dk), K-1250 (@lyonthermique-demo.fr)",
      thDesc: "Item description",
      thUnit: "Unit",
      thPrice: "Unit price",
      thAliases: "Recognized aliases / EAN-13 / codes",
      lblSender: "Sender email",
      phSender: "e.g. achats@lyonthermique-demo.fr",
      lblSubject: "Subject",
      phSubject: "e.g. Purchase Order PO-2027-8841",
      lblRefDate: "Received date",
      lblErp: "Target ERP",
      lblBody: "B2B order email body",
      phBody: "Paste order email text here...",
      btnParse: "Extract order & run QA",
      btnClear: "Clear fields",
      sec2Title: "2. Structured Order Overview & QA Status",
      flagsTitle: "QA Exception Flags & Holds",
      linesTitle: "Extracted Order Lines",
      thSkuMatch: "SKU & catalog match",
      thQty: "Qty",
      thUnitPrice: "Unit price",
      thTotal: "Line total",
      thConf: "Confidence",
      thStatus: "Status",
      sec3Title: "3. ERP Draft & n8n Webhook JSON",
      sec3Sub: "Ready for direct ERP draft creation or routing exceptions to sales QA in n8n.",
      btnCopy: "Copy JSON",
      btnCopied: "Copied!",
      btnDownload: "Download JSON",
      tabEco: "e-conomic Order Draft",
      tabN8n: "n8n Webhook Payload",
      footerCopy: "Built by Calvin Smith Aalbaek · 100% synthetic test data · Zero server-side data retention.",
      errEmpty: "Paste an order email before running the parser.",
      statusRunning: "Extracting order lines, delivery dates, and QA flags...",
      statusDone: (l, f) => `Extracted ${l} lines with ${f} QA flag(s).`,
      statusCleared: "Fields cleared.",
      errParse: "Failed to parse order email.",
      errLoad: "Failed to fetch sample emails from server.",
      errCopy: "Auto-copy unavailable — JSON selected, press Ctrl+C / Cmd+C.",
      eyebrow: (po, dt) => `Reference: ${po || "No PO"} · Received ${dt}`,
      kpiMatched: "Matched order lines",
      kpiMatchedSub: (n) => `${n} line(s) need manual review`,
      kpiFlags: "QA exception flags",
      kpiFlagsVal: (c) => `${c} critical`,
      kpiFlagsSub: (w, i) => `${w} warnings · ${i} info`,
      kpiDate: "Requested delivery",
      kpiDateMissing: "Missing",
      kpiDateFrom: (p, rush) => `From email: "${p}"${rush ? " (RUSH)" : ""}`,
      kpiDateNone: "No date found",
      kpiValue: "Estimated order value",
      kpiValueSub: (v) => `${v} incl. 25% VAT`,
      boxCust: "Customer & Reference",
      lblCust: "Customer",
      unknownCust: "Unknown (not in ERP)",
      lblCvr: "VAT / Reg. ID",
      lblContact: "Contact",
      lblPo: "PO / job ref",
      missing: "Missing",
      notSpecified: "Not specified",
      boxDeliv: "Delivery & Terms",
      lblMethod: "Delivery method",
      methodPickup: "Warehouse pickup",
      methodShip: "Ship to address",
      lblAddr: "Address",
      lblDelivDate: "Delivery date",
      confDate: { high: "high confidence", medium: "medium confidence", low: "low confidence" },
      lblDisc: "Mentioned discount",
      discVal: (p) => `${p}% (approval required)`,
      discNone: "None",
      recPrefix: "Recommended action: ",
      noFlagsTitle: "0 QA flags — order ready for automated ERP draft",
      noFlagsDetail: "Customer, PO reference, SKUs, quantities, delivery date, and address are fully validated.",
      sevCritical: "CRITICAL",
      sevWarning: "WARNING",
      sevInfo: "INFO",
      unknownSku: "UNKNOWN SKU",
      mailLinePrefix: "Source line: ",
      confMap: { high: "High", medium: "Medium", low: "Low" },
      stMatched: "Matched",
      stReview: "QA Hold",
      statusEn: {
        ready_for_erp: "Ready for automated ERP draft",
        qa_critical: "Sales QA required before creation",
        qa_warn: "Draft ready — review warnings",
      },
      recEn: {
        ready_for_erp: "All fields (customer, PO, SKUs, quantities, delivery date, address) validated with 0 exceptions. Ready for auto-draft.",
        qa_review_required: "Route to internal sales QA (Slack/Teams or draft hold queue) to resolve flagged exceptions before confirming order.",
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
        // ignore
      }
      return q;
    }
    try {
      const saved = (window.localStorage.getItem(LANG_STORAGE_KEY) || "").toLowerCase();
      if (saved === "en" || saved === "da") return saved;
    } catch {
      // ignore
    }
    return "da";
  }

  const state = {
    lang: detectInitialLang(),
    samples: [],
    catalog: [],
    selectedSampleId: null,
    lastResult: null,
    activeExport: "economic",
  };

  const els = {
    sampleButtons: document.getElementById("sample-buttons"),
    toggleCatalogBtn: document.getElementById("toggle-catalog-btn"),
    catalogPanel: document.getElementById("catalog-panel"),
    catalogTbody: document.getElementById("catalog-tbody"),
    senderInput: document.getElementById("sender-input"),
    subjectInput: document.getElementById("subject-input"),
    refdateInput: document.getElementById("refdate-input"),
    erpSelect: document.getElementById("erp-select"),
    emailBody: document.getElementById("email-body"),
    orderForm: document.getElementById("order-form"),
    parseBtn: document.getElementById("parse-btn"),
    clearBtn: document.getElementById("clear-btn"),
    formStatus: document.getElementById("form-status"),
    resultsSection: document.getElementById("results-section"),
    orderMetaEyebrow: document.getElementById("order-meta-eyebrow"),
    overallBadge: document.getElementById("overall-badge"),
    kpiGrid: document.getElementById("kpi-grid"),
    orderDetailsGrid: document.getElementById("order-details-grid"),
    recommendedAction: document.getElementById("recommended-action"),
    flagsList: document.getElementById("flags-list"),
    linesTbody: document.getElementById("lines-tbody"),
    exportPreview: document.getElementById("export-preview"),
    exportPanel: document.getElementById("panel-export"),
    copyExportBtn: document.getElementById("copy-export-btn"),
    downloadExportBtn: document.getElementById("download-export-btn"),
    tabs: Array.from(document.querySelectorAll('[role="tab"]')),
    langDaBtn: document.getElementById("lang-da-btn"),
    langEnBtn: document.getElementById("lang-en-btn"),
    navHome: document.getElementById("nav-home"),
    navFaktura: document.getElementById("nav-faktura"),
    navHub: document.getElementById("nav-hub"),
    footerHome: document.getElementById("footer-home"),
    footerFaktura: document.getElementById("footer-faktura"),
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

    els.senderInput.placeholder = tr.phSender;
    els.subjectInput.placeholder = tr.phSubject;
    els.emailBody.placeholder = tr.phBody;

    const isEn = state.lang === "en";
    els.navHome.href = isEn ? "https://smithaalbaek.dk/en/" : "https://smithaalbaek.dk";
    els.navFaktura.href = isEn ? "https://faktura.smithaalbaek.dk/?lang=en" : "https://faktura.smithaalbaek.dk";
    els.navHub.href = isEn ? "https://hub.smithaalbaek.dk/?lang=en" : "https://hub.smithaalbaek.dk";
    els.footerHome.href = isEn ? "https://smithaalbaek.dk/en/" : "https://smithaalbaek.dk";
    els.footerFaktura.href = isEn ? "https://faktura.smithaalbaek.dk/?lang=en" : "https://faktura.smithaalbaek.dk";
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
    renderCatalog();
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

  function formatDkk(val) {
    if (val === null || val === undefined) return "—";
    const locale = state.lang === "en" ? "en-US" : "da-DK";
    const formatted = new Intl.NumberFormat(locale, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(Number(val));
    return state.lang === "en" ? `${formatted} DKK` : `${formatted} kr.`;
  }

  function createEl(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function setStatus(msg, isError = false) {
    els.formStatus.textContent = msg;
    els.formStatus.classList.toggle("is-error", isError);
  }

  function badgeClassForSample(badge) {
    const low = String(badge || "").toLowerCase();
    if (low.includes("klar") || low.includes("ready")) return "badge badge--ok";
    if (low.includes("advars") || low.includes("warn")) return "badge badge--warn";
    return "badge badge--err";
  }

  function renderCatalog() {
    const tr = t();
    els.toggleCatalogBtn.textContent = els.catalogPanel.hidden
      ? tr.showCatalog(state.catalog.length)
      : tr.hideCatalog(state.catalog.length);

    els.catalogTbody.replaceChildren();
    for (const item of state.catalog) {
      const row = document.createElement("tr");
      const skuTd = createEl("td");
      skuTd.appendChild(createEl("span", "sku-code", item.sku));
      row.append(
        skuTd,
        createEl("td", "", item.name),
        createEl("td", "", item.unit),
        createEl("td", "num", formatDkk(item.unit_price_dkk)),
        createEl("td", "small muted", item.aliases.join(", ")),
      );
      els.catalogTbody.appendChild(row);
    }
  }

  function renderSampleButtons() {
    els.sampleButtons.replaceChildren();
    const isEn = state.lang === "en";
    for (const sample of state.samples) {
      const btn = createEl("button", "sample-btn");
      btn.type = "button";
      const isSelected = state.selectedSampleId === sample.id;
      if (isSelected) btn.classList.add("is-selected");
      btn.setAttribute("aria-pressed", String(isSelected));

      const label = (isEn && sample.label_en) || sample.label;
      const badge = (isEn && sample.badge_en) || sample.badge;
      const desc = (isEn && sample.description_en) || sample.description;

      const top = createEl("div", "sample-btn__top");
      top.append(
        createEl("span", "sample-btn__title", label),
        createEl("span", badgeClassForSample(sample.badge), badge),
      );
      btn.append(top, createEl("span", "sample-btn__desc", desc));
      btn.addEventListener("click", () => selectSample(sample.id, true));
      els.sampleButtons.appendChild(btn);
    }
  }

  function selectSample(sampleId, autoRun) {
    const sample = state.samples.find((s) => s.id === sampleId);
    if (!sample) return;
    state.selectedSampleId = sample.id;
    els.senderInput.value = sample.sender_email;
    els.subjectInput.value = sample.subject;
    els.refdateInput.value = sample.reference_date;
    els.emailBody.value = sample.email_body;
    renderSampleButtons();
    if (autoRun) parseOrder();
  }

  async function parseOrder() {
    const tr = t();
    const body = els.emailBody.value.trim();
    if (body.length < 5) {
      setStatus(tr.errEmpty, true);
      return;
    }

    els.parseBtn.disabled = true;
    setStatus(tr.statusRunning);

    try {
      const payload = {
        sender_email: els.senderInput.value.trim(),
        subject: els.subjectInput.value.trim(),
        email_body: body,
        reference_date: els.refdateInput.value || "2027-01-04",
        target_erp: els.erpSelect.value,
      };
      const res = await fetch("/api/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(formatApiError(data.detail, tr.errParse));
      }
      state.lastResult = data;
      renderResults(data);
      setStatus(tr.statusDone(data.summary.lines_extracted, data.qa_flags.length));
    } catch (err) {
      setStatus(err.message || tr.errParse, true);
    } finally {
      els.parseBtn.disabled = false;
    }
  }

  function makeDetailBox(title, rows) {
    const tr = t();
    const box = createEl("div", "detail-box");
    box.appendChild(createEl("h3", "", title));
    for (const [label, value] of rows) {
      const p = document.createElement("p");
      p.append(createEl("strong", "", `${label}: `), document.createTextNode(value || tr.notSpecified));
      box.appendChild(p);
    }
    return box;
  }

  function renderResults(data) {
    const tr = t();
    const { customer, delivery, summary, lines, qa_flags } = data;
    els.resultsSection.hidden = false;

    els.orderMetaEyebrow.textContent = tr.eyebrow(data.po_reference, data.reference_date);
    const pillClass =
      summary.status === "ready_for_erp"
        ? "status-pill status-pill--ok"
        : summary.critical_flags > 0
          ? "status-pill status-pill--err"
          : "status-pill status-pill--warn";
    els.overallBadge.className = pillClass;
    if (state.lang === "en") {
      els.overallBadge.textContent =
        summary.status === "ready_for_erp"
          ? tr.statusEn.ready_for_erp
          : summary.critical_flags > 0
            ? tr.statusEn.qa_critical
            : tr.statusEn.qa_warn;
    } else {
      els.overallBadge.textContent = summary.status_label_da;
    }

    els.kpiGrid.replaceChildren();
    const kpis = [
      {
        label: tr.kpiMatched,
        value: `${summary.lines_matched} / ${summary.lines_extracted}`,
        sub: tr.kpiMatchedSub(summary.lines_needing_review),
        tone: summary.lines_needing_review > 0 ? "err" : "ok",
      },
      {
        label: tr.kpiFlags,
        value: tr.kpiFlagsVal(summary.critical_flags),
        sub: tr.kpiFlagsSub(summary.warning_flags, summary.info_flags),
        tone: summary.critical_flags > 0 ? "err" : summary.warning_flags > 0 ? "warn" : "ok",
      },
      {
        label: tr.kpiDate,
        value: delivery.requested_date || tr.kpiDateMissing,
        sub: delivery.raw_date_phrase ? tr.kpiDateFrom(delivery.raw_date_phrase, delivery.is_rush) : tr.kpiDateNone,
        tone: !delivery.requested_date || delivery.is_rush ? "warn" : "ok",
      },
      {
        label: tr.kpiValue,
        value: formatDkk(summary.estimated_subtotal_dkk),
        sub: tr.kpiValueSub(formatDkk(summary.estimated_total_incl_vat_dkk)),
        tone: "neutral",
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

    els.orderDetailsGrid.replaceChildren(
      makeDetailBox(tr.boxCust, [
        [tr.lblCust, customer.name ? `${customer.name} (${customer.customer_number})` : tr.unknownCust],
        [tr.lblCvr, customer.cvr],
        [tr.lblContact, [customer.contact_name, customer.contact_phone].filter(Boolean).join(" · ") || customer.sender_email],
        [tr.lblPo, data.po_reference || tr.missing],
      ]),
      makeDetailBox(tr.boxDeliv, [
        [tr.lblMethod, delivery.delivery_method === "pickup" ? tr.methodPickup : tr.methodShip],
        [tr.lblAddr, delivery.delivery_address],
        [
          tr.lblDelivDate,
          delivery.requested_date
            ? `${delivery.requested_date} (${tr.confDate[delivery.date_confidence] || delivery.date_confidence})`
            : tr.notSpecified,
        ],
        [
          tr.lblDisc,
          data.mentioned_discount_pct !== null && Number(data.mentioned_discount_pct) > 0
            ? tr.discVal(Number(data.mentioned_discount_pct))
            : tr.discNone,
        ],
      ]),
    );

    const recText =
      state.lang === "en" && tr.recEn[summary.status]
        ? tr.recEn[summary.status]
        : summary.recommended_action_da;
    els.recommendedAction.textContent = `${tr.recPrefix}${recText}`;

    els.flagsList.replaceChildren();
    if (!qa_flags.length) {
      const ok = createEl("div", "finding-item finding-item--ok");
      ok.append(
        createEl("div", "finding-item__title", tr.noFlagsTitle),
        createEl("p", "finding-item__detail", tr.noFlagsDetail),
      );
      els.flagsList.appendChild(ok);
    } else {
      for (const flag of qa_flags) {
        const item = createEl("div", `finding-item finding-item--${flag.severity}`);
        const head = createEl("div", "finding-item__head");
        const sevLabel = flag.severity === "critical" ? tr.sevCritical : flag.severity === "warning" ? tr.sevWarning : tr.sevInfo;
        const sevClass =
          flag.severity === "critical" ? "badge badge--err" : flag.severity === "warning" ? "badge badge--warn" : "badge badge--info";
        head.append(createEl("span", sevClass, sevLabel), createEl("span", "finding-item__title", flag.title));
        item.append(head, createEl("p", "finding-item__detail", flag.detail));
        els.flagsList.appendChild(item);
      }
    }

    const numLocale = state.lang === "en" ? "en-US" : "da-DK";
    els.linesTbody.replaceChildren();
    for (const line of lines) {
      const row = document.createElement("tr");
      if (line.status !== "matched") row.className = "row-review";

      const descTd = document.createElement("td");
      descTd.append(
        createEl("div", "sku-code", line.sku || tr.unknownSku),
        createEl("div", "", line.matched_product_name || line.raw_description),
        createEl("div", "source-quote", `${tr.mailLinePrefix}"${line.source_line}"`),
        createEl("div", line.status === "matched" ? "match-note" : "match-note match-note--err", line.match_reason),
      );

      const statusTd = document.createElement("td");
      statusTd.appendChild(
        line.status === "matched"
          ? createEl("span", "badge badge--ok", tr.stMatched)
          : createEl("span", "badge badge--err", tr.stReview),
      );

      row.append(
        createEl("td", "", String(line.line_number)),
        descTd,
        createEl("td", "num", line.quantity !== null ? `${Number(line.quantity).toLocaleString(numLocale)} ${line.unit}` : tr.missing),
        createEl("td", "num", formatDkk(line.unit_price_dkk)),
        createEl("td", "num", formatDkk(line.line_total_dkk)),
        createEl("td", "", tr.confMap[line.confidence] || line.confidence),
        statusTd,
      );
      els.linesTbody.appendChild(row);
    }

    renderActiveExport();
  }

  function getActiveExport() {
    if (!state.lastResult) return { text: "", filename: "ordre-draft.json" };
    const ref = (state.lastResult.po_reference || "udkast").replace(/[^a-zA-Z0-9_-]/g, "_");
    if (state.activeExport === "economic") {
      return {
        text: JSON.stringify(state.lastResult.economic_order_draft, null, 2),
        filename: `economic-ordrekladde-${ref}.json`,
      };
    }
    if (state.activeExport === "bc") {
      return {
        text: JSON.stringify(state.lastResult.bc_uniconta_order_draft, null, 2),
        filename: `bc-uniconta-ordre-${ref}.json`,
      };
    }
    return {
      text: JSON.stringify(state.lastResult.n8n_webhook_payload, null, 2),
      filename: `n8n-ordre-webhook-${ref}.json`,
    };
  }

  function renderActiveExport() {
    let activeTab = null;
    for (const tab of els.tabs) {
      const active = tab.dataset.export === state.activeExport;
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
      tab.classList.toggle("is-active", active);
      if (active) activeTab = tab;
    }
    if (activeTab && els.exportPanel) {
      els.exportPanel.setAttribute("aria-labelledby", activeTab.id);
    }
    els.exportPreview.textContent = getActiveExport().text;
  }

  els.langDaBtn.addEventListener("click", () => setLang("da"));
  els.langEnBtn.addEventListener("click", () => setLang("en"));

  els.toggleCatalogBtn.addEventListener("click", () => {
    const nextHidden = !els.catalogPanel.hidden;
    els.catalogPanel.hidden = nextHidden;
    els.toggleCatalogBtn.setAttribute("aria-expanded", String(!nextHidden));
    renderCatalog();
  });

  els.erpSelect.addEventListener("change", () => {
    if (els.erpSelect.value === "economic") state.activeExport = "economic";
    else state.activeExport = "bc";
    if (state.lastResult) parseOrder();
  });

  els.orderForm.addEventListener("submit", (e) => {
    e.preventDefault();
    parseOrder();
  });

  els.clearBtn.addEventListener("click", () => {
    state.selectedSampleId = null;
    state.lastResult = null;
    els.senderInput.value = "";
    els.subjectInput.value = "";
    els.emailBody.value = "";
    els.resultsSection.hidden = true;
    els.exportPreview.textContent = "";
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
    const { text } = getActiveExport();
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
    const { text, filename } = getActiveExport();
    if (!text) return;
    const blob = new Blob([text], { type: "application/json" });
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
      state.samples = data.samples;
      state.catalog = data.catalog;
      renderCatalog();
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
