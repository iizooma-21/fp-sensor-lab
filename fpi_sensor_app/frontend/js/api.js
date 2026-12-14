/* Thin client for the FPI API. Every network call the page makes is in this file. */
const FpiApi = (() => {
  const base = () => (window.FPI_CONFIG.API_URL || "").replace(/\/$/, "");

  async function getJson(path) {
    const res = await fetch(base() + path);
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
    return res.json();
  }

  return {
    health: () => getJson("/api/health"),
    info: () => getJson("/api/info"),

    /** image: File/Blob (required); reference: File/Blob or null; returns the JSON result. */
    async predict({ image, reference, wavelengthNm, focalLengthMm }) {
      const fd = new FormData();
      fd.append("image", image, image.name || "image.png");
      if (reference) fd.append("reference", reference, reference.name || "reference.png");
      fd.append("wavelength_nm", String(wavelengthNm));
      fd.append("focal_length_mm", String(focalLengthMm));
      const res = await fetch(base() + "/api/predict", { method: "POST", body: fd });
      let body;
      try { body = await res.json(); } catch { body = {}; }
      if (!res.ok) {
        const d = body.detail;
        const msg = Array.isArray(d) ? d.map((x) => `${x.loc?.slice(-1)[0]}: ${x.msg}`).join("; ") : d;
        throw new Error(msg || `${res.status} ${res.statusText}`);
      }
      return body;
    },

    referenceUrl: (wavelengthNm, focalLengthMm) =>
      `${base()}/api/reference.png?wavelength_nm=${encodeURIComponent(wavelengthNm)}&focal_length_mm=${encodeURIComponent(focalLengthMm)}`,

    /** Example images listed in samples.json, with absolute URLs for each file. */
    async samples() {
      const url = window.FPI_CONFIG.SAMPLES_URL;
      if (!url) return [];
      const full = /^https?:/.test(url) ? url : base() + url;
      const res = await fetch(full).catch(() => null);
      if (!res || !res.ok) return [];
      const dir = full.replace(/[^/]*$/, "");
      return (await res.json()).map((s) => ({ ...s, currentUrl: dir + s.current, referenceUrl: dir + s.reference }));
    },
  };
})();
