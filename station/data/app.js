// AeroMet Web UI: display-only. Every number shown here is computed by the station firmware
// (src/core pipeline) and published in /api/state, /api/history and /api/history/minutes. The browser
// only converts units, formats text and draws. JSON null (sensor missing / not computable) => "—".

const COMPASS_16 = ["N","NNE","NE","ENE","E","ESE","SE","SSE","S","SSW","SW","WSW","W","WNW","NW","NNW"];
const BEAUFORT_NAMES = [
  "Calm","Light Air","Light Breeze","Gentle Breeze","Moderate Breeze","Fresh Breeze",
  "Strong Breeze","Near Gale","Gale","Strong Gale","Storm","Violent Storm","Hurricane"
];

const UNIT_OPTS = {
  temp:  { c: { tFn: c => c, tUnit: "°", tScale: 1.0, tCode: "c" }, f: { tFn: c => c * 1.8 + 32.0, tUnit: "°", tScale: 1.8, tCode: "f" } },
  wind:  { ms: { wMul: 1.0, wUnit: "m/s" }, kmh: { wMul: 3.6, wUnit: "km/h" }, kt: { wMul: 1.94384, wUnit: "kt" }, mph: { wMul: 2.23694, wUnit: "mph" } },
  press: { hpa: { pMul: 1.0, pUnit: "hPa", pDec: 0, pDecFine: 1 }, mmhg: { pMul: 0.750062, pUnit: "mmHg", pDec: 0, pDecFine: 1 }, inhg: { pMul: 0.02953, pUnit: "inHg", pDec: 2, pDecFine: 2 } },
  rain:  { mm: { rMul: 1.0, rUnit: "mm", rDec: 1 }, in: { rMul: 0.03937, rUnit: "in", rDec: 2 } },
  dist:  { km: { dMul: 1.0, dUnit: "km" }, mi: { dMul: 0.621371, dUnit: "mi" }, nmi: { dMul: 0.539957, dUnit: "nmi" } },
  alt:   { m: { hMul: 1.0, hUnit: "m" }, ft: { hMul: 3.28084, hUnit: "ft" } },
};
const UNIT_PRESETS = {
  metric:     { temp: "c", wind: "ms",  press: "hpa",  rain: "mm", dist: "km",  alt: "m",  label: "Metric" },
  metric_kmh: { temp: "c", wind: "kmh", press: "mmhg", rain: "mm", dist: "km",  alt: "m",  label: "Metric (km/h · mmHg)" },
  imperial:   { temp: "f", wind: "mph", press: "inhg", rain: "in", dist: "mi",  alt: "ft", label: "Imperial" },
  nautical:   { temp: "c", wind: "kt",  press: "hpa",  rain: "mm", dist: "nmi", alt: "ft", label: "Marine / Aviation" },
};
let unitPrefs = { ...UNIT_PRESETS.metric };
let unitIdx = 0;
let lastUnitIdx = 0;
function loadUnitPrefs() {
  try {
    const raw = localStorage.getItem("aeromet_units");
    if (!raw) return;
    const saved = JSON.parse(raw);
    for (const k of ["temp", "wind", "press", "rain", "dist", "alt"]) {
      if (saved[k] && UNIT_OPTS[k][saved[k]]) unitPrefs[k] = saved[k];
    }
  } catch (_) {}
}
loadUnitPrefs();
function activeUnits() {
  if (unitIdx !== lastUnitIdx) {
    lastUnitIdx = unitIdx;
    const p = unitIdx === 1 ? UNIT_PRESETS.imperial : (unitIdx === 2 ? UNIT_PRESETS.nautical : UNIT_PRESETS.metric);
    unitPrefs = { ...p };
  }
  const t = UNIT_OPTS.temp[unitPrefs.temp] || UNIT_OPTS.temp.c;
  const w = UNIT_OPTS.wind[unitPrefs.wind] || UNIT_OPTS.wind.ms;
  const p = UNIT_OPTS.press[unitPrefs.press] || UNIT_OPTS.press.hpa;
  const r = UNIT_OPTS.rain[unitPrefs.rain] || UNIT_OPTS.rain.mm;
  const d = UNIT_OPTS.dist[unitPrefs.dist] || UNIT_OPTS.dist.km;
  const a = UNIT_OPTS.alt[unitPrefs.alt] || UNIT_OPTS.alt.m;
  const impLoad = unitPrefs.temp === "f" && unitPrefs.wind === "mph";
  return {
    id: impLoad ? "imperial" : "custom",
    ...t, ...w, ...p, ...r, ...d, ...a,
    lMul: impLoad ? 0.2048 : 1.0,
    lUnit: impLoad ? "lb/ft²" : "kg/m²",
  };
}
let lastState = null;
let minuteHist = null;      // /api/history/minutes: 60 x 1-minute chart series for the cards
// Trends ranges: firmware tier + number of closed intervals (RAM: 60 min; flash: 14 d of hours, 6 months of days)
const TREND_RANGES = { "1h": ["minute", 60], "24h": ["hour", 24], "7d": ["hour", 168], "14d": ["hour", 336], "31d": ["day", 31], "6mo": ["day", 183] };
let trendRange = "1h";
let trendTier = "minute";   // tier of trendRange
let trendN = 60;
let trendData = null;       // /api/history?tier=...
let dailyData = null, recordsData = null, roseData = null;   // Trends: day tier, records, wind rose
let trendsTimer = null;
let rain31d = null;
let stationCfg = null;
let clockPushed = false;
let setupTimer = null;      // Setup tab: 5 s status poll (inputs are not touched)
let calTimer = null;        // Calibration tab: 1 s status poll while the tab is open
let calStatus = null;       // last /api/calibration status
let rsHiField = null;       // highlighted RS-485 field index or "crc"

const el = (id) => document.getElementById(id);
const isNum = (v) => typeof v === "number" && Number.isFinite(v);
// Format a nullable number: fv(v, decimals, suffix) => "12.3 suffix" or "—"
function fv(v, dec = 1, suffix = "") {
  return isNum(v) ? `${v.toFixed(dec)}${suffix}` : "—";
}
function setText(id, text) {
  const node = el(id);
  if (node) node.textContent = text;
}
function clampPct(v, lo, hi) {
  if (!isNum(v)) return 0;
  return Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100));
}
function degToCardinal(deg) {
  return isNum(deg) ? COMPASS_16[Math.floor(((deg + 11.25) % 360) / 22.5)] : "—";
}
function hhmm(min) {
  if (!isNum(min)) return "—";
  const m = Math.round(min) % 1440;
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
}
const conv = {
  t: (c) => (isNum(c) ? activeUnits().tFn(c) : null),
  w: (v) => (isNum(v) ? v * activeUnits().wMul : null),
  p: (v) => (isNum(v) ? v * activeUnits().pMul : null),
  r: (v) => (isNum(v) ? v * activeUnits().rMul : null),
  l: (v) => (isNum(v) ? v * activeUnits().lMul : null),
  d: (v) => (isNum(v) ? v * activeUnits().dMul : null),
  h: (v) => (isNum(v) ? v * activeUnits().hMul : null),
};
// Failed requests / renders: logged (the LIVE badge shows a lost connection), never silently dropped
const logErr = (e) => console.error("AeroMet UI:", e);
const postJson = (url, body) =>
  fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(r => r.json());

// ---------------------------------------------------------------------------------------------
// Controls
// ---------------------------------------------------------------------------------------------
document.querySelectorAll("[data-trange]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-trange]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    trendRange = btn.dataset.trange;
    [trendTier, trendN] = TREND_RANGES[trendRange] || ["minute", 60];
    loadTrends();
  });
});

(function initCompassTicks() {
  const g = el("compass-ticks");
  if (!g) return;
  let s = "";
  for (let d = 0; d < 360; d += 10) {
    const rad = (d * Math.PI) / 180;
    const r1 = d % 30 === 0 ? 84 : 88;
    const r2 = 93;
    const x1 = 115 + r1 * Math.sin(rad), y1 = 115 - r1 * Math.cos(rad);
    const x2 = 115 + r2 * Math.sin(rad), y2 = 115 - r2 * Math.cos(rad);
    s += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="var(--border)" stroke-width="${d % 90 === 0 ? 2 : 1}"/>`;
  }
  g.innerHTML = s;
})();

function showTab(name) {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === "tab-" + name));
  clearInterval(trendsTimer);
  trendsTimer = null;
  if (name === "trends") {
    loadTrends();
    trendsTimer = setInterval(loadTrends, 60000);   // a new minute / hour closes
  }
  if (name === "settings") loadConfig();
  clearInterval(setupTimer);
  setupTimer = name === "settings" ? setInterval(loadSetupStatus, 5000) : null;   // live MQTT / RS-485 status
  clearInterval(calTimer);
  calTimer = null;
  if (name === "calibration") {
    loadCal();
    loadConfig();
    calTimer = setInterval(loadCal, 1000);
  }
}
document.querySelectorAll(".tab").forEach((btn) => btn.addEventListener("click", () => showTab(btn.dataset.tab)));
el("loc-banner-btn").addEventListener("click", () => showTab("calibration"));

function syncUnitControls() {
  for (const [k, id] of [["temp", "u-temp"], ["wind", "u-wind"], ["press", "u-press"], ["rain", "u-rain"], ["dist", "u-dist"], ["alt", "u-alt"]]) {
    const node = el(id);
    if (node) node.value = unitPrefs[k];
  }
  let matched = null;
  for (const [pk, p] of Object.entries(UNIT_PRESETS)) {
    if (["temp", "wind", "press", "rain", "dist", "alt"].every(k => p[k] === unitPrefs[k])) { matched = pk; break; }
  }
  document.querySelectorAll("[data-upreset]").forEach((b) => b.classList.toggle("active", b.dataset.upreset === matched));
  setText("unit-preset-badge", matched ? UNIT_PRESETS[matched].label : "Custom");
}
function applyUnitsChanged() {
  try { localStorage.setItem("aeromet_units", JSON.stringify(unitPrefs)); } catch (_) {}
  syncUnitControls();
  if (lastState) applyTelemetry(lastState);
  renderTrends();
}
document.querySelectorAll("[data-upreset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const p = UNIT_PRESETS[btn.dataset.upreset];
    if (!p) return;
    unitPrefs = { ...p };
    applyUnitsChanged();
  });
});
for (const [k, id] of [["temp", "u-temp"], ["wind", "u-wind"], ["press", "u-press"], ["rain", "u-rain"], ["dist", "u-dist"], ["alt", "u-alt"]]) {
  const node = el(id);
  if (node) node.addEventListener("change", () => { unitPrefs[k] = node.value; applyUnitsChanged(); });
}
syncUnitControls();

function showSubtab(name) {
  document.querySelectorAll(".subtab").forEach((b) => b.classList.toggle("active", b.dataset.subtab === name));
  document.querySelectorAll(".subpanel").forEach((p) => p.classList.toggle("active", p.id === "sub-" + name));
}
document.querySelectorAll(".subtab").forEach((b) => b.addEventListener("click", () => showSubtab(b.dataset.subtab)));

const SUN_SVG = '<svg viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="10" cy="10" r="3.6"/><path d="M10 2.5V4.4M10 15.6V17.5M2.5 10H4.4M15.6 10H17.5M4.7 4.7L6 6M14 14L15.3 15.3M15.3 4.7L14 6M6 14L4.7 15.3"/></svg>';
const MOON_SVG = '<svg viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M15.5 12.6A6.5 6.5 0 0 1 7.4 4.5a6.8 6.8 0 1 0 8.1 8.1z"/></svg>';
function applyTheme(next) {
  document.documentElement.setAttribute("data-theme", next);
  el("theme-toggle").innerHTML = next === "light" ? MOON_SVG : SUN_SVG;
  document.querySelectorAll("[data-settheme]").forEach((b) => b.classList.toggle("active", b.dataset.settheme === next));
  setText("theme-status-badge", next === "light" ? "Light" : "Dark");
  try { localStorage.setItem("aeromet_theme", next); } catch (_) {}
}
try {
  const savedTheme = localStorage.getItem("aeromet_theme");
  if (savedTheme === "light" || savedTheme === "dark") applyTheme(savedTheme);
} catch (_) {}
el("theme-toggle").addEventListener("click", () => {
  const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
  applyTheme(next);
});
document.querySelectorAll("[data-settheme]").forEach((b) => b.addEventListener("click", () => applyTheme(b.dataset.settheme)));

// Development server only (/api/config reports "simulated": true): pick a simulated scenario.
el("scenario-select").addEventListener("change", (ev) => {
  postJson("/api/action", { action: "set_scenario", scenario: ev.target.value })
    .then(() => Promise.all([loadMinuteHistory(), loadRain31d(), loadTrends()]))
    .then(() => fetch("/api/state").then(r => r.json()))
    .then(applyTelemetry)
    .catch(logErr);
});

document.querySelectorAll(".card.clickable").forEach((card) => {
  card.addEventListener("click", () => {
    if (lastState) openInspectModal(card.dataset.inspect, lastState);
  });
});
el("modal-close").addEventListener("click", () => { el("inspect-modal").style.display = "none"; });
el("inspect-modal").addEventListener("click", (ev) => {
  if (ev.target.id === "inspect-modal") ev.target.style.display = "none";
});
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && el("inspect-modal").style.display !== "none") el("inspect-modal").style.display = "none";
});

function openInspectModal(kind, d) {
  const u = activeUnits();
  const tUnit = u.tCode === "f" ? " °F" : " °C";
  const pDec = u.pDecFine;
  const rDec = u.rDec;
  const e = d.environment, w = d.wind, r = d.rain, s = d.solar, a = d.astronomy, q = d.air_quality, l = d.lightning, z = d.seismic || {};
  let title = "";
  let rows = [];
  if (kind === "wind") {
    title = "01 · Ultrasonic Wind (WMO statistics)";
    rows = [
      ["3-s wind / direction", `${fv(conv.w(w.speed_m_s), 1, " " + u.wUnit)} · ${fv(w.dir_deg, 0, "°")}`],
      ["2-min / 10-min mean", `${fv(conv.w(w.avg_2m_m_s), 1)} / ${fv(conv.w(w.avg_10m_m_s), 1, " " + u.wUnit)} @ ${fv(w.dir_10m_deg, 0, "°")}`],
      ["Gust / lull (max / min 3-s mean, 10 min)", `${fv(conv.w(w.gust_m_s), 1)} / ${fv(conv.w(w.lull_m_s), 1, " " + u.wUnit)}`],
      ["Turbulence intensity", fv(w.turbulence_pct, 0, " %")],
      ["Direction change 3 h", fv(w.dir_change_3h_deg, 0, "°")],
      ["Speed of sound / sonic temperature", `${fv(w.sound_m_s, 1, " m/s")} / ${fv(conv.t(w.acoustic_temp_c), 1, tUnit)}`],
      ["Mast tilt", fv(w.tilt_deg, 2, "°")],
    ];
  } else if (kind === "temp") {
    title = "02 · Temperature & Humidity";
    const tTrend = isNum(e.temp_trend_c_per_h) ? e.temp_trend_c_per_h * u.tScale : null;
    const tOff = isNum(e.solar_offset_c) ? e.solar_offset_c * u.tScale : null;
    rows = [
      ["Air temperature (radiation-corrected)", fv(conv.t(e.temp_c), 2, tUnit)],
      ["Shield solar-heating correction", fv(tOff, 2, tUnit)],
      ["Dew point / wet-bulb", `${fv(conv.t(e.dew_point_c), 2)} / ${fv(conv.t(e.wet_bulb_c), 2, tUnit)}`],
      ["Wind chill / heat index", `${fv(conv.t(e.wind_chill_c), 1)} / ${fv(conv.t(e.heat_index_c), 1, tUnit)}`],
      ["Absolute humidity / VPD", `${fv(e.abs_humidity_g_m3, 1, " g/m³")} / ${fv(e.vpd_kpa, 2, " kPa")}`],
      ["Cloud base (LCL)", fv(conv.h(e.cloud_base_m), 0, " " + u.hUnit)],
      ["24 h range / trend", `${fv(conv.t(e.temp_min_24h_c), 1)} … ${fv(conv.t(e.temp_max_24h_c), 1, tUnit)} · ${fv(tTrend, 1, tUnit + "/h")}`],
    ];
  } else if (kind === "baro") {
    title = "03 · Barometer & Sager Forecast";
    rows = [
      ["Sea-level pressure (QNH)", fv(conv.p(e.qnh_hpa), pDec, " " + u.pUnit)],
      ["Station pressure (wind-compensated)", `${fv(conv.p(e.pressure_hpa), pDec, " " + u.pUnit)} (port corr ${fv(conv.p(e.pressure_wind_corr_hpa), pDec, " " + u.pUnit)})`],
      ["3 h change = synoptic + solar tide", `${fv(conv.p(e.pressure_3h_delta_hpa), pDec)} = ${fv(conv.p(e.synoptic_3h_delta_hpa), pDec)} + ${fv(conv.p(e.solar_tide_hpa), pDec, " " + u.pUnit)}`],
      ["Trend / forecast", `${e.pressure_trend} · ${e.forecast}`],
      ["Weather system / wind shift", `${e.front_type} · ${e.wind_shift}`],
      ["Air density", fv(e.air_density_kg_m3, 3, " kg/m³")],
      ["Pressure ripple (gusts / infrasound)", fv(e.pressure_ripple_pa, 2, " Pa")],
    ];
  } else if (kind === "rain") {
    title = "04 · Piezo Rain & Hail";
    rows = [
      ["State / rate", `${r.state} · ${fv(conv.r(r.rate_mm_h), rDec, " " + u.rUnit + "/h")}`],
      ["Last hour / today / this shower", `${fv(conv.r(r.last_hour_mm), rDec)} / ${fv(conv.r(r.today_mm), rDec)} / ${fv(conv.r(r.event_mm), rDec, " " + u.rUnit)}`],
      ["Total since install", fv(conv.r(r.total_mm), 1, " " + u.rUnit)],
      ["Drops / hail hits / max hail", `${r.drops} / ${r.hail_hits} / ${fv(r.hail_diam_mm, 1, " mm")}`],
      ["Mast-shake impacts rejected", String(r.rejected_shake)],
      ["Surface", r.wet ? "Wet" : "Dry"],
    ];
  } else if (kind === "solar") {
    title = "05 · Solar Radiation & UV";
    rows = [
      ["Global irradiance / clear-sky", `${fv(s.irradiance_w_m2, 0)} / ${fv(s.clear_sky_w_m2, 0, " W/m²")}`],
      ["Visible / near-infrared", `${fv(s.visible_w_m2, 0)} / ${fv(s.nir_w_m2, 0, " W/m²")}`],
      ["UV index (fused) / source", `${fv(s.uv_index, 1)} · ${s.uv_source}`],
      ["UV index UV-B sensor / LTR-390", `${fv(s.uv_index_guvb, 1)} / ${fv(s.uv_index_ltr, 1)}`],
      ["UV-A / UV-B irradiance", `${fv(s.uva_w_m2, 1)} / ${fv(s.uvb_w_m2, 2, " W/m²")}`],
      ["Illuminance", isNum(s.lux) ? (s.lux < 1 ? `${(s.lux * 1000).toFixed(2)} mlx` : `${Math.round(s.lux).toLocaleString()} lx`) : "—"],
    ];
  } else if (kind === "sky") {
    const cc = s.cloud_cover_pct;
    const ccLabel = !isNum(cc) ? (a.is_night ? "No estimate at night" : "No estimate (low sun)")
      : (cc >= 80 ? (r.raining ? "Heavy Wet Cloud" : "Overcast") : (cc >= 50 ? "Broken Clouds" : (cc >= 20 ? "Scattered" : "Clear Sky")));
    title = a.is_night ? "06 · Night Sky & Moon" : "06 · Sky, Clouds & Moon";
    rows = [
      ["Cloud cover / sky condition", `${fv(cc, 0, " %")} · ${ccLabel}`],
      ["Cloud base (LCL)", fv(conv.h(e.cloud_base_m), 0, " " + u.hUnit)],
      ["Sun altitude / azimuth", `${fv(a.sun_alt_deg, 1, "°")} / ${fv(a.sun_az_deg, 0, "°")}`],
      ["Moon", `${fv(a.moon_illum_pct, 0, " %")} · ${a.moon_phase} · age ${fv(a.moon_age_days, 1, " d")}`],
      ["Sky quality / Bortle (estimate)", `${fv(s.sqm, 2, " mag/arcsec²")} · ${fv(s.bortle, 0)}`],
    ];
  } else if (kind === "lightning") {
    title = "08 · Lightning (AS3935)";
    rows = [
      ["Strikes: last hour / today / total", `${l.strikes_1h} / ${l.strikes_today} / ${l.strikes_total}`],
      ["Distance (method) / closest 1 h", `${fv(conv.d(l.distance_km), 1, " " + u.dUnit)} (${l.method}) / ${fv(conv.d(l.closest_1h_km), 1, " " + u.dUnit)}`],
      ["Thunder delay Δt", fv(l.thunder_delay_s, 1, " s")],
    ];
  } else if (kind === "seismic") {
    title = "09 · Seismic & Mast Vibration";
    rows = [
      ["Peak particle velocity (PPV)", fv(z.ppv_mm_s, 3, " mm/s")],
      ["Peak ground acceleration (PGA)", fv(z.pga_cm_s2, 2, " cm/s²")],
      ["Dominant frequency / classification", `${fv(z.dominant_hz, 0, " Hz")} · ${z.source || "—"} (${z.mmi || "—"})`],
      ["Mast static tilt", fv(w.tilt_deg, 2, "°")],
    ];
  } else {
    title = "07 · Air Quality & Particles";
    rows = [
      ["US AQI (NowCast PM) / EU EAQI band", `${fv(q.aqi, 0)} ${q.level} / ${fv(q.eaqi, 0)}`],
      ["PM2.5 dry / raw (humidity correction)", `${fv(q.pm2_5, 1)} / ${fv(q.pm2_5_raw, 1, " µg/m³")}`],
      ["PM1.0 / PM10 (PMSA003I)", `${fv(q.pm1_0, 1)} / ${fv(q.pm10, 1, " µg/m³")}`],
      ["CO₂ (SCD41, pressure-compensated in sensor)", fv(q.co2_ppm, 0, " ppm")],
      ["VOC / NOx index (SGP41, relative to this site's last ~24 h)", `${fv(q.voc_index, 0)} / ${fv(q.nox_index, 0)}${q.gas_learning ? " (learning)" : ""}`],
    ];
  }
  rows = rows.concat(qcRows(d, kind));
  el("modal-title").textContent = title;
  el("modal-body").innerHTML = rows.map(([k, v]) => `<div class="m-kv"><span class="sub-lbl">${k}</span><b>${v}</b></div>`).join("");
  el("inspect-modal").style.display = "flex";
}

function renderSkyHeroVisual(d) {
  const hero = document.getElementById("sky-hero");
  const fx = document.getElementById("sky-fx");
  const icon = document.getElementById("hero-wx-icon");
  if (!hero || !fx || !icon) return;

  hero.style.background = "";
  if (d.rain.raining) {
    hero.dataset.sky = "rain";
    icon.innerHTML = `<svg viewBox="0 0 40 40" width="38" height="38" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M11 23a7 7 0 0 1 1.5-13.5 9 9 0 0 1 17 2.2A6 6 0 0 1 30 23z" stroke="var(--muted)"/><line x1="14" y1="27" x2="11.5" y2="34" stroke="var(--data)"/><line x1="21" y1="27" x2="18.5" y2="34" stroke="var(--data)"/><line x1="28" y1="27" x2="25.5" y2="34" stroke="var(--data)"/></svg>`;
    let drops = "";
    for (let i = 0; i < 16; i++) {
      const x = (i * 57) % 880;
      const y = (i * 23) % 95;
      drops += `<line x1="${x}" y1="${y}" x2="${x - 6}" y2="${y + 18}" stroke="var(--data)" stroke-width="1.2" stroke-opacity="0.35"/>`;
    }
    fx.innerHTML = drops;
  } else if (d.environment.temp_c !== null && d.environment.temp_c <= 0.5) {
    hero.dataset.sky = "freeze";
    icon.innerHTML = `<svg viewBox="0 0 40 40" width="38" height="38" fill="none" stroke="var(--data)" stroke-width="1.8" stroke-linecap="round"><circle cx="20" cy="20" r="9" stroke-dasharray="3 3"/><line x1="20" y1="6" x2="20" y2="34"/><line x1="6" y1="20" x2="34" y2="20"/></svg>`;
    fx.innerHTML = `<circle cx="780" cy="40" r="56" fill="none" stroke="var(--data)" stroke-opacity="0.2" stroke-dasharray="4 4"/>`;
  } else {
    hero.dataset.sky = "clear";
    icon.innerHTML = `<svg viewBox="0 0 40 40" width="38" height="38" fill="none" stroke-width="1.8" stroke-linecap="round"><circle cx="17" cy="16" r="7" fill="var(--accent)" stroke="var(--accent)"/><path d="M16 29a6.5 6.5 0 0 1 1.5-12.5 8 8 0 0 1 14.5 2A5.5 5.5 0 0 1 32 29z" fill="var(--surface)" stroke="var(--text)"/></svg>`;
    fx.innerHTML = `<circle cx="790" cy="36" r="64" fill="none" stroke="var(--accent)" stroke-opacity="0.16" stroke-dasharray="2 6"/>`;
  }
}

function renderRosePetals(roseArr) {
  const g = document.getElementById("rose-petals");
  if (!g || !Array.isArray(roseArr)) return;
  const maxPct = Math.max(10, ...roseArr);
  let html = "";
  roseArr.forEach((pct, i) => {
    const r = 36 + (pct / maxPct) * 44;
    const a0 = ((i * 22.5 - 8.5 - 90) * Math.PI) / 180;
    const a1 = ((i * 22.5 + 8.5 - 90) * Math.PI) / 180;
    const x0 = 115 + 36 * Math.cos(a0), y0 = 115 + 36 * Math.sin(a0);
    const x1 = 115 + r * Math.cos(a0),  y1 = 115 + r * Math.sin(a0);
    const x2 = 115 + r * Math.cos(a1),  y2 = 115 + r * Math.sin(a1);
    const x3 = 115 + 36 * Math.cos(a1), y3 = 115 + 36 * Math.sin(a1);
    html += `<polygon points="${x0.toFixed(1)},${y0.toFixed(1)} ${x1.toFixed(1)},${y1.toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)} ${x3.toFixed(1)},${y3.toFixed(1)}" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="0.8"/>`;
  });
  g.innerHTML = html;

  const secGrid = document.getElementById("sector-bars-grid");
  if (secGrid) {
    let bestIdx = 0;
    roseArr.forEach((v, idx) => { if (v > roseArr[bestIdx]) bestIdx = idx; });
    const domEl = document.getElementById("rose-dom-sector");
    if (domEl) domEl.textContent = `Dominant: ${COMPASS_16[bestIdx]} (${roseArr[bestIdx].toFixed(0)}%)`;
    secGrid.innerHTML = roseArr.map((pct, i) => `
      <div class="sec-item">
        <div class="sec-top"><span>${COMPASS_16[i]}</span><span>${pct.toFixed(0)}%</span></div>
        <div class="sec-bar-bg"><div class="sec-bar-fg" style="width:${Math.min(100, (pct / maxPct) * 100).toFixed(0)}%"></div></div>
      </div>`).join("");
  }
}

// Shared frame for all card charts (Rain, Lightning, Seismic): identical geometry, grid & axis labels.
// The Y axis sits just right of the widest tick label, so that label starts at x=0 (flush with the
// chart title above) and every gridline is attached to the axis like a conventional chart.
const CH = { x1: 316, yTop: 8, yMid: 32, yBot: 56, xLblY: 71 };
function chartFrame(yLabels, xLabels, zeroAtMid = false) {
  const labels = yLabels.map(String);
  const textW = (txt) => [...txt].reduce((w, c) => w + (".,".includes(c) ? 2.6 : (c === "+" || c === "-" ? 5.3 : 5.1)), 0);
  const x0 = Math.ceil(Math.max(...labels.map(textW))) + 4;
  const g = (y, solid) => `<line x1="${x0}" y1="${y}" x2="${CH.x1}" y2="${y}" stroke="var(${solid ? "--border" : "--hair"})"${solid ? "" : ' stroke-dasharray="2 2"'}/>`;
  const t = (y, txt) => `<text x="${x0 - 4}" y="${y + 3}" fill="var(--muted)" font-size="9" text-anchor="end">${txt}</text>`;
  const xm = (x0 + CH.x1) * 0.5;
  const html =
    `<line x1="${x0}" y1="${CH.yTop}" x2="${x0}" y2="${CH.yBot}" stroke="var(--hair)"/>` +
    g(CH.yTop, false) + t(CH.yTop, labels[0]) +
    g(CH.yMid, zeroAtMid) + t(CH.yMid, labels[1]) +
    g(CH.yBot, !zeroAtMid) + t(CH.yBot, labels[2]) +
    `<text x="${x0}" y="${CH.xLblY}" fill="var(--muted)" font-size="9" text-anchor="start">${xLabels[0]}</text>` +
    `<text x="${xm.toFixed(1)}" y="${CH.xLblY}" fill="var(--muted)" font-size="9" text-anchor="middle">${xLabels[1]}</text>` +
    `<text x="${CH.x1}" y="${CH.xLblY}" fill="var(--muted)" font-size="9" text-anchor="end">${xLabels[2]}</text>`;
  return { html, x0 };
}

// All card charts use 60 x 1-minute bars (index 0 = -59 min, index 59 = current minute)
const MINUTE_BINS = 60;
function minuteSeries(arr, liveValue) {
  const out = (Array.isArray(arr) ? arr.slice(-MINUTE_BINS) : []).map(v => Number(v) || 0);
  while (out.length < MINUTE_BINS) out.unshift(0);
  if (liveValue !== undefined) out[MINUTE_BINS - 1] = Math.max(out[MINUTE_BINS - 1], liveValue);
  return out;
}
function minuteBarGeom(frame) {
  const xStart = frame.x0 + 2;
  const w = (CH.x1 - xStart) / MINUTE_BINS;
  return { xStart, w, bw: Math.max(1.5, w - 1.0) };
}


function renderWaveAndSeismic(d) {
  const svg = el("spark-seismic");
  const z = d.seismic;
  if (!svg || !z) return;
  const ppv = z.ppv_mm_s;
  const maxAxisV = isNum(ppv) && ppv >= 1.0 ? 3.0 : 0.5;
  setText("seismic-badge", z.mmi);
  el("seismic-badge").className = z.mmi === "MMI I" || z.mmi === "—" ? "badge" : "badge warn";
  setText("seis-pga-big", fv(ppv, 2));
  setText("seis-freq-sub", isNum(z.dominant_hz) ? `Dominant ${z.dominant_hz.toFixed(0)} Hz · ${z.source}` : "—");
  setText("seis-ground-lbl", fv(z.pga_cm_s2, 1, " cm/s²"));
  el("seis-ground-fill").style.width = `${clampPct(z.pga_cm_s2, 0, 8.0).toFixed(0)}%`;
  setText("seis-freq-lbl", isNum(ppv) ? `Peak ±${ppv.toFixed(2)} mm/s` : "—");

  // 60-minute peak-velocity envelope: one mirrored ±PPV bar per minute.
  const frame = chartFrame([`+${maxAxisV.toFixed(1)}`, "0", `-${maxAxisV.toFixed(1)}`], ["-60m", "-30m", "Now"], true);
  const { xStart, w, bw } = minuteBarGeom(frame);
  const halfH = CH.yMid - CH.yTop;
  const peaks = minuteSeries(minuteHist && minuteHist.ppv_mm_s, isNum(ppv) ? ppv : undefined);
  const col = z.source !== "Ambient" && z.source !== "—" ? "var(--accent)" : "var(--ok)";
  svg.innerHTML = frame.html + peaks.map((v, i) => {
    const h = Math.max(1.0, Math.min(1.0, v / maxAxisV) * halfH);
    const x = xStart + i * w;
    return `<rect x="${x.toFixed(1)}" y="${(CH.yMid - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${(2 * h).toFixed(1)}" fill="${col}" fill-opacity="${i === MINUTE_BINS - 1 ? 1.0 : 0.72}"/>`;
  }).join("");
}

function niceCeiling(val, minFloor) {
  const v = Math.max(minFloor, val);
  const mag = Math.pow(10, Math.floor(Math.log10(v)));
  const norm = v / mag;
  if (norm <= 1.2) return 1.2 * mag;
  if (norm <= 2.0) return 2.0 * mag;
  if (norm <= 3.0) return 3.0 * mag;
  if (norm <= 5.0) return 5.0 * mag;
  if (norm <= 8.0) return 8.0 * mag;
  return 10.0 * mag;
}

function renderSparkRain() {
  const svg = document.getElementById("spark-rain");
  if (!svg || !lastState || !lastState.rain) return;
  const u = activeUnits();
  const r = lastState.rain;
  const rates = minuteSeries(minuteHist && minuteHist.rain_mm_h, r.rate_mm_h).map(v => v * u.rMul);
  const hail = minuteSeries(minuteHist && minuteHist.hail_mm_h).map(v => v * u.rMul);
  // Dynamic Y-axis rescaling: adapts smoothly from light drizzle (1-2 mm/h) to heavy downpour (40+ mm/h)
  const maxR = niceCeiling(Math.max(...rates) * 1.1, 1.0 * u.rMul);
  const rDec = u.rUnit === "in" ? 2 : (maxR < 5 ? 1 : 0);
  const frame = chartFrame([maxR.toFixed(rDec), (maxR * 0.5).toFixed(rDec), "0"], ["-60m", "-30m", "Now"]);
  const { xStart, w, bw } = minuteBarGeom(frame);
  const yTop = CH.yTop;
  const yBot = CH.yBot;

  // Stacked Liquid-Equivalent Precipitation Rate (mm/h): Blue = Liquid Rain, Violet = Hail Liquid-Water Equivalent (mm/h)
  svg.innerHTML = frame.html + rates.map((val, i) => {
    const x = xStart + i * w;
    if (val <= 0.01 * u.rMul) {
      return `<rect x="${x.toFixed(1)}" y="${(yBot - 2.5).toFixed(1)}" width="${bw.toFixed(1)}" height="2.5" fill="var(--dim)" fill-opacity="0.35"/>`;
    }
    const h = Math.max(3.0, (val / maxR) * (yBot - yTop));
    const hailH = hail[i] > 0.02 * u.rMul ? Math.min(h * 0.45, Math.max(2.0, (hail[i] / maxR) * (yBot - yTop))) : 0;
    const rainH = h - hailH;
    let bars = `<rect x="${x.toFixed(1)}" y="${(yBot - rainH).toFixed(1)}" width="${bw.toFixed(1)}" height="${rainH.toFixed(1)}" fill="var(--data)"/>`;
    if (hailH > 0) {
      bars += `<rect x="${x.toFixed(1)}" y="${(yBot - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${hailH.toFixed(1)}" fill="var(--accent)"/>`;
    }
    return bars;
  }).join("");
}

function renderLightningTimeline(d) {
  const svg = el("lt-timeline-svg");
  if (!svg) return;
  const bins = minuteSeries(minuteHist && minuteHist.strikes);
  const peakStrikes = Math.max(...bins);
  const maxB = Math.max(2, Math.ceil(peakStrikes * 1.15));
  const midB = Math.round(maxB * 0.5);
  const frame = chartFrame([maxB, midB, "0"], ["-60m", "-30m", "Now"]);
  const { xStart, w, bw } = minuteBarGeom(frame);
  const yTop = CH.yTop;
  const yBot = CH.yBot;
  setText("lt-peak-lbl", `Peak ${peakStrikes}`);
  svg.innerHTML = frame.html + bins.map((cnt, i) => {
    const h = cnt > 0 ? Math.max(5.0, (cnt / maxB) * (yBot - yTop)) : 2.5;
    const x = xStart + i * w;
    const col = cnt >= 3 ? "var(--danger)" : (cnt > 0 ? "var(--warn)" : "var(--dim)");
    const op = cnt > 0 ? 1 : 0.35;
    return `<rect x="${x.toFixed(1)}" y="${(yBot - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" fill="${col}" fill-opacity="${op}"/>`;
  }).join("");

  const l = d.lightning;
  const u = activeUnits();
  setText("lt-lock-badge", `${l.strikes_1h} ${l.strikes_1h === 1 ? "Strike" : "Strikes"} / h`);
  el("lt-lock-badge").className = l.strikes_1h > 0 ? "badge danger" : "badge";
  if (isNum(l.distance_km)) {
    const dist = conv.d(l.distance_km);
    setText("lt-dist-big", l.method === "acoustic" ? dist.toFixed(2) : `~${dist.toFixed(0)}`);
    setText("lt-dist-unit", u.dUnit);
    const age = isNum(l.last_strike_age_s) ? (l.last_strike_age_s < 120 ? `${l.last_strike_age_s.toFixed(0)} s ago` : `${(l.last_strike_age_s / 60).toFixed(0)} min ago`) : "";
    setText("lt-thunder-sub", isNum(l.thunder_delay_s) ? `Δt ${l.thunder_delay_s.toFixed(1)} s · ${age}` : `RF estimate · ${age}`);
  } else {
    setText("lt-dist-big", ">40");
    setText("lt-dist-unit", u.dUnit === "km" ? "km" : u.dUnit);
    setText("lt-thunder-sub", "Δt — s");
  }
}

// Trends tab: tier history from /api/history (null slots break the line).
// ---------------------------------------------------------------------------------------------
// Trends: history charts (firmware history tiers: 60 x 1 min, 24 x 1 h, 31 x 1 day + the running interval).
// The browser only scales, labels and draws what /api/history returns (incl. min / max bands and "cum" totals).
// ---------------------------------------------------------------------------------------------
const U = () => activeUnits();
const same = (v) => v;
// Every plottable series. `lane` = unit group: series with the same lane share one y axis (one lane per unit,
// stacked under a shared time axis, meteogram style). type: line | bars | dots; band: shade the interval's min..max.
const LANES = {
  temp: { unit: () => (U().tCode === "f" ? "°F" : "°C"), conv: (v) => conv.t(v), span: 3 },
  pct: { unit: () => "%", conv: same, span: 10, lo: 0, hi: 100 },
  speed: { unit: () => U().wUnit, conv: (v) => conv.w(v), span: 2, lo: 0 },
  dir: { unit: () => "from", conv: same, fixed: [0, 360] },
  mm: { unit: () => U().rUnit, conv: (v) => conv.r(v), span: 1, lo: 0 },
  mmh: { unit: () => `${U().rUnit}/h`, conv: (v) => conv.r(v), span: 1, lo: 0 },
  press: { unit: () => U().pUnit, conv: (v) => conv.p(v), span: 3 },
  wm2: { unit: () => "W/m²", conv: same, span: 100, lo: 0 },
  uv: { unit: () => "UV", conv: same, span: 1, lo: 0 },
  lux: { unit: () => "lx", conv: same, span: 100, lo: 0 },
  ugm3: { unit: () => "µg/m³", conv: same, span: 5, lo: 0 },
  ppm: { unit: () => "ppm", conv: same, span: 30 },
  idx: { unit: () => "index", conv: same, span: 30, lo: 0 },
  count: { unit: () => "strikes", conv: same, span: 2, lo: 0 },
  km: { unit: () => U().dUnit, conv: (v) => conv.d(v), span: 10, lo: 0 },
  volt: { unit: () => "V", conv: same, span: 1 },
  watt: { unit: () => "W", conv: same, span: 1, lo: 0 },
  mms: { unit: () => "mm/s", conv: same, span: 0.05, lo: 0 },
  cms2: { unit: () => "cm/s²", conv: same, span: 0.5, lo: 0 },
};
const TREND_FAMILIES = [
  { id: "temperature", label: "Temperature", series: [
    { id: "temp", key: "temp_c", lane: "temp", label: "Temperature", color: "#e85426", band: true, dec: 1, on: true },
    { id: "dew", key: "dew_point_c", lane: "temp", label: "Dew point", color: "#3d85b8", dash: "5 3", dec: 1, on: true },
    { id: "rh", key: "rh_pct", lane: "pct", label: "Humidity", color: "#7c68b8", dec: 0, on: true }] },
  { id: "wind", label: "Wind", series: [
    { id: "wind", key: "wind_m_s", lane: "speed", label: "Wind (mean)", color: "#4e94c8", band: true, dec: 1, on: true },
    { id: "gust", key: "wind_m_s", field: "max", lane: "speed", label: "Gust", color: "#d9921c", width: 1.4, dec: 1, on: true },
    { id: "dir", key: "wind_dir_deg", lane: "dir", label: "Direction", color: "#8c8980", type: "dots", dec: 0, on: true },
    { id: "rose", rose: true, label: "Wind rose", color: "#e85426", on: true }] },
  { id: "rain", label: "Rain", series: [
    { id: "rain", key: "rain_mm", lane: "mm", label: "Rain", color: "#3d85b8", type: "bars", dec: 1, on: true },
    { id: "raintot", key: "rain_mm", field: "cum", lane: "mm", label: "Rain total", color: "#265c87", dec: 1, on: true },
    { id: "rainrate", key: "rain_rate_mm_h", lane: "mmh", label: "Rain rate (peak)", color: "#4e94c8", dec: 1 },
    { id: "hail", key: "hail_mm", lane: "mm", label: "Hail", color: "#e85426", type: "bars", dec: 1 }] },
  { id: "pressure", label: "Pressure", series: [
    { id: "qnh", key: "qnh_hpa", lane: "press", label: "Sea-level pressure", color: "#8c74c8", band: true, dec: 1, on: true }] },
  { id: "sun", label: "Sun & UV", series: [
    { id: "solar", key: "solar_w_m2", lane: "wm2", label: "Sunlight", color: "#d9921c", band: true, dec: 0, on: true },
    { id: "uv", key: "uv_index", lane: "uv", label: "UV index", color: "#e85426", dec: 1, on: true },
    { id: "lux", key: "lux", lane: "lux", label: "Illuminance", color: "#c29c2b", dec: 0 },
    { id: "cloud", key: "cloud_pct", lane: "pct", label: "Cloud cover", color: "#8c8980", dec: 0 }] },
  { id: "air", label: "Air quality", series: [
    { id: "pm1", key: "pm1", lane: "ugm3", label: "PM1.0", color: "#5ba36d", dec: 1 },
    { id: "pm25", key: "pm25", lane: "ugm3", label: "PM2.5", color: "#36995b", dec: 1, on: true },
    { id: "pm10", key: "pm10", lane: "ugm3", label: "PM10", color: "#7a9e4e", dash: "5 3", dec: 1, on: true },
    { id: "co2", key: "co2_ppm", lane: "ppm", label: "CO₂", color: "#d9752b", dec: 0, on: true },
    { id: "voc", key: "voc_index", lane: "idx", label: "VOC index", color: "#c9961f", dec: 0 },
    { id: "nox", key: "nox_index", lane: "idx", label: "NOx index", color: "#d94343", dec: 0 }] },
  { id: "lightning", label: "Lightning", series: [
    { id: "strikes", key: "strikes", lane: "count", label: "Strikes", color: "#d94343", type: "bars", dec: 0, on: true },
    { id: "strikekm", key: "lightning_km", lane: "km", label: "Closest strike", color: "#d9921c", type: "dots", dec: 0, on: true }] },
  { id: "station", label: "Station", series: [
    { id: "vin", key: "vin_v", lane: "volt", label: "Supply", color: "#4e94c8", dec: 1, on: true },
    { id: "heater", key: "heater_w", lane: "watt", label: "Heater power", color: "#e85426", dec: 1, on: true },
    { id: "ppv", key: "ppv_mm_s", lane: "mms", label: "Vibration (PPV)", color: "#8c8980", type: "bars", dec: 3 },
    { id: "pga", key: "pga_cm_s2", lane: "cms2", label: "Acceleration (PGA)", color: "#6b6962", type: "bars", dec: 2 }] },
];
const TREND_SERIES = TREND_FAMILIES.flatMap((f) => f.series.map((s) => ({ ...s, family: f.id })));
const MAX_LANES = 6;
let trendSel = (() => {
  try {
    const saved = JSON.parse(localStorage.getItem("aeromet.trendSel") || "null");
    if (Array.isArray(saved) && saved.length) return saved.filter((i) => TREND_SERIES.some((s) => s.id === i));
  } catch (_) { /* default below */ }
  return ["temp", "dew", "rh"];
})();
let explorer = null;   // geometry + values of the drawn chart (hover read-out)

// Lane series (the wind rose is a picker entry too, but drawn as a polar panel beside the lanes)
const selectedSeries = () => TREND_SERIES.filter((s) => trendSel.includes(s.id) && !s.rose);
const roseSelected = () => trendSel.includes("rose");
const trendMetricKeys = () => [...new Set(selectedSeries().map((s) => s.key))];
function saveSel() {
  try { localStorage.setItem("aeromet.trendSel", JSON.stringify(trendSel)); } catch (_) { /* private mode */ }
}

// Picker (dashboard pattern: preset menu + removable chips + "Add metric" popover with search and grouped checkboxes).
// The chips are also the legend. Families can be added whole from the popover; presets replace the selection.
const TREND_PRESETS = [
  { id: "overview", label: "Overview", series: ["temp", "rh", "wind", "gust", "raintot", "qnh"] },
  ...TREND_FAMILIES.map((f) => ({ id: f.id, label: f.label, series: f.series.filter((s) => s.on).map((s) => s.id) })),
];
let addFilter = "";

function canAdd(sid, sel = trendSel) {
  const def = TREND_SERIES.find((x) => x.id === sid);
  if (!def || def.rose) return true;
  const lanes = new Set(TREND_SERIES.filter((x) => sel.includes(x.id) && !x.rose).map((x) => x.lane));
  return lanes.has(def.lane) || lanes.size < MAX_LANES;
}

function setSelection(next) {
  trendSel = next;
  saveSel();
  renderPicker();
  loadTrendSeries();
  if (roseSelected()) loadRose();
}

function renderPicker() {
  const chips = el("trend-chips"), list = el("add-list"), menu = el("preset-menu");
  if (!chips || !list) return;
  const sel = TREND_SERIES.filter((s) => trendSel.includes(s.id));
  chips.innerHTML = sel.length ? sel.map((s) => `<span class="sel-chip"><i style="background:${s.color}"></i>${s.label}` +
    `<button class="chip-x" data-remove="${s.id}" title="Remove ${s.label}">×</button></span>`).join("")
    : `<span class="muted-xs">Nothing selected: pick a preset or add a metric</span>`;
  if (menu) menu.innerHTML = TREND_PRESETS.map((p) => `<button class="dd-item" data-preset="${p.id}">${p.label}</button>`).join("");
  const q = addFilter.trim().toLowerCase();
  list.innerHTML = TREND_FAMILIES.map((f) => {
    const items = f.series.filter((s) => !q || s.label.toLowerCase().includes(q) || f.label.toLowerCase().includes(q));
    if (!items.length) return "";
    const on = f.series.filter((s) => trendSel.includes(s.id)).length;
    const famState = on === 0 ? "" : (on === f.series.length ? " all" : " some");
    return `<div class="add-group"><button class="add-fam${famState}" data-family="${f.id}"><span class="box"></span>${f.label}` +
      `<span class="add-count">${on ? `${on}/${f.series.length}` : "add all"}</span></button>` +
      items.map((s) => {
        const checked = trendSel.includes(s.id);
        const blocked = !checked && !canAdd(s.id);
        return `<button class="add-item${checked ? " all" : ""}" data-series="${s.id}" ${blocked ? 'disabled title="Up to 6 different units at a time"' : ""}>` +
          `<span class="box"></span><i style="background:${s.color}"></i>${s.label}</button>`;
      }).join("") + "</div>";
  }).join("") || `<div class="muted-xs">No metric matches “${addFilter}”</div>`;
  const units = new Set(selectedSeries().map((s) => s.lane)).size;
  setText("add-note", `${units} of ${MAX_LANES} units in use${units >= MAX_LANES ? " · remove one to add another unit" : ""}`);
}

function pickerClick(ev) {
  const t = ev.target;
  const rm = t.closest("[data-remove]"), pr = t.closest("[data-preset]"), fam = t.closest("[data-family]"), it = t.closest("[data-series]");
  if (rm) {
    setSelection(trendSel.filter((x) => x !== rm.dataset.remove));
  } else if (pr) {
    setSelection(TREND_PRESETS.find((x) => x.id === pr.dataset.preset).series.slice());
    closeMenus();
  } else if (fam) {   // whole family: add every series that still fits, or remove them all when all are shown
    const f = TREND_FAMILIES.find((x) => x.id === fam.dataset.family);
    const ids = f.series.map((x) => x.id);
    if (ids.every((x) => trendSel.includes(x))) {
      setSelection(trendSel.filter((x) => !ids.includes(x)));
    } else {
      const next = trendSel.slice();
      ids.forEach((x) => { if (!next.includes(x) && canAdd(x, next)) next.push(x); });
      setSelection(next);
    }
  } else if (it && !it.disabled) {
    const sid = it.dataset.series;
    if (trendSel.includes(sid)) setSelection(trendSel.filter((x) => x !== sid));
    else if (canAdd(sid)) setSelection([...trendSel, sid]);
  }
}

function closeMenus() {
  document.querySelectorAll(".dd.open").forEach((d) => d.classList.remove("open"));
}
function toggleMenu(id) {
  const d = el(id);
  const open = !d.classList.contains("open");
  closeMenus();
  if (open) {
    d.classList.add("open");
    if (id === "add-dd") { el("add-search").value = addFilter; el("add-search").focus(); }
  }
}

// Local wall-clock label for a unix time (the station's UTC offset, not the browser's)
function localDate(unix) {
  const off = lastState && isNum(lastState.utc_offset_s) ? lastState.utc_offset_s : 0;
  return new Date((unix + off) * 1000);
}
function timeLabel(unix, tier, long) {
  const t = localDate(unix);
  const hh = String(t.getUTCHours()).padStart(2, "0"), mm = String(t.getUTCMinutes()).padStart(2, "0");
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  if (tier === "day") return `${t.getUTCDate()} ${MON[t.getUTCMonth()]}`;
  if (tier === "hour") return long ? `${t.getUTCDate()} ${MON[t.getUTCMonth()]} ${hh}:00` : `${hh}:00`;
  return `${hh}:${mm}`;
}

// Time-axis label at round times for the selected range (null = no tick here)
function axisTick(t) {
  const d = localDate(t);
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const hh = d.getUTCHours(), mm = d.getUTCMinutes(), day = d.getUTCDate();
  switch (trendRange) {
    case "1h": return mm % 10 === 0 ? timeLabel(t, "minute") : null;
    case "24h": return hh % 4 === 0 ? `${String(hh).padStart(2, "0")}:00` : null;
    case "7d": return hh === 0 ? `${day} ${MON[d.getUTCMonth()]}` : null;
    case "14d": return hh === 0 && day % 2 === 0 ? `${day} ${MON[d.getUTCMonth()]}` : null;
    case "31d": return (day - 1) % 5 === 0 ? `${day} ${MON[d.getUTCMonth()]}` : null;
    default: return day === 1 ? MON[d.getUTCMonth()] : null;   // 6 months
  }
}

function laneRange(lane, values) {
  const L = LANES[lane];
  if (L.fixed) return L.fixed;
  if (!values.length) return null;
  let lo = Math.min(...values), hi = Math.max(...values);
  const span = Math.abs(L.conv(L.span) - L.conv(0)) || L.span;
  if (L.lo === 0 && lo >= 0) lo = 0;
  if (hi - lo < span) {
    if (L.lo === 0 && lo === 0) {
      hi = span;
    } else {
      const mid = (hi + lo) / 2;
      lo = mid - span / 2;
      hi = mid + span / 2;
    }
  }
  const pad = (hi - lo) * 0.08;
  const top = isNum(L.hi) ? Math.min(L.hi, hi + pad) : hi + pad;   // a humidity axis never shows 103 %
  return [L.lo === 0 && lo === 0 ? 0 : lo - pad, top];
}

function renderExplorer() {
  const svg = el("trend-chart");
  if (!svg) return;
  const sel = selectedSeries();
  const S = trendData && trendData.series ? trendData.series : {};
  const lanes = [...new Set(sel.map((s) => s.lane))];
  // layout first (it sets the chart width): lanes only, lanes + rose side by side, or the rose alone
  const body = el("trend-body");
  if (body) body.className = `trend-body${roseSelected() ? (sel.length ? " with-rose" : " rose-only") : ""}`;
  // drawn 1:1 in CSS pixels, so text stays the same size on any screen
  const W = Math.max(360, Math.round(svg.getBoundingClientRect().width || 600));
  const L = 50, R = 14, laneH = lanes.length <= 1 ? 240 : (lanes.length === 2 ? 170 : (lanes.length === 3 ? 130 : 105)), gap = 12, B = 22;
  const H = lanes.length * laneH + (lanes.length - 1) * gap + B + 6;
  svg.setAttribute("viewBox", `0 0 ${W} ${Math.max(120, H)}`);
  if (!sel.length && roseSelected()) { svg.innerHTML = ""; explorer = null; return; }
  const conv1 = (s, v) => (isNum(v) ? LANES[s.lane].conv(v) : null);
  const vals = sel.map((s) => ((S[s.key] && S[s.key][s.field || "v"]) || []).map((v) => conv1(s, v)));
  const lows = sel.map((s) => (s.band && S[s.key] && S[s.key].min ? S[s.key].min.map((v) => conv1(s, v)) : null));
  const highs = sel.map((s) => (s.band && S[s.key] && S[s.key].max ? S[s.key].max.map((v) => conv1(s, v)) : null));
  const n = Math.max(0, ...vals.map((v) => v.length));
  if (!sel.length || n < 2 || !vals.some((v) => v.some(isNum))) {
    svg.setAttribute("viewBox", `0 0 ${W} 120`);
    svg.innerHTML = `<text x="${W / 2}" y="64" class="ch-empty" text-anchor="middle">${sel.length ? "No data in this period yet" : "Pick a family or metric above"}</text>`;
    explorer = null;
    return;
  }
  const PW = W - L - R;
  const xs = [...Array(n).keys()].map((i) => L + (i / (n - 1)) * PW);
  const times = [...Array(n).keys()].map((i) => trendData.end_unix - (n - 1 - i) * trendData.step_s);
  const top = (li) => 6 + li * (laneH + gap);
  let h = "";
  // night shading (24-h view), across all lanes
  const astro = lastState && lastState.astronomy;
  if (trendTier === "hour" && astro && isNum(astro.sunrise_min) && isNum(astro.sunset_min)) {
    times.forEach((t, i) => {
      const d = localDate(t);
      const mid = d.getUTCHours() * 60 + 30;
      if (mid < astro.sunrise_min || mid > astro.sunset_min) {
        const w = PW / (n - 1);
        h += `<rect x="${(xs[i] - w / 2).toFixed(1)}" y="6" width="${w.toFixed(1)}" height="${H - B - 12}" class="ch-night"/>`;
      }
    });
  }
  lanes.forEach((lane, li) => {
    const idx = sel.map((s, i) => [s, i]).filter(([s]) => s.lane === lane);
    const all = [];
    idx.forEach(([, i]) => {
      vals[i].forEach((v) => isNum(v) && all.push(v));
      if (lows[i]) lows[i].forEach((v) => isNum(v) && all.push(v));
      if (highs[i]) highs[i].forEach((v) => isNum(v) && all.push(v));
    });
    const r = laneRange(lane, all);
    const y0 = top(li);
    h += `<rect x="${L}" y="${y0}" width="${PW}" height="${laneH}" class="lane-bg"/>`;
    h += `<text x="${W - R - 6}" y="${y0 + 13}" class="lane-unit" text-anchor="end">${LANES[lane].unit()}</text>`;
    if (!r) return;
    const yOf = (v) => y0 + laneH - ((v - r[0]) / (r[1] - r[0])) * laneH;
    const ticks = lanes.length <= 2 ? 4 : 2;
    for (let g = 0; g <= ticks; g++) {
      const y = y0 + (g / ticks) * laneH;
      const v = r[1] - (g / ticks) * (r[1] - r[0]);
      const step = (r[1] - r[0]) / ticks;
      const dec = Math.min(Math.abs(r[1]) >= 100 ? 1 : 3, step < 0.05 ? 3 : (step < 0.5 ? 2 : (step < 5 ? 1 : 0)));
      const txt = LANES[lane].fixed ? ["N", "W", "S", "E", "N"][Math.round((g / ticks) * 4)] : (Math.abs(v) < 0.5 * 10 ** -dec ? (0).toFixed(dec) : v.toFixed(dec));
      const ty = g === 0 ? y + 9 : (g === ticks ? y - 2 : y + 3.5);   // edge labels stay inside their lane
      h += `<line x1="${L}" y1="${y}" x2="${W - R}" y2="${y}" class="ch-grid"/><text x="${L - 5}" y="${ty}" class="ch-tick" text-anchor="end">${txt}</text>`;
    }
    idx.forEach(([s, i]) => {
      if (s.band && lows[i]) {
        const up = [], dn = [];
        lows[i].forEach((lo, k) => {
          const hi = highs[i][k];
          if (isNum(lo) && isNum(hi)) { up.push(`${xs[k].toFixed(1)},${yOf(hi).toFixed(1)}`); dn.unshift(`${xs[k].toFixed(1)},${yOf(lo).toFixed(1)}`); }
        });
        if (up.length > 1) h += `<polygon points="${up.concat(dn).join(" ")}" fill="${s.color}" opacity="0.14"/>`;
      }
      if (s.type === "bars") {
        const bw = Math.max(1.5, (PW / n) * 0.7);
        vals[i].forEach((v, k) => {
          if (!isNum(v) || v <= 0) return;
          const y = yOf(v), yb = yOf(Math.max(r[0], 0));
          h += `<rect x="${(xs[k] - bw / 2).toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(0.8, yb - y).toFixed(1)}" fill="${s.color}" opacity="0.85" rx="1"/>`;
        });
        return;
      }
      if (s.type === "dots") {
        vals[i].forEach((v, k) => { if (isNum(v)) h += `<circle cx="${xs[k].toFixed(1)}" cy="${yOf(v).toFixed(1)}" r="1.9" fill="${s.color}"/>`; });
        return;
      }
      let seg = [];
      const flush = () => {
        if (seg.length > 1) h += `<polyline fill="none" stroke="${s.color}" stroke-width="${s.width || 2}" stroke-linejoin="round" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""} points="${seg.join(" ")}"/>`;
        seg = [];
      };
      vals[i].forEach((v, k) => { if (!isNum(v)) { flush(); return; } seg.push(`${xs[k].toFixed(1)},${yOf(v).toFixed(1)}`); });
      flush();
    });
  });
  // shared time axis
  const axisY = H - B + 2;
  times.forEach((t, i) => {
    const lbl = axisTick(t);
    if (lbl && xs[n - 1] - xs[i] > 52) {
      h += `<line x1="${xs[i]}" y1="6" x2="${xs[i]}" y2="${axisY - 8}" class="ch-vgrid"/>`;
      h += `<text x="${xs[i]}" y="${axisY + 8}" class="ch-tick" text-anchor="middle">${lbl}</text>`;
    }
  });
  h += `<text x="${xs[n - 1]}" y="${axisY + 8}" class="ch-tick ch-now" text-anchor="end">now</text>`;
  h += `<line class="ch-cross" id="trend-cross" x1="0" x2="0" y1="6" y2="${axisY - 8}" style="display:none"/>`;
  h += `<rect class="ch-hit" x="${L}" y="0" width="${PW}" height="${H}" fill="transparent"/>`;
  svg.innerHTML = h;
  explorer = { xs, times, sel, vals, lows, highs, W };
  const hit = svg.querySelector(".ch-hit");
  const move = (clientX) => {
    const box = svg.getBoundingClientRect();
    const x = ((clientX - box.left) / box.width) * W;
    showHover(Math.max(0, Math.min(n - 1, Math.round(((x - L) / PW) * (n - 1)))));
  };
  hit.addEventListener("mousemove", (ev) => move(ev.clientX));
  hit.addEventListener("touchmove", (ev) => { if (ev.touches[0]) move(ev.touches[0].clientX); }, { passive: true });
  hit.addEventListener("mouseleave", hideHover);
}

function showHover(k) {
  const st = explorer, tip = el("trend-tip"), cross = el("trend-cross");
  if (!st || !tip || !cross || k >= st.xs.length) return;
  cross.setAttribute("x1", st.xs[k]);
  cross.setAttribute("x2", st.xs[k]);
  cross.style.display = "";
  const rows = st.sel.map((s, i) => {
    const v = st.vals[i][k];
    const unit = LANES[s.lane].unit();
    const val = isNum(v) ? (s.lane === "dir" ? `${v.toFixed(0)}° ${degToCardinal(v)}` : `${v.toFixed(s.dec)} ${unit}`) : "—";
    const range = st.lows[i] && isNum(st.lows[i][k]) ? ` <span class="tip-range">${st.lows[i][k].toFixed(s.dec)}…${st.highs[i][k].toFixed(s.dec)}</span>` : "";
    return `<div><i style="background:${s.color}"></i>${s.label} <b>${val}</b>${range}</div>`;
  }).join("");
  tip.innerHTML = `<div class="tip-time">${timeLabel(st.times[k], trendTier, true)}${k === st.xs.length - 1 ? " (so far)" : ""}</div>${rows}`;
  tip.style.display = "block";
  const frac = st.xs[k] / st.W;
  tip.style.left = frac > 0.6 ? "" : `${(frac * 100 + 2).toFixed(1)}%`;
  tip.style.right = frac > 0.6 ? `${((1 - frac) * 100 + 2).toFixed(1)}%` : "";
}
function hideHover() {
  const tip = el("trend-tip"), cross = el("trend-cross");
  if (tip) tip.style.display = "none";
  if (cross) cross.style.display = "none";
}

function renderTrends() {
  renderPicker();
  renderExplorer();
  const csv = el("trend-csv");
  if (csv) csv.setAttribute("href", `/api/history.csv?tier=${trendTier}&n=${trendN}&metrics=${trendMetricKeys().join(",")}`);
  renderDaily();
  renderRecords();
  renderRose();
}

// ---- daily summary (day tier) ----
function renderDaily() {
  const t = el("daily-table");
  if (!t || !dailyData || !dailyData.series) return;
  const S = dailyData.series;
  const g = (k, f = "v") => (S[k] && S[k][f]) ? S[k][f] : [];
  const n = g("temp_c").length;
  const u = U();
  const T = (v) => (isNum(v) ? `${conv.t(v).toFixed(1)}${u.tUnit}` : "—");
  const head = `<tr><th>Day</th><th>High</th><th>Low</th><th>Mean</th><th>Rain</th><th>Max gust</th><th>Mean wind</th><th>Pressure</th><th>UV max</th><th>Sun max</th><th>Strikes</th></tr>`;
  let rows = "";
  for (let i = n - 1; i >= 0; i--) {
    const day = dailyData.end_unix - (n - 1 - i) * 86400;
    const rain = g("rain_mm")[i], gust = g("wind_m_s", "max")[i], wind = g("wind_m_s")[i], dir = g("wind_dir_deg")[i];
    const pLo = g("qnh_hpa", "min")[i], pHi = g("qnh_hpa", "max")[i];
    const pd = u.pUnit === "inHg" ? 2 : 0;
    rows += `<tr${i === n - 1 ? ' class="today"' : ""}><td>${i === n - 1 ? "Today" : timeLabel(day, "day")}</td>` +
      `<td class="hot">${T(g("temp_c", "max")[i])}</td><td class="cold">${T(g("temp_c", "min")[i])}</td><td>${T(g("temp_c")[i])}</td>` +
      `<td>${isNum(rain) ? `${conv.r(rain).toFixed(1)} ${u.rUnit}` : "—"}</td>` +
      `<td>${isNum(gust) ? `${conv.w(gust).toFixed(1)} ${u.wUnit}` : "—"}</td>` +
      `<td>${isNum(wind) ? `${conv.w(wind).toFixed(1)} ${u.wUnit}${isNum(dir) ? ` ${degToCardinal(dir)}` : ""}` : "—"}</td>` +
      `<td>${isNum(pLo) && isNum(pHi) ? `${conv.p(pLo).toFixed(pd)}–${conv.p(pHi).toFixed(pd)} ${u.pUnit}` : "—"}</td>` +
      `<td>${fv(g("uv_index", "max")[i], 1)}</td><td>${fv(g("solar_w_m2", "max")[i], 0, " W/m²")}</td><td>${fv(g("strikes")[i], 0)}</td></tr>`;
  }
  t.innerHTML = head + rows;
}

// ---- records (firmware: /api/records) ----
const RECORD_ROWS = [
  ["temp_max", "Highest temperature", "t"], ["temp_min", "Lowest temperature", "t"],
  ["rh_max", "Highest humidity", "%"], ["rh_min", "Lowest humidity", "%"],
  ["qnh_max", "Highest pressure", "p"], ["qnh_min", "Lowest pressure", "p"],
  ["gust_max", "Strongest gust", "w"], ["rain_rate_max", "Heaviest rain", "rr"], ["rain_day_max", "Wettest day", "r"],
  ["uv_max", "Highest UV index", "uv"], ["solar_max", "Strongest sun", "sun"], ["pm25_max", "Highest PM2.5", "pm"],
];
function recordValue(v, kind) {
  const u = U();
  switch (kind) {
    case "t": return `${conv.t(v).toFixed(1)}${u.tUnit}`;
    case "p": return `${conv.p(v).toFixed(u.pUnit === "inHg" ? 2 : 1)} ${u.pUnit}`;
    case "w": return `${conv.w(v).toFixed(1)} ${u.wUnit}`;
    case "r": return `${conv.r(v).toFixed(1)} ${u.rUnit}`;
    case "rr": return `${conv.r(v).toFixed(1)} ${u.rUnit}/h`;
    case "%": return `${v.toFixed(0)} %`;
    case "uv": return v.toFixed(1);
    case "sun": return `${v.toFixed(0)} W/m²`;
    default: return `${v.toFixed(1)} µg/m³`;
  }
}
function renderRecords() {
  const t = el("records-table");
  if (!t || !recordsData || !recordsData.records) return;
  const P = [["today", "Today"], ["yesterday", "Yesterday"], ["month", "This month"], ["all_time", "All time"]];
  t.innerHTML = `<tr><th></th>${P.map(([, l]) => `<th>${l}</th>`).join("")}</tr>` + RECORD_ROWS.map(([key, label, kind]) => {
    const r = recordsData.records[key] || {};
    return `<tr><td>${label}</td>${P.map(([p]) => {
      const e = r[p];
      if (!e) return "<td>—</td>";
      const when = timeLabel(e.unix, p === "today" || p === "yesterday" ? "minute" : "day");
      return `<td><b>${recordValue(e.v, kind)}</b><span class="rec-when">${when}</span></td>`;
    }).join("")}</tr>`;
  }).join("");
  const vs = recordsData.vs_yesterday || {};
  const u = U();
  const chip = (k, label, f, unit, dec) => {
    const o = vs[k];
    if (!o) return "";
    const dlt = Number((f(o.now) - f(o.then)).toFixed(dec));
    const cls = dlt === 0 ? "" : (dlt > 0 ? "up" : "down");
    const txt = dlt === 0 ? "±0" : `${dlt > 0 ? "+" : "−"}${Math.abs(dlt).toFixed(dec)}`;
    return `<span class="vs-chip ${cls}"><b>${label}</b>${txt}${unit}</span>`;
  };
  el("vs-yesterday").innerHTML = `<span class="vs-head">vs. this time yesterday</span>` +
    chip("temp_c", "Temperature", (v) => conv.t(v), u.tUnit, 1) + chip("dew_point_c", "Dew point", (v) => conv.t(v), u.tUnit, 1) +
    chip("rh_pct", "Humidity", same, " %", 0) + chip("qnh_hpa", "Pressure", (v) => conv.p(v), ` ${u.pUnit}`, u.pUnit === "inHg" ? 2 : 1) +
    chip("wind_m_s", "Wind", (v) => conv.w(v), ` ${u.wUnit}`, 1);
}

// ---- wind rose (firmware: /api/windrose), stacked by speed class ----
const ROSE_COLORS = ["#b8cde0", "#8ab2d4", "#5c96c6", "#3576ad", "#d9921c", "#e85426"];
function renderRose() {
  const svg = el("rose-svg");
  if (!svg || !roseSelected() || !roseData || !Array.isArray(roseData.pct)) return;
  const RL = { "1h": "this hour", "24h": "last 24 hours", "7d": "last 7 days", "14d": "last 14 days", "31d": "last 31 days", "6mo": "last 6 months" };
  setText("rose-title", `Wind rose · ${RL[trendRange] || ""}`);
  const cx = 150, cy = 150, R0 = 18, R1 = 128;
  const totals = roseData.pct.map((row) => row.reduce((a, b) => a + b, 0));
  const maxT = Math.max(1, ...totals);
  const ring = maxT > 20 ? 10 : (maxT > 8 ? 5 : 2);
  const scale = (pct) => R0 + (pct / (Math.ceil(maxT / ring) * ring)) * (R1 - R0);
  let h = "";
  for (let p = ring; p <= Math.ceil(maxT / ring) * ring; p += ring) {
    h += `<circle cx="${cx}" cy="${cy}" r="${scale(p).toFixed(1)}" class="rose-ring"/><text x="${cx + 3}" y="${(cy - scale(p) + 10).toFixed(1)}" class="ch-tick">${p} %</text>`;
  }
  roseData.pct.forEach((row, s) => {
    let acc = 0;
    const a0 = ((s * 22.5 - 9.5 - 90) * Math.PI) / 180, a1 = ((s * 22.5 + 9.5 - 90) * Math.PI) / 180;
    row.forEach((pct, k) => {
      if (pct <= 0) return;
      const r0 = scale(acc), r1 = scale(acc + pct);
      acc += pct;
      const pt = (r, a) => `${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`;
      h += `<polygon points="${pt(r0, a0)} ${pt(r1, a0)} ${pt(r1, a1)} ${pt(r0, a1)}" fill="${ROSE_COLORS[k]}"><title>${COMPASS_16[s]}: ${pct.toFixed(1)} %</title></polygon>`;
    });
  });
  ["N", "E", "S", "W"].forEach((c, i) => {
    const a = ((i * 90 - 90) * Math.PI) / 180;
    h += `<text x="${(cx + (R1 + 12) * Math.cos(a)).toFixed(1)}" y="${(cy + (R1 + 12) * Math.sin(a) + 4).toFixed(1)}" class="rose-card" text-anchor="middle">${c}</text>`;
  });
  h += `<circle cx="${cx}" cy="${cy}" r="${R0 - 2}" class="rose-calm"/><text x="${cx}" y="${cy + 4}" class="rose-calm-t" text-anchor="middle">${roseData.minutes ? `${roseData.calm_pct.toFixed(0)}%` : "—"}</text>`;
  svg.innerHTML = h;
  const e = roseData.edges_m_s || [];
  const u = U();
  el("rose-legend").innerHTML = `<span class="l-key"><i class="calm"></i>calm (centre)</span>` + e.map((lo, k) => {
    const hi = e[k + 1];
    const f = (v) => conv.w(v).toFixed(conv.w(v) < 10 ? 1 : 0);
    return `<span class="l-key"><i style="background:${ROSE_COLORS[k]}"></i>${hi ? `${f(lo)}–${f(hi)}` : `≥ ${f(lo)}`} ${u.wUnit}</span>`;
  }).join("") + `<span class="rose-n">${roseData.minutes ? `${roseData.minutes} minutes of data` : "no wind data yet"}</span>`;
}

// Connection badge: LIVE while station data keeps arriving (WebSocket ~1/s), OFFLINE when it stops
let lastDataMs = 0;
function updateLinkPill() {
  const pill = el("pill-link");
  if (!pill) return;
  const age = (Date.now() - lastDataMs) / 1000;
  const state = !lastDataMs ? "wait" : (age <= 15 ? "ok" : "bad");
  pill.className = `pill ${state}`;
  setText("pill-link-txt", state === "wait" ? "CONNECTING" : (state === "ok" ? "LIVE" : `OFFLINE · ${age < 120 ? `${Math.round(age)} s` : `${Math.round(age / 60)} min`}`));
}
setInterval(updateLinkPill, 2000);

function applyTelemetry(d) {
  if (!d || !d.wind) return;
  lastState = d;
  lastDataMs = Date.now();
  updateLinkPill();
  const u = activeUnits();
  const e = d.environment, w = d.wind, r = d.rain, s = d.solar, a = d.astronomy, q = d.air_quality;
  const pDec = u.pUnit === "inHg" ? 2 : 0;
  const rDec = u.rUnit === "in" ? 2 : 1;
  const wDec = 1;

  // Browser clock fallback when the station has no internet time (SNTP) yet.
  if (d.clock_valid === false && !clockPushed) {
    clockPushed = true;
    postJson("/api/action", { action: "set_time", unix: Math.floor(Date.now() / 1000) }).catch(logErr);
  }
  el("loc-banner").style.display = d.location_set ? "none" : "flex";
  setText("hdr-fw", `fw ${d.fw}`);

  // ---- Hero ----
  renderSkyHeroVisual(d);
  setText("hero-temp", isNum(e.temp_c) ? `${conv.t(e.temp_c).toFixed(1)}°` : "—");
  setText("hero-cond", `${e.forecast} · Feels like ${fv(conv.t(e.feels_like_c), 1, "°")}`);
  setText("hc-wind", isNum(w.avg_2m_m_s) ? `${conv.w(w.avg_2m_m_s).toFixed(wDec)} ${u.wUnit} ${degToCardinal(w.dir_10m_deg)}` : "—");
  const d3h = e.pressure_3h_delta_hpa;
  const arrowP = !isNum(d3h) ? "" : (d3h < -1 ? "↓" : (d3h > 1 ? "↑" : "→"));
  setText("hc-baro", isNum(e.qnh_hpa) ? `${conv.p(e.qnh_hpa).toFixed(pDec)} ${u.pUnit} ${arrowP}` : "—");
  setText("hc-rain", `${r.state} · ${conv.r(r.today_mm).toFixed(rDec)} ${u.rUnit}`);
  setText("hc-aqi", `Air: ${q.level} (${fv(q.aqi, 0)})`);
  el("hc-aqi-dot").style.background = !isNum(q.aqi) ? "var(--dim)" : (q.aqi <= 50 ? "var(--ok)" : (q.aqi <= 100 ? "var(--warn)" : "var(--danger)"));

  // ---- 1. Wind ----
  const bft = isNum(w.beaufort) ? Math.min(12, Math.max(0, Math.round(w.beaufort))) : null;
  setText("wind-beaufort", bft === null ? "—" : BEAUFORT_NAMES[bft]);
  setText("wind-speed", fv(conv.w(w.speed_m_s), 1));
  setText("wind-unit-dir", `${u.wUnit} · ${isNum(w.dir_deg) ? degToCardinal(w.dir_deg) : "Calm"}`);
  const arrowDir = isNum(w.dir_deg) ? w.dir_deg : (isNum(w.dir_10m_deg) ? w.dir_10m_deg : 0);
  el("wind-arrow").setAttribute("transform", `rotate(${arrowDir} 115 115)`);
  setText("wind-lull", fv(conv.w(w.lull_m_s), 1));
  setText("wind-gust", isNum(w.gust_m_s) ? `${conv.w(w.gust_m_s).toFixed(1)} ${u.wUnit}` : "—");
  const tr = conv.w(w.trend_m_s_per_h);
  setText("wind-trend-lbl", isNum(tr) ? `${tr > 0.2 ? "↗ +" : (tr < -0.2 ? "↘ " : "→ ")}${tr.toFixed(1)} ${u.wUnit}/h` : "—");
  const scaleW = Math.max(12, (w.gust_m_s || 0) * 1.28);
  const lullP = clampPct(w.lull_m_s, 0, scaleW);
  const gustP = clampPct(w.gust_m_s, 0, scaleW);
  el("wind-range-span").style.left = `${lullP.toFixed(0)}%`;
  el("wind-range-span").style.width = `${Math.max(6, gustP - lullP).toFixed(0)}%`;
  el("wind-avg-dot").style.left = `${clampPct(w.speed_m_s, 0, scaleW).toFixed(0)}%`;
  const ldDec = u.lUnit === "lb/ft²" ? 2 : 1;
  setText("wload-min", fv(conv.l(w.load_min_1h_kg_m2), ldDec));
  setText("wload-trend-lbl", fv(conv.l(w.load_kg_m2), ldDec));
  setText("wload-max", isNum(w.load_max_1h_kg_m2) ? `${conv.l(w.load_max_1h_kg_m2).toFixed(ldDec)} ${u.lUnit}` : "—");
  const ldCeil = Math.max(4.0, (w.load_max_1h_kg_m2 || 0) * 1.25);
  const ldMinP = clampPct(w.load_min_1h_kg_m2, 0, ldCeil);
  const ldMaxP = clampPct(w.load_max_1h_kg_m2, 0, ldCeil);
  el("wload-span").style.left = `${ldMinP.toFixed(0)}%`;
  el("wload-span").style.width = `${Math.max(6, ldMaxP - ldMinP).toFixed(0)}%`;
  el("wload-now-dot").style.left = `${clampPct(w.load_kg_m2, 0, ldCeil).toFixed(0)}%`;
  if (Array.isArray(w.rose)) renderRosePetals(w.rose);

  // ---- 2. Temperature & humidity ----
  setText("env-temp", isNum(e.temp_c) ? `${conv.t(e.temp_c).toFixed(1)}°` : "—");
  setText("env-feels", `Feels like ${fv(conv.t(e.feels_like_c), 1, "°")} outside`);
  setText("env-rh", fv(e.humidity_rh, 0, "%"));
  el("rh-arc").setAttribute("stroke-dasharray", `${((e.humidity_rh || 0) / 100 * 220).toFixed(0)} 220`);
  setText("temp-min-lbl", fv(conv.t(e.temp_min_24h_c), 1, "°"));
  setText("temp-max-lbl", fv(conv.t(e.temp_max_24h_c), 1, "°"));
  const tt = isNum(e.temp_trend_c_per_h) ? e.temp_trend_c_per_h * u.tScale : null;
  setText("temp-trend-lbl", !isNum(tt) ? "—" : (tt > 0.15 ? `↗ +${tt.toFixed(1)}°/h · Warming` : (tt < -0.15 ? `↘ ${tt.toFixed(1)}°/h · Cooling` : `→ ${tt.toFixed(1)}°/h · Steady`)));
  if (isNum(e.temp_min_24h_c) && isNum(e.temp_max_24h_c) && isNum(e.temp_c)) {
    const lo = e.temp_min_24h_c - 3.5, hi = e.temp_max_24h_c + 3.5;
    const pMin = clampPct(e.temp_min_24h_c, lo, hi), pMax = clampPct(e.temp_max_24h_c, lo, hi);
    el("t24-bridge").style.left = `${pMin.toFixed(1)}%`;
    el("t24-bridge").style.width = `${Math.max(8, pMax - pMin).toFixed(1)}%`;
    el("pin-temp").style.left = `${clampPct(e.temp_c, lo, hi).toFixed(1)}%`;
  }
  setText("env-dew", fv(conv.t(e.dew_point_c), 1, "°"));
  const spread = isNum(e.temp_c) && isNum(e.dew_point_c) ? e.temp_c - e.dew_point_c : null;
  const spreadDisp = isNum(spread) ? spread * u.tScale : null;
  setText("fog-risk-lbl", !isNum(spread) ? "—" : (spread <= 2.0 ? `Fog risk (${spreadDisp.toFixed(1)}°)` : `${spreadDisp.toFixed(1)}° gap`));
  setText("env-wetbulb", fv(conv.t(e.wet_bulb_c), 1, "°"));
  setText("wetbulb-sub", !isNum(e.wet_bulb_c) ? "—" : (e.wet_bulb_c <= 0.5 ? "Snow (< 0.5°)" : (e.wet_bulb_c >= 24.0 ? "Heat limit" : "Rain phase")));
  setText("abs-hum-lbl", fv(e.abs_humidity_g_m3, 1, " g/m³"));
  setText("abs-hum-sub", !isNum(e.abs_humidity_g_m3) ? "—" : (e.abs_humidity_g_m3 >= 16.5 ? "Humid air" : (e.abs_humidity_g_m3 >= 9.0 ? "Pleasant" : "Crisp air")));
  setText("comfort-badge", e.comfort);
  el("comfort-badge").className = ["Heat Stress", "Cold Stress", "Frost Risk", "Freezing"].includes(e.comfort) ? "badge warn" : "badge ok";

  // ---- 3. Barometer ----
  const needle = (hpa) => Math.max(-88, Math.min(88, ((hpa - 1010) / 30) * 90));
  if (isNum(e.qnh_hpa)) {
    el("baro-needle").setAttribute("transform", `rotate(${needle(e.qnh_hpa).toFixed(1)} 120 110)`);
    el("baro-ghost-needle").setAttribute("transform", `rotate(${needle(e.qnh_hpa - (isNum(d3h) ? d3h : 0)).toFixed(1)} 120 110)`);
    el("baro-ghost-needle").style.display = isNum(d3h) ? "" : "none";
  }
  setText("env-qnh", fv(conv.p(e.qnh_hpa), pDec));
  setText("env-qnh-unit", u.pUnit);
  const pdLbl = u.pUnit === "inHg" ? 1 : 0;
  setText("baro-lbl-lo", `${conv.p(980).toFixed(pdLbl)} Rain`);
  setText("baro-lbl-mid", `${conv.p(1010).toFixed(pdLbl)}`);
  setText("baro-lbl-hi", `Fair ${conv.p(1040).toFixed(pdLbl)}`);
  setText("env-zambretti", e.forecast);
  setText("baro-rain-prob", `Rain Chance ${fv(e.rain_prob_pct, 0, "%")}`);
  el("baro-rain-prob-fill").style.width = `${isNum(e.rain_prob_pct) ? e.rain_prob_pct : 0}%`;
  setText("baro-front-lbl", `${e.front_type} · Wind ${e.wind_shift}`);
  setText("baro-minmax", isNum(e.qnh_min_24h_hpa) ? `24h: ${conv.p(e.qnh_min_24h_hpa).toFixed(pDec)}–${conv.p(e.qnh_max_24h_hpa).toFixed(pDec)} ${u.pUnit}` : "24h: —");
  setText("baro-outlook-lbl", isNum(e.synoptic_3h_delta_hpa)
    ? `3h: ${e.synoptic_3h_delta_hpa >= 0 ? "+" : ""}${conv.p(e.synoptic_3h_delta_hpa).toFixed(u.pUnit === "inHg" ? 3 : 1)} ${u.pUnit} weather` + (isNum(e.solar_tide_hpa) ? ` (tide ${e.solar_tide_hpa >= 0 ? "+" : ""}${conv.p(e.solar_tide_hpa).toFixed(u.pUnit === "inHg" ? 3 : 1)} removed)` : "")
    : "3h tendency available after 3 h of data");
  const rate1h = isNum(e.synoptic_3h_delta_hpa) ? conv.p(e.synoptic_3h_delta_hpa / 3.0) : null;
  setText("baro-trend-badge", isNum(rate1h) ? `Change: ${rate1h >= 0 ? "+" : ""}${rate1h.toFixed(u.pUnit === "inHg" ? 3 : 1)} ${u.pUnit}/h` : "Change: —");

  // ---- 4. Precipitation ----
  setText("rain-state", `This Shower: ${conv.r(r.event_mm).toFixed(rDec)} ${u.rUnit}`);
  el("rain-state").className = r.raining ? "badge info" : "badge ok";
  setText("rain-rate", r.sensor_ok ? conv.r(r.rate_mm_h).toFixed(rDec) : "—");
  setText("rain-rate-unit", `${u.rUnit}/h · ${r.state}`);
  setText("rain-chart-title", `Precipitation Rate (${u.rUnit}/h)`);
  setText("rain-daily", `${conv.r(r.today_mm).toFixed(rDec)} ${u.rUnit}`);
  el("rain-water").style.height = `${Math.max(6, clampPct(r.today_mm, 0, 35)).toFixed(0)}%`;
  setText("trend-rain-1h", `${conv.r(r.last_hour_mm).toFixed(rDec)} ${u.rUnit}`);
  setText("trend-rain-day", `${conv.r(r.today_mm).toFixed(rDec)} ${u.rUnit}`);
  setText("trend-rain-month", isNum(rain31d) ? `${conv.r(rain31d).toFixed(rDec)} ${u.rUnit}` : "—");
  const hail = r.hail_hits > 0 ? r.hail_diam_mm : 0;
  setText("rain-hail", r.hail_hits > 0 ? `${r.hail_hits} hits · Max Ø ${hail.toFixed(1)} mm` : "0 hits · Max Ø 0.0 mm");
  document.querySelectorAll("#hail-scale .hs-item").forEach((item) => {
    const mm = parseFloat(item.dataset.mm);
    item.className = hail > 0 && Math.abs(hail - mm) <= 3.5 ? "hs-item active" : "hs-item";
  });

  // ---- 5. Solar & UV ----
  const night = Boolean(a.is_night);
  setText("daylight-badge", isNum(s.burn_time_min) ? `Burn ~${s.burn_time_min.toFixed(0)} min` : "No Burn Risk");
  el("daylight-badge").className = isNum(s.uv_index) && s.uv_index >= 6 ? "badge warn" : "badge ok";
  if (night && isNum(s.lux)) {
    const mlx = s.lux * 1000.0;
    setText("env-solar", mlx < 10 ? mlx.toFixed(2) : mlx.toFixed(0));
    setText("env-solar-unit", "mlx (Night)");
    setText("env-lux", `Night Illuminance (${s.lux.toFixed(4)} lx)`);
  } else {
    setText("env-solar", fv(s.irradiance_w_m2, 0));
    setText("env-solar-unit", "W/m²");
    setText("env-lux", isNum(s.lux) ? `Brightness: ${Math.round(s.lux).toLocaleString()} lx` : "Brightness: —");
  }
  const uvi = s.uv_index;
  const uvCat = !isNum(uvi) ? "—" : (uvi >= 11 ? "Extreme" : (uvi >= 8 ? "Very High" : (uvi >= 6 ? "High" : (uvi >= 3 ? "Moderate" : "Low"))));
  el("uv-left-lbl").innerHTML = `UV Index <b class="accent">${fv(uvi, 1)} · ${uvCat}</b>`;
  setText("uv-sub-row", `UVA ${fv(s.uva_w_m2, 1)} · UVB ${fv(s.uvb_w_m2, 1, " W/m²")}`);
  el("uv-dot").style.left = `${clampPct(uvi, 0, 11.5).toFixed(0)}%`;
  const uvW = (s.uva_w_m2 || 0) + (s.uvb_w_m2 || 0), visW = s.visible_w_m2 || 0, nirW = s.nir_w_m2 || 0;
  const sumW = Math.max(1.0, uvW + visW + nirW);
  setText("sp-uv", uvW.toFixed(0));
  setText("sp-vis", visW.toFixed(0));
  setText("sp-nir", `${nirW.toFixed(0)} W/m²`);
  el("bar-sp-uv").style.width = `${Math.max(uvW > 0 ? 5 : 0, (uvW / sumW) * 100).toFixed(0)}%`;
  el("bar-sp-vis").style.width = `${((visW / sumW) * 100).toFixed(0)}%`;
  el("bar-sp-nir").style.width = `${((nirW / sumW) * 100).toFixed(0)}%`;

  // ---- 6. Sky, clouds & moon ----
  const cc = s.cloud_cover_pct;
  setText("cloud-cover-lbl", fv(cc, 0, "%"));
  const ccDesc = !isNum(cc) ? (night ? "No estimate at night" : "No estimate (low sun)")
    : (cc >= 80 ? (r.raining ? "Heavy Wet Cloud" : "Overcast") : (cc >= 50 ? "Broken Clouds" : (cc >= 20 ? "Scattered" : "Clear Sky")));
  setText("sky-cond-big", isNum(cc) ? `Clouds · ${ccDesc}` : ccDesc);
  setText("sky-base-badge", isNum(e.cloud_base_m) ? `Cloud Base: ${Math.round(conv.h(e.cloud_base_m)).toLocaleString()} ${u.hUnit}` : "Cloud Base: —");
  setText("sky-moon-sub", isNum(a.moon_illum_pct) ? `Moon ${a.moon_illum_pct.toFixed(0)}% Illuminated · ${a.moon_phase}` : "Moon — (set the station location)");
  setText("sun-window", `${hhmm(a.sunrise_min)}–${hhmm(a.sunset_min)}`);
  setText("moon-window", `${hhmm(a.moonrise_min)}–${hhmm(a.moonset_min)} · ${fv(a.moon_illum_pct, 0, "%")}`);
  const span = (rise, set, node) => {
    if (!isNum(rise) || !isNum(set)) { node.style.display = "none"; return; }
    node.style.display = "";
    const l = rise / 1440 * 100, rr = set / 1440 * 100;
    node.style.left = `${(set >= rise ? l : 0).toFixed(1)}%`;
    node.style.width = `${(set >= rise ? rr - l : rr).toFixed(1)}%`;
  };
  span(a.sunrise_min, a.sunset_min, el("sky24-sun-span"));
  span(a.moonrise_min, a.moonset_min, el("sky24-moon-span"));
  const nowMin = isNum(d.unix_s) ? (((d.unix_s + d.utc_offset_s) % 86400) / 60) : null;
  const nowPct = isNum(nowMin) ? `${(nowMin / 1440 * 100).toFixed(1)}%` : "50%";
  el("sky24-sun-dot").style.left = nowPct;
  el("sky24-moon-dot").style.left = nowPct;
  el("sky24-sun-dot").style.opacity = isNum(a.sun_alt_deg) && a.sun_alt_deg > 0 ? "1" : "0.25";
  el("sky24-moon-dot").style.opacity = isNum(a.moon_alt_deg) && a.moon_alt_deg > 0 ? "1" : "0.25";
  const sg = el("stargazing-box");
  if (night && isNum(s.sqm)) {
    sg.style.display = "block";
    setText("sky-bortle-val", `Bortle ${s.bortle} · ${s.bortle <= 3 ? "Milky Way" : (s.bortle <= 6 ? "Night Sky" : "Bright Sky")}`);
    setText("sky-sqm-val", `SQM ${s.sqm.toFixed(1)} mag/arcsec² (est.)`);
    el("bortle-dot").style.left = `${clampPct(s.bortle, 1, 9).toFixed(0)}%`;
  } else {
    sg.style.display = "none";
  }

  // ---- 7. Air quality ----
  const aqi = q.aqi;
  setText("aq-dom-badge", `Main: ${q.dominant}`);
  el("aq-dom-badge").className = !isNum(aqi) || aqi <= 50 ? "badge ok" : (aqi <= 100 ? "badge warn" : "badge danger");
  setText("aq-aqi-big", fv(aqi, 0));
  setText("aq-level-lbl", q.level.toUpperCase());
  const aqiArc = el("aqi-arc");
  aqiArc.setAttribute("stroke-dasharray", `${Math.min(239, ((aqi || 0) / 200) * 239).toFixed(0)} 239`);
  aqiArc.setAttribute("class", !isNum(aqi) || aqi <= 50 ? "ring-fg-ok" : "ring-fg-cyan");
  const bar = (valId, barId, v, max, limit, dec = 1, suffix = "") => {
    setText(valId, fv(v, dec, suffix));
    el(barId).style.width = `${clampPct(v, 0, max).toFixed(0)}%`;
    el(barId).className = `b-fill ${!isNum(v) || v <= limit ? "ok" : "warn"}`;
  };
  bar("aq-pm1", "b-pm1", q.pm1_0, 25, 10);
  bar("aq-pm25", "b-pm25", q.pm2_5, 35, 15);
  bar("aq-pm10", "b-pm10", q.pm10, 90, 45);
  bar("aq-bio", "b-bio", q.coarse, 45, 20);
  setText("aq-co2", fv(q.co2_ppm, 0, " ppm"));
  el("b-co2").style.width = `${clampPct(q.co2_ppm, 380, 1600).toFixed(0)}%`;
  el("b-co2").className = `b-fill ${!isNum(q.co2_ppm) || q.co2_ppm <= 1000 ? "cyan" : "warn"}`;
  bar("aq-voc", "b-voc", q.voc_index, 300, 150, 0, " idx");
  bar("aq-nox", "b-nox", q.nox_index, 80, 20, 0, " idx");

  renderSparkRain();
  renderLightningTimeline(d);
  renderWaveAndSeismic(d);

  renderHealth(d);
}


// ---------------------------------------------------------------------------------------------
// Station health + data quality (computed by the firmware: src/quality, "health" / "quality" in /api/state)
// ---------------------------------------------------------------------------------------------
const QC_LABELS = {
  temp_c: "Temperature", rh_pct: "Humidity", pressure_hpa: "Pressure", wind_speed: "Wind speed", wind_dir: "Wind direction",
  rain_rate: "Rain", irradiance: "Sunlight", uv_index: "UV index", pm2_5: "PM2.5", co2_ppm: "CO₂",
};
const QC_CARDS = {   // Now-tab card (data-inspect) -> its quality-checked measurements
  temp: ["temp_c", "rh_pct"], baro: ["pressure_hpa"], wind: ["wind_speed", "wind_dir"], rain: ["rain_rate"],
  solar: ["irradiance", "uv_index"], sky: ["irradiance"], air: ["pm2_5", "co2_ppm"], lightning: [], seismic: [],
};
const QC_RANK = { good: 0, missing: 1, suspect: 2, fail: 3 };
// Live reading per health entry (unit-aware formatting only; the status and the reason come from the firmware)
const HEALTH_VALUES = {
  supply: (d) => fv(d.heater.vin_v, 1, " V"),
  rail_5v: (d) => fv(d.heater.rail_logic_v, 2, " V"),
  rail_heat: (d) => fv(d.heater.rail_heat_v, 2, " V"),
  wind: (d) => (isNum(d.wind.speed_m_s) ? `${fv(conv.w(d.wind.speed_m_s), 1)} ${activeUnits().wUnit} from ${fv(d.wind.dir_deg, 0, "°")} · sound ${fv(d.wind.sound_m_s, 1, " m/s")}` : ""),
  rain: (d) => (d.rain.sensor_ok ? `${d.rain.raining ? `${fv(conv.r(d.rain.rate_mm_h), 1)} ${activeUnits().rUnit}/h` : "dry"} · today ${fv(conv.r(d.rain.today_mm), 1)} ${activeUnits().rUnit}` : ""),
  thermo: (d) => (isNum(d.environment.temp_c) ? `${fv(conv.t(d.environment.temp_c), 1)}${activeUnits().tUnit} · ${fv(d.environment.humidity_rh, 0, " % RH")}` : ""),
  baro: (d) => (isNum(d.environment.qnh_hpa) ? `${fv(conv.p(d.environment.qnh_hpa), activeUnits().pDecFine)} ${activeUnits().pUnit} sea level` : ""),
  co2: (d) => (isNum(d.air_quality.co2_ppm) ? fv(d.air_quality.co2_ppm, 0, " ppm") : ""),
  voc: (d) => (isNum(d.air_quality.voc_index) ? `VOC ${fv(d.air_quality.voc_index, 0)} · NOx ${fv(d.air_quality.nox_index, 0)}` : ""),
  pm: (d) => (isNum(d.air_quality.pm2_5) ? `PM2.5 ${fv(d.air_quality.pm2_5, 1)} · PM10 ${fv(d.air_quality.pm10, 1, " µg/m³")}` : ""),
  imu: (d) => (isNum(d.wind.tilt_deg) ? `${fv(d.wind.tilt_deg, 1, "°")} tilt` : ""),
  compass: (d) => (isNum(d.wind.heading_deg) ? `N mark → ${fv(d.wind.heading_deg, 0, "°")} (${degToCardinal(d.wind.heading_deg)})` : ""),
  optics: (d) => {
    const s = d.solar;
    const lux = isNum(s.lux) ? (s.lux >= 1000 ? `${(s.lux / 1000).toFixed(1)} klx` : `${s.lux.toFixed(s.lux < 10 ? 2 : 0)} lx`) : "—";
    const behind = isNum(s.lux_behind_dome) ? ` · ${s.lux_behind_dome >= 1000 ? `${(s.lux_behind_dome / 1000).toFixed(1)} klx` : `${Math.round(s.lux_behind_dome)} lx`} behind the dome` : "";
    return `${lux} · UV ${fv(s.uv_index, 1)}${behind}`;
  },
  reflector_heater: (d) => (isNum(d.heater.reflector_c) ? `${fv(conv.t(d.heater.reflector_c), 1)}${activeUnits().tUnit} · ${fv(d.heater.reflector_w, 1, " W")}` : ""),
  probe_heater: (d) => (isNum(d.heater.probe_c) ? `${fv(conv.t(d.heater.probe_c), 1)}${activeUnits().tUnit} · ${d.heater.probe_on ? "heating" : "off"}` : ""),
  wifi: (d) => (d.wifi && d.wifi.connected ? `${d.wifi.rssi_dbm} dBm` : ""),
  lightning: (d) => {
    const l = d.lightning;
    const last = isNum(l.distance_km) ? ` · last ${fv(conv.d(l.distance_km), 0)} ${activeUnits().dUnit}` : "";
    const dist = isNum(l.disturbers_10min) ? ` · ${l.disturbers_10min} disturbers / 10 min` : "";
    return `${l.strikes_today} strikes today${last} · antenna ${fv(l.antenna_khz, 1, " kHz")}${dist}`;
  },
  seismic: (d) => (isNum(d.seismic.ppv_mm_s) ? `PPV ${fv(d.seismic.ppv_mm_s, 2, " mm/s")}${d.seismic.source && d.seismic.source !== "—" ? ` · ${d.seismic.source}` : ""}` : ""),
};

function qcRows(d, kind) {
  const q = d.quality || {};
  return (QC_CARDS[kind] || []).filter(k => q[k]).map(k => [`Data quality: ${QC_LABELS[k]}`,
    q[k].flag === "good" ? "good" : `${q[k].flag}${q[k].reason ? ` · ${q[k].reason}` : ""}`]);
}

function renderHealth(d) {
  const list = el("health-list");
  if (!list || !Array.isArray(d.health)) return;
  const sum = d.health_summary || "off";
  const badge = el("health-summary");
  badge.textContent = { ok: "all ok", warn: "check", fail: "fault", off: "—" }[sum] || sum;
  badge.className = `badge ${{ ok: "ok", warn: "warn", fail: "danger" }[sum] || "info"}`;
  list.innerHTML = d.health.map((h) => {
    let value = "";
    try { value = HEALTH_VALUES[h.id] ? HEALTH_VALUES[h.id](d) : ""; } catch (_) { value = ""; }
    const label = h.id === "rail_heat" ? "Heater power rail" : h.label;
    // secondary: what it is; primary: the reading (or the problem when there is no reading)
    const primary = value || h.detail || "—";
    const note = value ? h.detail : "";
    return `<div class="health-item ${h.status}"><span class="health-dot"></span><span class="health-label">${label}</span>` +
      `<span class="health-value">${primary}</span>` + (note ? `<span class="health-detail">${note}</span>` : "") + "</div>";
  }).join("");
  const q = d.quality || {};
  // Now-tab cards: a badge when one of their measurements is suspect / failed
  document.querySelectorAll(".card.clickable[data-inspect]").forEach((card) => {
    const keys = QC_CARDS[card.dataset.inspect] || [];
    const worst = keys.map(k => (q[k] ? q[k].flag : "missing")).reduce((a, b) => (QC_RANK[b] > QC_RANK[a] ? b : a), "good");
    let b = card.querySelector(".qc-badge");
    if (worst !== "suspect" && worst !== "fail") {
      if (b) b.remove();
      return;
    }
    if (!b) {
      b = document.createElement("span");
      b.className = "badge qc-badge";
      const header = card.querySelector(".card-header");
      if (header) header.appendChild(b);
    }
    b.className = `badge qc-badge ${worst === "fail" ? "danger" : "warn"}`;
    b.textContent = worst === "fail" ? "Sensor fault" : "Check data";
  });
}

// ---------------------------------------------------------------------------------------------
// Setup tab
// ---------------------------------------------------------------------------------------------
// Browser time zone -> POSIX TZ for the station (EU / US DST rules, otherwise fixed offset).
function browserPosixTz() {
  const year = new Date().getFullYear();
  const jan = -new Date(year, 0, 1).getTimezoneOffset();   // minutes east of UTC
  const jul = -new Date(year, 6, 1).getTimezoneOffset();
  const std = Math.min(jan, jul), dst = Math.max(jan, jul);
  const fmt = (m) => {
    const sign = m > 0 ? "-" : "+";  // POSIX: positive = west of UTC
    const a = Math.abs(m);
    return `${sign}${Math.floor(a / 60)}${a % 60 ? ":" + String(a % 60).padStart(2, "0") : ""}`;
  };
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
  if (std === dst) return `STD${fmt(std)}`;
  if (zone.startsWith("Europe/")) {
    const startH = 1 + std / 60, endH = 1 + dst / 60;  // EU: switch at 01:00 UTC
    return `STD${fmt(std)}DST,M3.5.0/${startH},M10.5.0/${endH}`;
  }
  if (zone.startsWith("America/")) return `STD${fmt(std)}DST,M3.2.0,M11.1.0`;
  return `STD${fmt(std)}DST`;
}

function loadConfig() {
  return fetch("/api/config").then(r => r.json()).then(c => {
    stationCfg = c;
    // development simulator only (a station never reports "simulated"): scenario picker built from its list
    const sc = el("scenario-select");
    sc.hidden = !c.simulated;
    if (c.simulated && Array.isArray(c.scenarios)) {
      sc.innerHTML = c.scenarios.map((s) => `<option value="${s.id}">${s.label}</option>`).join("");
      if (c.scenario) sc.value = c.scenario;
    }
    const set = (id, v) => { if (el(id) && v !== undefined && v !== null) el(id).value = v; };
    set("cfg-lat", c.location_set ? c.latitude : "");
    set("cfg-lon", c.location_set ? c.longitude : "");
    set("cfg-alt", c.altitude_m);
    set("cfg-tz", c.tz || browserPosixTz());
    set("cfg-decl", c.declination_deg);
    set("cfg-dt-ns", c.dt_ns_offset_us);
    set("cfg-dt-ew", c.dt_ew_offset_us);
    set("cfg-us-delay", c.us_delay_us);
    set("cfg-pcoef", c.pressure_wind_coef);
    set("cfg-rain-gain", c.rain_gain);
    set("cfg-rain-scale", c.rain_impact_scale);
    set("cfg-wind-gain", c.wind_speed_gain);
    set("cfg-rs485-addr", isNum(c.rs485_address) ? c.rs485_address : (c.rs485 ? c.rs485.address : null));
    set("cfg-optics-tr", c.optics_transmission);
    set("cfg-tuncap", c.as3935_tun_cap);
    set("cfg-heading-mode", c.heading_mode);
    set("cfg-heading-fixed", c.heading_fixed_deg);
    set("cfg-heading-off", c.heading_offset_deg);
    set("cfg-t-off", c.temp_offset_c);
    set("cfg-rh-off", c.rh_offset_pct);
    if (el("cfg-as3935-indoor")) el("cfg-as3935-indoor").checked = !!c.as3935_indoor;
    set("cfg-ssid", c.wifi_ssid);
    // broker URI -> host / port fields ("mqtt://host:port", or a bare host)
    const uri = c.mqtt_uri || "";
    const um = /^(?:(mqtts?):\/\/)?([^:/]+)(?::(\d+))?/.exec(uri);
    set("cfg-mqtt-host", um ? (um[1] === "mqtts" ? `mqtts://${um[2]}` : um[2]) : "");
    set("cfg-mqtt-port", um && um[3] ? um[3] : "");
    set("cfg-mqtt-user", c.mqtt_user);
    if (el("cfg-mqtt-pass")) el("cfg-mqtt-pass").placeholder = c.mqtt_pass_set ? "unchanged" : "not set";
    set("cfg-mqtt-topic", c.mqtt_topic);
    if (el("cfg-mqtt-topic") && c.mqtt && c.mqtt.node_id) el("cfg-mqtt-topic").placeholder = `aeromet/${c.mqtt.node_id}`;
    set("cfg-mqtt-int", c.mqtt_interval_s);
    set("cfg-ha", c.ha_prefix);
    if (el("cfg-ha-disc")) el("cfg-ha-disc").checked = c.ha_discovery !== false;
    setText("loc-status", c.location_set ? `${(+c.latitude).toFixed(4)}, ${(+c.longitude).toFixed(4)}` : "Not set");
    renderSetupStatus(c);
  }).catch(logErr);
}

function setRsHighlight(key) {
  rsHiField = rsHiField === key ? null : key;
  document.querySelectorAll("[data-rsf]").forEach((node) => {
    node.classList.toggle("hi", node.dataset.rsf === rsHiField);
  });
}
for (const id of ["rs485-frame", "rs485-decode"]) {
  const node = el(id);
  if (node) node.addEventListener("click", (ev) => {
    const t = ev.target.closest("[data-rsf]");
    if (t) setRsHighlight(t.dataset.rsf);
  });
}

function loadSetupStatus() {
  return fetch("/api/config").then(r => r.json()).then((c) => { stationCfg = c; renderSetupStatus(c); }).catch(logErr);
}

// Setup tab status: Wi-Fi, MQTT, RS-485 bus activity + the current frame decoded with the firmware's field list
function renderSetupStatus(c) {
  const wf = lastState && lastState.wifi;
  setText("net-status", wf ? (wf.connected ? `${wf.ip} · ${wf.rssi_dbm} dBm` : (wf.ap_mode ? "setup AP 192.168.4.1" : "offline")) : "—");
  const kv = (rows) => rows.map(([k, v]) => `<div class="m-kv"><span class="sub-lbl">${k}</span><b>${v}</b></div>`).join("");
  const mq = c.mqtt || {};
  const ms = el("mqtt-status");
  if (ms) {
    ms.textContent = !mq.configured ? "off" : (mq.connected ? "connected" : "not connected");
    ms.className = `badge ${!mq.configured ? "info" : (mq.connected ? "ok" : "warn")}`;
  }
  setText("mqtt-note", mq.configured && mq.state_topic
    ? `State JSON goes to ${mq.state_topic} every ${c.mqtt_interval_s || 10} s.${c.ha_discovery !== false ? ` Home Assistant finds the sensors under ${c.ha_prefix || "homeassistant"}/sensor/aeromet_${mq.node_id || ""}_…` : ""} Changes apply after a reboot.`
    : "Enter a broker to publish to Home Assistant or any MQTT client. Changes apply after a reboot.");
  const rs = c.rs485;
  if (rs && el("rs485-stats")) {
    const age = rs.last_cmd_age_s;
    const st = el("rs485-status");
    st.textContent = isNum(age) ? (age < 120 ? `active · ${age} s ago` : `idle · last ${Math.round(age / 60)} min ago`) : "no requests yet";
    st.className = `badge ${isNum(age) && age < 120 ? "ok" : "info"}`;
    el("rs485-stats").innerHTML = kv([
      ["Requests", `STATE? ${rs.states} · PING ${rs.pings} · RESET_RAIN ${rs.resets} · HEAT_CHECK ${rs.heat_checks}`],
      ["Replies sent / lines ignored", `${rs.replies} / ${rs.ignored} (other address or unknown)`],
      ["Last command", rs.last_cmd ? `${rs.last_cmd}${isNum(age) ? ` · ${age} s ago` : ""}` : "—"],
      ["Line settings", `${rs.baud} baud 8N1 · address ${rs.address}`],
    ]);
    const frame = (rs.frame || "").trim();
    const fm = /^(\$AM\d*),(.+)\*([0-9A-F]{4})$/.exec(frame);
    const vals = fm ? fm[2].split(",") : [];
    const fields = rs.fields || [];
    if (fm) {
      el("rs485-frame").innerHTML = `<span class="rs-dim">${fm[1]}</span>` +
        vals.map((v, i) => {
          const f = fields[i];
          const tip = f ? `#${i + 1} ${f.label}: ${v ? `${v} ${f.unit}` : "—"}` : `#${i + 1}`;
          return `<span class="rs-dim">,</span><span class="rs-tok${rsHiField === String(i) ? " hi" : ""}" data-rsf="${i}" title="${tip}">${v}</span>`;
        }).join("") +
        `<span class="rs-dim">*</span><span class="rs-tok${rsHiField === "crc" ? " hi" : ""}" data-rsf="crc" title="Checksum (CRC-16/MODBUS)">${fm[3]}</span>`;
    } else {
      el("rs485-frame").textContent = frame || "—";
    }
    el("rs485-decode").innerHTML = fields.map((f, i) => `<div class="rs-field${rsHiField === String(i) ? " hi" : ""}" data-rsf="${i}"><span><i>${i + 1}</i>${f.label}</span>` +
      `<b>${vals[i] ? `${vals[i]} ${f.unit}` : "—"}</b></div>`).join("") +
      (fm ? `<div class="rs-field${rsHiField === "crc" ? " hi" : ""}" data-rsf="crc"><span><i>*</i>Checksum (CRC-16/MODBUS)</span><b>${fm[3]}</b></div>` : "");
  }
  const cr = c.crown;
  const ota = c.ota;
  if (el("fw-info")) {
    el("fw-info").innerHTML = kv([
      ["Station firmware", ota ? `${ota.version} · slot ${ota.running}` : (lastState ? lastState.fw : "—")],
      ["Crown firmware (built in)", cr ? `${cr.embedded_fw}${cr.present ? "" : " · crown not detected"}` : "—"],
      ["Crown install at last start", cr && cr.auto_update ? (cr.auto_update === "not needed" ? "up to date" : cr.auto_update) : "—"],
    ]);
  }
  if (el("maint-info")) {
    el("maint-info").innerHTML = kv([
      ["Crown", cr ? (cr.present ? "connected" : "not detected") : "—"],
      ["Station id", mq.node_id || "—"],
      ["Uptime", lastState && isNum(lastState.uptime_s) ? `${Math.floor(lastState.uptime_s / 86400)} d ${Math.floor((lastState.uptime_s % 86400) / 3600)} h` : "—"],
    ]);
  }
}

// Firmware upload with progress (XHR: fetch has no upload progress)
function uploadFirmware(url, fileInputId, onDone) {
  const f = el(fileInputId).files && el(fileInputId).files[0];
  if (!f) { setText("fw-status", "choose a .bin file"); return; }
  if (!confirm(`Upload ${f.name} (${(f.size / 1024).toFixed(0)} KB)? Keep the power on until it finishes.`)) return;
  const bar = el("fw-progress"), fg = el("fw-progress-fg");
  bar.classList.add("on");
  fg.style.width = "0%";
  setText("fw-status", "uploading…");
  const xhr = new XMLHttpRequest();
  xhr.open("POST", url);
  xhr.upload.onprogress = (ev) => {
    if (ev.lengthComputable) {
      fg.style.width = `${((100 * ev.loaded) / ev.total).toFixed(0)}%`;
      setText("fw-status", ev.loaded < ev.total ? `uploading ${((100 * ev.loaded) / ev.total).toFixed(0)} %` : "installing…");
    }
  };
  xhr.onload = () => {
    let res = {};
    try { res = JSON.parse(xhr.responseText); } catch (_) { res = { ok: false, error: `HTTP ${xhr.status}` }; }
    onDone(res);
  };
  xhr.onerror = () => onDone({ ok: false, error: "connection lost" });
  xhr.send(f);
}

el("btn-fw-station").addEventListener("click", () => uploadFirmware("/api/firmware", "fw-station-file", (res) => {
  if (res.ok) {
    setText("fw-status", "installed: restarting…");
    setTimeout(() => location.reload(), 35000);   // the page comes back with the new firmware
  } else {
    setText("fw-status", `failed: ${res.error || "unknown error"}`);
  }
}));
// file picker: click or drag & drop onto the drop zone
function setFirmwareFile(file) {
  const ok = !!file && /\.bin$/i.test(file.name);
  el("fw-drop").classList.toggle("has-file", ok);
  el("btn-fw-station").disabled = !ok;
  el("fw-file-name").innerHTML = file ? (ok ? `<b>${file.name}</b> · ${(file.size / 1024).toFixed(0)} KB` : `${file.name}: not a .bin file`)
    : "Choose <b>firmware.bin</b> or drop it here";
}
el("fw-station-file").addEventListener("change", () => setFirmwareFile(el("fw-station-file").files[0]));
el("fw-drop").addEventListener("dragover", (ev) => { ev.preventDefault(); el("fw-drop").classList.add("drag"); });
el("fw-drop").addEventListener("dragleave", () => el("fw-drop").classList.remove("drag"));
el("fw-drop").addEventListener("drop", (ev) => {
  ev.preventDefault();
  el("fw-drop").classList.remove("drag");
  if (ev.dataTransfer && ev.dataTransfer.files.length) {
    el("fw-station-file").files = ev.dataTransfer.files;
    setFirmwareFile(ev.dataTransfer.files[0]);
  }
});

function rebootPrompt(res, statusId) {
  if (res && res.reboot_required) {
    setText(statusId, "saved: reboot to apply");
    if (confirm("Saved. Reboot the station now to apply it?")) postJson("/api/action", { action: "reboot" }).catch(logErr);
  } else {
    setText(statusId, "saved ✓");
  }
}

el("btn-geolocate").addEventListener("click", () => {
  if (!navigator.geolocation) {
    setText("geo-status", "This browser has no location service: enter latitude / longitude manually.");
    return;
  }
  setText("geo-status", "Asking the browser for this device's location…");
  navigator.geolocation.getCurrentPosition((pos) => {
    el("cfg-lat").value = pos.coords.latitude.toFixed(4);
    el("cfg-lon").value = pos.coords.longitude.toFixed(4);
    if (isNum(pos.coords.altitude)) el("cfg-alt").value = pos.coords.altitude.toFixed(0);
    el("cfg-tz").value = browserPosixTz();
    setText("geo-status", `Location found (±${pos.coords.accuracy.toFixed(0)} m). Check the elevation, then save.`);
  }, (err) => {
    setText("geo-status", `Location unavailable (${err.message}). Browsers allow it only over HTTPS or localhost: enter it manually.`);
  }, { enableHighAccuracy: true, timeout: 15000 });
});

el("btn-save-loc").addEventListener("click", () => {
  const lat = parseFloat(el("cfg-lat").value), lon = parseFloat(el("cfg-lon").value);
  if (!isNum(lat) || !isNum(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
    setText("geo-status", "Enter a valid latitude (-90…90) and longitude (-180…180).");
    return;
  }
  postJson("/api/config", { latitude: lat, longitude: lon, altitude_m: parseFloat(el("cfg-alt").value) || 0, tz: el("cfg-tz").value || browserPosixTz() })
    .then(() => { setText("geo-status", "Location saved ✓"); loadConfig(); })
    .catch(() => setText("geo-status", "Saving failed"));
});

el("btn-save-wifi").addEventListener("click", () => {
  const ssid = el("cfg-ssid").value.trim(), pass = el("cfg-pass").value;
  if (!ssid) { setText("net-status", "enter the network name"); return; }
  const body = { wifi_ssid: ssid };
  // password: send a typed one; a new network without one is taken as open; otherwise keep the stored one
  if (pass || !stationCfg || ssid !== stationCfg.wifi_ssid) body.wifi_pass = pass;
  postJson("/api/config", body).then((res) => rebootPrompt(res, "net-status")).catch(logErr);
});

el("btn-save-mqtt").addEventListener("click", () => {
  const host = el("cfg-mqtt-host").value.trim(), port = parseInt(el("cfg-mqtt-port").value, 10);
  const uri = !host ? "" : (host.includes("://") ? `${host}${isNum(port) ? `:${port}` : ""}` : `mqtt://${host}:${isNum(port) ? port : 1883}`);
  const body = {
    mqtt_uri: uri, mqtt_user: el("cfg-mqtt-user").value.trim(), mqtt_topic: el("cfg-mqtt-topic").value.trim(),
    ha_prefix: el("cfg-ha").value.trim() || "homeassistant", ha_discovery: el("cfg-ha-disc").checked,
    mqtt_interval_s: parseInt(el("cfg-mqtt-int").value, 10) || 10,
  };
  if (el("cfg-mqtt-pass").value) body.mqtt_pass = el("cfg-mqtt-pass").value;
  postJson("/api/config", body).then((res) => rebootPrompt(res, "mqtt-status")).catch(logErr);
});

el("btn-save-rs485").addEventListener("click", () => {
  const a = parseInt(el("cfg-rs485-addr").value, 10);
  if (!isNum(a) || a < 0 || a > 247) { setText("rs485-status", "address 0…247"); return; }
  postJson("/api/config", { rs485_address: a }).then(() => { setText("rs485-status", "saved ✓"); loadSetupStatus(); }).catch(logErr);
});

el("btn-save-cfg").addEventListener("click", () => {
  const num = (id) => parseFloat(el(id).value);
  postJson("/api/config", {
    declination_deg: num("cfg-decl"), dt_ns_offset_us: num("cfg-dt-ns"), dt_ew_offset_us: num("cfg-dt-ew"),
    us_delay_us: num("cfg-us-delay"), pressure_wind_coef: num("cfg-pcoef"), rain_gain: num("cfg-rain-gain"),
    as3935_tun_cap: parseInt(el("cfg-tuncap").value, 10),
    rain_impact_scale: num("cfg-rain-scale"), wind_speed_gain: num("cfg-wind-gain"), as3935_indoor: el("cfg-as3935-indoor").checked,
    optics_transmission: num("cfg-optics-tr"),
    heading_mode: parseInt(el("cfg-heading-mode").value, 10) || 0, heading_fixed_deg: num("cfg-heading-fixed"),
    heading_offset_deg: num("cfg-heading-off"), temp_offset_c: num("cfg-t-off"), rh_offset_pct: num("cfg-rh-off"),
  }).then(() => setText("cfg-save-status", "Saved ✓")).catch(logErr);
});

el("btn-reset-compass").addEventListener("click", () => {
  if (!confirm("Forget the compass-spin fit (magnetometer offsets and scales)?")) return;
  postJson("/api/config", { reset_compass: true }).then(() => setText("cfg-save-status", "Compass fit reset ✓")).catch(logErr);
});

// ---------------------------------------------------------------------------------------------
// Calibrate tab: guided home procedures. The station runs each measurement and computes every result
// (src/calibration, /api/calibration); the page collects the inputs, starts / finishes / applies and displays.
// ---------------------------------------------------------------------------------------------
const CAL_LIVE = {
  coverage_bins: ["Directions covered", 0, " / 12"], field_ut: ["Horizontal field", 1, " µT"],
  bearing_deg: ["N-mark bearing", 1, "°"], compass_deg: ["Compass reads", 1, "°"],
  station_raw_m_s: ["Station speed (before gain)", 2, " m/s"], seconds: ["Seconds of data", 0, " s"],
  impacts: ["Impacts", 0, ""], median_mv: ["Median impact", 0, " mV"], expected_mv: ["Expected per drop", 0, " mV"],
  station_mm: ["Station rain so far", 2, " mm"], station_hpa: ["Station pressure", 2, " hPa"],
  elevation_m: ["Implied elevation", 1, " m"], lux_behind_cover: ["Light behind the dome", 0, " lx"],
  expected_lux: ["Clear-sky light (model)", 0, " lx"], sun_alt_deg: ["Sun height", 1, "°"],
  variation_pct: ["Light varies", 1, " %"], guvb_counts: ["UV-B sensor (counts or nA)", 2, ""],
  ltr_uvi_behind_cover: ["LTR-390 UVI behind dome", 2, ""], rh_pct: ["RH (last minute)", 2, " %"],
  expected_pct: ["Salt equilibrium", 2, " %"], temp_c: ["Temperature (last minute)", 2, " °C"],
  co2_ppm: ["CO₂ mean", 0, " ppm"], co2_std_ppm: ["CO₂ spread", 0, " ppm"],
};
const CAL_SUGGEST = {
  mag_offset_x: ["Magnetometer offset X", 2, " µT"], mag_offset_y: ["Magnetometer offset Y", 2, " µT"],
  mag_scale_x: ["Magnetometer scale X", 4, ""], mag_scale_y: ["Magnetometer scale Y", 4, ""],
  heading_mode: ["Heading source (0 compass, 1 fixed)", 0, ""], heading_fixed_deg: ["Fixed heading", 1, "°"],
  heading_offset_deg: ["Compass correction", 1, "°"], wind_speed_gain: ["Wind speed gain", 4, ""],
  rain_impact_scale: ["Rain impact scale", 3, ""], rain_gain: ["Rain gain", 3, ""], altitude_m: ["Elevation", 1, " m"],
  optics_transmission: ["Dome transmission", 4, ""], guvb_counts_per_uvi: ["UV-B sensor per UVI", 3, ""],
  rh_offset_pct: ["Humidity offset", 2, " %"], temp_offset_c: ["Temperature offset", 2, " °C"],
};
// Calibration header: only what the procedures need beyond Station health (sun position, solar noon)
const CAL_NOW = {
  sun_alt_deg: ["Sun", 0, "° high"], sun_az_deg: ["Sun azimuth", 0, "°"], shadow_deg: ["Shadow points to", 0, "°"],
  solar_noon_min: ["Solar noon", 0, ""],
};
const UI_ONLY_KINDS = ["still_air", "level", "self_tests"];

function calChips(obj, map) {
  const fmt = (k) => (k === "solar_noon_min" ? hhmm(obj[k]) : `${obj[k].toFixed(map[k][1])}${map[k][2]}`);
  return Object.keys(map).filter(k => isNum(obj[k]))
    .map(k => `<span class="cal-chip"><b>${map[k][0]}</b>${fmt(k)}</span>`).join("");
}

function calInput(card, name) {
  const n = card.querySelector(`[data-p="${name}"]`);
  if (!n) return NaN;
  return n.type === "checkbox" ? n.checked : parseFloat(n.value);
}

function calStartParams(kind, card) {
  switch (kind) {
    case "heading": {
      const m = parseInt(card.querySelector('[data-p="method"]').value, 10);
      const base = { p2: m, fixed: calInput(card, "fixed") };
      if (m === 2) return { ...base, p1: calInput(card, "lm_lat"), p3: calInput(card, "lm_lon") };
      return { ...base, p1: m === 0 ? calInput(card, "bearing") : 0 };
    }
    case "pressure": {
      const m = parseInt(card.querySelector('[data-p="pmethod"]').value, 10);
      return m === 1 ? { p1: calInput(card, "ground_m"), p2: 1, p3: calInput(card, "above_m") } : { p1: calInput(card, "qnh"), p2: 0 };
    }
    case "uv_reference": {
      const m = parseInt(card.querySelector('[data-p="uvmethod"]').value, 10);
      return m === 1 ? { p2: 1 } : { p1: calInput(card, "uvi"), p2: 0 };
    }
    case "drop_test": return { p1: calInput(card, "drops_per_ml"), p2: calInput(card, "height_m") };
    case "co2_fresh_air": return { p1: calInput(card, "co2_ref") };
    default: return {};
  }
}

// Finish input: reference speed in m/s (GPS km/h, distance / time, or an anemometer); rain from the gauge, or from
// the water weight in a round container (1 g = 1000 mm³)
function calFinishParam(kind, card) {
  if (kind === "car_run") {
    const m = card.querySelector('[data-p="wmethod"]').value;
    if (m === "anemo") return calInput(card, "anemo_ms");
    const kmh = calInput(card, "gps_kmh");
    if (isNum(kmh) && kmh > 0) return kmh / 3.6;
    const d = calInput(card, "dist_m"), t = calInput(card, "time_s");
    return m === "hand" && isNum(d) && isNum(t) && t > 0 ? d / t : NaN;
  }
  if (kind === "rain_gauge") {
    const mm = calInput(card, "gauge_mm"), d = calInput(card, "cont_d_mm"), g = calInput(card, "water_g");
    if (isNum(mm) && mm > 0) return mm;
    if (isNum(d) && isNum(g) && d > 0) return (g * 1000) / (Math.PI * d * d / 4);
    return NaN;
  }
  return 0;
}

function calCard(kind) {
  return document.querySelector(`.cal-proc[data-kind="${kind}"]`);
}

function renderCal(st) {
  calStatus = st;
  const running = st.state === "running";
  const activeCard = calCard(st.kind);
  const activeTitle = activeCard ? activeCard.querySelector(".cal-title").textContent : st.kind;
  setText("cal-active", running ? `${activeTitle} · ${st.elapsed_s} s` : (st.state === "done" ? `${activeTitle}: done` : "idle"));
  el("cal-now").innerHTML = calChips(st.now || {}, CAL_NOW) || '<span class="muted-xs">Waiting for station readings…</span>';
  setText("cal-frc", st.frc ? `SCD41 forced recalibration: ${st.frc}` : "");
  const cfg = st.config || {};
  el("cal-loc-warn").style.display = cfg.location_set === false ? "" : "none";
  document.querySelectorAll(".cal-proc").forEach((card) => {
    const kind = card.dataset.kind;
    const stamp = card.querySelector(".cal-stamp");
    const mine = kind === st.kind && st.state !== "idle";
    card.classList.toggle("active", mine && running);
    if (UI_ONLY_KINDS.includes(kind)) {
      if (kind === "still_air") {
        const ws = stationCfg && stationCfg.wind_cal_status ? stationCfg.wind_cal_status : "—";
        stamp.textContent = ws.startsWith("ok") ? "done" : (ws === "running" ? "running" : "not run yet");
        stamp.className = `badge ${ws.startsWith("ok") ? "ok" : ""} cal-stamp`;
        const msg = card.querySelector(".cal-msg");
        msg.textContent = `Last result: ${ws}`;
        msg.className = `cal-msg ${ws.startsWith("ok") ? "ok" : (ws.startsWith("never") || ws === "running" ? "" : "fail")}`;
      } else if (kind === "level") {
        const t = st.now ? st.now.tilt_deg : null;
        stamp.textContent = isNum(t) ? (t < 1 ? "level" : (t < 2 ? "acceptable" : "adjust")) : "—";
        stamp.className = `badge ${isNum(t) && t < 2 ? "ok" : "warn"} cal-stamp`;
        card.querySelector(".cal-live").innerHTML = isNum(t) ? `<span class="cal-chip"><b>Tilt now</b>${t.toFixed(2)}°</span>` : "";
      } else {
        stamp.style.display = "none";
      }
      return;
    }
    const unix = st.stamps ? st.stamps[kind] : 0;
    stamp.textContent = unix > 1 ? new Date(unix * 1000).toLocaleDateString() : (unix === 1 ? "applied" : "not run yet");
    stamp.className = `badge ${unix > 0 ? "ok" : ""} cal-stamp`;
    const btn = (cmd) => card.querySelector(`[data-cmd="${cmd}"]`);
    if (btn("finish")) btn("finish").disabled = !(mine && running);
    if (btn("apply")) btn("apply").disabled = !(mine && st.state === "done" && st.ok && !st.applied);
    const prog = card.querySelector(".cal-progress");
    prog.classList.toggle("on", mine && running && st.duration_s > 0);
    if (mine && st.duration_s > 0) {
      card.querySelector(".cal-progress-fg").style.width = `${Math.min(100, (100 * st.elapsed_s) / st.duration_s).toFixed(0)}%`;
    }
    let live = mine ? calChips(st.live || {}, CAL_LIVE) : "";
    if (kind === "car_run" && st.runs && st.runs.length) {
      live += st.runs.map((r, i) => `<span class="cal-chip"><b>Run ${i + 1}</b>GPS ${(r.ref_m_s * 3.6).toFixed(1)} km/h · station ${(r.station_raw_m_s * 3.6).toFixed(1)} km/h · ${r.seconds} s</span>`).join("");
    }
    if (mine && running && st.duration_s > 0) live += `<span class="cal-chip"><b>Time left</b>${Math.max(0, st.duration_s - st.elapsed_s)} s</span>`;
    card.querySelector(".cal-live").innerHTML = live;
    const msg = card.querySelector(".cal-msg");
    msg.textContent = mine ? (running ? (st.duration_s > 0 ? "Measuring…" : "Measuring… press Finish when done.") : st.message + (st.applied ? " Applied ✓" : "")) : "";
    msg.className = `cal-msg ${mine && st.state === "done" ? (st.ok ? "ok" : "fail") : ""}`;
    const keys = mine && st.state === "done" && st.suggest ? Object.keys(st.suggest) : [];
    card.querySelector(".cal-suggest").innerHTML = keys.length ? `<table><tr><th>Setting</th><th>Now</th><th>${st.applied ? "Applied" : "After Apply"}</th></tr>${keys.map((k) => {
      const m = CAL_SUGGEST[k] || [k, 3, ""];
      const cur = isNum(cfg[k]) ? `${cfg[k].toFixed(m[1])}${m[2]}` : "—";
      return `<tr><td>${m[0]}</td><td>${st.applied ? "" : cur}</td><td><b>${st.suggest[k].toFixed(m[1])}${m[2]}</b></td></tr>`;
    }).join("")}</table>` : "";
  });
}

function loadCal() {
  return fetch("/api/calibration").then(r => r.json()).then(renderCal).catch(logErr);
}

document.querySelectorAll(".cal-proc").forEach((card) => card.addEventListener("click", (ev) => {
  const b = ev.target.closest("button");
  if (!b) return;
  const kind = card.dataset.kind;
  const msg = card.querySelector(".cal-msg");
  if (b.dataset.act) {
    if (b.dataset.act === "wind_calibrate" && !confirm("Box over the station, air settled for 10 min, nobody near it for 60 s?")) return;
    postJson("/api/action", { action: b.dataset.act }).then(() => {
      msg.textContent = b.dataset.act === "wind_calibrate" ? "Running (60 s)…" : `${b.textContent}: sent ✓`;
      msg.className = "cal-msg";
      if (b.dataset.act === "wind_calibrate") setTimeout(loadConfig, 63000);
    }).catch(logErr);
    return;
  }
  const cmd = b.dataset.cmd;
  const body = { cmd, kind };
  if (cmd === "start") Object.assign(body, calStartParams(kind, card));
  if (cmd === "finish") {
    body.p1 = calFinishParam(kind, card);
    if (!isNum(body.p1)) {
      msg.textContent = kind === "car_run" ? "Enter the reference speed first (GPS, distance and time, or anemometer)." : "Enter the gauge reading (or container diameter and water weight) first.";
      msg.className = "cal-msg fail";
      return;
    }
  }
  if (cmd === "cancel" && calStatus && calStatus.kind !== kind) return;
  postJson("/api/calibration", body).then((st) => { renderCal(st); if (cmd === "apply") loadConfig(); }).catch(logErr);
}));

el("btn-reset-rain").addEventListener("click", () => {
  postJson("/api/action", { action: "reset_rain" }).then(() => setText("ota-status", "Today's rain reset ✓")).catch(logErr);
});
el("btn-reboot").addEventListener("click", () => {
  if (confirm("Reboot the station? History is saved first.")) postJson("/api/action", { action: "reboot" }).catch(logErr);
});

// ---------------------------------------------------------------------------------------------
// Data loading
// ---------------------------------------------------------------------------------------------
function loadMinuteHistory() {
  return fetch("/api/history/minutes").then(r => r.json()).then(m => {
    if (m && Array.isArray(m.rain_mm_h)) {
      minuteHist = m;
      if (lastState) applyTelemetry(lastState);
    }
  }).catch(logErr);
}

function fetchTrendSeries() {
  const keys = trendMetricKeys();
  if (!keys.length) { trendData = null; return Promise.resolve(); }
  return fetch(`/api/history?tier=${trendTier}&n=${trendN}&metrics=${keys.join(",")}`).then(r => r.json()).then((h) => { trendData = h; });
}
// Selection change: only the chart needs new data
function loadTrendSeries() {
  return fetchTrendSeries().catch(logErr).then(() => { renderExplorer(); renderTrends(); });
}

function loadTrends() {
  const jobs = [
    fetchTrendSeries(),
    foldOpen("daily-fold") ? fetchDaily() : Promise.resolve(),
    foldOpen("records-fold") ? fetchRecords() : Promise.resolve(),
    roseSelected() ? fetchRose() : Promise.resolve(),
  ].map((p) => p.catch(logErr));
  return Promise.all(jobs).then(renderTrends);
}

["trend-chips", "add-list", "preset-menu"].forEach((pid) => { if (el(pid)) el(pid).addEventListener("click", pickerClick); });
el("preset-btn").addEventListener("click", (ev) => { ev.stopPropagation(); toggleMenu("preset-dd"); });
el("add-btn").addEventListener("click", (ev) => { ev.stopPropagation(); toggleMenu("add-dd"); });
el("add-search").addEventListener("input", (ev) => { addFilter = ev.target.value; renderPicker(); });
["add-menu", "preset-menu"].forEach((id) => el(id).addEventListener("click", (ev) => ev.stopPropagation()));
document.addEventListener("click", closeMenus);
document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") closeMenus(); });
let resizeTimer = null;
window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(renderExplorer, 150); });

// Records and the daily summary are collapsed by default and loaded only while open
const foldOpen = (id) => !!(el(id) && el(id).open);
function fetchDaily() {
  return fetch("/api/history?tier=day&n=31&metrics=temp_c,rain_mm,wind_m_s,wind_dir_deg,qnh_hpa,uv_index,solar_w_m2,strikes")
    .then(r => r.json()).then((h) => { dailyData = h; });
}
function fetchRecords() {
  return fetch("/api/records").then(r => r.json()).then((r) => { recordsData = r; });
}
el("daily-fold").addEventListener("toggle", () => { if (foldOpen("daily-fold")) fetchDaily().then(renderDaily).catch(logErr); });
el("records-fold").addEventListener("toggle", () => { if (foldOpen("records-fold")) fetchRecords().then(renderRecords).catch(logErr); });

// Wind rose over the chart's range (firmware: /api/windrose)
function fetchRose() {
  return fetch(`/api/windrose?range=${trendRange}`).then(r => r.json()).then((r) => { roseData = r; });
}
function loadRose() {
  return fetchRose().catch(logErr).then(renderRose);
}

function loadRain31d() {
  return fetch("/api/history?tier=day&metrics=rain_mm").then(r => r.json()).then(h => {
    const v = h.series && h.series.rain_mm ? h.series.rain_mm.v : [];
    rain31d = v.reduce((acc, x) => acc + (isNum(x) ? x : 0), 0);
  }).catch(logErr);
}

function connectWs() {
  if (location.protocol === "file:") return;
  try {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${location.host}/ws`);
    ws.onmessage = (ev) => {
      try { applyTelemetry(JSON.parse(ev.data)); } catch (e) { console.error("telemetry", e); }
    };
    ws.onclose = () => setTimeout(connectWs, 2500);
  } catch (_) {}
}

loadConfig()
  .then(() => Promise.all([loadMinuteHistory(), loadRain31d()]))
  .then(() => fetch("/api/state").then(r => r.json()).then(applyTelemetry))
  .catch(logErr)
  .then(() => {
    setInterval(loadMinuteHistory, 15000);
    setInterval(loadRain31d, 300000);
    connectWs();
  });

// Deep link, last (every tab's code above is defined): /#calibration, or a shareable Trends view such as
// /#trends?range=7d&metrics=temp,dew,wind,gust,rose
(function deepLink() {
  const [tab, query] = location.hash.slice(1).split("?");
  if (!tab || !document.querySelector(`.tab[data-tab="${tab}"]`)) return;
  if (tab === "trends" && query) {
    const q = new URLSearchParams(query);
    const range = q.get("range");
    if (TREND_RANGES[range]) {
      trendRange = range;
      [trendTier, trendN] = TREND_RANGES[range];
      document.querySelectorAll("[data-trange]").forEach((b) => b.classList.toggle("active", b.dataset.trange === range));
    }
    const ids = (q.get("metrics") || "").split(",").filter((x) => TREND_SERIES.some((s) => s.id === x));
    if (ids.length) trendSel = ids.filter((x, i) => canAdd(x, ids.slice(0, i)));
  }
  showTab(tab);
})();
