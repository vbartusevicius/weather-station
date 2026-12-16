# Forensic Water-Leakage & Wind-Driven Rain Squeeze-Through Audit — AeroMet RIBBON-BLADE v5

- **Date:** 2026-12-16
- **Auditor:** `hardware-product-os:sealing-waterproofing-engineer` (read-only forensic audit)
- **Target:** Confirmed AeroMet V1 **RIBBON-BLADE v5** universal direct-path ultrasonic leg & wind-head architecture (`Ø 96.0 mm`, `D = 55.0 mm`, `Z = 0` radial-split clamshell, `M14×1.75` hollow threaded studs, `4.2 mm` rear pin bay, `4.0 × 8.0 mm` B2B raceway, `15°` convex anti-multipath deck).
- **Environment:** Outdoor rooftop, IP65 / `60 m/s` storm (`q = ½ρv² ≈ 2.2 kPa ≈ 224 mm H₂O` dynamic stagnation pressure), `-30..+60 °C` freeze-thaw, strictly **silicone-free** sealing (siloxane outgassing permanently poisons `SGP41` VOC/NOx).
- **Pre-fix Verdict:** **`CONDITIONAL_FIX`** (as drawn in prototype `/tmp/render_ribbon_blade_v5.py`: **`WILL_LEAK_FAIL`**; with all 5 P0 CAD geometry fixes below + bench verification: watertight for IP65 rooftop service).

---

## 1. Master Leak-Path & Wind-Squeeze Audit Table

| ID | Leak / Squeeze Path | Physics & Tolerance Analysis | Pre-Fix | Mandatory Fix Incorporated into Repo CAD |
| :--- | :--- | :--- | :--- | :--- |
| **F1 (P0)** | **`Z = 0` seam bisects dry B2B raceway** | Split plane passes through `z = ±4.0 mm` raceway and `1.4 mm` bulkhead. Single-stage outer labyrinth (`y = 134..167`) leaves upper/lower seam bare and allows `2.2 kPa` mist across `0–0.3 mm` MJF warp gap into dry raceway. | **FAIL** | Extend outer stepped rain-labyrinth **full height (`y = 127..174`)**, add **second inner labyrinth stage**, AND cut a **continuous `Z = 0` perimeter sealing groove (`1.1 × 0.45 mm` per half → `Ø 1.0 mm` EPDM cord or silicone-free `Sikaflex-291i` PU bead)** around the dry B2B raceway and both stud bosses. |
| **F2 (P0)** | **Top/bottom stud face O-ring groove straddles `Z = 0` seam & over-squeezes** | Annular groove (`r = 8.3..9.6 mm`, `depth = 0.8 mm`) gave `47%` squeeze on `CS 1.5 mm` (`>35%` limit) and had a seam discontinuity at `x = 33.2 ± 8.95, z = 0`. | **FAIL** | Resize top and bottom stud face O-ring grooves to **`ID 15 × CS 1.5 mm` EPDM** (`r = 7.5..9.5 mm`, **`depth = 1.08 mm`** → `28%` squeeze, `60%` fill) bridged by the continuous F1 `Z = 0` PU/EPDM perimeter seal across both seam crossings (`isInside()` probes verified). |
| **F3 (P0)** | **Drain sump wind blow-back (`224 mm H₂O` vs `9 mm` head)** | Open windward inner weep slot (`3.2 × 2.4 mm` at `x = 25, y = 136..138.4`) faces `2.2 kPa` wind stagnation pressure inside the wind tunnel, pumping water *up* the `20°` ramp into the `4.2 mm` pin bay and up the wire throat into `crown_base`. | **FAIL** | Relocate weep exit **downward into the sheltered lower root shadow (`y = 127.5..129.5`, downward-facing `2.0 × 1.6 mm` mouth behind a `1.5 mm` proud wind-deflector drip brow)** + add a **`>= 12 mm` internal vertical dam/potting barrier** between the rear pin bay and top wire exit. |
| **F4 (P0)** | **Shared `Ø 8.0 mm` top `M14` bore couples wet pin bay to dry B2B harness** | Transducer pigtail (from drained bay) and dry B2B harness shared one open `Ø 8.0 mm` shaft into `crown_base` — creating a vertical moisture chimney and drip path into `pagoda`. | **FAIL** | Add an **integral `1.0 mm` internal divider wall** splitting the upper `M14` bore into a dedicated **`Ø 2.8 mm` transducer pigtail potting well (`8 mm` deep, `y = 166..174`, potted with silicone-free `Sikaflex-291i` PU over stripped wire strands to kill capillary core-wicking)** and an isolated **dry B2B channel (`4.0 × 5.2 mm`)** exiting separately into `crown_base`. |
| **F5/F6 (P0)** | **Transducer-bore axial seam + split `M14` helical thread wicking** | Radial O-ring in a split cylinder bridges two `0–0.3 mm` axial seam lines (`y = 151 ± 7.8`); split `M14×1.75` threads (`0.30 mm` flank gap) wick water along the helix into `crown_base` and `wind_tunnel`. | **FAIL** | Cut a **`0.7 mm` annular silicone-free PU sealing trough** at the front transducer/adapter rim (`x = 27.5..28.5`) to wet & bridge the `Z = 0` seam continuously (while keeping radial EPDM O-rings for `>20 dB` acoustic decoupling). Specify `Sikaflex-291i` PU thread-root seal on the last 2 turns of every `M14` nut + **`ID 12 × CS 1.0 mm` EPDM face O-ring seat** inside all `3×` closed-bottom `M14` blind cap nuts. |
| **R1 (P1)** | **Front Clamping Collar capillary gap & loose slip-fit** | `0.10 mm` radial slip clearance (`r = 7.75` on `7.65`) acts as a `150 mm` capillary wick and does not actively clamp the waist. | **RISK** | Extend Front Clamping Collar grip (`x = 25.4..29.2`, `3.8 mm` engagement) with **4 internal `0.15 mm` interference clamping ribs** (`Ø 15.1 mm` rib ID on `Ø 15.3 mm` split nose spigot) + rear PU sealing fillet chamfer. |
| **R2–R6 (P1)** | **Unused bottom bores, freeze-thaw ice, `Ø 10` adapter CTE, PA12/ASA porosity** | Water trapped in `0.15 mm` adapter gap or sump expands `+9%` on freeze; uncoated PA12/ASA wicks at `2.2 kPa`. | **RISK** | Bond `Ø 10` adapter outer/inner interface with silicone-free `Sikaflex-291i` (elastic `>200%` strain absorbs `0.08 mm` Al/PA12 CTE over `ΔT = 90 K`); round sump floor `R >= 1 mm`; enforce `2×` UV-blocking non-silicone PU/acrylic clearcoat on MJF PA12 (including seam & drain faces) or `5`-perimeter `100%`-infill ASA + internal epoxy wipe. |

---

## 2. Physical Water-Leakage & Wind-Driven Rain Squeeze-Through Bench Test Plan

*(CAD & simulation alone cannot certify IP65; execute on first printed EVT leg + `wind_tunnel` + `crown_base` and commit results to `bench/results/`.)*

| Test ID | Test Method | Pass Criteria |
| :--- | :--- | :--- |
| **W1 — Wind-Driven Rain Squeeze-Through** | Fully assembled coated leg (all nuts, Front Clamping Collar, potted pigtail, `3×` blind cap nuts, `1×` open cable nut), sprayed head-on and `60°` off-axis at **`>= 2.5 kPa` nozzle stagnation pressure** (`~64 m/s` equivalent) with **fluorescein UV dye** for `30 min`. | Zero UV-fluorescein traces inside dry B2B raceway, inside `Z = 0` perimeter gasket line, or inside `crown_base` / `pagoda` bores; blotter papers `100%` dry. |
| **W2 — Drain Sump Blow-Back** | Apply **`250 mm H₂O` (`2.45 kPa`)** dyed water pressure directly to the sheltered downward weep mouth for `10 min`. | Zero dye past internal `>= 12 mm` dam / PU potting well into top `M14` bore or B2B raceway. |
| **W3 — Freeze-Thaw Survival** | Mist transducer mouth & drain sump, run **`20×` cycles `-30 °C (4 h) ↔ +40 °C (2 h)`**, then repeat W1 spray. | Zero cracking at `Z = 0` seam, collar, or sump; seam gap growth `<= 0.05 mm`; W1 re-test `100%` dry. |
| **W4 — Thread Capillary Wicking** | Submerge bottom blind cap-nut & top nut seam lines in dyed water for `24 h`. | Zero dye above face O-ring groove or inside `Ø 8.0 mm` stud bore. |
| **W5 — Wet Insulation Resistance** | Immediately after W1, measure **`500 VDC` IR** between `Crown ↔ Main` harness conductors, transducer aluminum shell, and wet outer surface. | **`>= 100 MΩ`** on every pair. |
