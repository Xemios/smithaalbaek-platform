"use strict";

(() => {
  const LANG_STORAGE_KEY = "smithaalbaek-demo-lang";
  const SUPPORTED_LANGS = new Set(["da", "en", "fr"]);

  const I18N = {
    da: {
      docTitle: "Faktura- & Rabataftale-Revisor — OIOUBL / Peppol / Factur-X | Calvin Smith Aalbaek",
      skip: "Spring til hovedindhold",
      banner: "Interaktiv demo (fiktive data) — Calvin Smith Aalbaek",
      navHome: "← Oversigt",
      navOrdre: "Ordre-mail demo",
      navHub: "Ops & RAG Hub",
      heroEyebrow: "OIOUBL 2.02 · Peppol BIS 3.0 · Factur-X EN 16931 (CII / PDF/A-3) · e-conomic & n8n",
      heroTitle: "Dansk Faktura- & Rabataftale-Revisor",
      heroLead:
        "Kontrollerer elektroniske grossistfakturaer og kreditnotaer (OIOUBL, Peppol BIS 3.0 & fransk Factur-X CII / PDF/A-3) mod aftalte nettopriser, linjerabatter (AllowanceCharge), uaftalte gebyrer og moms/TVA — og genererer klar e-conomic leverandørkladde samt n8n webhook-payload.",
      chip1: "OIOUBL · Peppol · Factur-X PDF/A-3",
      chip2: "25 % moms / 20 % TVA & Decimal-kontrol",
      chip3: "XXE-sikret parser (defusedxml + pypdf)",
      sec1Title: "1. Vælg prøvefaktura eller indlæs egen XML / Factur-X PDF",
      sec1Sub:
        "1-klik syntetiske OIOUBL, Peppol og fransk Factur-X CII-eksempler — eller upload din egen XML- eller hybrid Factur-X PDF/A-3-fil.",
      agreementNote: (tol, tolPct, vatPct) =>
        `Pristolerance: ${tol} eller ${tolPct} · Forventet moms/TVA: ${vatPct} · Uaftalte gebyrer afvises.`,
      showAgreement: (n) => `Vis aktiv rabataftale (${n} varer)`,
      hideAgreement: (n) => `Skjul aktiv rabataftale (${n} varer)`,
      thSku: "Varenr.",
      thDesc: "Varebeskrivelse",
      thUnit: "Enhed",
      thListPrice: "Listepris",
      thDiscount: "Rabat",
      thNetPrice: "Aftalt netto",
      thAccount: "Konto",
      lblUpload: "Upload XML eller Factur-X PDF/A-3 (maks. 512 KB)",
      lblJournal: "e-conomic kladdenr.",
      lblProject: "Sags-/projektnr. (overstyr)",
      phProject: "F.eks. SAG-2027-104",
      lblXml: "OIOUBL / Peppol / Factur-X CII XML-indhold",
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
      sec3Title: "3. Eksport til e-conomic, Uniconta, BC / E-Komplet, n8n & leverandør",
      sec3Sub: "Klar til direkte integration i bogføringsflow eller reklamationsmail.",
      btnCopy: "Kopiér indhold",
      btnCopied: "Kopieret!",
      btnDownload: "Download fil",
      tabEco: "e-conomic kladde (JSON)",
      tabUniconta: "Uniconta kladde (JSON)",
      tabBcEkomplet: "BC / E-Komplet (JSON)",
      tabN8n: "n8n Webhook Payload (JSON)",
      tabDispute: "Reklamationsmail (tekst)",
      footerCopy: "Bygget af Calvin Smith Aalbaek · 100 % fiktive testdata · Ingen data gemmes på serveren.",
      errEmptyXml: "Indsæt eller upload en gyldig OIOUBL/Peppol/Factur-X XML- eller PDF-faktura først.",
      errJournal: "e-conomic kladdenr. skal være et heltal mellem 1 og 999.",
      statusRunning: "Kontrollerer faktura mod rabataftale og momssatser...",
      statusRunningPdf: "Udtrækker Factur-X XML fra PDF/A-3 og kontrollerer faktura...",
      statusDone: (num) => `Faktura ${num} kontrolleret.`,
      statusDonePdf: (num, src) => `Factur-X PDF (${src}) — faktura ${num} kontrolleret.`,
      statusCleared: "Feltet er ryddet.",
      errAudit: "Kunne ikke kontrollere fakturaen.",
      errLoad: "Kunne ikke indlæse prøvefakturaer fra serveren.",
      errFileSize: "Filen er for stor (maks. 512 KB).",
      errFileRead: "Kunne ikke læse den valgte fil.",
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
      metaSource: "Kilde",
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
      docTitle: "Invoice & Discount Agreement Auditor — OIOUBL / Peppol / Factur-X | Calvin Smith Aalbaek",
      skip: "Skip to main content",
      banner: "Interactive demo (synthetic data) — Calvin Smith Aalbaek",
      navHome: "← Portfolio",
      navOrdre: "Order-email demo",
      navHub: "Ops & RAG Hub",
      heroEyebrow: "OIOUBL 2.02 · Peppol BIS 3.0 · Factur-X EN 16931 (CII / PDF/A-3) · e-conomic & n8n",
      heroTitle: "OIOUBL / Peppol / Factur-X Invoice & Discount Auditor",
      heroLead:
        "Audits electronic B2B supplier invoices and credit notes (Danish OIOUBL, Peppol BIS 3.0, and French Factur-X CII / hybrid PDF/A-3) against contracted net prices, line allowances, unagreed fees, and multi-country VAT/TVA — exporting balanced ERP drafts and n8n webhooks.",
      chip1: "OIOUBL · Peppol · Factur-X PDF/A-3",
      chip2: "25% DK VAT / 20% FR TVA & Decimal math",
      chip3: "XXE-safe parser (defusedxml + pypdf)",
      sec1Title: "1. Choose a sample invoice or upload XML / Factur-X PDF",
      sec1Sub:
        "1-click synthetic OIOUBL, Peppol, and French Factur-X CII presets — or upload any UBL/CII XML or hybrid Factur-X PDF/A-3 file.",
      agreementNote: (tol, tolPct, vatPct) =>
        `Price tolerance: ${tol} or ${tolPct} · Expected VAT/TVA: ${vatPct} · Unagreed surcharges rejected.`,
      showAgreement: (n) => `Show active discount agreement (${n} items)`,
      hideAgreement: (n) => `Hide active discount agreement (${n} items)`,
      thSku: "SKU",
      thDesc: "Item description",
      thUnit: "Unit",
      thListPrice: "List price",
      thDiscount: "Discount",
      thNetPrice: "Agreed net",
      thAccount: "Account",
      lblUpload: "Upload XML or Factur-X PDF/A-3 (max 512 KB)",
      lblJournal: "e-conomic journal #",
      lblProject: "Project / job ref (override)",
      phProject: "e.g. SAG-2027-104",
      lblXml: "OIOUBL / Peppol / Factur-X CII XML payload",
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
      sec3Title: "3. Export to e-conomic, Uniconta, BC / E-Komplet, n8n & Supplier",
      sec3Sub: "Ready for direct ERP draft integration or supplier credit-note dispute routing.",
      btnCopy: "Copy content",
      btnCopied: "Copied!",
      btnDownload: "Download file",
      tabEco: "e-conomic Draft (JSON)",
      tabUniconta: "Uniconta Journal Draft (JSON)",
      tabBcEkomplet: "Business Central / E-Komplet (JSON)",
      tabN8n: "n8n Webhook Payload (JSON)",
      tabDispute: "Supplier Dispute Draft",
      footerCopy: "Built by Calvin Smith Aalbaek · 100% synthetic test data · Zero server-side data retention.",
      errEmptyXml: "Paste or upload a valid OIOUBL/Peppol/Factur-X XML or PDF document first.",
      errJournal: "Journal number must be an integer between 1 and 999.",
      statusRunning: "Auditing invoice against discount agreement and VAT/TVA rules...",
      statusRunningPdf: "Extracting embedded Factur-X XML from PDF/A-3 and auditing...",
      statusDone: (num) => `Document ${num} audited.`,
      statusDonePdf: (num, src) => `Factur-X PDF (${src}) — document ${num} audited.`,
      statusCleared: "Editor cleared.",
      errAudit: "Failed to audit invoice document.",
      errLoad: "Failed to load sample documents from server.",
      errFileSize: "File exceeds 512 KB limit.",
      errFileRead: "Could not read selected file.",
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
      metaSource: "Source",
      metaNoRef: "None",
      recPrefix: "Recommended action: ",
      noFindingsTitle: "No discrepancies detected",
      noFindingsDetail: "All unit prices, line allowances, VAT/TVA rates, and header totals match the active supplier agreement.",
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
        approved: "All lines, allowances, and VAT/TVA rates match the agreement 100%. Ready for automated ERP draft creation.",
        approvedCredit: "CreditNote matches contracted net prices, line allowances, and VAT 100%. Ready for balanced reversal in ERP.",
        review_required: "No price or VAT errors on contracted items, but one or more lines require manual confirmation.",
        discrepancy_found: "Hold voucher in ERP journal for approval and send supplier dispute requesting a credit note before posting.",
        discrepancyCredit: "Hold CreditNote for review and request a corrected credit amount or VAT rate before reconciliation.",
      },
    },
    fr: {
      docTitle: "Auditeur Factur-X, Peppol & OIOUBL — Contrôle Factures & Contrats | Calvin Smith Aalbaek",
      skip: "Aller au contenu principal",
      banner: "Démo interactive (données fictives) — Calvin Smith Aalbaek",
      navHome: "← Portfolio",
      navOrdre: "Démo commandes",
      navHub: "Ops & RAG Hub",
      heroEyebrow: "Factur-X EN 16931 (CII / PDF/A-3) · Plateforme Agréée 2027 · Peppol BIS 3.0 · OIOUBL 2.02",
      heroTitle: "Auditeur de Factures Électroniques — Factur-X, Peppol & OIOUBL",
      heroLead:
        "Contrôle automatiquement les factures et avoirs B2B (Factur-X CII / PDF/A-3 hybride, Peppol BIS 3.0, OIOUBL) par rapport aux tarifs nets contractuels, remises ligne (SpecifiedTradeAllowanceCharge), frais non convenus et TVA 20 % / 25 % — avec brouillard comptable JSON, webhook n8n et courriel de réclamation fournisseur.",
      chip1: "Factur-X CII & PDF/A-3 · Peppol · OIOUBL",
      chip2: "TVA 20 % FR / 25 % DK & calcul Decimal exact",
      chip3: "Parseur anti-XXE (defusedxml + pypdf)",
      sec1Title: "1. Choisir un scénario ou importer votre XML / PDF Factur-X",
      sec1Sub:
        "5 scénarios synthétiques en 1 clic (dont Factur-X CII France TVA 20 % EUR) — ou importez un fichier XML ou PDF/A-3 hybride Factur-X.",
      agreementNote: (tol, tolPct, vatPct) =>
        `Tolérance tarifaire : ${tol} ou ${tolPct} · TVA attendue : ${vatPct} · Frais non contractuels rejetés.`,
      showAgreement: (n) => `Afficher le contrat-cadre actif (${n} réf.)`,
      hideAgreement: (n) => `Masquer le contrat-cadre actif (${n} réf.)`,
      thSku: "Référence",
      thDesc: "Désignation article",
      thUnit: "Unité",
      thListPrice: "Tarif brut",
      thDiscount: "Remise",
      thNetPrice: "Net contractuel",
      thAccount: "Compte",
      lblUpload: "Importer un fichier XML ou PDF/A-3 Factur-X (max. 512 Ko)",
      lblJournal: "N° journal comptable",
      lblProject: "Réf. commande / chantier",
      phProject: "Ex. CMD-FR-2027-318",
      lblXml: "Contenu XML Factur-X (CII) / Peppol / OIOUBL",
      btnRun: "Lancer l'audit facture",
      btnClear: "Effacer",
      sec2Title: "2. Résultat de l'audit",
      findingsTitle: "Écarts & anomalies détectés",
      linesTitle: "Contrôle ligne par ligne vs contrat-cadre",
      thLine: "Ligne",
      thItem: "Référence & désignation",
      thQty: "Qté",
      thBilled: "Prix facturé",
      thAgreed: "Net contractuel",
      thDiscPair: "Remise (fact./contr.)",
      thVat: "TVA",
      thOver: "Surfacturation",
      thStatus: "Statut",
      sec3Title: "3. Export e-conomic, Uniconta, BC / E-Komplet, n8n & réclamation",
      sec3Sub: "Prêt pour intégration ERP, routage Plateforme Agréée / n8n ou demande d'avoir fournisseur.",
      btnCopy: "Copier le contenu",
      btnCopied: "Copié !",
      btnDownload: "Télécharger",
      tabEco: "Brouillard ERP (JSON)",
      tabUniconta: "Brouillard Uniconta (JSON)",
      tabBcEkomplet: "Business Central / E-Komplet (JSON)",
      tabN8n: "Payload Webhook n8n (JSON)",
      tabDispute: "Courriel de réclamation (FR)",
      footerCopy: "Développé par Calvin Smith Aalbaek · Données de démonstration 100 % fictives · Aucune conservation serveur.",
      errEmptyXml: "Collez un XML Factur-X/Peppol/OIOUBL ou importez un fichier PDF/A-3 Factur-X d'abord.",
      errJournal: "Le numéro de journal doit être un entier entre 1 et 999.",
      statusRunning: "Audit de la facture en cours (tarifs contractuels, remises et TVA)...",
      statusRunningPdf: "Extraction du XML embarqué Factur-X (PDF/A-3) et audit en cours...",
      statusDone: (num) => `Document ${num} audité.`,
      statusDonePdf: (num, src) => `PDF Factur-X (${src}) — document ${num} audité.`,
      statusCleared: "Champ réinitialisé.",
      errAudit: "Impossible d'auditer ce document.",
      errLoad: "Impossible de charger les scénarios de démonstration.",
      errFileSize: "Le fichier dépasse la limite de 512 Ko.",
      errFileRead: "Impossible de lire le fichier sélectionné.",
      errCopy: "Copie automatique indisponible — texte sélectionné, utilisez Ctrl+C / Cmd+C.",
      kpiOver: "Surfacturation HT",
      kpiOverSub: (v) => `${v} TTC`,
      kpiVat: "Écart de TVA",
      kpiVatSub: (inv, exp) => `Facturée ${inv} / attendue ${exp}`,
      kpiTotal: "Total facture TTC",
      kpiTotalCredit: "Total avoir TTC",
      kpiTotalSub: (v) => `${v} HT`,
      kpiLines: "Lignes auditées",
      kpiLinesVal: (n) => `${n} lignes`,
      kpiLinesSub: (c, w) => `${c} critiques · ${w} alertes`,
      metaSupplier: "Fournisseur",
      metaCustomer: "Client",
      metaDate: "Date d'émission",
      metaDue: "Échéance",
      metaNone: "Non renseignée",
      metaRef: "Réf. commande",
      metaBillingRef: "Facture créditée",
      metaSource: "Source",
      metaNoRef: "Aucune",
      recPrefix: "Action recommandée : ",
      noFindingsTitle: "Aucun écart détecté",
      noFindingsDetail: "Tous les prix unitaires, remises, taux de TVA et totaux correspondent au contrat-cadre actif.",
      sevCritical: "CRITIQUE",
      sevWarning: "ALERTE",
      sevInfo: "INFO",
      vatMissing: "Manquante",
      notInAgreement: "Hors contrat",
      stOk: "Conforme",
      stWarn: "À vérifier",
      stErr: "Écart",
      noDispute: "Aucun écart critique de prix ou de TVA détecté — aucune réclamation fournisseur nécessaire.",
      docInvoice: "Facture",
      docCreditNote: "Avoir",
      statusLabels: {
        approved: "Conforme — prêt pour écriture ERP",
        approvedCredit: "Avoir conforme — prêt pour écriture ERP",
        review_required: "Vérification rapide requise",
        discrepancy_found: "Écart détecté — bloquer le règlement",
        discrepancyCredit: "Écart sur avoir — suspendre le lettrage",
      },
    },
  };

  function detectInitialLang() {
    const params = new URLSearchParams(window.location.search);
    const q = (params.get("lang") || "").toLowerCase();
    if (SUPPORTED_LANGS.has(q)) {
      try {
        window.localStorage.setItem(LANG_STORAGE_KEY, q);
      } catch {
        // ignore storage errors
      }
      return q;
    }
    try {
      const saved = (window.localStorage.getItem(LANG_STORAGE_KEY) || "").toLowerCase();
      if (SUPPORTED_LANGS.has(saved)) return saved;
    } catch {
      // ignore storage errors
    }
    return "da";
  }

  const state = {
    lang: detectInitialLang(),
    samples: [],
    agreement: null,
    agreements: {},
    selectedSampleId: null,
    lastResult: null,
    activeExport: "economic",
  };

  const els = {
    sampleButtons: document.getElementById("sample-buttons"),
    toggleAgreementBtn: document.getElementById("toggle-agreement-btn"),
    agreementPanel: document.getElementById("agreement-panel"),
    agreementTitle: document.getElementById("agreement-title"),
    agreementNote: document.getElementById("agreement-note"),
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
    langFrBtn: document.getElementById("lang-fr-btn"),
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

  function currentLocale() {
    if (state.lang === "fr") return "fr-FR";
    if (state.lang === "en") return "en-US";
    return "da-DK";
  }

  function applyStaticTranslations() {
    const tr = t();
    document.documentElement.lang = state.lang;
    document.title = tr.docTitle;
    els.langDaBtn.setAttribute("aria-pressed", String(state.lang === "da"));
    els.langEnBtn.setAttribute("aria-pressed", String(state.lang === "en"));
    els.langFrBtn.setAttribute("aria-pressed", String(state.lang === "fr"));

    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (key && typeof tr[key] === "string") {
        node.textContent = tr[key];
      }
    });

    els.projectInput.placeholder = tr.phProject;
    const useEnLinks = state.lang === "en" || state.lang === "fr";
    els.navHome.href = useEnLinks ? "https://smithaalbaek.dk/en/" : "https://smithaalbaek.dk";
    els.navOrdre.href = useEnLinks ? "https://ordre.smithaalbaek.dk/?lang=en" : "https://ordre.smithaalbaek.dk";
    els.navHub.href = useEnLinks ? "https://hub.smithaalbaek.dk/?lang=en" : "https://hub.smithaalbaek.dk";
    els.footerHome.href = useEnLinks ? "https://smithaalbaek.dk/en/" : "https://smithaalbaek.dk";
    els.footerOrdre.href = useEnLinks ? "https://ordre.smithaalbaek.dk/?lang=en" : "https://ordre.smithaalbaek.dk";
  }

  function setLang(nextLang) {
    if (!SUPPORTED_LANGS.has(nextLang)) return;
    const prevLang = state.lang;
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
      if (
        prevLang !== nextLang &&
        (prevLang === "fr" || nextLang === "fr") &&
        els.xmlTextarea.value.trim().length >= 20
      ) {
        runAudit();
      }
    }
  }

  function formatApiError(detail, fallback) {
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item?.msg || JSON.stringify(item)).join(" · ");
    }
    return fallback;
  }

  function formatMoney(value, currency = "DKK") {
    const curr = String(currency || "DKK").toUpperCase();
    const num = Number(value ?? 0);
    const formatted = new Intl.NumberFormat(currentLocale(), {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num);
    if (curr === "DKK") {
      return state.lang === "da" ? `${formatted} kr.` : `${formatted} DKK`;
    }
    if (curr === "EUR") {
      return state.lang === "fr" ? `${formatted} €` : `${formatted} EUR`;
    }
    return `${formatted} ${curr}`;
  }

  function formatPct(value) {
    if (value === null || value === undefined) return "—";
    const num = Number(value);
    const sep = state.lang === "en" ? "%" : " %";
    return `${num.toLocaleString(currentLocale(), { maximumFractionDigits: 1 })}${sep}`;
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
    if (lower.includes("godkendt") || lower.includes("approved") || lower.includes("conforme")) {
      return "badge badge--ok";
    }
    if (lower.includes("moms") || lower.includes("vat") || lower.includes("tva")) {
      return "badge badge--warn";
    }
    return "badge badge--err";
  }

  function renderAgreementTable() {
    if (!state.agreement) return;
    const tr = t();
    const agr = state.agreement;
    const curr = agr.currency || "DKK";
    els.agreementTitle.textContent = `${agr.agreement_id} — ${agr.name}`;
    if (els.agreementNote && typeof tr.agreementNote === "function") {
      els.agreementNote.textContent = tr.agreementNote(
        formatMoney(agr.price_tolerance_dkk, curr),
        formatPct(agr.price_tolerance_pct),
        formatPct(agr.expected_vat_pct),
      );
    }
    els.toggleAgreementBtn.textContent = els.agreementPanel.hidden
      ? tr.showAgreement(agr.items.length)
      : tr.hideAgreement(agr.items.length);

    els.agreementTbody.replaceChildren();
    for (const item of agr.items) {
      const row = document.createElement("tr");
      const skuTd = createEl("td");
      skuTd.appendChild(createEl("span", "sku-code", item.sku));
      row.append(
        skuTd,
        createEl("td", "", item.name),
        createEl("td", "", item.unit),
        createEl("td", "num", formatMoney(item.list_price_dkk, curr)),
        createEl("td", "num", formatPct(item.discount_pct)),
        createEl("td", "num", formatMoney(item.net_price_dkk, curr)),
        createEl("td", "num", String(item.economic_account)),
      );
      els.agreementTbody.appendChild(row);
    }
  }

  function localizedSampleField(sample, baseKey) {
    if (state.lang === "fr" && sample[`${baseKey}_fr`]) return sample[`${baseKey}_fr`];
    if (state.lang === "en" && sample[`${baseKey}_en`]) return sample[`${baseKey}_en`];
    return sample[baseKey];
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

      const label = localizedSampleField(sample, "label");
      const badge = localizedSampleField(sample, "badge");
      const description = localizedSampleField(sample, "description");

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
    if (sample.agreement_id && state.agreements[sample.agreement_id]) {
      state.agreement = state.agreements[sample.agreement_id];
      renderAgreementTable();
    }
    els.xmlTextarea.value = sample.xml.trim();
    els.projectInput.value = "";
    updateXmlSizeHint();
    renderSampleButtons();
    if (autoRun) {
      runAudit();
    }
  }

  function syncActiveAgreementFromResult(data) {
    if (!data || !data.agreement_used) return;
    const aid = String(data.agreement_used).split(" — ")[0].trim();
    if (aid && state.agreements[aid] && state.agreement?.agreement_id !== aid) {
      state.agreement = state.agreements[aid];
      renderAgreementTable();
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
        agreement: state.selectedSampleId ? state.agreement : null,
        economic_journal_number: journalNum,
        project_reference: els.projectInput.value.trim() || null,
        lang: state.lang,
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
      syncActiveAgreementFromResult(data);
      renderResults(data);
      setStatus(tr.statusDone(data.invoice.invoice_number));
    } catch (err) {
      setStatus(err.message || tr.errAudit, true);
    } finally {
      els.runAuditBtn.disabled = false;
    }
  }

  async function runPdfUploadAudit(file) {
    const tr = t();
    const journalNum = Number(els.journalInput.value || 2);
    if (!Number.isInteger(journalNum) || journalNum < 1 || journalNum > 999) {
      setStatus(tr.errJournal, true);
      return;
    }

    els.runAuditBtn.disabled = true;
    setStatus(tr.statusRunningPdf);

    try {
      const formData = new FormData();
      formData.append("file", file, file.name);
      formData.append("economic_journal_number", String(journalNum));
      formData.append("lang", state.lang);
      const proj = els.projectInput.value.trim();
      if (proj) formData.append("project_reference", proj);

      const res = await fetch("/api/audit/upload", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(formatApiError(data.detail, tr.errAudit));
      }
      state.selectedSampleId = null;
      state.lastResult = data;
      syncActiveAgreementFromResult(data);
      renderSampleButtons();
      renderResults(data);
      const src = data.invoice.source_filename || file.name;
      setStatus(tr.statusDonePdf(data.invoice.invoice_number, src));
    } catch (err) {
      setStatus(err.message || tr.errAudit, true);
    } finally {
      els.runAuditBtn.disabled = false;
    }
  }

  function renderResults(data) {
    const tr = t();
    const { invoice, summary, lines, findings } = data;
    const curr = invoice.currency || "DKK";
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

    if (state.lang === "fr") {
      els.overallBadge.textContent = summary.status_label_fr || tr.statusLabels[statusKey] || summary.status_label_da;
    } else if (state.lang === "en") {
      els.overallBadge.textContent = tr.statusLabels[statusKey] || summary.status_label_da;
    } else {
      els.overallBadge.textContent = summary.status_label_da;
    }

    els.kpiGrid.replaceChildren();
    const kpis = [
      {
        label: tr.kpiOver,
        value: formatMoney(summary.total_overcharge_excl_vat_dkk, curr),
        sub: tr.kpiOverSub(formatMoney(summary.total_overcharge_incl_vat_dkk, curr)),
        tone: Number(summary.total_overcharge_excl_vat_dkk) > 0 ? "err" : "ok",
      },
      {
        label: tr.kpiVat,
        value: formatMoney(summary.vat_discrepancy_dkk, curr),
        sub: tr.kpiVatSub(
          formatMoney(invoice.invoiced_vat_total_dkk, curr),
          formatMoney(invoice.expected_vat_total_dkk, curr),
        ),
        tone: Math.abs(Number(summary.vat_discrepancy_dkk)) > 0.1 ? "err" : "ok",
      },
      {
        label: isCredit ? tr.kpiTotalCredit : tr.kpiTotal,
        value: formatMoney(invoice.payable_total_dkk, curr),
        sub: tr.kpiTotalSub(formatMoney(invoice.tax_exclusive_total_dkk, curr)),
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
    if (invoice.source_filename) {
      metaItems.push([tr.metaSource, invoice.source_filename]);
    }
    for (const [k, v] of metaItems) {
      const span = createEl("span");
      span.append(createEl("strong", "", `${k}: `), document.createTextNode(v));
      els.invoiceMetaBar.appendChild(span);
    }

    let recText = summary.recommended_action_da;
    if (state.lang === "fr" && summary.recommended_action_fr) {
      recText = summary.recommended_action_fr;
    } else if (state.lang === "en" && tr.recommendedEn[statusKey]) {
      recText = tr.recommendedEn[statusKey];
    }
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

    const numLocale = currentLocale();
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
        createEl("td", "num", formatMoney(line.invoiced_unit_price_dkk, curr)),
        createEl(
          "td",
          "num",
          line.agreed_net_price_dkk !== null ? formatMoney(line.agreed_net_price_dkk, curr) : tr.notInAgreement,
        ),
        createEl("td", "num", discountText),
        createEl("td", "num", vatText),
        createEl(
          "td",
          "num",
          Number(line.overcharge_dkk) > 0 ? `+${formatMoney(line.overcharge_dkk, curr)}` : formatMoney(0, curr),
        ),
        statusTd,
      );
      els.linesTbody.appendChild(row);
    }

    renderActiveExport();
  }

  function getActiveExportContent() {
    const tr = t();
    if (!state.lastResult) return { text: "", filename: "export.json", mime: "application/json" };
    const inv = state.lastResult.invoice;
    const invNo = inv.invoice_number.replace(/[^a-zA-Z0-9_-]/g, "_");
    if (state.activeExport === "economic") {
      return {
        text: JSON.stringify(state.lastResult.economic_draft, null, 2),
        filename: `economic-kladde-${invNo}.json`,
        mime: "application/json",
      };
    }
    if (state.activeExport === "uniconta") {
      return {
        text: JSON.stringify(state.lastResult.uniconta_draft, null, 2),
        filename: `uniconta-kladde-${invNo}.json`,
        mime: "application/json",
      };
    }
    if (state.activeExport === "bc_ekomplet") {
      return {
        text: JSON.stringify(state.lastResult.bc_ekomplet_draft, null, 2),
        filename: `bc-ekomplet-kladde-${invNo}.json`,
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
    const useFrenchDispute =
      state.lang === "fr" ||
      String(inv.currency || "").toUpperCase() === "EUR" ||
      String(inv.standard || "").toLowerCase().includes("factur-x") ||
      String(inv.standard || "").toLowerCase().includes("cii");
    const msg = useFrenchDispute
      ? state.lastResult.supplier_dispute_message_fr || state.lastResult.supplier_dispute_message_da || tr.noDispute
      : state.lastResult.supplier_dispute_message_da || tr.noDispute;
    return {
      text: msg,
      filename: useFrenchDispute ? `reclamation-fournisseur-${invNo}.txt` : `reklamation-${invNo}.txt`,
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
  els.langFrBtn.addEventListener("click", () => setLang("fr"));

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
    const isPdf = file.name.toLowerCase().endsWith(".pdf") || file.type === "application/pdf";
    if (isPdf) {
      els.xmlTextarea.value = "";
      updateXmlSizeHint();
      await runPdfUploadAudit(file);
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
      const res = await fetch(`/api/samples?lang=${encodeURIComponent(state.lang)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.agreement = data.agreement;
      state.agreements = data.agreements || {};
      if (data.agreement?.agreement_id && !state.agreements[data.agreement.agreement_id]) {
        state.agreements[data.agreement.agreement_id] = data.agreement;
      }
      state.samples = data.samples;
      renderAgreementTable();
      renderSampleButtons();
      if (state.samples.length > 0) {
        const initialId = data.default_sample_id || state.samples[0].id;
        selectSample(initialId, true);
      }
    } catch {
      setStatus(t().errLoad, true);
    }
  }

  init();
})();
