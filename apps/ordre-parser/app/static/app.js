"use strict";

(() => {
  const state = {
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
  };
  let copyTimerId = null;
  const COPY_BTN_LABEL = "Kopiér JSON";

  function formatApiError(detail, fallback) {
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item?.msg || JSON.stringify(item)).join(" · ");
    }
    return fallback;
  }

  const dkkFmt = new Intl.NumberFormat("da-DK", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

  function formatDkk(val) {
    if (val === null || val === undefined) return "—";
    return `${dkkFmt.format(Number(val))} kr.`;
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
    if (low.includes("klar")) return "badge badge--ok";
    if (low.includes("advars")) return "badge badge--warn";
    return "badge badge--err";
  }

  function renderCatalog() {
    els.toggleCatalogBtn.textContent = els.catalogPanel.hidden
      ? `Vis fiktivt varekatalog (${state.catalog.length} varer)`
      : `Skjul fiktivt varekatalog (${state.catalog.length} varer)`;

    els.catalogTbody.replaceChildren();
    for (const item of state.catalog) {
      const tr = document.createElement("tr");
      const skuTd = document.createElement("td");
      skuTd.appendChild(createEl("span", "sku-code", item.sku));
      tr.append(
        skuTd,
        createEl("td", "", item.name),
        createEl("td", "", item.unit),
        createEl("td", "num", formatDkk(item.unit_price_dkk)),
        createEl("td", "small muted", item.aliases.join(", ")),
      );
      els.catalogTbody.appendChild(tr);
    }
  }

  function renderSampleButtons() {
    els.sampleButtons.replaceChildren();
    for (const sample of state.samples) {
      const btn = createEl("button", "sample-btn");
      btn.type = "button";
      const isSelected = state.selectedSampleId === sample.id;
      if (isSelected) btn.classList.add("is-selected");
      btn.setAttribute("aria-pressed", String(isSelected));

      const top = createEl("div", "sample-btn__top");
      top.append(
        createEl("span", "sample-btn__title", sample.label),
        createEl("span", badgeClassForSample(sample.badge), sample.badge),
      );
      btn.append(top, createEl("span", "sample-btn__desc", sample.description));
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
    const body = els.emailBody.value.trim();
    if (body.length < 5) {
      setStatus("Indsæt en dansk ordre-mail før du kører analysen.", true);
      return;
    }

    els.parseBtn.disabled = true;
    setStatus("Udtrækker ordrelinjer, leveringsdato og QA-flag...");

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
        throw new Error(formatApiError(data.detail, "Kunne ikke behandle ordremailen."));
      }
      state.lastResult = data;
      renderResults(data);
      setStatus(`Udtrukket ${data.summary.lines_extracted} linjer med ${data.qa_flags.length} QA-flag.`);
    } catch (err) {
      setStatus(err.message || "Der opstod en fejl under behandlingen.", true);
    } finally {
      els.parseBtn.disabled = false;
    }
  }

  function makeDetailBox(title, rows) {
    const box = createEl("div", "detail-box");
    box.appendChild(createEl("h3", "", title));
    for (const [label, value] of rows) {
      const p = document.createElement("p");
      p.append(createEl("strong", "", `${label}: `), document.createTextNode(value || "Ikke angivet"));
      box.appendChild(p);
    }
    return box;
  }

  function renderResults(data) {
    const { customer, delivery, summary, lines, qa_flags } = data;
    els.resultsSection.hidden = false;

    els.orderMetaEyebrow.textContent = `Reference: ${data.po_reference || "Ingen PO"} · Modtaget ${data.reference_date}`;
    const pillClass =
      summary.status === "ready_for_erp"
        ? "status-pill status-pill--ok"
        : summary.critical_flags > 0
          ? "status-pill status-pill--err"
          : "status-pill status-pill--warn";
    els.overallBadge.className = pillClass;
    els.overallBadge.textContent = summary.status_label_da;

    // KPIs
    els.kpiGrid.replaceChildren();
    const kpis = [
      {
        label: "Matchede varelinjer",
        value: `${summary.lines_matched} / ${summary.lines_extracted}`,
        sub: `${summary.lines_needing_review} linje(r) til manuel afklaring`,
        tone: summary.lines_needing_review > 0 ? "err" : "ok",
      },
      {
        label: "QA-afvigelsesflag",
        value: `${summary.critical_flags} kritiske`,
        sub: `${summary.warning_flags} advarsler · ${summary.info_flags} info`,
        tone: summary.critical_flags > 0 ? "err" : summary.warning_flags > 0 ? "warn" : "ok",
      },
      {
        label: "Ønsket leveringsdato",
        value: delivery.requested_date || "Mangler",
        sub: delivery.raw_date_phrase
          ? `Fra mail: "${delivery.raw_date_phrase}"${delivery.is_rush ? " (HASTER)" : ""}`
          : "Ingen dato fundet",
        tone: !delivery.requested_date || delivery.is_rush ? "warn" : "ok",
      },
      {
        label: "Estimeret ordreværdi",
        value: formatDkk(summary.estimated_subtotal_dkk),
        sub: `${formatDkk(summary.estimated_total_incl_vat_dkk)} inkl. 25 % moms`,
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

    // Customer + Delivery boxes
    els.orderDetailsGrid.replaceChildren(
      makeDetailBox("Kunde & reference", [
        ["Kunde", customer.name ? `${customer.name} (${customer.customer_number})` : "Ukendt (ikke i ERP)"],
        ["CVR", customer.cvr],
        ["Kontakt", [customer.contact_name, customer.contact_phone].filter(Boolean).join(" · ") || customer.sender_email],
        ["PO / sagsnr.", data.po_reference || "Mangler"],
      ]),
      makeDetailBox("Levering & betingelser", [
        ["Leveringsform", delivery.delivery_method === "pickup" ? "Afhentning på lager" : "Levering til adresse"],
        ["Adresse", delivery.delivery_address],
        [
          "Leveringsdato",
          delivery.requested_date
            ? `${delivery.requested_date} (${{ high: "høj sikkerhed", medium: "mellem sikkerhed", low: "lav sikkerhed" }[delivery.date_confidence] || delivery.date_confidence})`
            : "Ikke angivet",
        ],
        ["Nævnt særrabat", data.mentioned_discount_pct !== null && Number(data.mentioned_discount_pct) > 0 ? `${Number(data.mentioned_discount_pct)} % (kræver godkendelse)` : "Ingen"],
      ]),
    );

    els.recommendedAction.textContent = `Anbefalet handling: ${summary.recommended_action_da}`;

    // QA Flags
    els.flagsList.replaceChildren();
    if (!qa_flags.length) {
      const ok = createEl("div", "finding-item finding-item--ok");
      ok.append(
        createEl("div", "finding-item__title", "0 QA-afvigelser — ordren er klar til automatisk ERP-kladde"),
        createEl("p", "finding-item__detail", "Kunde, PO-nr., SKU'er, mængder, leveringsdato og adresse er fuldt valideret."),
      );
      els.flagsList.appendChild(ok);
    } else {
      for (const flag of qa_flags) {
        const item = createEl("div", `finding-item finding-item--${flag.severity}`);
        const head = createEl("div", "finding-item__head");
        const sevLabel = flag.severity === "critical" ? "KRITISK" : flag.severity === "warning" ? "ADVARSEL" : "INFO";
        const sevClass =
          flag.severity === "critical" ? "badge badge--err" : flag.severity === "warning" ? "badge badge--warn" : "badge badge--info";
        head.append(createEl("span", sevClass, sevLabel), createEl("span", "finding-item__title", flag.title));
        item.append(head, createEl("p", "finding-item__detail", flag.detail));
        els.flagsList.appendChild(item);
      }
    }

    // Lines table
    els.linesTbody.replaceChildren();
    for (const line of lines) {
      const tr = document.createElement("tr");
      if (line.status !== "matched") tr.className = "row-review";

      const descTd = document.createElement("td");
      descTd.append(
        createEl("div", "sku-code", line.sku || "UKENDT SKU"),
        createEl("div", "", line.matched_product_name || line.raw_description),
        createEl("div", "source-quote", `Mail-linje: "${line.source_line}"`),
        createEl("div", line.status === "matched" ? "match-note" : "match-note match-note--err", line.match_reason),
      );

      const confMap = { high: "Høj", medium: "Mellem", low: "Lav" };
      const statusTd = document.createElement("td");
      statusTd.appendChild(
        line.status === "matched"
          ? createEl("span", "badge badge--ok", "Matchet")
          : createEl("span", "badge badge--err", "QA-kontrol"),
      );

      tr.append(
        createEl("td", "", String(line.line_number)),
        descTd,
        createEl("td", "num", line.quantity !== null ? `${Number(line.quantity).toLocaleString("da-DK")} ${line.unit}` : "Mangler"),
        createEl("td", "num", formatDkk(line.unit_price_dkk)),
        createEl("td", "num", formatDkk(line.line_total_dkk)),
        createEl("td", "", confMap[line.confidence] || line.confidence),
        statusTd,
      );
      els.linesTbody.appendChild(tr);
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
    setStatus("Felterne er ryddet.");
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
    const { text } = getActiveExport();
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      if (copyTimerId !== null) clearTimeout(copyTimerId);
      els.copyExportBtn.textContent = "Kopieret!";
      copyTimerId = setTimeout(() => {
        els.copyExportBtn.textContent = COPY_BTN_LABEL;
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
      setStatus("Kunne ikke kopiere automatisk — JSON er markeret, tryk Ctrl+C / Cmd+C.", true);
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
      setStatus("Kunne ikke hente prøve-mails fra serveren.", true);
    }
  }

  init();
})();
