# AeroMet V1 — Braun Meteo UI/UX & Brand Design System (SSOT)

Single source of truth for the AeroMet V1 embedded Web UI (`station/data/`) and matching physical enclosure CMF direction. Established on 2026-12-09 following forensic audit, domain benchmarking (WeatherFlow Tempest, Davis WeatherLink Console, Netatmo, Ecowitt, Windy), and interactive multi-paradigm studio review.

---

## 1. Brand Archetype & Visual Philosophy — "Braun Meteo"

- **Positioning:** EUR 499 ex-VAT solid-state rooftop meteorological & multi-gas air-quality observatory. Sits above consumer gadgets without industrial-UI hostility.
- **Lineage:** Dieter Rams / Braun instrumentation, Swiss International Typographic Style, Leica Q-series frontplates.
- **Core Structural Laws:**
  1. **Zero rounded SaaS cards, zero drop shadows, zero fuzzy glows.** Information is organized on a crisp `1 px` / `1.5 px` architectural hairline grid with sharp `0 px` geometry.
  2. **100% full-density parity without visual noise.** All 9 sensing domains and ~48 live readings remain visible simultaneously on one 1440 px desktop viewport, tamed through typographic scale, hairline division, and strict color restraint rather than hiding measurements.
  3. **Semantic silence.** Default status metadata sits in neutral ink; color is spent strictly on live vectors/needles (Signal Orange) and genuine warnings/faults (Golden Amber / Crimson).
  4. **Zero OS-dependent emoji.** Module headers use Swiss numbered indices (`01`–`09`, `01`–`05`); controls use crisp `1.5–1.75 px` inline SVGs.
  5. **Zero external dependencies.** 100% offline-safe system typography and inline SVG assets compiled via `station/scripts/pack_webui.py` into `station/src/firmware/WebAssets.hpp` (~61 KB gzipped within the ESP32-C6 4 MB flash budget).

---

## 2. Color Token System (Dark + Light)

Defined in `station/data/app.css` (`:root` = Dark default, `html[data-theme="light"]` = Warm Bone Paper). `color-scheme` is explicitly declared on both themes so scrollbars and native controls stay theme-matched.

| Role | CSS Token | Dark — Matte Leica Black | Light — Anodized Bone Paper | Usage |
| --- | --- | --- | --- | --- |
| Ground | `--bg` | `#111110` | `#F2F0EA` | Page ground & 9-domain sheet cells |
| Surface 1 | `--surface` | `#161614` | `#F8F6F1` | Topbar, bulletin strip, tab cards, modal |
| Surface 2 | `--surface-2` | `#1E1E1B` | `#EAE7DF` | Hover states, secondary buttons, night chart bands |
| Surface 3 | `--surface-3` | `#282824` | `#DDD9CE` | Illustration mechanical parts |
| Recessed Well | `--well` | `#0D0D0C` | `#E6E3DA` | Form inputs, range tracks, chart canvases, health tiles |
| Structural Border | `--border` | `rgba(242, 240, 234, 0.24)` | `#1C1C1A` | Outer frames, section rules, dial bezels |
| Hairline Divider | `--hair` | `rgba(242, 240, 234, 0.11)` | `rgba(28, 28, 26, 0.16)` | Internal grid rules, table dividers, chart gridlines |
| Primary Ink | `--text` | `#F2F0EA` | `#141413` | Primary numeric readouts & headings |
| Secondary Ink | `--muted` | `#9E9B92` | `#585650` | Labels, units, axis ticks, secondary captions |
| Tertiary Ink | `--dim` | `#6E6C64` | `#86837B` | Index prefixes, `"not run yet"` stamps, inactive scales |
| **Brand / Action Accent** | `--accent` | `#FF5A26` | `#E84C1E` | Active tab, primary buttons, live wind/baro needles, N-marker |
| **Telemetry / Data Accent** | `--data` | `#64A8E0` | `#1E5A8A` | Rain water/bars, wind load, moon horizon, dew point |
| **Secondary Data** | `--data-2` | `#A08CE0` | `#6B4FA8` | Barometric series & secondary comparisons |
| **Nominal / OK** | `--ok` | `#42B872` | `#267347` | LIVE link pill, OK sensor dots, clean AQI, calibrated stamps |
| **Warning** | `--warn` | `#E8A825` | `#B87400` | Hue-shifted golden amber (distinct from orange `--accent`) |
| **Fault / Danger** | `--danger` | `#F24B4B` | `#C42020` | Sensor faults, lightning alerts, Danger Zone actions |

---

## 3. Typography, Controls & Interaction Rules

- **Font Stack:** `"Helvetica Neue", Helvetica, -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Arial, sans-serif` (UI) and `ui-monospace, "SF Mono", Consolas, Menlo, monospace` (RS-485 frames).
- **Weight Discipline:** Primary KPIs use `font-weight: 500` (not `800`) so size and contrast create hierarchy without visual shouting. All live numeric readouts, tables, dials, and health values enforce `font-variant-numeric: tabular-nums` to prevent 1 Hz digit jitter.
- **Controls:**
  - Checkboxes (`.cal-check input[type="checkbox"]`) render as pure-CSS Braun toggle switches without breaking existing DOM IDs.
  - `<select>` elements use custom CSS chevrons and recessed `--well` surfaces.
  - Keyboard accessibility via `:focus-visible { outline: 2px solid var(--accent); }` and `Escape` to close `#inspect-modal`.
- **Tab-Specific Ergonomics:**
  - **01 Now:** 9-domain hairline sheet (`01 Wind` .. `09 Seismic`). Clicking any module opens `#inspect-modal` with dedicated handlers for all 9 domains (including `sky`, `lightning`, and `seismic` with no collisions) and zero `"Click to inspect"` boilerplate text.
  - **02 Trends:** Multi-lane meteogram with unit-grouped Y axes, Braun technical palette (`TREND_SERIES`, `ROSE_COLORS`), collapsible Records & Daily Summary tables, and crisp inline SVG CSV export icons.
  - **03 Calibration:** Static 18-sensor Station Health grid (no click modal on health tiles; plain-language rail label `"Heater power rail"` instead of raw net name `"+12V_HEAT rail"`), Location & Time form, and all 14 guided calibration procedures retaining every inline SVG technical illustration (`.cal-svg` / `.fg-*` themed for both Dark and Light modes).
  - **04 Setup (4 Uncluttered Sub-Tabs):**
    1. *Display & Units:* Theme switcher (`Dark · Matte Black` / `Light · Bone Paper`), 4 quick scale presets (`Metric m/s·hPa`, `Metric km/h·mmHg`, `Imperial °F·mph`, `Marine / Aviation kt`), and 6 independent granular selectors (`°C/°F`, `m/s · km/h · kt · mph`, `hPa · mmHg · inHg`, `mm · in`, `km · mi · nmi`, `m · ft`) persisted in `localStorage` and applied across Now, Barometer dial labels, Trends, Wind Rose, Inspect Modals, and Health.
    2. *Network & MQTT:* Wi-Fi credentials and MQTT / Home Assistant auto-discovery.
    3. *RS-485 Bus:* Dedicated full-width 3-column 33-field `$AM` frame decoder with bidirectional click-to-highlight between raw `$AM` tokens (including `*CRC`) and decoded rows (persisting across 5 s live polls), address config, counters, and protocol help.
    4. *System & OTA:* Unified Station+Crown firmware upload and Maintenance with destructive actions (`Reset today's rain`, `Reboot`) isolated in `.danger-zone`.

---

## 4. Physical Enclosure CMF Alignment

Align the 96 mm OD × 235.2 mm tall cylindrical AeroMet V1 hardware (`hardware/product/spec.yaml`) directly with the Braun Meteo UI:

- **Primary ("Bone & Signal" — matches Light theme):** Natural light-grey / matte bone PA12 MJF body (`base`, `crown`), white 5-plate radiation pagoda shield (solar albedo benefit), white-soldermask FR-4 annular rain ring, satin white turned PTFE optical dome, and a **single signal-orange (`RAL 2004` / `#E84C1E`) accent collar ring or North-index dot** on the crown bezel.
- **Alternate ("Graphite Atelier" — matches Dark theme):** Dyed matte-graphite PA12 base & crown, white pagoda plates (preserving thermal radiation accuracy), frosted white PTFE dome, and the same signal-orange North-index / collar ring.

---

## 5. Verification & Flash Budget Guardrails

Whenever modifying `station/data/`:
1. Repack embedded assets: `python3 station/scripts/pack_webui.py` (target total gzipped footprint `<= 65 KB`; current Braun Meteo build = **64.1 KB gz**: `index.html` 19.5 KB + `app.css` 9.3 KB + `app.js` 35.2 KB).
2. Run syntax & full 8-scenario smoke test against `mock_webui_server.py`: `node --check station/data/app.js && node station/tests/webui/smoke.mjs`.
3. Verify both Dark and Light themes visually (including calibration SVG diagrams) and refresh `docs/images/webui_*.png` via `docs/render_readme_images.py --skip-pcb` when UI visuals change.
