# Procurement Pack (GATED DRAFT) — AeroMet V1 Roof Weather Station (Qty 5 PCBs / 2–5 EVT Builds)

- **Date:** 2026-12-03
- **Order Status:** **GATED — LOCK B2/B5 LIVE QUOTES & VERIFY DOCKER BASELINE BEFORE PAYING**
- **Gate Basis:** `product/reviews/gate-P2_EVT-2026-12-03.md` (`CONDITIONAL-FIX`)
- **Estimated Cash Outlay:** **~EUR 2,290** for 5 complete EVT builds *(or **~EUR 1,250–1,500** if ordering 5 PCBs / 2 assembled sensor+enclosure sets to de-risk Q1–Q4 & N9 first!)*

---

## Critical Assembly Warning (Before Buying Consumables)
> **ZERO SILICONE ANYWHERE IN THE STATION (`docs/building.md:73`):** Never buy or use RTV silicone or silicone grease (`Molykote 111`) — siloxane vapors permanently poison `SGP41` and drift `SHT40`. Use ONLY **silicone-free** polyurethane/acrylic conformal coating (`Humiseal 1A33`, `Electrolube URC`, or `MG Chemicals 419D`) and **PTFE grease** (`Krytox GPL 205`) or 2-part PU resin.

---

## Vendor Split (Close `B2` & `B5` Live Quotes)

### 1. JLCPCB — 4-Layer ENIG PCBs + Standard Double-Sided PCBA
- **Order A — Breakaway Panel (`hardware/releases/v1/panel/`):**
  - Files: `panel_gerbers.zip`, `panel_bom_jlc.csv`, `panel_cpl_jlc.csv`
  - Settings: **4-layer FR-4, `120.1 × 76.1 mm`, `1.6 mm` thickness** *(exact for `probe_sleeve`)*, **`ENIG`** surface finish *(outdoor corrosion protection)*, Impedance Control `JLC04161H-7628`, `1 oz / 0.5 oz`, Tented vias, **"Panel by Customer — Edge rails & fiducials added by JLCPCB"**.
  - PCBA: **Standard Double-Sided** (`108 top / 119 bottom` placements).
  - **MANDATORY DNP LIST on JLCPCB BOM Upload (unblocks 5-panel order + saves ~$36):**
    - **`dome_legacy` (OOS `C492374` `LTR-390UV-01` = 0 stock):** uncheck/DNP `U601`, `U602`, `C601`, `C602`, `C603`, `J601` (saves `$3` feeder + `$29.92` parts/5 panels).
    - **`crown U106` (`C404329` `MMC5983MA` = only 5 in JLC stock — attrition blocker!):** uncheck/DNP `U106` on JLCPCB (saves `$3` feeder) and hand-reflow alongside `AS3935` from Digi-Key (`1267-MMC5983MACT-ND`, `39,422` in stock @ `$2.96`/ea @ qty 5) or Mouser (`438-MMC5983MA`, `827` in stock).
- **Order B — Crown Board (`hardware/releases/v1/crown/`):** *(confirm whether included in panel or ordered separately per current release README)*
  - Same 4L `1.6 mm` ENIG double-sided settings.
- **B2 Resolved (Owner Decision 2026-12-03):** Hand-solder / hot-air reflow `AS3935` (QFN-16), `MMC5983MA` (LGA-16), `GUVB-C21SD`, `GUVA-C22SD`, `MA5532-AE`, and XIAO ESP32-C6 on first EVT.

### 2. Verified Hand-Fit Distributor Split (`order_elsewhere.csv` + `MMC5983MA`)
- **Digi-Key (single cart):**
  - `1267-MMC5983MACT-ND` (`MMC5983MA`, LGA-16, **39,422 in stock @ `$2.96` @ qty 5**) — qty 6–7 (incl. spares)
  - `AS3935-BQFTCT-ND` (`AS3935-BQFT`, QFN-16) — qty 6
  - `2096-GUVB-C21SDCT-ND` (`GUVB-C21SD`) & `2096-GUVA-C22SDCT-ND` (`GUVA-C22SD`) — qty 6 each
  - `2223-CUSA-TR65-065-2200-TH68-ND` (Same Sky IP68 40 kHz transducers) — qty 22 (4/unit + spares)
  - `102-1126-ND` (Same Sky `CEB-20D64` 20 mm piezo rain discs) — qty 22
- **Mouser (single cart — avoid Digi-Key for XIAO due to 0-stock/4-wk LT):**
  - Seeed XIAO ESP32-C6 Pre-Soldered (`102010636`) — Mouser or Seeed Direct, qty 6
  - `200-CES10702GS` (Samtec `CES-107-02-G-S` 1×7 sockets) — qty 12
  - `485-4505` (bare Plantower `PMSA003I` — check stock; do NOT buy 4632 breakout!) — qty 5
  - `200-FFSD05D059101N` (Samtec 2×5 1.27 mm IDC ribbon for PM harness) — qty 6
- **Coilcraft Direct (Mouser EU-restricted for LT!):**
  - `MA5532-AEB` (cut tape, `100 µH ±2%` 500 kHz ferrite antenna, `$1.36`/ea direct from `coilcraft.com`) — qty 6–8 *(or Premo `SDTR1103-HF1-0100J` with `R26 = 6.8k`)*.
- **Harnesses & Connectors (CRITICAL `M4` wire gauge):**
  - Crown cable (`main J2 <-> crown J1`, JST SH 12-pin `SHR-12V-S-B`, `260 mm`): **MUST be 30 AWG (`OD <= 3.2 mm` bundled)** — pre-crimped 28 AWG leads bundle to `~4 mm` and will NOT pass the NE strut conduit! Thread bare cable before crimping (`SSH-003T-P0.2`).
  - Probe jumper (`SHR-10V-S-B`, `60 mm`), Power jumper (`SHR-10V-S-B`, `28 mm`), PM harness (`ZHR-6` -> `2×5 1.27 mm` IDC, `100 mm`), `8×` `SHR-02V-S-B` pigtails.
- **Fasteners & O-Rings (ISO exact):**
  - `DIN 7984` low-head `M6×55` bolts (`M3` clearance critical!) + `ISO 4032` M6 nuts + `M3×12` stainless screws + `M4×16` mast bolts
  - Standard EPDM/NBR 70A O-rings: `3× ID 88×CS 2.0 mm`, `1× ID 21×CS 1.5 mm`, `1× ID 18×CS 1.0 mm`

### 3. JLC3DP — 8 Structural Enclosure Plates (`hardware/releases/v1/enclosure/print/`)
- Upload the **8 spaced print plates** (`base.stl`, `pagoda.stl`, `wind_tunnel.stl`, `probe_sleeve.stl`, `mast_clamp.stl`, `struts.stl`, `crown.stl`, plus `orings.stl` only if not buying rubber O-rings).
- Process: **MJF `PA12-HP Nylon`** (or SLS PA12) — NEVER standard SLA resin. Spray exterior of `pagoda`/`crown` with 2 coats of white UV-resistant acrylic/PU clear-coat.

### 4. Custom Optics — PTFE UV/Light Dome
- Request live quote from local lathe shop vs JLCCNC / PCBWay CNC for virgin white PTFE dome (`hardware/releases/v1/enclosure/` STEP) — check optical transmission consistency across batch.
