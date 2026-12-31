"use strict";

(() => {
  const state = {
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
  };
  let copyTimerId = null;
  const COPY_BTN_LABEL = "Kopiér indhold";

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

  function formatDkk(value) {
    const num = Number(value ?? 0);
    return `${dkkFmt.format(num)} kr.`;
  }

  function formatPct(value) {
    if (value === null || value === undefined) return "—";
    const num = Number(value);
    return `${num.toLocaleString("da-DK", { maximumFractionDigits: 1 })} %`;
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
    if (lower.includes("godkendt")) return "badge badge--ok";
    if (lower.includes("moms")) return "badge badge--warn";
    return "badge badge--err";
  }

  function renderAgreementTable() {
    if (!state.agreement) return;
    els.agreementTitle.textContent = `${state.agreement.agreement_id} — ${state.agreement.name}`;
    els.toggleAgreementBtn.textContent = els.agreementPanel.hidden
      ? `Vis aktiv rabataftale (${state.agreement.items.length} varer)`
      : `Skjul aktiv rabataftale (${state.agreement.items.length} varer)`;

    els.agreementTbody.replaceChildren();
    for (const item of state.agreement.items) {
      const tr = document.createElement("tr");
      const skuTd = createEl("td");
      skuTd.appendChild(createEl("span", "sku-code", item.sku));
      tr.append(
        skuTd,
        createEl("td", "", item.name),
        createEl("td", "", item.unit),
        createEl("td", "num", formatDkk(item.list_price_dkk)),
        createEl("td", "num", formatPct(item.discount_pct)),
        createEl("td", "num", formatDkk(item.net_price_dkk)),
        createEl("td", "num", String(item.economic_account)),
      );
      els.agreementTbody.appendChild(tr);
    }
  }

  function renderSampleButtons() {
    els.sampleButtons.replaceChildren();
    for (const sample of state.samples) {
      const btn = createEl("button", "sample-btn");
      btn.type = "button";
      btn.dataset.sampleId = sample.id;
      const isSelected = state.selectedSampleId === sample.id;
      if (isSelected) btn.classList.add("is-selected");
      btn.setAttribute("aria-pressed", String(isSelected));

      const top = createEl("div", "sample-btn__top");
      top.append(
        createEl("span", "sample-btn__title", sample.label),
        createEl("span", badgeClassForSample(sample.badge), sample.badge),
      );
      const desc = createEl("span", "sample-btn__desc", sample.description);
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
    const xml = els.xmlTextarea.value.trim();
    if (xml.length < 20) {
      setStatus("Indsæt eller upload en gyldig OIOUBL/Peppol XML-faktura først.", true);
      return;
    }
    const journalNum = Number(els.journalInput.value || 2);
    if (!Number.isInteger(journalNum) || journalNum < 1 || journalNum > 999) {
      setStatus("e-conomic kladdenr. skal være et heltal mellem 1 og 999.", true);
      return;
    }

    els.runAuditBtn.disabled = true;
    setStatus("Kontrollerer faktura mod rabataftale og momssatser...");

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
        throw new Error(formatApiError(data.detail, "Kunne ikke kontrollere XML-fakturaen."));
      }
      state.lastResult = data;
      renderResults(data);
      setStatus(`Faktura ${data.invoice.invoice_number} kontrolleret.`);
    } catch (err) {
      setStatus(err.message || "Der opstod en fejl under fakturakontrollen.", true);
    } finally {
      els.runAuditBtn.disabled = false;
    }
  }

  function renderResults(data) {
    const { invoice, summary, lines, findings } = data;
    els.resultsSection.hidden = false;

    els.invoiceStandardLabel.textContent = `${invoice.standard} · Faktura ${invoice.invoice_number}`;

    const pillClass =
      summary.status === "approved"
        ? "status-pill status-pill--ok"
        : summary.status === "review_required"
          ? "status-pill status-pill--warn"
          : "status-pill status-pill--err";
    els.overallBadge.className = pillClass;
    els.overallBadge.textContent = summary.status_label_da;

    // KPI Cards
    els.kpiGrid.replaceChildren();
    const kpis = [
      {
        label: "Overfakturering ekskl. moms",
        value: formatDkk(summary.total_overcharge_excl_vat_dkk),
        sub: `${formatDkk(summary.total_overcharge_incl_vat_dkk)} inkl. moms`,
        tone: Number(summary.total_overcharge_excl_vat_dkk) > 0 ? "err" : "ok",
      },
      {
        label: "Momsafvigelse",
        value: formatDkk(summary.vat_discrepancy_dkk),
        sub: `Faktureret ${formatDkk(invoice.invoiced_vat_total_dkk)} / forventet ${formatDkk(invoice.expected_vat_total_dkk)}`,
        tone: Math.abs(Number(summary.vat_discrepancy_dkk)) > 0.1 ? "err" : "ok",
      },
      {
        label: "Fakturatotal inkl. moms",
        value: formatDkk(invoice.payable_total_dkk),
        sub: `${formatDkk(invoice.tax_exclusive_total_dkk)} ekskl. moms`,
        tone: "neutral",
      },
      {
        label: "Kontrollerede linjer",
        value: `${summary.lines_audited} linjer`,
        sub: `${summary.critical_count} kritiske · ${summary.warning_count} advarsler`,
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

    // Metadata bar
    els.invoiceMetaBar.replaceChildren();
    const metaItems = [
      ["Leverandør", `${invoice.supplier_name}${invoice.supplier_cvr ? ` (${invoice.supplier_cvr})` : ""}`],
      ["Kunde", invoice.customer_name],
      ["Fakturadato", invoice.issue_date],
      ["Forfald", invoice.due_date || "Ikke angivet"],
      ["Sags-/ordreref.", invoice.order_reference || "Ingen"],
    ];
    for (const [k, v] of metaItems) {
      const span = createEl("span");
      span.append(createEl("strong", "", `${k}: `), document.createTextNode(v));
      els.invoiceMetaBar.appendChild(span);
    }

    els.recommendedAction.textContent = `Anbefalet handling: ${summary.recommended_action_da}`;

    // Findings
    els.findingsList.replaceChildren();
    if (!findings.length) {
      const okItem = createEl("div", "finding-item finding-item--ok");
      okItem.append(
        createEl("div", "finding-item__title", "Ingen afvigelser fundet"),
        createEl(
          "p",
          "finding-item__detail",
          "Alle priser, rabatsatser, momsbeløb og totaler stemmer overens med den aktive rabataftale.",
        ),
      );
      els.findingsList.appendChild(okItem);
    } else {
      for (const f of findings) {
        const item = createEl("div", `finding-item finding-item--${f.severity}`);
        const head = createEl("div", "finding-item__head");
        const sevLabel =
          f.severity === "critical" ? "KRITISK" : f.severity === "warning" ? "ADVARSEL" : "INFO";
        const sevClass =
          f.severity === "critical" ? "badge badge--err" : f.severity === "warning" ? "badge badge--warn" : "badge badge--info";
        head.append(createEl("span", sevClass, sevLabel), createEl("span", "finding-item__title", f.title));
        item.append(head, createEl("p", "finding-item__detail", f.detail));
        els.findingsList.appendChild(item);
      }
    }

    // Lines table
    els.linesTbody.replaceChildren();
    for (const line of lines) {
      const tr = document.createElement("tr");
      if (line.status === "discrepancy") tr.className = "row-discrepancy";
      else if (line.status === "warning") tr.className = "row-warning";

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

      const vatText =
        line.invoiced_vat_pct !== null ? `${formatPct(line.invoiced_vat_pct)}` : "Mangler";

      const statusTd = document.createElement("td");
      const statusBadge =
        line.status === "ok"
          ? createEl("span", "badge badge--ok", "OK")
          : line.status === "warning"
            ? createEl("span", "badge badge--warn", "Kontrol")
            : createEl("span", "badge badge--err", "Afvigelse");
      statusTd.appendChild(statusBadge);

      tr.append(
        createEl("td", "", line.line_id),
        descTd,
        createEl("td", "num", `${Number(line.quantity).toLocaleString("da-DK")} ${line.unit}`),
        createEl("td", "num", formatDkk(line.invoiced_unit_price_dkk)),
        createEl("td", "num", line.agreed_net_price_dkk !== null ? formatDkk(line.agreed_net_price_dkk) : "Ikke i aftale"),
        createEl("td", "num", discountText),
        createEl("td", "num", vatText),
        createEl("td", "num", Number(line.overcharge_dkk) > 0 ? `+${formatDkk(line.overcharge_dkk)}` : "0,00 kr."),
        statusTd,
      );
      els.linesTbody.appendChild(tr);
    }

    renderActiveExport();
  }

  function getActiveExportContent() {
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
    const msg =
      state.lastResult.supplier_dispute_message_da ||
      "Ingen kritiske pris- eller momsafvigelser fundet på denne faktura — ingen reklamation nødvendig.";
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

  // Event wiring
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
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 512 * 1024) {
      e.target.value = "";
      setStatus("XML-filen er for stor (maks. 512 KB).", true);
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
      setStatus("Kunne ikke læse den valgte XML-fil.", true);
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
    setStatus("Feltet er ryddet.");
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
    const { text } = getActiveExportContent();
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
      setStatus("Kunne ikke kopiere automatisk — teksten er markeret, tryk Ctrl+C / Cmd+C.", true);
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
      setStatus("Kunne ikke indlæse prøvefakturaer fra serveren.", true);
    }
  }

  init();
})();
