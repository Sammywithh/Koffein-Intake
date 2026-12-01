(() => {
  "use strict";

  const GUEST_ID = -1;

  const state = {
    profiles: [],
    guestProfile: null,
    activeProfileId: null,
    products: [],
    selectedProductId: null,
    intakes: [],
    curveData: null,
    optimizerData: null,
    dialogMode: "edit",
    consumedPercent: 100,
    lastPlotGeometry: null,
    activeTab: "today",
    historyRangeDays: "all",
    historyQuery: "",
    editingIntake: null,
    deletingIntake: null,
  };

  const els = {
    profileSelect: document.getElementById("profile-select"),
    btnGuestMode: document.getElementById("btn-guest-mode"),
    btnEditProfile: document.getElementById("btn-edit-profile"),
    btnNewProfile: document.getElementById("btn-new-profile"),
    guestActions: document.getElementById("guest-actions"),
    btnSaveGuest: document.getElementById("btn-save-guest"),
    btnResetGuest: document.getElementById("btn-reset-guest"),
    platformBadge: document.getElementById("platform-badge"),
    footerDbPath: document.getElementById("footer-db-path"),

    tabBtnToday: document.getElementById("tab-btn-today"),
    tabBtnHistory: document.getElementById("tab-btn-history"),
    tabBadgeToday: document.getElementById("tab-badge-today"),
    tabBadgeHistory: document.getElementById("tab-badge-history"),
    btnMobileJumpIntake: document.getElementById("btn-mobile-jump-intake"),
    panelToday: document.getElementById("panel-today"),
    panelHistory: document.getElementById("panel-history"),
    intakeFormSection: document.getElementById("intake-form-section"),

    kpiCurrentMg: document.getElementById("kpi-current-mg"),
    kpiCurrentPlasma: document.getElementById("kpi-current-plasma"),
    kpiPeakMg: document.getElementById("kpi-peak-mg"),
    kpiPeakSub: document.getElementById("kpi-peak-sub"),
    kpiSleepMg: document.getElementById("kpi-sleep-mg"),
    kpiSleepSub: document.getElementById("kpi-sleep-sub"),
    kpiHalfLife: document.getElementById("kpi-half-life"),
    kpiVd: document.getElementById("kpi-vd"),
    kpiDailyDose: document.getElementById("kpi-daily-dose"),
    kpiDailySub: document.getElementById("kpi-daily-sub"),
    dailyDoseProgress: document.getElementById("daily-dose-progress"),

    canvas: document.getElementById("pk-canvas"),
    tooltip: document.getElementById("chart-tooltip"),
    chartReadout: document.getElementById("chart-readout"),

    intakesCount: document.getElementById("intakes-count"),
    intakesTbody: document.getElementById("intakes-tbody"),
    intakesHistoryHint: document.getElementById("intakes-history-hint"),

    histKpiDays: document.getElementById("hist-kpi-days"),
    histKpiEntries: document.getElementById("hist-kpi-entries"),
    histKpiAvg: document.getElementById("hist-kpi-avg"),
    histKpiAvgSub: document.getElementById("hist-kpi-avg-sub"),
    histKpiMax: document.getElementById("hist-kpi-max"),
    histKpiMaxSub: document.getElementById("hist-kpi-max-sub"),
    histKpiTopProduct: document.getElementById("hist-kpi-top-product"),
    histKpiTopSub: document.getElementById("hist-kpi-top-sub"),
    historyFilteredCount: document.getElementById("history-filtered-count"),
    historySearch: document.getElementById("history-search"),
    historyRangeButtons: Array.from(document.querySelectorAll(".btn-hist-range")),
    historyDaysList: document.getElementById("history-days-list"),

    productQuery: document.getElementById("product-query"),
    productDatalist: document.getElementById("product-datalist"),
    btnResearch: document.getElementById("btn-research"),
    productSourceBadge: document.getElementById("product-source-badge"),
    productNotes: document.getElementById("product-notes"),

    intakeForm: document.getElementById("intake-form"),
    prodUnit: document.getElementById("prod-unit"),
    prodStdSize: document.getElementById("prod-std-size"),
    prodCaff100: document.getElementById("prod-caff-100"),
    prodCaffStd: document.getElementById("prod-caff-std"),
    lblCaff100: document.getElementById("lbl-caff-100"),
    lblCaffStd: document.getElementById("lbl-caff-std"),
    btnSaveProduct: document.getElementById("btn-save-product"),

    pctButtons: Array.from(document.querySelectorAll("#intake-form .btn-pct")),
    consumedAmount: document.getElementById("consumed-amount"),
    lblConsumedAmount: document.getElementById("lbl-consumed-amount"),
    consumedCaffeine: document.getElementById("consumed-caffeine"),
    startTime: document.getElementById("start-time"),
    btnSetNow: document.getElementById("btn-set-now"),
    durationMinutes: document.getElementById("duration-minutes"),
    durationChips: Array.from(document.querySelectorAll("#intake-form .btn-chip")),
    intakeDailyPreview: document.getElementById("intake-daily-preview"),

    optDosePreview: document.getElementById("opt-dose-preview"),
    optDurPreview: document.getElementById("opt-dur-preview"),
    optSleepTime: document.getElementById("opt-sleep-time"),
    optSleepTarget: document.getElementById("opt-sleep-target"),
    btnRunOptimizer: document.getElementById("btn-run-optimizer"),
    optimizerResults: document.getElementById("optimizer-results"),
    optPeakBox: document.getElementById("opt-peak-box"),
    optPeakMsg: document.getElementById("opt-peak-msg"),
    optSleepBox: document.getElementById("opt-sleep-box"),
    optSleepMsg: document.getElementById("opt-sleep-msg"),
    optCombinedBox: document.getElementById("opt-combined-box"),
    optCombinedMsg: document.getElementById("opt-combined-msg"),
    btnApplyRecommended: document.getElementById("btn-apply-recommended"),

    profileDialog: document.getElementById("profile-dialog"),
    profileDialogTitle: document.getElementById("profile-dialog-title"),
    profileForm: document.getElementById("profile-form"),
    btnCloseDialog: document.getElementById("btn-close-dialog"),
    btnCancelProfile: document.getElementById("btn-cancel-profile"),
    btnDeleteProfile: document.getElementById("btn-delete-profile"),

    profName: document.getElementById("prof-name"),
    profGender: document.getElementById("prof-gender"),
    profWeight: document.getElementById("prof-weight"),
    profHeight: document.getElementById("prof-height"),
    profAge: document.getElementById("prof-age"),
    profBaseHl: document.getElementById("prof-base-hl"),
    profHabituation: document.getElementById("prof-habituation"),
    profCustomHl: document.getElementById("prof-custom-hl"),
    profSmoker: document.getElementById("prof-smoker"),
    profOc: document.getElementById("prof-oc"),
    profKa: document.getElementById("prof-ka"),
    profMaxDailyDose: document.getElementById("prof-max-daily-dose"),
    profSleepTime: document.getElementById("prof-sleep-time"),
    profSleepThreshold: document.getElementById("prof-sleep-threshold"),

    guestSaveDialog: document.getElementById("guest-save-dialog"),
    guestSaveForm: document.getElementById("guest-save-form"),
    guestProfileName: document.getElementById("guest-profile-name"),
    btnCloseGuestDialog: document.getElementById("btn-close-guest-dialog"),
    btnCancelGuestDialog: document.getElementById("btn-cancel-guest-dialog"),

    deleteIntakeDialog: document.getElementById("delete-intake-dialog"),
    deleteIntakeForm: document.getElementById("delete-intake-form"),
    deleteIntakeSummary: document.getElementById("delete-intake-summary"),
    btnCloseDeleteDialog: document.getElementById("btn-close-delete-dialog"),
    btnCancelDeleteIntake: document.getElementById("btn-cancel-delete-intake"),

    editIntakeDialog: document.getElementById("edit-intake-dialog"),
    editIntakeForm: document.getElementById("edit-intake-form"),
    btnCloseEditDialog: document.getElementById("btn-close-edit-dialog"),
    btnCancelEditIntake: document.getElementById("btn-cancel-edit-intake"),
    editProductName: document.getElementById("edit-product-name"),
    editUnit: document.getElementById("edit-unit"),
    editStdSize: document.getElementById("edit-std-size"),
    editPctButtons: Array.from(document.querySelectorAll("#edit-intake-form .btn-edit-pct")),
    lblEditConsumedAmount: document.getElementById("lbl-edit-consumed-amount"),
    editConsumedAmount: document.getElementById("edit-consumed-amount"),
    editCaffeineMg: document.getElementById("edit-caffeine-mg"),
    editStartTime: document.getElementById("edit-start-time"),
    btnEditSetNow: document.getElementById("btn-edit-set-now"),
    editDurationMinutes: document.getElementById("edit-duration-minutes"),
    editDurationChips: Array.from(document.querySelectorAll("#edit-intake-form .btn-edit-chip")),

    statusToast: document.getElementById("status-toast"),
  };

  let toastTimer = null;

  function showToast(message) {
    els.statusToast.textContent = message;
    els.statusToast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.statusToast.hidden = true;
    }, 3400);
  }

  function safeCssEscape(value) {
    const str = String(value ?? "");
    if (window.CSS && typeof window.CSS.escape === "function") {
      return window.CSS.escape(str);
    }
    return str.replace(/[^a-zA-Z0-9_-]/g, "\\$&");
  }

  function safeMatches(el, selector) {
    if (!el || typeof el.matches !== "function") return false;
    try {
      return el.matches(selector);
    } catch {
      return false;
    }
  }

  function openModalSafe(dialog) {
    if (!dialog) return;
    if (dialog.hasAttribute("data-closing")) {
      dialog.removeAttribute("data-closing");
      if (dialog.open) {
        try {
          dialog.close();
        } catch {
          // ignore
        }
      }
    }
    if (!dialog.open) {
      try {
        dialog.showModal();
      } catch {
        dialog.setAttribute("open", "");
      }
    }
  }

  async function apiFetch(url, options = {}) {
    const opts = {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    };
    const response = await fetch(url, opts);
    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const err = await response.json();
        if (err?.detail) detail = String(err.detail);
      } catch {
        // ignore JSON parse failure
      }
      throw new Error(detail);
    }
    return response.json();
  }

  function toLocalInputValue(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return (
      `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
      `T${pad(date.getHours())}:${pad(date.getMinutes())}`
    );
  }

  function formatTimeShort(isoStr) {
    if (!isoStr) return "–";
    const dt = new Date(isoStr);
    if (Number.isNaN(dt.getTime())) return isoStr;
    return dt.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
  }

  function formatDateTimeShort(isoStr) {
    if (!isoStr) return "–";
    const dt = new Date(isoStr);
    if (Number.isNaN(dt.getTime())) return isoStr;
    return dt.toLocaleString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function getLocalDateKey(input) {
    const pad = (n) => String(n).padStart(2, "0");
    if (input instanceof Date) {
      return `${input.getFullYear()}-${pad(input.getMonth() + 1)}-${pad(input.getDate())}`;
    }
    const raw = String(input || "");
    const dt = new Date(raw);
    if (!Number.isNaN(dt.getTime())) {
      return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`;
    }
    return raw.slice(0, 10);
  }

  function formatDayHeading(dateKey) {
    const parts = String(dateKey || "").split("-").map(Number);
    if (parts.length !== 3 || parts.some(Number.isNaN)) return String(dateKey || "–");
    const dt = new Date(parts[0], parts[1] - 1, parts[2]);
    const formatted = dt.toLocaleDateString("de-DE", {
      weekday: "short",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    if (dateKey === getLocalDateKey(yesterday)) {
      return `Gestern — ${formatted}`;
    }
    return formatted;
  }

  function splitIntakesForViews(intakes) {
    const todayKey = getLocalDateKey(new Date());
    const todayItems = [];
    const pastItems = [];
    for (const item of intakes || []) {
      const key = getLocalDateKey(item.start_time_iso);
      if (key >= todayKey) {
        todayItems.push(item);
      } else {
        pastItems.push(item);
      }
    }
    return { todayKey, todayItems, pastItems };
  }

  function unitLabel(unit) {
    if (unit === "piece") return "Stück";
    return unit || "ml";
  }

  function getActiveProfile() {
    if (state.activeProfileId === GUEST_ID) {
      return state.guestProfile;
    }
    return (
      state.profiles.find((p) => p.id === state.activeProfileId) ||
      state.profiles[0] ||
      state.guestProfile
    );
  }

  // ------------------------------------------------------------------
  // Initialization & Data Loading
  // ------------------------------------------------------------------
  async function loadStatus() {
    const status = await apiFetch("/api/status");
    const modeLabel = status.storage_mode === "portable" ? "Portable" : "Standard";
    els.platformBadge.textContent = `${status.os} · Python ${status.python_version} · ${modeLabel}`;
    els.footerDbPath.textContent = `SQLite: ${status.db_path}`;
  }

  async function loadProfiles(preferredId = null) {
    const data = await apiFetch("/api/profiles");
    state.profiles = data.profiles || [];
    state.guestProfile = data.guest;

    if (preferredId !== null) {
      state.activeProfileId = preferredId;
    } else if (state.activeProfileId === null) {
      if (data.active_profile_id !== undefined && data.active_profile_id !== null) {
        state.activeProfileId = Number(data.active_profile_id);
      } else {
        state.activeProfileId = state.profiles.length > 0 ? state.profiles[0].id : GUEST_ID;
      }
    }

    renderProfileSelect();
    syncOptimizerDefaultsFromProfile();
  }

  function renderProfileSelect() {
    els.profileSelect.textContent = "";

    for (const p of state.profiles) {
      const opt = document.createElement("option");
      opt.value = String(p.id);
      opt.textContent = `${p.name} (${p.weight_kg} kg · t₁/₂ ${p.effective_half_life_h} h)`;
      els.profileSelect.appendChild(opt);
    }

    if (state.guestProfile) {
      const gOpt = document.createElement("option");
      gOpt.value = String(GUEST_ID);
      gOpt.textContent = `${state.guestProfile.name} (${state.guestProfile.weight_kg} kg)`;
      els.profileSelect.appendChild(gOpt);
    }

    els.profileSelect.value = String(state.activeProfileId);
    const isGuest = state.activeProfileId === GUEST_ID;
    els.guestActions.hidden = !isGuest;
    els.btnGuestMode.classList.toggle("btn-primary", isGuest);
    els.btnGuestMode.classList.toggle("btn-secondary", !isGuest);
  }

  function syncOptimizerDefaultsFromProfile() {
    const prof = getActiveProfile();
    if (!prof) return;
    els.optSleepTime.value = prof.sleep_time || "23:00";
    els.optSleepTarget.value = String(prof.sleep_threshold_mg ?? 40);
  }

  async function loadProducts(query = "") {
    const params = new URLSearchParams({ q: query, limit: "100" });
    const data = await apiFetch(`/api/products?${params.toString()}`);
    state.products = data.products || [];
    els.productDatalist.textContent = "";
    for (const prod of state.products) {
      const opt = document.createElement("option");
      opt.value = prod.name;
      opt.textContent = `${prod.standard_size} ${unitLabel(prod.unit)} = ${prod.caffeine_per_standard_unit} mg`;
      els.productDatalist.appendChild(opt);
    }
  }

  async function refreshProfileData() {
    if (state.activeProfileId === null) return;
    const refIso = toLocalInputValue(new Date()) + ":00";
    const [intakeResp, curveResp] = await Promise.all([
      apiFetch(`/api/intakes?profile_id=${state.activeProfileId}`),
      apiFetch(
        `/api/pharmacokinetics/curve?profile_id=${state.activeProfileId}&reference_time_iso=${encodeURIComponent(refIso)}`
      ),
    ]);
    state.intakes = intakeResp.intakes || [];
    state.curveData = curveResp;
    renderIntakesTable();
    renderHistoryView();
    renderKPIs();
    recomputeConsumedCaffeine();
    if (state.activeTab === "today") {
      drawChart();
    }
  }

  // ------------------------------------------------------------------
  // Product Form & Separate Quantity Logic
  // ------------------------------------------------------------------
  function updateProductUnitLabels() {
    const unit = els.prodUnit.value;
    if (unit === "piece") {
      els.lblCaff100.textContent = "mg / Stück";
      els.lblCaffStd.textContent = "mg / Packung";
      els.lblConsumedAmount.textContent = "Menge (Stück)";
    } else {
      els.lblCaff100.textContent = `mg / 100 ${unit}`;
      els.lblCaffStd.textContent = "mg / Packung";
      els.lblConsumedAmount.textContent = `Menge (${unit})`;
    }
  }

  function applyProductToForm(prod) {
    state.selectedProductId = prod.id ?? null;
    els.productQuery.value = prod.name || "";
    els.prodUnit.value = prod.unit || "ml";
    els.prodStdSize.value = String(prod.standard_size ?? 250);
    els.prodCaff100.value = String(prod.caffeine_per_100 ?? 0);
    els.prodCaffStd.value = String(prod.caffeine_per_standard_unit ?? 0);

    const sourceNames = {
      seed: "Basis-DB",
      manual: "Manuell",
      openfoodfacts: "OpenFoodFacts",
      llm: "LLM-Recherche",
      heuristic: "Heuristik",
    };
    const src = prod.source || "manual";
    els.productSourceBadge.textContent = prod.cache_hit
      ? `Cache · ${sourceNames[src] || src}`
      : sourceNames[src] || src;
    els.productSourceBadge.className =
      "source-pill " + (prod.caffeine_per_standard_unit === 0 ? "source-pill-ok" : "source-pill-info");
    els.productNotes.textContent = prod.notes || "Werte können bei Bedarf direkt korrigiert werden.";

    updateProductUnitLabels();
    setConsumedPercent(100);
  }

  function setConsumedPercent(pct) {
    state.consumedPercent = pct;
    const stdSize = Math.max(0.01, Number(els.prodStdSize.value) || 0);
    const amount = Number(((stdSize * pct) / 100).toFixed(2));
    els.consumedAmount.value = String(amount);

    for (const btn of els.pctButtons) {
      const isMatch = Number(btn.dataset.pct) === pct;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-pressed", isMatch ? "true" : "false");
    }
    recomputeConsumedCaffeine();
  }

  function recomputeFromPer100() {
    const unit = els.prodUnit.value;
    const stdSize = Math.max(0.01, Number(els.prodStdSize.value) || 0);
    const per100 = Math.max(0, Number(els.prodCaff100.value) || 0);
    const perStd = unit === "piece" ? per100 * stdSize : (per100 * stdSize) / 100;
    els.prodCaffStd.value = String(Number(perStd.toFixed(2)));
    setConsumedPercent(state.consumedPercent);
  }

  function recomputeFromPerStd() {
    const unit = els.prodUnit.value;
    const stdSize = Math.max(0.01, Number(els.prodStdSize.value) || 0);
    const perStd = Math.max(0, Number(els.prodCaffStd.value) || 0);
    const per100 = unit === "piece" ? perStd / stdSize : (perStd / stdSize) * 100;
    els.prodCaff100.value = String(Number(per100.toFixed(2)));
    recomputeConsumedCaffeine();
  }

  function recomputeConsumedCaffeine() {
    const stdSize = Math.max(0.01, Number(els.prodStdSize.value) || 0);
    const perStd = Math.max(0, Number(els.prodCaffStd.value) || 0);
    const amount = Math.max(0, Number(els.consumedAmount.value) || 0);
    const pct = (amount / stdSize) * 100;
    state.consumedPercent = Number(pct.toFixed(1));

    for (const btn of els.pctButtons) {
      const isMatch = Math.abs(Number(btn.dataset.pct) - pct) < 0.25;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-pressed", isMatch ? "true" : "false");
    }

    const doseMg = Number(((perStd * amount) / stdSize).toFixed(2));
    els.consumedCaffeine.value = String(doseMg);
    els.optDosePreview.textContent = `${doseMg.toFixed(1)} mg`;
    els.optDurPreview.textContent = `${Number(els.durationMinutes.value || 0)} Min.`;

    if (els.intakeDailyPreview) {
      const selectedDay = getLocalDateKey(els.startTime.value || new Date());
      const existingOnDay = (state.intakes || [])
        .filter((item) => getLocalDateKey(item.start_time_iso) === selectedDay)
        .reduce((acc, item) => acc + Math.max(0, Number(item.caffeine_mg || 0)), 0);
      const maxDaily = Math.max(25, Number(getActiveProfile()?.max_daily_dose_mg ?? 400));
      const projected = existingOnDay + doseMg;
      const pctOfMax = (projected / maxDaily) * 100;
      const diff = maxDaily - projected;

      if (projected > maxDaily) {
        els.intakeDailyPreview.textContent =
          `⚠ Mit dieser Dosis am ${selectedDay.slice(8, 10)}.${selectedDay.slice(5, 7)}.: ${projected.toFixed(1)} / ${maxDaily.toFixed(0)} mg (${pctOfMax.toFixed(0)} % · +${Math.abs(diff).toFixed(1)} mg über Limit)`;
        els.intakeDailyPreview.className = "daily-preview-line is-danger";
      } else if (pctOfMax >= 80) {
        els.intakeDailyPreview.textContent =
          `Mit dieser Dosis am ${selectedDay.slice(8, 10)}.${selectedDay.slice(5, 7)}.: ${projected.toFixed(1)} / ${maxDaily.toFixed(0)} mg (${pctOfMax.toFixed(0)} % · noch ${diff.toFixed(1)} mg frei)`;
        els.intakeDailyPreview.className = "daily-preview-line is-warn";
      } else {
        els.intakeDailyPreview.textContent =
          `Mit dieser Dosis am ${selectedDay.slice(8, 10)}.${selectedDay.slice(5, 7)}.: ${projected.toFixed(1)} / ${maxDaily.toFixed(0)} mg (${pctOfMax.toFixed(0)} % · noch ${diff.toFixed(1)} mg frei)`;
        els.intakeDailyPreview.className = "daily-preview-line";
      }
    }
  }

  async function handleResearchProduct() {
    const query = els.productQuery.value.trim();
    if (!query) {
      showToast("Bitte zuerst einen Produktnamen eingeben.");
      els.productQuery.focus();
      return;
    }
    els.btnResearch.disabled = true;
    els.btnResearch.textContent = "Suche...";
    try {
      const result = await apiFetch("/api/products/research", {
        method: "POST",
        body: JSON.stringify({ query, save_to_cache: true, force_refresh: true }),
      });
      applyProductToForm(result);
      await loadProducts();
      showToast(`Produkt geladen: ${result.name} (${result.caffeine_per_standard_unit} mg)`);
    } catch (err) {
      showToast(`Recherche fehlgeschlagen: ${err.message}`);
    } finally {
      els.btnResearch.disabled = false;
      els.btnResearch.textContent = "Suchen";
    }
  }

  async function handleSaveProductCorrection() {
    const name = els.productQuery.value.trim();
    if (!name) {
      showToast("Bitte einen Produktnamen angeben.");
      els.productQuery.focus();
      return;
    }
    try {
      const saved = await apiFetch("/api/products", {
        method: "POST",
        body: JSON.stringify({
          name,
          category: "Benutzerdefiniert",
          unit: els.prodUnit.value,
          standard_size: Number(els.prodStdSize.value),
          caffeine_per_100: Number(els.prodCaff100.value),
          caffeine_per_standard_unit: Number(els.prodCaffStd.value),
          source: "manual",
          notes: "Manuell korrigiert & im SQLite-Cache gespeichert",
        }),
      });
      applyProductToForm({ ...saved, cache_hit: true });
      await loadProducts();
      showToast(`"${saved.name}" im Cache gespeichert.`);
    } catch (err) {
      showToast(`Speichern fehlgeschlagen: ${err.message}`);
    }
  }

  async function handleAddIntake(event) {
    event.preventDefault();
    if (!els.intakeForm.reportValidity()) return;

    const name = els.productQuery.value.trim() || "Benutzerdefiniertes Getränk";
    const startVal = els.startTime.value;
    const startIso = startVal.length === 16 ? `${startVal}:00` : startVal;
    const stdSize = Math.max(0.01, Number(els.prodStdSize.value));
    const amount = Math.max(0.01, Number(els.consumedAmount.value));
    const pct = Number(((amount / stdSize) * 100).toFixed(1));
    const doseMg = Math.max(0, Number(els.consumedCaffeine.value));
    const durMin = Math.max(0, Number(els.durationMinutes.value));

    try {
      await apiFetch("/api/intakes", {
        method: "POST",
        body: JSON.stringify({
          profile_id: state.activeProfileId,
          product_id: state.selectedProductId,
          product_name: name,
          unit: els.prodUnit.value,
          standard_size: stdSize,
          consumed_amount: amount,
          consumed_percent: pct,
          caffeine_mg: doseMg,
          start_time_iso: startIso,
          duration_minutes: durMin,
        }),
      });
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      await refreshProfileData();
      showToast(`Einnahme gespeichert: ${name} (${doseMg.toFixed(1)} mg)`);
    } catch (err) {
      showToast(`Fehler beim Speichern: ${err.message}`);
    }
  }

  // ------------------------------------------------------------------
  // KPIs & Intakes Table
  // ------------------------------------------------------------------
  function renderKPIs() {
    const summary = state.curveData?.summary;
    const prof = getActiveProfile();
    if (!summary || !prof) return;

    els.kpiCurrentMg.textContent = `${summary.current_active_mg.toFixed(1)} mg`;
    els.kpiCurrentPlasma.textContent = `Plasma: ${summary.current_plasma_mg_l.toFixed(3)} mg/l`;

    els.kpiPeakMg.textContent = `${summary.daily_peak_mg.toFixed(1)} mg`;
    if (summary.daily_peak_time_iso) {
      els.kpiPeakSub.textContent =
        `${summary.daily_peak_plasma_mg_l.toFixed(3)} mg/l um ${formatTimeShort(summary.daily_peak_time_iso)} Uhr`;
    } else {
      els.kpiPeakSub.textContent = "Noch kein Tages-Peak";
    }

    const sleepTarget = Number(prof.sleep_threshold_mg ?? 40);
    const sleepStatus = summary.caffeine_at_sleep_mg <= sleepTarget ? "✓ Im Ziel" : "⚠ Über Ziel";
    els.kpiSleepMg.textContent = `${summary.caffeine_at_sleep_mg.toFixed(1)} mg`;
    els.kpiSleepSub.textContent =
      `Um ${formatTimeShort(summary.sleep_time_iso)} (${summary.plasma_at_sleep_mg_l.toFixed(3)} mg/l) · ${sleepStatus} (≤ ${sleepTarget} mg)`;

    els.kpiHalfLife.textContent = `${summary.effective_half_life_h.toFixed(2)} h`;
    els.kpiVd.textContent = `V_d: ${summary.volume_of_distribution_l.toFixed(1)} l · k_e=${summary.ke_per_h.toFixed(3)} h⁻¹`;

    const dailyTotal = Number(summary.daily_total_dose_mg ?? 0);
    const maxDaily = Math.max(25, Number(summary.max_daily_dose_mg ?? prof.max_daily_dose_mg ?? 400));
    const dailyPct = Number(summary.daily_dose_percent ?? (dailyTotal / maxDaily) * 100);
    const remaining = Number(summary.remaining_daily_dose_mg ?? maxDaily - dailyTotal);

    if (els.kpiDailyDose && els.dailyDoseProgress && els.kpiDailySub) {
      els.kpiDailyDose.textContent = `${dailyTotal.toFixed(1)} / ${maxDaily.toFixed(0)} mg (${dailyPct.toFixed(0)} %)`;
      els.dailyDoseProgress.max = maxDaily;
      els.dailyDoseProgress.value = Math.min(dailyTotal, maxDaily);

      if (dailyTotal > maxDaily) {
        els.dailyDoseProgress.dataset.level = "danger";
        els.kpiDailySub.textContent = `⚠ Tageslimit um +${Math.abs(remaining).toFixed(1)} mg überschritten`;
        els.kpiDailySub.className = "daily-budget-sub is-danger";
      } else if (dailyPct >= 75) {
        els.dailyDoseProgress.dataset.level = "warn";
        els.kpiDailySub.textContent = `Noch ${remaining.toFixed(1)} mg Restbudget heute (nah am Limit)`;
        els.kpiDailySub.className = "daily-budget-sub is-warn";
      } else {
        delete els.dailyDoseProgress.dataset.level;
        els.kpiDailySub.textContent = `✓ Noch ${remaining.toFixed(1)} mg Restbudget heute`;
        els.kpiDailySub.className = "daily-budget-sub";
      }
    }
  }

  function switchTab(tabName) {
    const nextTab = tabName === "history" ? "history" : "today";
    state.activeTab = nextTab;
    const isToday = nextTab === "today";

    if (els.tabBtnToday && els.tabBtnHistory) {
      els.tabBtnToday.classList.toggle("is-active", isToday);
      els.tabBtnToday.setAttribute("aria-selected", String(isToday));
      els.tabBtnToday.tabIndex = isToday ? 0 : -1;

      els.tabBtnHistory.classList.toggle("is-active", !isToday);
      els.tabBtnHistory.setAttribute("aria-selected", String(!isToday));
      els.tabBtnHistory.tabIndex = !isToday ? 0 : -1;
    }

    if (els.panelToday) els.panelToday.hidden = !isToday;
    if (els.panelHistory) els.panelHistory.hidden = isToday;

    if (isToday) {
      requestAnimationFrame(() => drawChart(null));
    }
  }

  function createIntakeRow(item, { showDateWithTime = false } = {}) {
    const tr = document.createElement("tr");

    const tdName = document.createElement("td");
    tdName.className = "cell-product";
    tdName.dataset.label = "Produkt";
    tdName.textContent = item.product_name;

    const tdAmount = document.createElement("td");
    tdAmount.className = "cell-amount";
    tdAmount.dataset.label = "Menge";
    tdAmount.textContent = `${item.consumed_amount} ${unitLabel(item.unit)} (${Math.round(item.consumed_percent)} %)`;

    const tdCaff = document.createElement("td");
    tdCaff.className = "cell-caffeine";
    tdCaff.dataset.label = "Koffein";
    tdCaff.textContent = `${Number(item.caffeine_mg).toFixed(1)} mg`;

    const tdStart = document.createElement("td");
    tdStart.className = "cell-start";
    tdStart.dataset.label = "Startzeit";
    tdStart.textContent = showDateWithTime
      ? formatDateTimeShort(item.start_time_iso)
      : `${formatTimeShort(item.start_time_iso)} Uhr`;

    const tdDur = document.createElement("td");
    tdDur.className = "cell-duration";
    tdDur.dataset.label = "Dauer";
    tdDur.textContent = `${Math.round(item.duration_minutes)} Min.`;

    const tdAct = document.createElement("td");
    tdAct.className = "cell-actions";
    tdAct.dataset.label = "Aktion";
    const actGroup = document.createElement("div");
    actGroup.className = "table-actions";

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "btn btn-small btn-secondary";
    editBtn.textContent = "Bearbeiten";
    editBtn.addEventListener("click", () => openEditIntakeDialog(item));

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-small btn-outline btn-danger-outline";
    delBtn.textContent = "Entfernen";
    delBtn.addEventListener("click", () => openDeleteIntakeDialog(item));

    actGroup.append(editBtn, delBtn);
    tdAct.appendChild(actGroup);

    tr.append(tdName, tdAmount, tdCaff, tdStart, tdDur, tdAct);
    return tr;
  }

  function renderIntakesTable() {
    const { todayKey, todayItems, pastItems } = splitIntakesForViews(state.intakes);
    const pastDayCount = new Set(pastItems.map((i) => getLocalDateKey(i.start_time_iso))).size;

    els.intakesCount.textContent = `${todayItems.length} ${todayItems.length === 1 ? "Eintrag" : "Einträge"} heute`;
    if (els.tabBadgeToday) {
      els.tabBadgeToday.textContent = String(todayItems.length);
    }

    if (els.intakesHistoryHint) {
      if (pastDayCount > 0) {
        els.intakesHistoryHint.hidden = false;
        els.intakesHistoryHint.textContent =
          `${pastDayCount} vergangene ${pastDayCount === 1 ? "Tag" : "Tage"} (${pastItems.length} ${pastItems.length === 1 ? "Eintrag" : "Einträge"}) im Tab „Verlauf & Historie“ ansehen →`;
      } else {
        els.intakesHistoryHint.hidden = true;
      }
    }

    els.intakesTbody.textContent = "";

    if (todayItems.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "empty-cell";
      td.textContent = "Heute noch keine Einnahmen protokolliert.";
      tr.appendChild(td);
      els.intakesTbody.appendChild(tr);
      return;
    }

    for (const item of todayItems) {
      const isFutureDay = getLocalDateKey(item.start_time_iso) > todayKey;
      els.intakesTbody.appendChild(createIntakeRow(item, { showDateWithTime: isFutureDay }));
    }
  }

  function renderHistoryView() {
    if (!els.historyDaysList) return;

    const { pastItems } = splitIntakesForViews(state.intakes);
    const prof = getActiveProfile();
    const maxDaily = Math.max(25, Number(prof?.max_daily_dose_mg ?? 400));

    // Gruppierung nach lokalem Kalendertag (neuester Tag zuerst)
    const groupsMap = new Map();
    for (const item of pastItems) {
      const key = getLocalDateKey(item.start_time_iso);
      if (!groupsMap.has(key)) {
        groupsMap.set(key, { dateKey: key, items: [], totalMg: 0 });
      }
      const grp = groupsMap.get(key);
      grp.items.push(item);
      grp.totalMg += Math.max(0, Number(item.caffeine_mg || 0));
    }

    const allGroups = Array.from(groupsMap.values()).sort((a, b) =>
      b.dateKey.localeCompare(a.dateKey)
    );

    if (els.tabBadgeHistory) {
      els.tabBadgeHistory.textContent = `${allGroups.length} ${allGroups.length === 1 ? "Tag" : "Tage"}`;
    }

    // Historien-KPIs über alle vergangenen Tage
    if (els.histKpiDays) {
      els.histKpiDays.textContent = String(allGroups.length);
      els.histKpiEntries.textContent =
        `${pastItems.length} ${pastItems.length === 1 ? "Eintrag" : "Einträge"} gesamt`;
    }

    if (allGroups.length > 0) {
      const totalAllMg = allGroups.reduce((sum, g) => sum + g.totalMg, 0);
      const avgMg = totalAllMg / allGroups.length;
      const maxGroup = allGroups.reduce((best, g) => (g.totalMg > best.totalMg ? g : best), allGroups[0]);

      const productCounts = new Map();
      for (const item of pastItems) {
        const pname = String(item.product_name || "Unbekannt").trim();
        productCounts.set(pname, (productCounts.get(pname) || 0) + 1);
      }
      let topName = "–";
      let topCount = 0;
      for (const [pname, count] of productCounts.entries()) {
        if (count > topCount) {
          topName = pname;
          topCount = count;
        }
      }

      els.histKpiAvg.textContent = `${avgMg.toFixed(1)} mg`;
      els.histKpiAvgSub.textContent = `${((avgMg / maxDaily) * 100).toFixed(0)} % vom Tageslimit (${maxDaily.toFixed(0)} mg)`;
      els.histKpiMax.textContent = `${maxGroup.totalMg.toFixed(1)} mg`;
      els.histKpiMaxSub.textContent = formatDayHeading(maxGroup.dateKey);
      els.histKpiTopProduct.textContent = topName;
      els.histKpiTopSub.textContent = `${topCount}× in vergangenen Tagen`;
    } else {
      els.histKpiAvg.textContent = "0,0 mg";
      els.histKpiAvgSub.textContent = "an protokollierten Tagen";
      els.histKpiMax.textContent = "0,0 mg";
      els.histKpiMaxSub.textContent = "Noch keine Daten";
      els.histKpiTopProduct.textContent = "–";
      els.histKpiTopSub.textContent = "Noch keine Daten";
    }

    // Zeitraum- & Suchfilter anwenden
    let cutoffKey = null;
    if (state.historyRangeDays !== "all") {
      const daysBack = Number(state.historyRangeDays);
      if (!Number.isNaN(daysBack) && daysBack > 0) {
        const cutoffDate = new Date();
        cutoffDate.setDate(cutoffDate.getDate() - daysBack);
        cutoffKey = getLocalDateKey(cutoffDate);
      }
    }

    const q = state.historyQuery.trim().toLowerCase();
    const filteredGroups = [];
    for (const grp of allGroups) {
      if (cutoffKey && grp.dateKey < cutoffKey) continue;
      const heading = formatDayHeading(grp.dateKey);
      if (!q) {
        filteredGroups.push({ ...grp, heading, visibleItems: grp.items });
        continue;
      }
      const dateMatches =
        heading.toLowerCase().includes(q) || grp.dateKey.toLowerCase().includes(q);
      const matchingItems = dateMatches
        ? grp.items
        : grp.items.filter((i) => String(i.product_name || "").toLowerCase().includes(q));
      if (matchingItems.length > 0) {
        filteredGroups.push({ ...grp, heading, visibleItems: matchingItems });
      }
    }

    if (els.historyFilteredCount) {
      els.historyFilteredCount.textContent =
        `${filteredGroups.length} ${filteredGroups.length === 1 ? "Tag" : "Tage"}`;
    }

    els.historyDaysList.textContent = "";

    if (allGroups.length === 0) {
      const empty = document.createElement("div");
      empty.className = "history-empty-state";
      empty.textContent =
        "Noch keine vergangenen Tage vorhanden. Sobald Einträge von früheren Kalendertagen vorliegen, erscheinen sie hier tagesweise gruppiert.";
      els.historyDaysList.appendChild(empty);
      return;
    }

    if (filteredGroups.length === 0) {
      const empty = document.createElement("div");
      empty.className = "history-empty-state";
      empty.textContent = "Keine vergangenen Einträge für den aktuellen Filter gefunden.";
      els.historyDaysList.appendChild(empty);
      return;
    }

    filteredGroups.forEach((grp, idx) => {
      const details = document.createElement("details");
      details.className = "history-day-card";
      if (idx < 5 || q.length > 0) {
        details.open = true;
      }

      const summary = document.createElement("summary");
      summary.className = "history-day-summary";

      const titleGroup = document.createElement("span");
      titleGroup.className = "history-day-title-group";

      const chevron = document.createElement("span");
      chevron.className = "history-day-chevron";
      chevron.setAttribute("aria-hidden", "true");
      chevron.textContent = "▶";

      const titleSpan = document.createElement("span");
      titleSpan.className = "history-day-title";
      titleSpan.textContent = grp.heading;

      titleGroup.append(chevron, titleSpan);

      const meta = document.createElement("span");
      meta.className = "history-day-meta";

      const countSpan = document.createElement("span");
      countSpan.className = "count-tag";
      countSpan.textContent =
        `${grp.items.length} ${grp.items.length === 1 ? "Eintrag" : "Einträge"}`;

      const pct = (grp.totalMg / maxDaily) * 100;
      const dosePill = document.createElement("span");
      dosePill.className =
        "history-dose-pill " +
        (grp.totalMg > maxDaily ? "is-danger" : pct >= 75 ? "is-warn" : "is-ok");
      dosePill.textContent = `${grp.totalMg.toFixed(1)} / ${maxDaily.toFixed(0)} mg (${pct.toFixed(0)} %)`;

      meta.append(countSpan, dosePill);
      summary.append(titleGroup, meta);

      const body = document.createElement("div");
      body.className = "history-day-body";

      const scrollWrap = document.createElement("div");
      scrollWrap.className = "table-scroll";

      const table = document.createElement("table");
      table.className = "intake-table";

      const thead = document.createElement("thead");
      const headRow = document.createElement("tr");
      for (const col of ["Produkt", "Menge (Anteil)", "Koffein", "Startzeit", "Dauer", "Aktion"]) {
        const th = document.createElement("th");
        th.scope = "col";
        th.textContent = col;
        headRow.appendChild(th);
      }
      thead.appendChild(headRow);

      const tbody = document.createElement("tbody");
      for (const item of grp.visibleItems) {
        tbody.appendChild(createIntakeRow(item, { showDateWithTime: false }));
      }

      table.append(thead, tbody);
      scrollWrap.appendChild(table);
      body.appendChild(scrollWrap);
      details.append(summary, body);
      els.historyDaysList.appendChild(details);
    });
  }

  // ------------------------------------------------------------------
  // Delete Confirmation & Edit Intake Modal Dialogs
  // ------------------------------------------------------------------
  function openDeleteIntakeDialog(item) {
    state.deletingIntake = item;
    els.deleteIntakeSummary.textContent = "";

    const title = document.createElement("strong");
    title.textContent = item.product_name;

    const line1 = document.createElement("span");
    line1.textContent =
      `${item.consumed_amount} ${unitLabel(item.unit)} (${Math.round(item.consumed_percent)} %) · ${Number(item.caffeine_mg).toFixed(1)} mg Koffein`;

    const line2 = document.createElement("span");
    line2.className = "confirm-summary-meta";
    line2.textContent =
      `Start: ${formatDateTimeShort(item.start_time_iso)} Uhr · Dauer: ${Math.round(item.duration_minutes)} Min.`;

    els.deleteIntakeSummary.append(title, line1, line2);
    openModalSafe(els.deleteIntakeDialog);
  }

  async function handleConfirmDeleteIntake(event) {
    event.preventDefault();
    const item = state.deletingIntake;
    if (!item) return;

    try {
      await apiFetch(`/api/intakes/${item.id}?profile_id=${state.activeProfileId}`, {
        method: "DELETE",
      });
      state.deletingIntake = null;
      await closeTopLayer(els.deleteIntakeDialog);
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      await refreshProfileData();
      showToast(`Eintrag entfernt: ${item.product_name}`);
    } catch (err) {
      showToast(`Löschen fehlgeschlagen: ${err.message}`);
    }
  }

  function updateEditUnitLabel() {
    const unit = els.editUnit.value;
    els.lblEditConsumedAmount.textContent = `Menge (${unitLabel(unit)})`;
  }

  function syncEditPctButtons(pct) {
    for (const btn of els.editPctButtons) {
      const isMatch = Math.abs(Number(btn.dataset.pct) - pct) < 0.35;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-pressed", isMatch ? "true" : "false");
    }
  }

  function setEditConsumedPercent(pct) {
    const stdSize = Math.max(0.01, Number(els.editStdSize.value) || 0);
    const amount = Number(((stdSize * pct) / 100).toFixed(2));
    els.editConsumedAmount.value = String(amount);
    recomputeEditCaffeineFromAmount();
  }

  function recomputeEditCaffeineFromAmount() {
    if (!state.editingIntake) return;
    const stdSize = Math.max(0.01, Number(els.editStdSize.value) || 0);
    const amount = Math.max(0, Number(els.editConsumedAmount.value) || 0);
    const pct = (amount / stdSize) * 100;
    syncEditPctButtons(pct);
    const caffPerStd = Math.max(0, Number(state.editingIntake.caffeinePerStd || 0));
    const doseMg = Number(((caffPerStd * amount) / stdSize).toFixed(2));
    els.editCaffeineMg.value = String(doseMg);
  }

  function openEditIntakeDialog(item) {
    const stdSize = Math.max(0.01, Number(item.standard_size || 250));
    const amount = Math.max(0.01, Number(item.consumed_amount || stdSize));
    const caffMg = Math.max(0, Number(item.caffeine_mg || 0));
    const caffeinePerStd = (caffMg * stdSize) / amount;

    state.editingIntake = {
      ...item,
      caffeinePerStd,
    };

    els.editProductName.value = item.product_name || "";
    els.editUnit.value = item.unit || "ml";
    els.editStdSize.value = String(stdSize);
    els.editConsumedAmount.value = String(amount);
    els.editCaffeineMg.value = String(Number(caffMg.toFixed(2)));
    const parsedStart = new Date(item.start_time_iso);
    els.editStartTime.value = !Number.isNaN(parsedStart.getTime())
      ? toLocalInputValue(parsedStart)
      : String(item.start_time_iso || "").slice(0, 16);
    els.editDurationMinutes.value = String(Math.round(Number(item.duration_minutes || 0)));

    updateEditUnitLabel();
    syncEditPctButtons((amount / stdSize) * 100);
    openModalSafe(els.editIntakeDialog);
  }

  async function handleUpdateIntake(event) {
    event.preventDefault();
    if (!els.editIntakeForm.reportValidity() || !state.editingIntake) return;

    const orig = state.editingIntake;
    const name = els.editProductName.value.trim() || orig.product_name;
    const unit = els.editUnit.value;
    const stdSize = Math.max(0.01, Number(els.editStdSize.value));
    const amount = Math.max(0.01, Number(els.editConsumedAmount.value));
    const pct = Number(((amount / stdSize) * 100).toFixed(1));
    const doseMg = Math.max(0, Number(els.editCaffeineMg.value));
    const startVal = els.editStartTime.value;
    const startIso = startVal.length === 16 ? `${startVal}:00` : startVal;
    const durMin = Math.max(0, Number(els.editDurationMinutes.value));

    try {
      await apiFetch(`/api/intakes/${orig.id}`, {
        method: "PUT",
        body: JSON.stringify({
          profile_id: state.activeProfileId,
          product_id: name === orig.product_name ? (orig.product_id ?? null) : null,
          product_name: name,
          unit,
          standard_size: stdSize,
          consumed_amount: amount,
          consumed_percent: pct,
          caffeine_mg: doseMg,
          start_time_iso: startIso,
          duration_minutes: durMin,
          notes: orig.notes || "",
        }),
      });
      state.editingIntake = null;
      await closeTopLayer(els.editIntakeDialog);
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      await refreshProfileData();
      showToast(`Eintrag aktualisiert: ${name} (${doseMg.toFixed(1)} mg · ${Math.round(durMin)} Min.)`);
    } catch (err) {
      showToast(`Aktualisierung fehlgeschlagen: ${err.message}`);
    }
  }

  // ------------------------------------------------------------------
  // Optimizer
  // ------------------------------------------------------------------
  async function handleRunOptimizer() {
    const doseMg = Math.max(0, Number(els.consumedCaffeine.value) || 0);
    const durMin = Math.max(0, Number(els.durationMinutes.value) || 0);
    const refIso = toLocalInputValue(new Date()) + ":00";
    const sleepTime = els.optSleepTime.value || "23:00";
    const sleepTarget = Math.max(0, Number(els.optSleepTarget.value) || 40);

    els.btnRunOptimizer.disabled = true;
    try {
      const opt = await apiFetch("/api/pharmacokinetics/optimize", {
        method: "POST",
        body: JSON.stringify({
          profile_id: state.activeProfileId,
          candidate_dose_mg: doseMg,
          candidate_duration_minutes: durMin,
          reference_time_iso: refIso,
          sleep_time: sleepTime,
          sleep_target_mg: sleepTarget,
        }),
      });
      state.optimizerData = opt;
      state.curveData = opt.preview_curve;

      els.optimizerResults.hidden = false;
      els.optPeakMsg.textContent = opt.peak_optimization.message;
      els.optPeakBox.className =
        "opt-box " + (opt.peak_optimization.feasible ? "is-ok" : "is-warn");

      els.optSleepMsg.textContent = opt.sleep_optimization.message;
      els.optSleepBox.className =
        "opt-box " + (opt.sleep_optimization.feasible_at_reference ? "is-ok" : "is-danger");

      els.optCombinedMsg.textContent = opt.combined.message;
      els.optCombinedBox.className =
        "opt-box opt-combined " + (opt.combined.feasible_both ? "is-ok" : "is-warn");

      const recIso = opt.combined.recommended_start_time_iso;
      els.btnApplyRecommended.hidden = !recIso;
      els.btnApplyRecommended.dataset.startIso = recIso || "";

      renderKPIs();
      drawChart();
    } catch (err) {
      showToast(`Optimierung fehlgeschlagen: ${err.message}`);
    } finally {
      els.btnRunOptimizer.disabled = false;
    }
  }

  // ------------------------------------------------------------------
  // Interactive HTML5 Canvas Pharmacokinetic Chart (mg & mg/l)
  // ------------------------------------------------------------------
  function getThemeColors() {
    const isDark = window.matchMedia?.("(prefers-color-scheme: dark)")?.matches;
    const fallbacks = isDark
      ? {
          text: "#ede8de",
          muted: "#ada496",
          border: "#332f28",
          primary: "#e59648",
          preview: "#53cbd9",
          warn: "#f2ba57",
          ok: "#5cd492",
          surface: "#1d1b18",
        }
      : {
          text: "#1b1916",
          muted: "#575046",
          border: "#d7d0c3",
          primary: "#9a3b10",
          preview: "#0e6773",
          warn: "#8f4f06",
          ok: "#165e38",
          surface: "#fcfbf8",
        };

    const probe = document.createElement("span");
    probe.style.cssText = "position:fixed;visibility:hidden;pointer-events:none;";
    (document.body || document.documentElement).appendChild(probe);

    const resolveVar = (cssVar, fallback) => {
      probe.style.color = "";
      probe.style.color = `var(${cssVar})`;
      const computed = getComputedStyle(probe).color;
      return computed && !computed.includes("light-dark") ? computed : fallback;
    };

    const resolved = {
      text: resolveVar("--text", fallbacks.text),
      muted: resolveVar("--muted", fallbacks.muted),
      border: resolveVar("--border-subtle", fallbacks.border),
      primary: resolveVar("--primary", fallbacks.primary),
      preview: resolveVar("--preview", fallbacks.preview),
      warn: resolveVar("--warn", fallbacks.warn),
      ok: resolveVar("--ok", fallbacks.ok),
      surface: resolveVar("--surface", fallbacks.surface),
    };
    probe.remove();
    return resolved;
  }

  function drawChart(hoverIndex = null) {
    const canvas = els.canvas;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const cssWidth = Math.max(240, rect.width || 800);
    const cssHeight = Math.max(240, rect.height || 340);

    if (canvas.width !== Math.round(cssWidth * dpr) || canvas.height !== Math.round(cssHeight * dpr)) {
      canvas.width = Math.round(cssWidth * dpr);
      canvas.height = Math.round(cssHeight * dpr);
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssWidth, cssHeight);

    const colors = getThemeColors();
    const isCompact = cssWidth < 500;
    const pad = {
      top: 26,
      right: isCompact ? 46 : 68,
      bottom: 38,
      left: isCompact ? 38 : 56,
    };
    const plotW = Math.max(80, cssWidth - pad.left - pad.right);
    const plotH = Math.max(80, cssHeight - pad.top - pad.bottom);

    const curve = state.curveData;
    if (!curve || !curve.timestamps || curve.timestamps.length === 0) {
      ctx.fillStyle = colors.muted;
      ctx.font = "13px system-ui, sans-serif";
      ctx.fillText("Keine Zeitreihe verfügbar.", pad.left, pad.top + 30);
      return;
    }

    const timestamps = curve.timestamps;
    const active = curve.active_mg;
    const hasPreview = Boolean(curve.has_preview && curve.preview_mg?.length === timestamps.length);
    const preview = hasPreview ? curve.preview_mg : [];
    const summary = curve.summary || {};
    const prof = getActiveProfile();
    const vd = Math.max(1, Number(summary.volume_of_distribution_l || prof?.volume_of_distribution_l || 45));
    const sleepTargetMg = Number(els.optSleepTarget.value || prof?.sleep_threshold_mg || 40);
    const dailyPeakMg = Number(summary.daily_peak_mg || 0);

    let maxSeries = Math.max(100, sleepTargetMg * 1.2, dailyPeakMg * 1.15);
    for (let i = 0; i < active.length; i++) {
      const v = Number(active[i]);
      if (Number.isFinite(v) && v > maxSeries) maxSeries = v;
    }
    if (hasPreview) {
      for (let i = 0; i < preview.length; i++) {
        const v = Number(preview[i]);
        if (Number.isFinite(v) && v > maxSeries) maxSeries = v;
      }
    }
    const yMaxMg = Math.ceil(maxSeries / 25) * 25;
    const yMaxPlasma = yMaxMg / vd;

    const n = timestamps.length;
    const xForIndex = (idx) => pad.left + (idx / Math.max(1, n - 1)) * plotW;
    const yForMg = (mg) => pad.top + plotH - (Math.max(0, mg) / yMaxMg) * plotH;

    // Präzisions-Raster & Achsenbeschriftungen
    ctx.font = '11px ui-monospace, "Cascadia Mono", system-ui, sans-serif';
    if (isCompact) {
      ctx.fillStyle = colors.muted;
      ctx.textAlign = "right";
      ctx.fillText("mg", pad.left - 6, pad.top - 10);
      ctx.textAlign = "left";
      ctx.fillText("mg/l", pad.left + plotW + 6, pad.top - 10);
    }

    const yTicks = 5;
    for (let i = 0; i <= yTicks; i++) {
      const valMg = (yMaxMg * i) / yTicks;
      const y = Math.round(yForMg(valMg)) + 0.5;
      ctx.save();
      ctx.strokeStyle = colors.border;
      ctx.lineWidth = 1;
      if (i > 0) {
        ctx.setLineDash([2, 4]);
      }
      ctx.beginPath();
      ctx.moveTo(pad.left, y);
      ctx.lineTo(pad.left + plotW, y);
      ctx.stroke();
      ctx.restore();

      ctx.fillStyle = colors.muted;
      ctx.textAlign = "right";
      ctx.fillText(isCompact ? `${Math.round(valMg)}` : `${Math.round(valMg)} mg`, pad.left - 6, y + 3.5);

      ctx.textAlign = "left";
      const valPlasma = (yMaxPlasma * i) / yTicks;
      ctx.fillText(
        isCompact ? valPlasma.toFixed(1) : `${valPlasma.toFixed(2)} mg/l`,
        pad.left + plotW + 6,
        y + 3.5
      );
    }

    // X-Axis Time Labels (mit Kollisionsschutz für schmale Ansichten)
    const tsMs = timestamps.map((t) => new Date(t).getTime());
    const minMs = tsMs[0];
    const maxMs = tsMs[tsMs.length - 1];
    const spanHours = (maxMs - minMs) / 3600000;
    const minSpacingPx = spanHours > 28 ? 86 : 54;
    const maxLabels = Math.max(2, Math.floor(plotW / minSpacingPx));
    const labelStep = Math.max(1, Math.ceil(n / maxLabels));

    ctx.fillStyle = colors.muted;
    ctx.textAlign = "center";
    let lastRightEdge = -Infinity;
    for (let i = 0; i < n; i += labelStep) {
      const x = xForIndex(i);
      const dt = new Date(tsMs[i]);
      const lbl = spanHours > 28
        ? dt.toLocaleString("de-DE", { day: "2-digit", hour: "2-digit", minute: "2-digit" })
        : dt.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
      const textW = ctx.measureText(lbl).width;
      const leftEdge = x - textW / 2;
      if (leftEdge < pad.left - 10 || x + textW / 2 > pad.left + plotW + 10) {
        continue;
      }
      if (leftEdge > lastRightEdge + 10) {
        ctx.fillText(lbl, x, pad.top + plotH + 18);
        lastRightEdge = x + textW / 2;
      }
    }

    // Horizontal reference: Sleep Target
    if (sleepTargetMg > 0 && sleepTargetMg <= yMaxMg) {
      const ySleep = yForMg(sleepTargetMg);
      ctx.save();
      ctx.setLineDash([6, 4]);
      ctx.strokeStyle = colors.ok;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(pad.left, ySleep);
      ctx.lineTo(pad.left + plotW, ySleep);
      ctx.stroke();
      ctx.fillStyle = colors.ok;
      ctx.textAlign = "left";
      ctx.fillText(`Schlaf-Ziel (${sleepTargetMg} mg)`, pad.left + 6, ySleep - 5);
      ctx.restore();
    }

    // Horizontal reference: Existing Daily Peak
    if (dailyPeakMg > 0 && dailyPeakMg <= yMaxMg) {
      const yPeak = yForMg(dailyPeakMg);
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = colors.warn;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(pad.left, yPeak);
      ctx.lineTo(pad.left + plotW, yPeak);
      ctx.stroke();
      ctx.fillStyle = colors.warn;
      ctx.textAlign = "right";
      ctx.fillText(`Tages-Peak (${dailyPeakMg.toFixed(1)} mg)`, pad.left + plotW - 6, yPeak - 5);
      ctx.restore();
    }

    // Vertical Markers: Now & Bedtime (mit Kollisionsschutz auf schmalen Displays)
    function drawVerticalMarker(isoStr, label, strokeColor, avoidRange = null) {
      if (!isoStr) return null;
      const tMs = new Date(isoStr).getTime();
      if (Number.isNaN(tMs) || tMs < minMs || tMs > maxMs) return null;
      const frac = (tMs - minMs) / Math.max(1, maxMs - minMs);
      const x = pad.left + frac * plotW;
      ctx.save();
      ctx.setLineDash([3, 3]);
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(x, pad.top);
      ctx.lineTo(x, pad.top + plotH);
      ctx.stroke();

      const labelText = isCompact && label === "Schlafenszeit" ? "Schlaf" : label;
      const labelW = ctx.measureText(labelText).width;
      const labelX = Math.max(
        pad.left + labelW / 2 + 2,
        Math.min(pad.left + plotW - labelW / 2 - 4, x)
      );
      const bounds = { left: labelX - labelW / 2, right: labelX + labelW / 2 };
      const collides =
        avoidRange !== null &&
        bounds.left <= avoidRange.right + 6 &&
        bounds.right >= avoidRange.left - 6;

      ctx.textAlign = "center";
      if (collides) {
        const pillPadX = 4;
        const pillH = 14;
        const pillY = pad.top + 3;
        ctx.fillStyle = colors.surface;
        ctx.fillRect(bounds.left - pillPadX, pillY, labelW + pillPadX * 2, pillH);
        ctx.fillStyle = strokeColor;
        ctx.fillText(labelText, labelX, pillY + 11);
      } else {
        ctx.fillStyle = strokeColor;
        ctx.fillText(labelText, labelX, pad.top - 8);
      }
      ctx.restore();
      return bounds;
    }

    const nowBounds = drawVerticalMarker(curve.reference_time_iso, "Jetzt", colors.text);
    drawVerticalMarker(summary.sleep_time_iso, "Schlafenszeit", colors.ok, nowBounds);

    // Preview Curve (Dashed)
    if (hasPreview) {
      ctx.save();
      ctx.setLineDash([7, 5]);
      ctx.strokeStyle = colors.preview;
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      for (let i = 0; i < n; i++) {
        const x = xForIndex(i);
        const y = yForMg(preview[i]);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.restore();
    }

    // Primary Curve + Soft Fill
    ctx.save();
    ctx.strokeStyle = colors.primary;
    ctx.lineWidth = 2.8;
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const x = xForIndex(i);
      const y = yForMg(active[i]);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    ctx.globalAlpha = 0.12;
    ctx.fillStyle = colors.primary;
    ctx.lineTo(xForIndex(n - 1), pad.top + plotH);
    ctx.lineTo(xForIndex(0), pad.top + plotH);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Hover Crosshair
    if (hoverIndex !== null && hoverIndex >= 0 && hoverIndex < n) {
      const hx = xForIndex(hoverIndex);
      const hy = yForMg(active[hoverIndex]);
      ctx.save();
      ctx.strokeStyle = colors.muted;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(hx, pad.top);
      ctx.lineTo(hx, pad.top + plotH);
      ctx.stroke();

      ctx.fillStyle = colors.primary;
      ctx.beginPath();
      ctx.arc(hx, hy, 5, 0, Math.PI * 2);
      ctx.fill();

      if (hasPreview) {
        const py = yForMg(preview[hoverIndex]);
        ctx.fillStyle = colors.preview;
        ctx.beginPath();
        ctx.arc(hx, py, 5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    state.lastPlotGeometry = { pad, plotW, plotH, n, cssWidth };
  }

  function handleCanvasMove(event) {
    const geom = state.lastPlotGeometry;
    const curve = state.curveData;
    if (!geom || !curve || !curve.timestamps?.length) return;

    const rect = els.canvas.getBoundingClientRect();
    const relX = event.clientX - rect.left;
    if (relX < geom.pad.left || relX > geom.pad.left + geom.plotW) {
      els.tooltip.hidden = true;
      drawChart(null);
      return;
    }

    const frac = (relX - geom.pad.left) / geom.plotW;
    const idx = Math.max(0, Math.min(geom.n - 1, Math.round(frac * (geom.n - 1))));
    drawChart(idx);

    const timeText = formatDateTimeShort(curve.timestamps[idx]);
    const mg = curve.active_mg[idx];
    const plasma = curve.plasma_mg_l[idx];
    let text = `${timeText} · Aktiv: ${mg.toFixed(1)} mg (${plasma.toFixed(3)} mg/l)`;

    if (curve.has_preview && curve.preview_mg?.length === geom.n) {
      const pMg = curve.preview_mg[idx];
      const pPl = curve.preview_plasma_mg_l[idx];
      text += ` | Vorschau: ${pMg.toFixed(1)} mg (${pPl.toFixed(3)} mg/l)`;
    }

    els.chartReadout.textContent = text;
    els.tooltip.textContent = text;
    els.tooltip.hidden = false;
    els.tooltip.style.left = "8px";
    els.tooltip.style.top = "8px";

    const tipW = els.tooltip.offsetWidth || 200;
    const maxLeft = Math.max(8, geom.cssWidth - tipW - 8);
    const preferredLeft =
      relX + 12 + tipW <= geom.cssWidth - 8 ? relX + 12 : relX - tipW - 12;
    const tipX = Math.min(maxLeft, Math.max(8, preferredLeft));
    els.tooltip.style.left = `${Math.round(tipX)}px`;
    els.tooltip.style.top = "8px";
  }

  // ------------------------------------------------------------------
  // Native <dialog> Profile Editor
  // ------------------------------------------------------------------
  function openProfileDialog(mode) {
    state.dialogMode = mode;
    const prof = mode === "new" ? null : getActiveProfile();

    if (mode === "new") {
      els.profileDialogTitle.textContent = "Neues Nutzerprofil anlegen";
      els.profName.value = "";
      els.profGender.value = "d";
      els.profWeight.value = "75";
      els.profHeight.value = "175";
      els.profAge.value = "30";
      els.profBaseHl.value = "4.5";
      els.profHabituation.value = "low";
      els.profCustomHl.value = "";
      els.profSmoker.checked = false;
      els.profOc.checked = false;
      els.profKa.value = "3.0";
      els.profMaxDailyDose.value = "400";
      els.profSleepTime.value = "23:00";
      els.profSleepThreshold.value = "40";
      els.btnDeleteProfile.hidden = true;
    } else if (prof) {
      els.profileDialogTitle.textContent =
        prof.id === GUEST_ID
          ? "Gastmodus-Physiologie (temporär)"
          : `Profil bearbeiten: ${prof.name}`;
      els.profName.value = prof.name;
      els.profGender.value = prof.gender;
      els.profWeight.value = String(prof.weight_kg);
      els.profHeight.value = String(prof.height_cm);
      els.profAge.value = String(prof.age);
      els.profBaseHl.value = String(prof.base_half_life_h);
      els.profHabituation.value = prof.habituation;
      els.profCustomHl.value = prof.custom_half_life_h ? String(prof.custom_half_life_h) : "";
      els.profSmoker.checked = Boolean(prof.is_smoker);
      els.profOc.checked = Boolean(prof.oral_contraceptives);
      els.profKa.value = String(prof.absorption_ka_per_h);
      els.profMaxDailyDose.value = String(prof.max_daily_dose_mg ?? 400);
      els.profSleepTime.value = prof.sleep_time || "23:00";
      els.profSleepThreshold.value = String(prof.sleep_threshold_mg ?? 40);
      els.btnDeleteProfile.hidden = prof.id === GUEST_ID || state.profiles.length <= 1;
    }

    openModalSafe(els.profileDialog);
  }

  async function handleSaveProfile(event) {
    event.preventDefault();
    if (!els.profileForm.reportValidity()) return;

    const customHlRaw = els.profCustomHl.value.trim();
    const payload = {
      name: els.profName.value.trim() || "Profil",
      gender: els.profGender.value,
      weight_kg: Number(els.profWeight.value),
      height_cm: Number(els.profHeight.value),
      age: Number(els.profAge.value),
      base_half_life_h: Number(els.profBaseHl.value),
      habituation: els.profHabituation.value,
      custom_half_life_h: customHlRaw ? Number(customHlRaw) : null,
      clear_custom_half_life: !customHlRaw,
      is_smoker: els.profSmoker.checked,
      oral_contraceptives: els.profOc.checked,
      absorption_ka_per_h: Number(els.profKa.value),
      max_daily_dose_mg: Number(els.profMaxDailyDose.value),
      sleep_time: els.profSleepTime.value,
      sleep_threshold_mg: Number(els.profSleepThreshold.value),
    };

    try {
      let saved;
      if (state.dialogMode === "new") {
        const createPayload = { ...payload };
        delete createPayload.clear_custom_half_life;
        saved = await apiFetch("/api/profiles", {
          method: "POST",
          body: JSON.stringify(createPayload),
        });
        await loadProfiles(saved.id);
      } else {
        saved = await apiFetch(`/api/profiles/${state.activeProfileId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        await loadProfiles(state.activeProfileId);
      }
      await closeTopLayer(els.profileDialog);
      await refreshProfileData();
      showToast(`Profil gespeichert (t₁/₂ = ${saved.effective_half_life_h} h, V_d = ${saved.volume_of_distribution_l} l).`);
    } catch (err) {
      showToast(`Fehler beim Speichern: ${err.message}`);
    }
  }

  // ------------------------------------------------------------------
  // Top-Layer Animations, Dialog Light-Dismiss & Toggletip Help System
  // ------------------------------------------------------------------
  let supportsDisplayTransition;
  function canTransitionDisplay() {
    if (supportsDisplayTransition !== undefined) return supportsDisplayTransition;
    if (!window.CSS?.supports?.("transition-behavior", "allow-discrete") || !document.body) {
      return false;
    }
    const probe = document.createElement("div");
    probe.style.cssText = "transition: display 1s allow-discrete !important; display: block;";
    document.body.appendChild(probe);
    getComputedStyle(probe).display;
    probe.style.display = "none";
    supportsDisplayTransition = getComputedStyle(probe).display === "block";
    probe.remove();
    return supportsDisplayTransition;
  }

  function supportsTopLayerExit() {
    return Boolean(window.CSS?.supports?.("overlay", "auto") && canTransitionDisplay());
  }

  async function closeTopLayer(dialog) {
    if (!dialog?.open) return;
    if (!supportsTopLayerExit()) {
      dialog.setAttribute("data-closing", "");
      const animations =
        typeof dialog.getAnimations === "function"
          ? dialog.getAnimations({ subtree: true })
          : [];
      if (animations.length > 0) {
        await Promise.race([
          Promise.allSettled(animations.map((a) => a.finished)),
          new Promise((r) => setTimeout(r, 400)),
        ]);
      }
      if (!dialog.hasAttribute("data-closing")) return;
      dialog.removeAttribute("data-closing");
    }
    if (dialog.open) {
      dialog.close();
    }
  }

  function initHelpPopovers() {
    const ownedTriggers = new WeakSet();
    const lastSourceTrigger = new WeakMap();
    const popStates = new WeakMap();
    const supportsAnchorPos = Boolean(window.CSS?.supports?.("position-area", "block-start"));
    const nativeInterestSupported = "interestForElement" in HTMLButtonElement.prototype;

    const getAccessibleName = (el) => {
      const labelledby = el.getAttribute("aria-labelledby");
      if (labelledby) {
        return labelledby
          .split(/\s+/)
          .map((id) => document.getElementById(id)?.textContent || "")
          .join(" ")
          .replace(/\s+/g, " ")
          .trim();
      }
      return (el.getAttribute("aria-label") || el.textContent || el.getAttribute("title") || "")
        .replace(/\s+/g, " ")
        .trim();
    };

    const isPopoverOpen = (pop) =>
      safeMatches(pop, ":popover-open") || pop.classList.contains(":popover-open");

    const positionPopoverFallback = (trigger, pop) => {
      pop.setAttribute("data-anchored-fallback", "true");
      const gap = 4;
      const margin = 8;
      const trigRect = trigger.getBoundingClientRect();
      const popRect = pop.getBoundingClientRect();
      const vw = document.documentElement.clientWidth || window.innerWidth;
      const vh = document.documentElement.clientHeight || window.innerHeight;

      let left = trigRect.left + trigRect.width / 2 - popRect.width / 2;
      left = Math.max(margin, Math.min(vw - popRect.width - margin, left));

      let top = trigRect.top - popRect.height - gap;
      let placement = "top";
      if (top < margin && trigRect.bottom + popRect.height + gap <= vh - margin) {
        top = trigRect.bottom + gap;
        placement = "bottom";
      } else {
        top = Math.max(margin, top);
      }

      pop.setAttribute("data-placement", placement);
      pop.style.left = `${Math.round(left)}px`;
      pop.style.top = `${Math.round(top)}px`;
    };

    const resetPopoverPosition = (pop) => {
      pop.removeAttribute("data-anchored-fallback");
      pop.removeAttribute("data-placement");
      pop.style.left = "";
      pop.style.top = "";
    };

    const getStateFor = (pop) => {
      let s = popStates.get(pop);
      if (!s) {
        s = { showTimer: null, hideTimer: null, hoverTrig: false, hoverPop: false, focusTrig: false };
        popStates.set(pop, s);
      }
      return s;
    };

    const hidePopoverSafe = (pop) => {
      if (!isPopoverOpen(pop)) return;
      try {
        pop.hidePopover();
      } catch {
        pop.classList.remove(":popover-open");
      }
    };

    const openFromTrigger = (trigger, pop) => {
      document.querySelectorAll(".help-popover").forEach((other) => {
        if (other !== pop && isPopoverOpen(other)) {
          hidePopoverSafe(other);
        }
      });
      lastSourceTrigger.set(pop, trigger);
      if (!isPopoverOpen(pop)) {
        try {
          pop.showPopover({ source: trigger });
        } catch {
          try {
            pop.showPopover();
          } catch {
            // Fallback falls Popover-API komplett fehlt
          }
        }
      }
    };

    // 1. Upfront ARIA-Wiring für alle [interestfor]-Toggletips
    const triggers = Array.from(document.querySelectorAll("[interestfor]"));
    for (const trigger of triggers) {
      const targetId = trigger.getAttribute("interestfor");
      if (!targetId) continue;
      const target = document.getElementById(targetId);
      if (!target || target.getAttribute("popover") !== "hint") continue;

      const triggerName = getAccessibleName(trigger);
      const hintText = target.textContent.replace(/\s+/g, " ").trim();
      if (!target.hasAttribute("role") && triggerName !== hintText) {
        target.setAttribute("role", "tooltip");
      }

      const opensOnActivate =
        trigger.getAttribute("popovertarget") === targetId ||
        trigger.getAttribute("commandfor") === targetId;

      if (!triggerName && !trigger.hasAttribute("aria-labelledby")) {
        trigger.setAttribute("aria-labelledby", targetId);
      } else if (opensOnActivate) {
        if (!trigger.hasAttribute("aria-expanded")) {
          trigger.setAttribute("aria-expanded", String(isPopoverOpen(target)));
        }
        ownedTriggers.add(trigger);
      } else if (!trigger.hasAttribute("aria-describedby") && triggerName !== hintText) {
        trigger.setAttribute("aria-describedby", targetId);
      }

      // Quelle auch bei Klick/Tastatur-Aktivierung vormerken
      trigger.addEventListener("pointerdown", () => lastSourceTrigger.set(target, trigger));
      trigger.addEventListener("keydown", () => lastSourceTrigger.set(target, trigger));

      if (!nativeInterestSupported) {
        const st = getStateFor(target);
        const scheduleHide = () => {
          clearTimeout(st.showTimer);
          clearTimeout(st.hideTimer);
          st.hideTimer = setTimeout(() => {
            if (!st.hoverTrig && !st.hoverPop && !st.focusTrig) {
              hidePopoverSafe(target);
            }
          }, 180);
        };

        trigger.addEventListener("pointerenter", (e) => {
          if (e.pointerType === "touch") return;
          st.hoverTrig = true;
          clearTimeout(st.hideTimer);
          clearTimeout(st.showTimer);
          st.showTimer = setTimeout(() => {
            if (st.hoverTrig) {
              openFromTrigger(trigger, target);
            }
          }, 80);
        });

        trigger.addEventListener("pointerleave", () => {
          st.hoverTrig = false;
          scheduleHide();
        });

        trigger.addEventListener("focusin", () => {
          st.focusTrig = true;
          clearTimeout(st.hideTimer);
          openFromTrigger(trigger, target);
        });

        trigger.addEventListener("focusout", () => {
          st.focusTrig = false;
          scheduleHide();
        });

        if (!target.dataset.hoverWired) {
          target.dataset.hoverWired = "1";
          target.addEventListener("pointerenter", () => {
            st.hoverPop = true;
            clearTimeout(st.hideTimer);
          });
          target.addEventListener("pointerleave", () => {
            st.hoverPop = false;
            scheduleHide();
          });
        }
      }
    }

    // 2. Popover="hint" Fallback via beforetoggle
    const probe = document.createElement("div");
    probe.popover = "hint";
    if (probe.popover !== "hint") {
      document.addEventListener(
        "beforetoggle",
        (event) => {
          const target = event.target;
          if (
            event.newState === "open" &&
            target instanceof HTMLElement &&
            target.getAttribute("popover") === "hint" &&
            target.id &&
            document.querySelector(`[popovertarget="${safeCssEscape(target.id)}"]`)
          ) {
            target.setAttribute("popover", "auto");
          }
        },
        true
      );
    }

    // 3. Synchronisiere aria-expanded & Fallback-Positionierung beim Toggle (Capture)
    document.addEventListener(
      "toggle",
      (event) => {
        const pop = event.target;
        if (!(pop instanceof HTMLElement) || !pop.id) return;

        const isOpen = event.newState === "open";
        document
          .querySelectorAll(`[interestfor="${safeCssEscape(pop.id)}"]`)
          .forEach((tr) => {
            if (ownedTriggers.has(tr)) {
              tr.setAttribute("aria-expanded", String(isOpen));
            }
          });

        if (!pop.classList.contains("help-popover")) return;

        if (isOpen) {
          const srcTrigger =
            lastSourceTrigger.get(pop) ||
            document.querySelector(`[interestfor="${safeCssEscape(pop.id)}"]`);
          if (srcTrigger) {
            if (!supportsAnchorPos) {
              positionPopoverFallback(srcTrigger, pop);
            } else {
              requestAnimationFrame(() => {
                if (!isPopoverOpen(pop)) return;
                const pr = pop.getBoundingClientRect();
                const tr = srcTrigger.getBoundingClientRect();
                const unanchored =
                  (pr.top === 0 && pr.left === 0) ||
                  Math.abs(pr.top - tr.top) > 260 ||
                  Math.abs(pr.left - tr.left) > 360;
                if (unanchored) {
                  positionPopoverFallback(srcTrigger, pop);
                }
              });
            }
          }
        } else {
          const st = popStates.get(pop);
          if (st) {
            clearTimeout(st.showTimer);
            clearTimeout(st.hideTimer);
            st.hoverTrig = false;
            st.hoverPop = false;
            st.focusTrig = false;
          }
          resetPopoverPosition(pop);
        }
      },
      true
    );

    const repositionOpenPopovers = () => {
      document.querySelectorAll('.help-popover[data-anchored-fallback="true"]').forEach((pop) => {
        if (!isPopoverOpen(pop)) return;
        const tr =
          lastSourceTrigger.get(pop) ||
          document.querySelector(`[interestfor="${safeCssEscape(pop.id)}"]`);
        if (tr) positionPopoverFallback(tr, pop);
      });
    };
    window.addEventListener("resize", repositionOpenPopovers);
    document.addEventListener("scroll", repositionOpenPopovers, true);
  }

  function installUiEnhancements() {
    initHelpPopovers();

    const dialogs = [
      els.profileDialog,
      els.guestSaveDialog,
      els.deleteIntakeDialog,
      els.editIntakeDialog,
    ].filter(Boolean);
    for (const dlg of dialogs) {
      dlg.addEventListener("cancel", (event) => {
        event.preventDefault();
        closeTopLayer(dlg);
      });

      if (!("closedBy" in HTMLDialogElement.prototype)) {
        const outside = (e) => {
          const r = dlg.getBoundingClientRect();
          return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        };
        let pressedOutside = false;
        dlg.addEventListener("pointerdown", (e) => {
          pressedOutside = outside(e);
        });
        dlg.addEventListener("pointerup", (e) => {
          if (pressedOutside && outside(e)) {
            closeTopLayer(dlg);
          }
        });
      }
    }

    const syncAria = (el, markTouched = false) => {
      if (!safeMatches(el, "input, select")) return;
      if (markTouched) el.dataset.touched = "1";
      let invalid = false;
      try {
        invalid = el.matches(":user-invalid");
      } catch {
        invalid = Boolean(el.dataset.touched === "1" && el.validity && !el.validity.valid);
        el.classList.toggle("user-invalid-fallback", invalid);
      }
      el.setAttribute("aria-invalid", invalid ? "true" : "false");
    };
    document.querySelectorAll("input, select").forEach((el) => el.setAttribute("aria-invalid", "false"));
    document.addEventListener("blur", (e) => syncAria(e.target, true), true);
    document.addEventListener("input", (e) => {
      if (e.target instanceof Element && e.target.hasAttribute("aria-invalid")) {
        syncAria(e.target, false);
      }
    });
  }

  // ------------------------------------------------------------------
  // Event Wiring
  // ------------------------------------------------------------------
  function bindEvents() {
    els.profileSelect.addEventListener("change", async () => {
      state.activeProfileId = Number(els.profileSelect.value);
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      renderProfileSelect();
      syncOptimizerDefaultsFromProfile();
      if (state.activeProfileId !== GUEST_ID) {
        try {
          await apiFetch("/api/profiles/active", {
            method: "PUT",
            body: JSON.stringify({ profile_id: state.activeProfileId }),
          });
        } catch (err) {
          showToast(`Standardprofil konnte nicht gemerkt werden: ${err.message}`);
        }
      }
      try {
        await refreshProfileData();
      } catch (err) {
        showToast(`Daten konnten nicht geladen werden: ${err.message}`);
      }
    });

    els.btnGuestMode.addEventListener("click", async () => {
      state.activeProfileId = GUEST_ID;
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      renderProfileSelect();
      syncOptimizerDefaultsFromProfile();
      try {
        await refreshProfileData();
        showToast("Gastmodus aktiv (Daten werden nicht in SQLite gespeichert).");
      } catch (err) {
        showToast(`Gastmodus konnte nicht geladen werden: ${err.message}`);
      }
    });

    els.btnResetGuest.addEventListener("click", async () => {
      els.btnResetGuest.disabled = true;
      try {
        const resp = await apiFetch("/api/guest/reset", { method: "POST" });
        state.guestProfile = resp.guest;
        state.optimizerData = null;
        els.optimizerResults.hidden = true;
        renderProfileSelect();
        syncOptimizerDefaultsFromProfile();
        await refreshProfileData();
        showToast("Gastmodus zurückgesetzt.");
      } catch (err) {
        showToast(`Zurücksetzen fehlgeschlagen: ${err.message}`);
      } finally {
        els.btnResetGuest.disabled = false;
      }
    });

    els.btnSaveGuest.addEventListener("click", () => {
      els.guestProfileName.value = "Mein Profil";
      openModalSafe(els.guestSaveDialog);
      els.guestProfileName.select();
    });

    els.guestSaveForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!els.guestSaveForm.reportValidity()) return;
      const customName = els.guestProfileName.value.trim() || "Mein Profil";
      try {
        const created = await apiFetch("/api/guest/save-as-profile", {
          method: "POST",
          body: JSON.stringify({ profile_name: customName }),
        });
        await closeTopLayer(els.guestSaveDialog);
        await loadProfiles(created.id);
        await refreshProfileData();
        showToast(`Gastdaten dauerhaft als "${created.name}" gespeichert.`);
      } catch (err) {
        showToast(`Speichern fehlgeschlagen: ${err.message}`);
      }
    });

    els.btnCloseGuestDialog.addEventListener("click", () => closeTopLayer(els.guestSaveDialog));
    els.btnCancelGuestDialog.addEventListener("click", () => closeTopLayer(els.guestSaveDialog));

    // Tab-Umschaltung (Heute vs. Historie) inkl. Tastatur-Navigation
    if (els.tabBtnToday && els.tabBtnHistory) {
      els.tabBtnToday.addEventListener("click", () => switchTab("today"));
      els.tabBtnHistory.addEventListener("click", () => switchTab("history"));
      const tabButtons = [els.tabBtnToday, els.tabBtnHistory];
      for (const btn of tabButtons) {
        btn.addEventListener("keydown", (e) => {
          if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
            e.preventDefault();
            const next = btn === els.tabBtnToday ? els.tabBtnHistory : els.tabBtnToday;
            switchTab(next === els.tabBtnToday ? "today" : "history");
            next.focus();
          } else if (e.key === "Home") {
            e.preventDefault();
            switchTab("today");
            els.tabBtnToday.focus();
          } else if (e.key === "End") {
            e.preventDefault();
            switchTab("history");
            els.tabBtnHistory.focus();
          }
        });
      }
    }

    if (els.btnMobileJumpIntake && els.intakeFormSection) {
      els.btnMobileJumpIntake.addEventListener("click", () => {
        if (state.activeTab !== "today") {
          switchTab("today");
        }
        const reduceMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
        requestAnimationFrame(() => {
          els.intakeFormSection.scrollIntoView({
            behavior: reduceMotion ? "auto" : "smooth",
            block: "start",
          });
        });
      });
    }

    if (els.intakesHistoryHint) {
      els.intakesHistoryHint.addEventListener("click", () => switchTab("history"));
    }

    if (els.historySearch) {
      els.historySearch.addEventListener("input", () => {
        state.historyQuery = els.historySearch.value || "";
        renderHistoryView();
      });
    }

    for (const rangeBtn of els.historyRangeButtons) {
      rangeBtn.addEventListener("click", () => {
        state.historyRangeDays = rangeBtn.dataset.days || "all";
        for (const btn of els.historyRangeButtons) {
          const active = btn === rangeBtn;
          btn.classList.toggle("active", active);
          btn.setAttribute("aria-pressed", active ? "true" : "false");
        }
        renderHistoryView();
      });
    }

    // Lösch-Bestätigungsdialog
    if (els.deleteIntakeForm) {
      els.deleteIntakeForm.addEventListener("submit", handleConfirmDeleteIntake);
    }
    if (els.btnCloseDeleteDialog) {
      els.btnCloseDeleteDialog.addEventListener("click", () => {
        state.deletingIntake = null;
        closeTopLayer(els.deleteIntakeDialog);
      });
    }
    if (els.btnCancelDeleteIntake) {
      els.btnCancelDeleteIntake.addEventListener("click", () => {
        state.deletingIntake = null;
        closeTopLayer(els.deleteIntakeDialog);
      });
    }

    // Einnahme-Bearbeiten-Dialog
    if (els.editIntakeForm) {
      els.editIntakeForm.addEventListener("submit", handleUpdateIntake);
    }
    if (els.btnCloseEditDialog) {
      els.btnCloseEditDialog.addEventListener("click", () => {
        state.editingIntake = null;
        closeTopLayer(els.editIntakeDialog);
      });
    }
    if (els.btnCancelEditIntake) {
      els.btnCancelEditIntake.addEventListener("click", () => {
        state.editingIntake = null;
        closeTopLayer(els.editIntakeDialog);
      });
    }
    if (els.editUnit) {
      els.editUnit.addEventListener("change", updateEditUnitLabel);
    }
    if (els.editStdSize) {
      els.editStdSize.addEventListener("input", recomputeEditCaffeineFromAmount);
    }
    if (els.editConsumedAmount) {
      els.editConsumedAmount.addEventListener("input", recomputeEditCaffeineFromAmount);
    }
    if (els.editCaffeineMg) {
      els.editCaffeineMg.addEventListener("input", () => {
        if (!state.editingIntake) return;
        const stdSize = Math.max(0.01, Number(els.editStdSize.value) || 0);
        const amount = Math.max(0.01, Number(els.editConsumedAmount.value) || 0);
        const doseMg = Math.max(0, Number(els.editCaffeineMg.value) || 0);
        state.editingIntake.caffeinePerStd = (doseMg * stdSize) / amount;
      });
    }
    for (const btn of els.editPctButtons) {
      btn.addEventListener("click", () => {
        setEditConsumedPercent(Number(btn.dataset.pct));
      });
    }
    for (const chip of els.editDurationChips) {
      chip.addEventListener("click", () => {
        els.editDurationMinutes.value = chip.dataset.dur;
      });
    }
    if (els.btnEditSetNow) {
      els.btnEditSetNow.addEventListener("click", () => {
        els.editStartTime.value = toLocalInputValue(new Date());
      });
    }

    els.btnEditProfile.addEventListener("click", () => openProfileDialog("edit"));
    els.btnNewProfile.addEventListener("click", () => openProfileDialog("new"));
    els.btnCloseDialog.addEventListener("click", () => closeTopLayer(els.profileDialog));
    els.btnCancelProfile.addEventListener("click", () => closeTopLayer(els.profileDialog));
    els.profileForm.addEventListener("submit", handleSaveProfile);

    els.btnDeleteProfile.addEventListener("click", async () => {
      if (state.activeProfileId === GUEST_ID) return;
      try {
        await apiFetch(`/api/profiles/${state.activeProfileId}`, { method: "DELETE" });
        await closeTopLayer(els.profileDialog);
        state.activeProfileId = null;
        await loadProfiles();
        await refreshProfileData();
        showToast("Profil gelöscht.");
      } catch (err) {
        showToast(`Löschen fehlgeschlagen: ${err.message}`);
      }
    });

    // Produkt-Auswahl per Cache oder Auto-Recherche
    els.productQuery.addEventListener("change", () => {
      const match = state.products.find(
        (p) => p.name.toLowerCase() === els.productQuery.value.trim().toLowerCase()
      );
      if (match) {
        applyProductToForm({ ...match, cache_hit: true });
      }
    });
    els.productQuery.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing) {
        e.preventDefault();
        handleResearchProduct();
      }
    });

    els.btnResearch.addEventListener("click", handleResearchProduct);
    els.btnSaveProduct.addEventListener("click", handleSaveProductCorrection);

    els.prodUnit.addEventListener("change", () => {
      updateProductUnitLabels();
      recomputeFromPer100();
    });
    els.prodStdSize.addEventListener("input", recomputeFromPer100);
    els.prodCaff100.addEventListener("input", recomputeFromPer100);
    els.prodCaffStd.addEventListener("input", recomputeFromPerStd);

    for (const btn of els.pctButtons) {
      btn.addEventListener("click", () => {
        setConsumedPercent(Number(btn.dataset.pct));
      });
    }
    els.consumedAmount.addEventListener("input", recomputeConsumedCaffeine);

    els.btnSetNow.addEventListener("click", () => {
      els.startTime.value = toLocalInputValue(new Date());
      recomputeConsumedCaffeine();
    });
    els.startTime.addEventListener("change", recomputeConsumedCaffeine);

    for (const chip of els.durationChips) {
      chip.addEventListener("click", () => {
        els.durationMinutes.value = chip.dataset.dur;
        recomputeConsumedCaffeine();
      });
    }
    els.durationMinutes.addEventListener("input", recomputeConsumedCaffeine);

    els.intakeForm.addEventListener("submit", handleAddIntake);
    els.btnRunOptimizer.addEventListener("click", handleRunOptimizer);

    els.btnApplyRecommended.addEventListener("click", () => {
      const iso = els.btnApplyRecommended.dataset.startIso;
      if (!iso) return;
      const dt = new Date(iso);
      els.startTime.value = !Number.isNaN(dt.getTime()) ? toLocalInputValue(dt) : iso.slice(0, 16);
      recomputeConsumedCaffeine();
      showToast(`Empfohlener Zeitpunkt ${formatTimeShort(iso)} Uhr übernommen.`);
    });

    els.canvas.addEventListener("pointerdown", handleCanvasMove);
    els.canvas.addEventListener("pointermove", handleCanvasMove);
    els.canvas.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "touch") return;
      els.tooltip.hidden = true;
      drawChart(null);
    });
    document.addEventListener("pointerdown", (event) => {
      if (els.tooltip.hidden) return;
      if (!(event.target instanceof Node) || !els.canvas.parentElement?.contains(event.target)) {
        els.tooltip.hidden = true;
        drawChart(null);
      }
    });
    window.addEventListener("resize", () => drawChart(null));
    const darkMq = window.matchMedia?.("(prefers-color-scheme: dark)");
    darkMq?.addEventListener?.("change", () => {
      drawChart(null);
    });
  }

  async function init() {
    installUiEnhancements();
    bindEvents();
    els.startTime.value = toLocalInputValue(new Date());
    updateProductUnitLabels();

    let lastAutoRefreshAt = Date.now();
    const runBackgroundRefresh = async () => {
      if (
        document.visibilityState !== "visible" ||
        state.activeProfileId === null ||
        state.optimizerData !== null ||
        els.profileDialog?.open ||
        els.guestSaveDialog?.open ||
        els.editIntakeDialog?.open ||
        els.deleteIntakeDialog?.open
      ) {
        return;
      }
      lastAutoRefreshAt = Date.now();
      try {
        await refreshProfileData();
      } catch {
        // Hintergrund-Aktualisierung still überspringen, falls Server kurz neu startet
      }
    };

    window.setInterval(runBackgroundRefresh, 60000);
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible" && Date.now() - lastAutoRefreshAt > 30000) {
        runBackgroundRefresh();
      }
    });

    try {
      await Promise.all([loadStatus(), loadProfiles(), loadProducts()]);
      const monster = state.products.find((p) => p.name === "Monster Energy") || state.products[0];
      if (monster) {
        applyProductToForm({ ...monster, cache_hit: true });
      }
      await refreshProfileData();
      lastAutoRefreshAt = Date.now();
    } catch (err) {
      showToast(`Initialisierungsfehler: ${err.message}`);
    }
  }

  init();
})();
