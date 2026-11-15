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

    kpiCurrentMg: document.getElementById("kpi-current-mg"),
    kpiCurrentPlasma: document.getElementById("kpi-current-plasma"),
    kpiPeakMg: document.getElementById("kpi-peak-mg"),
    kpiPeakSub: document.getElementById("kpi-peak-sub"),
    kpiSleepMg: document.getElementById("kpi-sleep-mg"),
    kpiSleepSub: document.getElementById("kpi-sleep-sub"),
    kpiHalfLife: document.getElementById("kpi-half-life"),
    kpiVd: document.getElementById("kpi-vd"),

    canvas: document.getElementById("pk-canvas"),
    tooltip: document.getElementById("chart-tooltip"),
    chartReadout: document.getElementById("chart-readout"),

    intakesCount: document.getElementById("intakes-count"),
    intakesTbody: document.getElementById("intakes-tbody"),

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

    pctButtons: Array.from(document.querySelectorAll(".btn-pct")),
    consumedAmount: document.getElementById("consumed-amount"),
    lblConsumedAmount: document.getElementById("lbl-consumed-amount"),
    consumedCaffeine: document.getElementById("consumed-caffeine"),
    startTime: document.getElementById("start-time"),
    btnSetNow: document.getElementById("btn-set-now"),
    durationMinutes: document.getElementById("duration-minutes"),
    durationChips: Array.from(document.querySelectorAll(".btn-chip")),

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
    profSleepTime: document.getElementById("prof-sleep-time"),
    profSleepThreshold: document.getElementById("prof-sleep-threshold"),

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
      state.activeProfileId = state.profiles.length > 0 ? state.profiles[0].id : GUEST_ID;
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
    renderKPIs();
    drawChart();
  }

  // ------------------------------------------------------------------
  // Product Form & Separate Quantity Logic
  // ------------------------------------------------------------------
  function updateProductUnitLabels() {
    const unit = els.prodUnit.value;
    if (unit === "piece") {
      els.lblCaff100.textContent = "mg / Stück";
      els.lblCaffStd.textContent = "mg / Standardmenge";
      els.lblConsumedAmount.textContent = "Tatsächliche Menge (Stück)";
    } else {
      els.lblCaff100.textContent = `mg / 100 ${unit}`;
      els.lblCaffStd.textContent = "mg / Packung";
      els.lblConsumedAmount.textContent = `Tatsächliche Menge (${unit})`;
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
      seed: "Lokale Basis-DB",
      manual: "Manuell gespeichert",
      openfoodfacts: "OpenFoodFacts API",
      llm: "LLM-Recherche",
      heuristic: "Auto-Schätzung (Heuristik)",
    };
    const src = prod.source || "manual";
    els.productSourceBadge.textContent = prod.cache_hit
      ? `Cache (${sourceNames[src] || src})`
      : sourceNames[src] || src;
    els.productSourceBadge.className = "badge " + (prod.caffeine_per_standard_unit === 0 ? "badge-ok" : "badge-info");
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
      els.btnResearch.textContent = "Auto-Recherche";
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
    els.kpiCurrentPlasma.textContent = `Plasmakonzentration: ${summary.current_plasma_mg_l.toFixed(3)} mg/l`;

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
  }

  function renderIntakesTable() {
    const items = state.intakes || [];
    els.intakesCount.textContent = `${items.length} ${items.length === 1 ? "Eintrag" : "Einträge"}`;
    els.intakesTbody.textContent = "";

    if (items.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "empty-cell";
      td.textContent = "Noch keine Einnahmen erfasst.";
      tr.appendChild(td);
      els.intakesTbody.appendChild(tr);
      return;
    }

    for (const item of items) {
      const tr = document.createElement("tr");

      const tdName = document.createElement("td");
      tdName.textContent = item.product_name;

      const tdAmount = document.createElement("td");
      tdAmount.textContent = `${item.consumed_amount} ${unitLabel(item.unit)} (${Math.round(item.consumed_percent)} %)`;

      const tdCaff = document.createElement("td");
      tdCaff.textContent = `${Number(item.caffeine_mg).toFixed(1)} mg`;

      const tdStart = document.createElement("td");
      tdStart.textContent = formatDateTimeShort(item.start_time_iso);

      const tdDur = document.createElement("td");
      tdDur.textContent = `${Math.round(item.duration_minutes)} Min.`;

      const tdAct = document.createElement("td");
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-small btn-outline";
      delBtn.textContent = "Entfernen";
      delBtn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/intakes/${item.id}?profile_id=${state.activeProfileId}`, {
            method: "DELETE",
          });
          state.optimizerData = null;
          els.optimizerResults.hidden = true;
          await refreshProfileData();
          showToast("Eintrag entfernt.");
        } catch (err) {
          showToast(`Fehler: ${err.message}`);
        }
      });
      tdAct.appendChild(delBtn);

      tr.append(tdName, tdAmount, tdCaff, tdStart, tdDur, tdAct);
      els.intakesTbody.appendChild(tr);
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
    const cs = getComputedStyle(document.documentElement);
    return {
      text: cs.getPropertyValue("--text").trim() || "#151c24",
      muted: cs.getPropertyValue("--muted").trim() || "#4b5563",
      border: cs.getPropertyValue("--border-subtle").trim() || "#d1d5db",
      primary: cs.getPropertyValue("--primary").trim() || "#0f5bd6",
      preview: cs.getPropertyValue("--preview").trim() || "#7c3aed",
      warn: cs.getPropertyValue("--warn").trim() || "#92400e",
      ok: cs.getPropertyValue("--ok").trim() || "#166534",
      surface: cs.getPropertyValue("--surface").trim() || "#ffffff",
    };
  }

  function drawChart(hoverIndex = null) {
    const canvas = els.canvas;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const cssWidth = Math.max(320, rect.width || 800);
    const cssHeight = Math.max(240, rect.height || 340);

    if (canvas.width !== Math.round(cssWidth * dpr) || canvas.height !== Math.round(cssHeight * dpr)) {
      canvas.width = Math.round(cssWidth * dpr);
      canvas.height = Math.round(cssHeight * dpr);
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssWidth, cssHeight);

    const colors = getThemeColors();
    const pad = { top: 24, right: 64, bottom: 38, left: 56 };
    const plotW = Math.max(80, cssWidth - pad.left - pad.right);
    const plotH = Math.max(80, cssHeight - pad.top - pad.bottom);

    const curve = state.curveData;
    if (!curve || !curve.timestamps || curve.timestamps.length === 0) {
      ctx.fillStyle = colors.muted;
      ctx.font = "14px system-ui, sans-serif";
      ctx.fillText("Keine Zeitreihe verfügbar.", pad.left, pad.top + 30);
      return;
    }

    const timestamps = curve.timestamps;
    const active = curve.active_mg;
    const plasma = curve.plasma_mg_l;
    const hasPreview = Boolean(curve.has_preview && curve.preview_mg?.length === timestamps.length);
    const preview = hasPreview ? curve.preview_mg : [];
    const summary = curve.summary || {};
    const prof = getActiveProfile();
    const vd = Math.max(1, Number(summary.volume_of_distribution_l || prof?.volume_of_distribution_l || 45));
    const sleepTargetMg = Number(els.optSleepTarget.value || prof?.sleep_threshold_mg || 40);
    const dailyPeakMg = Number(summary.daily_peak_mg || 0);

    const maxSeries = Math.max(
      100,
      sleepTargetMg * 1.2,
      dailyPeakMg * 1.15,
      ...active,
      ...(hasPreview ? preview : [0])
    );
    const yMaxMg = Math.ceil(maxSeries / 25) * 25;
    const yMaxPlasma = yMaxMg / vd;

    const n = timestamps.length;
    const xForIndex = (idx) => pad.left + (idx / Math.max(1, n - 1)) * plotW;
    const yForMg = (mg) => pad.top + plotH - (Math.max(0, mg) / yMaxMg) * plotH;

    // Grid & Axes
    ctx.strokeStyle = colors.border;
    ctx.lineWidth = 1;
    ctx.font = "11px system-ui, sans-serif";

    const yTicks = 5;
    for (let i = 0; i <= yTicks; i++) {
      const valMg = (yMaxMg * i) / yTicks;
      const y = yForMg(valMg);
      ctx.beginPath();
      ctx.moveTo(pad.left, y);
      ctx.lineTo(pad.left + plotW, y);
      ctx.stroke();

      ctx.fillStyle = colors.muted;
      ctx.textAlign = "right";
      ctx.fillText(`${Math.round(valMg)} mg`, pad.left - 8, y + 4);

      ctx.textAlign = "left";
      const valPlasma = (yMaxPlasma * i) / yTicks;
      ctx.fillText(`${valPlasma.toFixed(2)} mg/l`, pad.left + plotW + 6, y + 4);
    }

    // X-Axis Time Labels
    const tsMs = timestamps.map((t) => new Date(t).getTime());
    const minMs = tsMs[0];
    const maxMs = tsMs[tsMs.length - 1];
    const spanHours = (maxMs - minMs) / 3600000;
    const labelStep = Math.max(1, Math.floor(n / 7));

    ctx.fillStyle = colors.muted;
    ctx.textAlign = "center";
    for (let i = 0; i < n; i += labelStep) {
      const x = xForIndex(i);
      const dt = new Date(tsMs[i]);
      const lbl = spanHours > 28
        ? dt.toLocaleString("de-DE", { day: "2-digit", hour: "2-digit", minute: "2-digit" })
        : dt.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
      ctx.fillText(lbl, x, pad.top + plotH + 18);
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

    // Vertical Markers: Now & Bedtime
    function drawVerticalMarker(isoStr, label, strokeColor) {
      if (!isoStr) return;
      const tMs = new Date(isoStr).getTime();
      if (tMs < minMs || tMs > maxMs) return;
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
      ctx.fillStyle = strokeColor;
      ctx.textAlign = "center";
      ctx.fillText(label, x, pad.top - 7);
      ctx.restore();
    }

    drawVerticalMarker(curve.reference_time_iso, "Jetzt", colors.text);
    drawVerticalMarker(summary.sleep_time_iso, "Schlafenszeit", colors.ok);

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

    const tipX = Math.min(geom.cssWidth - 260, Math.max(12, relX + 12));
    els.tooltip.style.left = `${tipX}px`;
    els.tooltip.style.top = "12px";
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
      els.profSleepTime.value = prof.sleep_time || "23:00";
      els.profSleepThreshold.value = String(prof.sleep_threshold_mg ?? 40);
      els.btnDeleteProfile.hidden = prof.id === GUEST_ID || state.profiles.length <= 1;
    }

    els.profileDialog.showModal();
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
      els.profileDialog.close();
      await refreshProfileData();
      showToast(`Profil gespeichert (t₁/₂ = ${saved.effective_half_life_h} h, V_d = ${saved.volume_of_distribution_l} l).`);
    } catch (err) {
      showToast(`Fehler beim Speichern: ${err.message}`);
    }
  }

  // ------------------------------------------------------------------
  // Progressive Enhancement: Dialog Light-Dismiss Fallback & ARIA sync
  // ------------------------------------------------------------------
  function installUiEnhancements() {
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const outside = (e, dlg) => {
        const r = dlg.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      els.profileDialog.addEventListener("pointerdown", (e) => {
        pressedOutside = outside(e, els.profileDialog);
      });
      els.profileDialog.addEventListener("pointerup", (e) => {
        if (pressedOutside && outside(e, els.profileDialog)) {
          els.profileDialog.close();
        }
      });
    }

    const syncAria = (el) => {
      if (!el.matches?.("input, select")) return;
      const invalid = el.matches(":user-invalid");
      el.setAttribute("aria-invalid", invalid ? "true" : "false");
    };
    document.querySelectorAll("input, select").forEach((el) => el.setAttribute("aria-invalid", "false"));
    document.addEventListener("blur", (e) => syncAria(e.target), true);
    document.addEventListener("input", (e) => {
      if (e.target.hasAttribute("aria-invalid")) syncAria(e.target);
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
      await refreshProfileData();
    });

    els.btnGuestMode.addEventListener("click", async () => {
      state.activeProfileId = GUEST_ID;
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      renderProfileSelect();
      syncOptimizerDefaultsFromProfile();
      await refreshProfileData();
      showToast("Gastmodus aktiv (Daten werden nicht in SQLite gespeichert).");
    });

    els.btnResetGuest.addEventListener("click", async () => {
      const resp = await apiFetch("/api/guest/reset", { method: "POST" });
      state.guestProfile = resp.guest;
      state.optimizerData = null;
      els.optimizerResults.hidden = true;
      renderProfileSelect();
      syncOptimizerDefaultsFromProfile();
      await refreshProfileData();
      showToast("Gastmodus zurückgesetzt.");
    });

    els.btnSaveGuest.addEventListener("click", async () => {
      const customName = window.prompt("Name für das neue dauerhafte SQLite-Profil:", "Mein Profil");
      if (customName === null) return;
      const created = await apiFetch("/api/guest/save-as-profile", {
        method: "POST",
        body: JSON.stringify({ profile_name: customName }),
      });
      await loadProfiles(created.id);
      await refreshProfileData();
      showToast(`Gastdaten dauerhaft als "${created.name}" gespeichert.`);
    });

    els.btnEditProfile.addEventListener("click", () => openProfileDialog("edit"));
    els.btnNewProfile.addEventListener("click", () => openProfileDialog("new"));
    els.btnCloseDialog.addEventListener("click", () => els.profileDialog.close());
    els.btnCancelProfile.addEventListener("click", () => els.profileDialog.close());
    els.profileForm.addEventListener("submit", handleSaveProfile);

    els.btnDeleteProfile.addEventListener("click", async () => {
      if (state.activeProfileId === GUEST_ID) return;
      try {
        await apiFetch(`/api/profiles/${state.activeProfileId}`, { method: "DELETE" });
        els.profileDialog.close();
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
    });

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
      els.startTime.value = iso.slice(0, 16);
      showToast(`Empfohlener Zeitpunkt ${formatTimeShort(iso)} Uhr übernommen.`);
    });

    els.canvas.addEventListener("pointermove", handleCanvasMove);
    els.canvas.addEventListener("pointerleave", () => {
      els.tooltip.hidden = true;
      drawChart(null);
    });
    window.addEventListener("resize", () => drawChart(null));
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
      drawChart(null);
    });
  }

  async function init() {
    installUiEnhancements();
    bindEvents();
    els.startTime.value = toLocalInputValue(new Date());
    updateProductUnitLabels();

    try {
      await Promise.all([loadStatus(), loadProfiles(), loadProducts()]);
      const monster = state.products.find((p) => p.name === "Monster Energy") || state.products[0];
      if (monster) {
        applyProductToForm({ ...monster, cache_hit: true });
      }
      await refreshProfileData();
    } catch (err) {
      showToast(`Initialisierungsfehler: ${err.message}`);
    }
  }

  init();
})();
