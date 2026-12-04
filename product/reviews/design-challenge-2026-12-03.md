# AeroMet V1 — First-Principles Design Challenge (2026-12-03)

Read-only adversarial review via `/hardware-product-os:challenge-design` (`scripts/design_xray.py` + `first-principles-architect`).
Sources: `REVIEW_CHECKLIST.md`, `product/economics.yaml`, `hardware/product/spec.yaml`, X-ray telemetry. Zero hardware built; everything below is still de-riskable before EVT spend.

---

## 0. Quantitative X-Ray Snapshot (`design_xray.py`)
- **Boards (6):** `crown`, `dome`, `main`, `power`, `probe`, `reflector` (`v1`)
- **PCBA:** `108` top / `119` bottom (**DOUBLE-SIDED**); `82` unique LCSC parts (`25` Basic / **`57` Extended = `~$171/order` feeder tax**); `6` hand-fit PCB parts
- **Mechanical:** `16` released STLs, `22` STEPs (`ASA-UV-stabilized` / `MJF PA12`, `2.0 mm` wall, 5 O-rings, 4 hand-crimped harnesses)
- **Economics (target `EUR 499 ex-VAT`):** `qty_5` EUR 458.08 (`8.2%` GM) | `qty_25` EUR 316.62 (`36.5%` GM) | `qty_50` EUR 259.42 (**`48.0%` GM < `55%` target**; `16.4%` labor, `31.1%` hand-fit) | `qty_100` EUR 217.96 (`56.3%` GM; `32.8%` hand-fit) | `qty_500` EUR 152.75 (`69.4%` GM)

---

## 1. Brutal Diagnosis — Top 3 Architectural Taxes

1. **Tax 1 — The "one cylinder, six boards, two MCUs" reflex costs `~EUR 81/unit` and `~150 min` labor:**
   6 double-sided boards + 12-pin 30 AWG hand-crimped crown cable (`N12`, `spec.yaml:146-151`) + 4 harnesses exist because sensors were scattered inside a 96 mm cylinder and then reconnected. `hand_fit_and_offboard` + `assembly_labor` ≈ **EUR 123–131/u at `qty_50`** — **48% of landed COGS**, vs EUR 50 for all SMT parts combined.
2. **Tax 2 — Rooftop AQ is a physics error being paid for twice:**
   `SCD41` (`-10 °C` rating, needs a heated thermostat — `N2`/`E2`), `SGP41` (siloxane-poisoned by sealants — `C1`), and `PMSA003I` (fan sensor in a rain/ice/rime zone, `-10 °C` — `S5`) were embedded in a frozen rooftop wind head, then extra engineering was piled on to survive their placement (probe heater, thermal slots, thermostat comparator, silicone-free grease rules, `+9.8 K` bias fixes). That is `~EUR 40` PMSA + `~EUR 20` SCD41/SGP41 + heater chain + a permanent outdoor reliability hazard.
3. **Tax 3 — 57 Extended feeders + double-sided PCBA is an architecture output, not a BOM detail:**
   `~$171/order` feeder tax (`economics.yaml:24`) comes from miniaturizing into 6 small boards each duplicating connectors/logic instead of 1–2 single-sided boards reusing JLCPCB Basic passives.

---

## 2. Top 7 High-Value Challenges (Zero Cosmetic Noise)

| # | Lens | Current Assumption | First-Principles Challenge | Quantified Gain | Trade-Off / New Risk | Verdict |
| :---: | --- | --- | --- | --- | --- | :---: |
| **1** | `Delete` | AQ sensors (`SCD41`+`SGP41`+`PMSA003I`) live inside the frozen rooftop head (`spec.yaml`, `S5`/`N2`/`C1`) | **Split SKU / relocate AQ** into a wired under-eave/indoor RS-485 AQ pod (reusing the existing RS-485 bus on `KF250-4P`). Deletes probe heater, thermostat, thermal slots & 2 harnesses. | **`−EUR 55–70/u`** BOM+labor on Base Weather SKU; eliminates `-10 °C` rating & fogging failure class; `qty_50` GM **`+10 pts`** | AQ pod is a second simple box (OTS IP65 + gland); loses "single monolith" claim | **`BENCH_TEST_FIRST`** (`S5`/`S3`), **`ADOPT_FOR_V2`** |
| **2** | `PCB` | Two MCUs (`ESP32-C6` + `STM32G431`) with I²C-to-I²C ROM bootloader auto-update (`E9`, `Q1–Q2`) | **Eliminate dual-MCU split** (single STM32 + dumb Wi-Fi bridge or external 2-ch ADC on ESP32) if AQ splits off. | **`−1` MCU**, `−30%` firmware surface, deletes cross-MCU protocol & ROM bootloader risk (`Q2`), **`−EUR 8–15/u`** | STM32-only needs Wi-Fi coprocessor story; verify RS-485 + Wi-Fi coexistence | **`BENCH_TEST_FIRST`** |
| **3** | `PCB` | 6 double-sided boards + 5 interconnects (`227` placements) | **Collapse `main` + `power` + `probe` into ONE single-sided board** (`~90×55 mm` with routed SHT40 tab). | **`−30–40%` placements**, `−2` boards, `−3` harnesses (`~30+ min` labor), single-sided Economic PCBA (`−EUR 34/order`) | Less compact nesting; verify SHT40 thermal isolation inside pagoda | **`ADOPT_NOW`** (if V1.1/V2 spin) |
| **4** | `Sealing/IP` | 16 STLs, porous MJF PA12, 5 bayonet face O-rings at **`15%` squeeze** (bottom of window, `N9`: `+0.25 mm` print error -> `3%`) | **Replace 3-section bayonet tube with 1 extruded/Al tube or PU-potted base bay + ePTFE breather vent** (`M13`), keeping only the wind head 3D-printed. | **`2×` sealing margin** (`25%` squeeze or zero wet O-rings), deletes `N9` & `M13` condensation, `−5` hand-fit seals | Potting prevents rework (use post-EVT only); extrusion needs end-cap tooling | **`BENCH_TEST_FIRST`** (hose test `N9`), **`ADOPT_FOR_V2`** |
| **5** | `Physics` | Reflective ultrasonic tunnel (`4` tilted transducers + heated reflector + `45°` strut wakes; `N4` ice accepted, `Q3` unmeasured) | **Direct horizontal opposing-path wind head** (`~90 mm` across, Gill MaxiMet style) — deletes reflector board, `4×2 W` heater + thermal pad (`M10`), and specular bounce loss. | **`−1` board**, `−4.5 W` heater, likely **`+6 dB` SNR**, removes bounce-path ice sensitivity | Wider head (`~Ø110 mm`) — clean-sheet geometry (Blueprint B); verify SNR first | **`BENCH_TEST_FIRST`** |
| **6** | `Delete` | Custom lathed/CNC PTFE dome + JGS1 window + `dome` µPCB on riser (`0.11` UV transmission, `19–34°` lip occlusion, `S4`) | **Delete `dome` board & custom PTFE dome**: mount single `VEML6035/7700` behind flat JGS1 disc on crown top surface. | **`−EUR 6–27`** custom optics, **`−1` board**, `−1` riser, `−1` O-ring, deletes `S4` calibration burden | Drops marginal `0.11`-transmission UV-B feature | **`ADOPT_FOR_V2`** |
| **7** | `DFA` | 57 Extended parts + hand-fit QFN-16 `AS3935` + hand-crimped 30 AWG cables (`B2`, `N12`) | **Execute Basic-library pass + JLC Global Sourcing for hand-fits + pre-crimped harness vendor (`B4`)** before pilot. | **`−EUR 60–90/batch`** feeders, **`−40–50%` assembly labor**, lifts `qty_100` GM `56% -> ~62%` | Consignment MOQ/LT | **`ADOPT_NOW`** (for pilot) |

---

## 3. Redesign Blueprints: Surgical (A) vs. Clean-Sheet Ground-Up (B)

- **Blueprint A (Surgical — keep 96 mm cylinder):** Move AQ to wired RS-485 pod -> collapse `main+power` single-sided -> drop `dome` PCB for flat JGS1 + VEML -> deepen bayonet O-ring squeeze to `22–28%` + add ePTFE vent -> Basic-library pass + pre-crimped harnesses.
- **Blueprint B (Brave Clean-Sheet — "Two Pods, One Bus"):**
  - **Wind head (`~Ø110 × 60 mm` flat top-hat):** Single 4L PCB carrying `STM32G431` + `AS3935` + piezo rain + 4 opposing direct-path ultrasonic transducers soldered directly (no reflector, no 30 AWG crown cable), PU-potted into lid with ePTFE vent + PCB copper-plane face de-icing (**fixes `N4` winter wind outage by design!**).
  - **Base pod:** Off-the-shelf/extruded IP67 tube with 1 single-sided PCB (`ESP32-C6-MINI-1` bare SMT + `TPS54360` + `SP3485`, optional vented AQ sub-chamber).

| Metric | V1 Today | Blueprint A (Surgical) | Blueprint B (Clean-Sheet) |
| --- | :---: | :---: | :---: |
| Boards | `6` | `3` | **`2` (both single-sided)** |
| Hand-crimped harnesses | `4` | `2` | **`1`** |
| STLs / O-rings | `16` / `5` | `~10` / `3` | **`4–5` / `1–2`** |
| `qty_50` Landed COGS | `EUR 259` | `~EUR 195` | **`~EUR 150–165`** |
| `qty_50` Gross Margin | `48.0%` | `~61%` | **`~68%`** |
| Winter wind outage (`N4`) | Accepted | Accepted | **Eliminated (heated faces)** |
| Condensation (`M13`) | Open | Vent + desiccant | **Potted + vent** |

---

## 4. Cheapest Validation Experiment (`~EUR 30–50`, 1 Afternoon)
Buy `2× CUSA-TR65-065-2200-TH68` (`~EUR 8`), drive one with a `22 Vpp` 8-cycle 40 kHz burst, and compare received echo SNR on a scope: **(a) direct opposing `90 mm` path** vs **(b) reflective bounce at equal path length** (dry, wet face, and in fan wind).
- **Pass criterion:** Direct-path SNR `>= +6 dB` over reflective -> commit **Blueprint B** head; `< +3 dB` -> keep Blueprint A geometry. Simultaneously settles `Q3` before spending `~EUR 2,290` on V1 EVT.
