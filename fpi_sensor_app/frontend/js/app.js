/* Page logic: inputs, drag-and-drop, calling the API, showing results. Network calls live in api.js. */
(() => {
  const cfg = window.FPI_CONFIG;
  const $ = (id) => document.getElementById(id);
  const state = { image: null, reference: null, sample: null, last: null, history: [] };

  // ---------------------------------------------------------------- sensor physics (for the ring hint only)
  // Same as backend/fpi/postprocess.py: rings = 2 n L (1 - cos(atan(12.5 mm / f))) / lambda
  function nSilica(lamNm) {
    const l2 = (lamNm / 1000) ** 2;
    return Math.sqrt(1 + 0.6961663 * l2 / (l2 - 0.0684043 ** 2) + 0.4079426 * l2 / (l2 - 0.1162414 ** 2)
      + 0.8974794 * l2 / (l2 - 9.896161 ** 2));
  }
  const ringsAcross = (lamNm, fMm) => 2 * nSilica(lamNm) * 2e6 * (1 - Math.cos(Math.atan(12.5 / fMm))) / lamNm;

  // ---------------------------------------------------------------- formatting
  const signed = (v, d) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);
  const fmt = (v, d) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(d);
  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---------------------------------------------------------------- API status
  async function checkHealth() {
    const el = $("status");
    try {
      const h = await FpiApi.health();
      const both = h.models.two_image && h.models.single_image;
      el.className = "status " + (both ? "ok" : "warn");
      $("status-text").textContent = both ? "API online" : "API online (model missing)";
    } catch {
      el.className = "status down";
      $("status-text").textContent = "API offline";
    }
  }

  // ---------------------------------------------------------------- drop zones
  function setupDropzone(zoneId, inputId, key) {
    const zone = $(zoneId), input = $(inputId);
    const thumb = zone.querySelector(".thumb"), clear = zone.querySelector(".dz-clear");
    const set = (file) => {
      state[key] = file || null;
      if (key === "image") state.sample = null;
      if (file && /^image\/(png|jpeg|gif|bmp|webp)$/.test(file.type)) {
        thumb.src = URL.createObjectURL(file); thumb.hidden = false;
      } else { thumb.hidden = true; thumb.removeAttribute("src"); }
      zone.classList.toggle("has-file", !!file);
      zone.querySelector(".dz-text").innerHTML = file
        ? `<strong>${escapeHtml(file.name || "image")}</strong><br><small>${(file.size / 1024).toFixed(0)} KB &middot; click to replace</small>`
        : zone.dataset.empty;
      clear.hidden = !file;
      hideError();
    };
    zone.dataset.empty = zone.querySelector(".dz-text").innerHTML;
    zone.addEventListener("click", (e) => { if (e.target !== clear) input.click(); });
    zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    input.addEventListener("change", () => set(input.files[0]));
    ["dragenter", "dragover"].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); zone.classList.add("drag"); }));
    ["dragleave", "drop"].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); zone.classList.remove("drag"); }));
    zone.addEventListener("drop", (e) => set(e.dataTransfer.files[0]));
    clear.addEventListener("click", (e) => { e.stopPropagation(); input.value = ""; set(null); });
    return set;
  }
  const setImage = setupDropzone("drop-image", "file-image", "image");
  const setReference = setupDropzone("drop-ref", "file-ref", "reference");

  $("use-ref").addEventListener("change", (e) => {
    $("drop-ref").hidden = !e.target.checked;
    $("ref-hint").hidden = e.target.checked;
  });

  // ---------------------------------------------------------------- λ, f and the ring-count hint
  $("lam").value = cfg.DEFAULT_WAVELENGTH_NM;
  $("foc").value = cfg.DEFAULT_FOCAL_LENGTH_MM;
  function updateRingsHint() {
    const lam = parseFloat($("lam").value), f = parseFloat($("foc").value), el = $("rings-hint");
    if (!(lam >= 375 && lam <= 1550 && f >= 100 && f <= 501.8)) { el.textContent = ""; el.className = "hint"; return; }
    const n = ringsAcross(lam, f);
    el.className = "hint" + (n < 2 ? " caution" : "");
    el.textContent = n < 2
      ? `About ${n.toFixed(1)} rings fit in the field: readings will be low confidence. A shorter focal length gives more rings.`
      : `About ${n.toFixed(0)} rings fit in the field.`;
  }
  ["input", "change"].forEach((t) => { $("lam").addEventListener(t, updateRingsHint); $("foc").addEventListener(t, updateRingsHint); });
  updateRingsHint();

  // ---------------------------------------------------------------- examples
  async function loadSamples() {
    const list = await FpiApi.samples().catch(() => []);
    if (!list.length) return;
    const sel = $("sample-select");
    list.forEach((s, i) => {
      const o = document.createElement("option");
      o.value = i;
      o.textContent = `λ ${Math.round(s.wavelength_nm)} nm, f ${Math.round(s.focal_length_mm)} mm` + (s.rings_across_field < 2 ? " (few rings)" : "");
      sel.appendChild(o);
    });
    sel.hidden = false;
    sel.addEventListener("change", async () => {
      const s = list[sel.value];
      if (!s) return;
      const blob = async (url, name) => new File([await (await fetch(url)).blob()], name, { type: "image/png" });
      setImage(await blob(s.currentUrl, s.current));
      state.sample = s;
      $("lam").value = s.wavelength_nm; $("foc").value = s.focal_length_mm; updateRingsHint();
      if ($("use-ref").checked) setReference(await blob(s.referenceUrl, s.reference));
      sel.value = "";
    });
  }

  // ---------------------------------------------------------------- submit
  function showError(msg) { const e = $("form-error"); e.textContent = msg; e.hidden = false; }
  function hideError() { $("form-error").hidden = true; }

  $("form").addEventListener("submit", async (e) => {
    e.preventDefault();
    hideError();
    const lam = parseFloat($("lam").value), f = parseFloat($("foc").value);
    if (!state.image) return showError("Choose a fringe image first.");
    if (!(lam >= 375 && lam <= 1550)) return showError("Wavelength must be between 375 and 1550 nm.");
    if (!(f >= 100 && f <= 501.8)) return showError("Focal length must be between 100 and 501.8 mm.");
    const useRef = $("use-ref").checked;
    if (useRef && !state.reference) return showError("Choose a reference image, or untick the reference option.");
    const btn = $("go");
    btn.disabled = true; btn.textContent = "Measuring…";
    try {
      const r = await FpiApi.predict({ image: state.image, reference: useRef ? state.reference : null, wavelengthNm: lam, focalLengthMm: f });
      showResult(r, useRef);
    } catch (err) {
      showError(err.message === "Failed to fetch" ? "Cannot reach the API. Is the server running, and is API_URL in js/config.js right?" : err.message);
    } finally {
      btn.disabled = false; btn.textContent = "Measure temperature";
    }
  });

  // ---------------------------------------------------------------- result
  function showResult(r, usedRef) {
    state.last = r;
    $("empty").hidden = true; $("filled").hidden = false;
    $("r-dT").textContent = `${signed(r.dT_C, 2)} °C`;
    $("r-T").textContent = `T = ${fmt(r.T_C, 2)} °C (reference 25 °C)`;
    const badge = $("r-badge");
    badge.textContent = r.low_confidence ? "Low confidence" : "Normal confidence";
    badge.className = "badge " + (r.low_confidence ? "low" : "ok");

    const lo = r.window_Tmin_C, hi = r.window_Tmax_C, pos = (x) => Math.min(100, Math.max(0, ((x - lo) / (hi - lo)) * 100));
    $("r-window").textContent = `${fmt(lo, 1)} to ${fmt(hi, 1)} °C`;
    $("r-wmin").textContent = `${fmt(lo, 1)} °C`; $("r-wmax").textContent = `${fmt(hi, 1)} °C`;
    $("r-marker").style.left = pos(r.T_C) + "%";
    $("r-marker").className = "bar-marker" + (r.low_confidence ? " low" : "");
    document.querySelector(".bar-ref").style.left = pos(25) + "%";

    $("r-warnings").innerHTML = r.warnings.map((w) => `<div class="warning">${escapeHtml(w)}</div>`).join("");
    const t = $("r-truth");
    if (state.sample) {
      const err = r.dT_C - state.sample.true_dT_C;
      t.hidden = false;
      t.innerHTML = `Example with known answer: true ΔT ${signed(state.sample.true_dT_C, 2)} °C, error ${signed(err, 3)} °C`;
    } else t.hidden = true;

    $("r-dl").textContent = `${signed(r.dlambda_pm, 3)} pm`;
    $("r-fsr").textContent = `${r.fsr_pm.toFixed(2)} pm`;
    $("r-ratio").textContent = signed(r.dlambda_over_fsr, 4);
    $("r-dn").textContent = r.dn.toExponential(3).replace("-", "−");
    $("r-rings").textContent = r.rings_across_field.toFixed(1);
    $("r-mode").textContent = (r.mode === "two_image" ? "Uploaded reference" : "Rendered reference") + ` · ${Math.round(r.elapsed_ms)} ms`;

    $("img-cur").src = URL.createObjectURL(state.image);
    $("img-ref").src = usedRef && state.reference ? URL.createObjectURL(state.reference) : FpiApi.referenceUrl(r.wavelength_nm, r.focal_length_mm);
    $("cap-ref").textContent = usedRef ? "Reference (uploaded)" : "Reference (rendered, 25 °C)";

    state.history.unshift({ time: new Date(), r });
    state.history = state.history.slice(0, cfg.HISTORY_LENGTH);
    renderHistory();
  }

  function renderHistory() {
    $("history").hidden = state.history.length === 0;
    $("history-body").innerHTML = state.history.map(({ time, r }) => `<tr>
      <td>${time.toLocaleTimeString()}</td><td>${+r.wavelength_nm.toFixed(2)}</td><td>${+r.focal_length_mm.toFixed(2)}</td>
      <td>${signed(r.dT_C, 2)}</td><td>${fmt(r.T_C, 2)}</td>
      <td><span class="badge ${r.low_confidence ? "low" : "ok"}">${r.low_confidence ? "low" : "normal"}</span></td></tr>`).join("");
  }
  $("clear-history").addEventListener("click", () => { state.history = []; renderHistory(); });

  $("copy-json").addEventListener("click", async () => {
    if (!state.last) return;
    await navigator.clipboard.writeText(JSON.stringify(state.last, null, 2)).catch(() => {});
    $("copy-json").textContent = "Copied"; setTimeout(() => ($("copy-json").textContent = "Copy JSON"), 1200);
  });

  $("docs-link").href = (cfg.API_URL || "").replace(/\/$/, "") + "/docs";
  checkHealth(); setInterval(checkHealth, 30000);
  loadSamples();
})();
