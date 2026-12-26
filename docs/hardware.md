# AeroMet V1 — Hardware Reference

Sensors, the 13-part enclosure and the five-board 4-layer panel (+ separate `rain_ring`) in detail. Overview and pictures: [README](../README.md); ordering,
printing and weatherproofing: [building.md](building.md); bring-up and calibration: [CALIBRATION.md](../CALIBRATION.md).

## Measured Parameters & Hardware Architecture

<details>
<summary><b>Wind Speed & Direction</b> · 4 ultrasonic transducers, direct horizontal time of flight · 0–60 m/s, 0.1°</summary>

- **Sensor / circuit:** 4× `40 kHz` waterproof ultrasonic transducers (`Same Sky CUSA-TR65-065-2200-TH68` Ø 14 × 9 mm default, or optional Ø 10 × 7 mm via printed concentric adapters) + crown `STM32G431` (4× `UCC27524` H-bridge, ≈ `21.8 Vpp` 4-cycle `100 µs` bursts from `+12V_HEAT`, `BAV99` T/R isolation, `74HC4052` + `TLV9062` + PGA, 2 MSPS echo sampling, envelope + reciprocal cross-correlation timing)
- **Range & resolution:** `0–60 m/s` (`0.01 m/s`), `0–359.9°` (`0.1°`), `4 Hz`
- **Location & protection:** Horizontally face-to-face inside the 4 identical **RIBBON-BLADE v5** universal direct-path legs at N/E/S/W (`y = 151.0 mm`, direct face-to-face span **`D = 55.0 mm`**, `cos α = 1.0`, zero V-bounce reflector or reflector-heater PCB; `15°` convex snow/rain-shedding deck).

</details>

<details>
<summary><b>Compass & Mast Tilt</b> · MMC5983MA compass + LSM6DS3TR-C IMU · ±0.5° heading, ±0.1° tilt</summary>

- **Sensor / circuit:** `MEMSIC MMC5983MA` 18-bit AMR compass + `ST LSM6DS3TR-C` 6-axis IMU
- **Range & resolution:** `±0.5°` heading, `±0.1°` tilt
- **Location & protection:** Auto-aligns wind direction to North and subtracts pole vibration from the rain sensor.

</details>

<details>
<summary><b>Rain & Hail</b> · 4 piezo discs under the lid · 0–200 mm/h, hail size</summary>

- **Sensor / circuit:** 4× `Ø 27 mm` `Same Sky CEB-27D44` piezo discs (`4.6 kHz`, `16 nF`) bonded dry to the underside of the `0.8 mm` white FR-4 `rain_ring` acoustic roof PCB (E/N/W/S, wired in parallel via an open C-arc `B.Cu` pair to `rain_ring J1` → single `45 mm` JST-SH cable → `crown J6`, leaving the SW `AS3935` antenna quadrant copper- and brass-free) + `TLV9062` charge amp
- **Range & resolution:** `0–200 mm/h`, `0.01 mm` step, hail hit counter
- **Location & protection:** Sealed flush into the default 4-spoke PA12 spider `crown.stl` with silicone-free flexible polyurethane sealant (`Sikaflex-291i/221` in `0.6 mm` CTE shear channels); `0.8 mm` acoustic air gap over the 4 radial spider ribs (`45°, 135°, 225°, 315°`); `crown` PCB stays completely dry and unpotted.

</details>

<details>
<summary><b>UV-A/B, Solar & Night Sky</b> · GUVB-C21SD + GUVA-C22SD photodiodes + TSL25911 under a PTFE dome · UVI 0–16+, 0.0002–88 000 lx</summary>

- **Sensor / circuit:** Genicom `GUVB-C21SD` UV-B (`D1`) + `GUVA-C22SD` UV-A (`D2`) photodiodes → `TLV9062` transimpedance → `ADS1115` (I²C 0x49), + `ams OSRAM TSL25911FN` (`U2`). Backup board `dome_legacy`: `LTR-390UV-01` + `TSL25911FN` + `GUVB-C31SM`
- **Range & resolution:** `UVI 0–16+`, `0.00018–157,000 lx`, `NIR 700–1100 nm`
- **Location & protection:** Mounted on the elevated round `dome` PCB under the default stock uncoated `Ø 20.0 × 1.5 mm` double-domed synthetic sapphire watch crystal (`Al₂O₃`, Mohs 9, `~78–82%` UV-B, `~81–84%` UV-A, `~84–86%` visible; `optics_transmission ~0.82`) top-seated in the zero-lip central hub of the 4-spoke PA12 spider `crown` top (`0.4 mm` watch L-gasket + silicone-free PU micro-bead, no M22 nut, horizon view `<= -3°`). The alternative solid PA12 `crown_ptfe` top holds a turned flanged PTFE diffuser dome (lathe or CNC hemisphere, `~11%` diffuse transmission, `18 × 1.0 mm` O-ring + M22 nut). The UV-B photodiode is the UV-index source.

</details>

<details>
<summary><b>Temperature & Humidity</b> · Sensirion SHT40 · −40…+85 °C ±0.2 °C, 0–100 % RH</summary>

- **Sensor / circuit:** `Sensirion SHT40-AD1F-R2` with factory IP67 PTFE membrane
- **Range & resolution:** `-40..+85 °C` (`±0.2 °C`), `0–100% RH` (`±1.8%`)
- **Location & protection:** Bottom tip of `probe` PCB below a 2-stage milled thermal-slot cascade (three milled thermal slots total, with `In1.Cu` ground plane cut across both upper slot bridges, and the heater thermostat relocated to the top of the board `35–41 mm` away), exposed through a `4.6 × 4.6 mm` window in `probe_sleeve_front.stl`.

</details>

<details>
<summary><b>Barometric Pressure & Thunder</b> · Bosch BMP585 · 300–1250 hPa, thunder pressure waves</summary>

- **Sensor / circuit:** `Bosch BMP585` (gel-filled, liquid-resistant)
- **Range & resolution:** `300–1,250 hPa` (`±0.06 hPa` relative, `< 0.1 Pa RMS`), thunder pressure waves
- **Location & protection:** Middle section of `probe` PCB (`U5`) in the vented probe chamber, directly behind a sleeve vent slot; dynamic wind-pressure (Bernoulli) compensation.

</details>

<details>
<summary><b>Particulate Matter</b> · Plantower PMSA003I · PM1 / PM2.5 / PM10</summary>

- **Sensor / circuit:** `Plantower PMSA003I` (I²C, outdoor-proven fan + laser counter)
- **Range & resolution:** $\text{PM}_{1.0}, \text{PM}_{2.5}, \text{PM}_{10}$ (`µg/m³`)
- **Location & protection:** Lies face-down on the left half of the `base.stl` bay beside `main`, on two sealed duct chambers whose `1.2 mm` floor slits draw (front-left) and exhaust (rear-left) outside air only; harness to `main J4`.

</details>

<details>
<summary><b>VOC & NOx</b> · Sensirion SGP41 · VOC / NOx index 1–500</summary>

- **Sensor / circuit:** `Sensirion SGP41-D-R4` + Sensirion Gas Index Algorithm `3.2.3`
- **Range & resolution:** VOC Index (`1–500`), NOx Index (`1–500`)
- **Location & protection:** Middle section of `probe` PCB (`U2`) behind a sleeve vent slot.

</details>

<details>
<summary><b>True CO₂</b> · Sensirion SCD41 with winter heater · 400–5000 ppm</summary>

- **Sensor / circuit:** `Sensirion SCD41-D-R2` (rated `−10…+60 °C`) + closed-loop `−7.6 °C` backside heater (`2× 680 Ω 1206` on `+12V_HEAT`, `0.42 W`, + `LM2903` on `+12V_HEAT` with `~2.3 K` hysteresis + `TH1`; off above `−8 °C` so it cannot warm the SHT40 in the common winter range)
- **Range & resolution:** `400–5,000 ppm`
- **Location & protection:** Top section of `probe` PCB; backside pocket in `probe_sleeve_back.stl` traps warmth in winter.

</details>

<details>
<summary><b>Lightning Detector</b> · AS3935 + MA5532 ferrite antenna · 1–40 km</summary>

- **Sensor / circuit:** `ScioSense AS3935-BQFT` on the crown STM32 SPI bus + `Coilcraft MA5532-AE` `100 µH` ferrite-rod antenna / `2× 470 pF C0G` `500 kHz` tank (AS3935-AN04; no copper under the antenna, automatic `TUN_CAP` tuning; events during a transducer burst are flagged)
- **Range & resolution:** `1–40 km` storm distance & strike count
- **Location & protection:** SW edge of the `crown` PCB, far from the base-bay bucks and the ESP32.

</details>

<details>
<summary><b>Power & Connectivity</b> · 12–32 V input, 2 bucks, ESP32-C6, RS-485 · Wi-Fi + 115 200 bps</summary>

- **Sensor / circuit:** `KF250-3.5-4P` terminal (`J1`, `60 V` PTC + `SMAJ36A` TVS) + `power` board (`U1` `TPS54360` `60 V` `3.5 A` `+5V` buck at `610 kHz` with `10 µH / 4.5 A` molded inductor feeding both electronics and `U2` `MT3608` `1.2 MHz` `+5V → +12V` boost rated to `0.75 A / 9 W` continuous with `0.75 A` PTC short-circuit isolation) + `XIAO ESP32-C6` + `SP3485EN` RS-485 (+ `SM712` surge TVS)
- **Range & resolution:** `12–32 V DC`, Wi-Fi 6 (`+20.5 dBm` + U.FL dipole) + `115,200 bps` RS-485
- **Location & protection:** All 4 wires of the roof cable (`VIN+`, `GND`, `RS485_A`, `RS485_B`) terminate in `main J1`.

</details>


---

## Modular 3D-Printed Enclosure (`hardware/releases/v1/enclosure/`)

The enclosure is split into **13 modular parts** printed from 8 print plates: `base`, `orings`, `pagoda`, `wind_tunnel`, `probe_sleeve` (front + back), `mast_clamp` (+ `mast_shims`), `struts` (+ `transducer_adapters`), `crown` (+ `crown_ptfe` + `crown_base`) in [`enclosure/print/`](../hardware/releases/v1/enclosure/print/) — every body laid out `≥ 6 mm` apart; never print the assembled multi-body STLs) using **8-lug Push-Turn-Click Bayonet Interlocks (`20.5°` / `~19 mm` turn travel with O-ring pre-load and a `0.47 mm` anti-unscrew detent step)** on the three main outer housing rings so internal wires never twist during assembly, while using **true right-hand helical screw threads** on the `probe_sleeve` bottom watertight bulkhead, the 4 split-C struts, and the optional PTFE UV-dome retainer nut.

<details>
<summary><b>1. base</b> · Sealed lower electronics bay</summary>

<img src="../hardware/releases/v1/enclosure/renders/base.png" width="320" align="right" alt="1. base">

**Files:** [`base.stl`](../hardware/releases/v1/enclosure/base.stl) · [`base.step`](../hardware/releases/v1/enclosure/base.step) · [bay floor](../hardware/releases/v1/enclosure/renders/base_floor.png) · [underside](../hardware/releases/v1/enclosure/renders/base_underside.png)

Sealed lower electronics bay: `main` PCB on the right half, the `PMSA003I` particulate module lying face-down on the left half on two sealed duct chambers (floor slits to the outside, 2 snap hooks). The bay is `15 mm` taller than the original design (`y = 34.5..85.2 mm`): `power` board `6 mm` above the floor, `main` `9.8 mm` above the power board's inductors, PMSA003I face `11 mm` above the floor on tall duct chambers with a roofed intake duct reaching `6 mm` further from the exhaust. Includes an **internal conical Drip Umbrella Canopy (`y = 69.2..74.0 mm`)** over the `main` PCB, a **bottom-protruding REBOOT / FACTORY-RESET button plunger (`x = +18.5, z = -20.0 mm` under `SW1`; captive, laid out on `print/base.stl`; its bore is not sealed)**, 4× 4-slit `1.2 mm` bottom micro-grilles + perimeter weep drains, 8 free-standing PCB edge snap-clips (4 for `main`, 4 for `power`, each ≥ 1 mm clear of the wall so it can flex), (no antenna cradle: stick the U.FL dipole to the inner wall with its adhesive), a center `M12 / PG7` cable-gland hole, and 8 external bayonet lugs (`y = 81.4..84.9 mm`). Every part above the base is listed in its design coordinates below and sits `15 mm` higher when assembled.
<br clear="right">

</details>

<details>
<summary><b>2. mast_clamp</b> · Detachable front pole saddle (40 mm tall, 6× Ø 6.4 mm M6 bolt holes in 3 rows) with flat outer seating…</summary>

<img src="../hardware/releases/v1/enclosure/renders/mast_clamp.png" width="320" align="right" alt="2. mast_clamp">

**Files:** [`mast_clamp.stl`](../hardware/releases/v1/enclosure/mast_clamp.stl) · [`mast_clamp.step`](../hardware/releases/v1/enclosure/mast_clamp.step)

Detachable front pole saddle (`40 mm` tall, `6× Ø 6.4 mm` M6 bolt holes in 3 rows) with flat outer seating faces for M6 bolts and `Ø 12 mm` washers. `31 mm` pole engagement, `2.0 mm` closing travel: grips `Ø 32–34 mm` poles directly, `Ø 24–32 mm` poles with the `mast_shims` (part 11).
<br clear="right">

</details>

<details>
<summary><b>3. orings</b> · Five elastomeric rings (buy standard EPDM/NBR 70A O-rings; TPU prints are a fallback)</summary>

<img src="../hardware/releases/v1/enclosure/renders/orings.png" width="320" align="right" alt="3. orings">

**Files:** [`orings.stl`](../hardware/releases/v1/enclosure/orings.stl) · [`orings.step`](../hardware/releases/v1/enclosure/orings.step)

Five elastomeric rings (buy standard EPDM/NBR 70A O-rings; TPU prints are a fallback): three `88 × 2.0 mm` bayonet face seals (`base ↔ pagoda`, `pagoda ↔ wind_tunnel`, `crown_base ↔ crown`; glands give `15 %` squeeze at rest and `38 %` while pushing through the detent — a `1.5 mm` ring does not seal), one `21 × 1.5 mm` `probe_sleeve` bottom seal, and one `18 × 1.0 mm` UV-dome flange seal (`crown_sapphire` uses a `0.4 mm` watch L-gasket or perimeter PU adhesive instead).
<br clear="right">

</details>

<details>
<summary><b>4. probe_sleeve_back</b> · Rear half of the probe PCB cartridge</summary>

<img src="../hardware/releases/v1/enclosure/renders/probe_sleeve_back.png" width="320" align="right" alt="4. probe_sleeve_back">

**Files:** [`probe_sleeve_back.stl`](../hardware/releases/v1/enclosure/probe_sleeve_back.stl) · [`probe_sleeve_back.step`](../hardware/releases/v1/enclosure/probe_sleeve_back.step)

Rear half of the `probe` PCB cartridge. Features a close-fitting (`0.10 mm` clearance) PCB pinch dam with a grease/sealant reservoir groove at the bottom, a dedicated `12.6 × 3.35 mm` vertical rear cable conduit for the 10-wire `crown` cable, a smooth press-fit top spigot, and the rear half of the bottom ISO `M22 × 1.5` helical thread.
<br clear="right">

</details>

<details>
<summary><b>5. probe_sleeve_front</b> · Front half of the probe cartridge</summary>

<img src="../hardware/releases/v1/enclosure/renders/probe_sleeve_front.png" width="320" align="right" alt="5. probe_sleeve_front">

**Files:** [`probe_sleeve_front.stl`](../hardware/releases/v1/enclosure/probe_sleeve_front.stl) · [`probe_sleeve_front.step`](../hardware/releases/v1/enclosure/probe_sleeve_front.step)

Front half of the `probe` cartridge. Fully encloses `probe J1` on the front (zero external notch), pinches within `0.10 mm` of the PCB above `J1` with a grease/glue groove, screws watertight into `pagoda`'s bottom deck via the ISO `M22 × 1.5` helical thread, and press-fits into `pagoda`'s upper collar. Air reaches the sensors through a `4.6 × 4.6 mm` `SHT40` window, a uniform grid of 6 slots over the `SGP41` / `BMP585` (slot at `y = 96.5`) and the `SCD41` above them, and 6 side slots per side that let the shield airflow cross the upper chamber.
<br clear="right">

</details>

<details>
<summary><b>6. pagoda</b> · Bolted 5-plate Stevenson radiation shield (y = 66.9..123.9 mm)</summary>

<img src="../hardware/releases/v1/enclosure/renders/pagoda.png" width="320" align="right" alt="6. pagoda">

**Files:** [`pagoda.stl`](../hardware/releases/v1/enclosure/pagoda.stl) · [`pagoda.step`](../hardware/releases/v1/enclosure/pagoda.step)

Bolted 5-plate Stevenson radiation shield (`y = 66.9..123.9 mm`). Clamped by 4× DIN 7984 low-head `M6 × 55 mm` stainless through-bolts (`at r = 20.5 mm`; a standard ISO 4762 head hits the `reflector` board) inside `Ø 10.0 mm OD / Ø 6.2 mm ID` spacer columns, `1.6 mm`-thick louver blades with interlocking male/female spigots and recessed top bolt-head wells, plus **4× 3-slit `1.2 mm` top ventilation & moisture-dissipation micro-grilles** sheltered under the 5th louver.
<br clear="right">

</details>

<details>
<summary><b>7. wind_tunnel</b> · 15° convex anti-multipath snow/rain-shedding deck (y = 120.6..135.4 mm)</summary>

<img src="../hardware/releases/v1/enclosure/renders/wind_tunnel.png" width="320" align="right" alt="7. wind_tunnel">

**Files:** [`wind_tunnel.stl`](../hardware/releases/v1/enclosure/wind_tunnel.stl) · [`wind_tunnel.step`](../hardware/releases/v1/enclosure/wind_tunnel.step)

Convex `15°` anti-multipath wind-tunnel floor deck (`y = 120.6..135.4 mm`, no reflector heater PCB). Locks onto `pagoda.stl` via an 8-lug internal Push-Turn-Click bayonet whose skirt leaves a `10.4 mm` service gap above the pagoda deck, deflects off-axis ultrasonic rays outward to eliminate floor multipath, sheds snow/rain naturally, and carries four keyed `M14` leg sockets at N/E/S/W (`r = 33.2 mm`, clear of the `45°` pagoda M6 bolts) so the crown cable passes straight from `probe_sleeve_back` up through the South (`270°`) universal leg.
<br clear="right">

</details>

<details>
<summary><b>8. struts</b> · Four identical universal RIBBON-BLADE v5 Z=0 radial-split direct-path transducer legs (M14×1.75 hollow studs)</summary>

<img src="../hardware/releases/v1/enclosure/renders/struts.png" width="320" align="right" alt="8. struts">

**Files:** [`struts.stl`](../hardware/releases/v1/enclosure/struts.stl) · [`struts.step`](../hardware/releases/v1/enclosure/struts.step)

Four identical universal **RIBBON-BLADE v5** `Z = 0` radial-split hollow legs strictly within `Ø 96.0 mm` (`R <= 48.0 mm`), each consisting of a Left Half + Right Half clamped `360°` by top & bottom printed **`M14 × 1.75` ring locknuts (`Ø 17.8 mm` OD)** and a 1-piece mid-span **Front Clamping Collar** (`3.8 mm` axial grip over the `r = 8.65 mm` split nose spigot). Every leg contains: a `360°`-enclosed horizontal transducer pocket (`D = 55.0 mm` face-to-face, `0.75 mm` front silicone-free PU sealing trough + EPDM acoustic decoupling rings), a **`3.8 mm`-deep open rear pin & wire-bend bay**, a **`1.2 mm` solid watertight bulkhead**, a **`3.6 × 8.0 mm` (`28.8 mm²`) dry board-to-board wire raceway** (fits pre-crimped 28 AWG 12-pin JST-SH leads!), a fully enclosed continuous `Z = 0` perimeter sealing groove (`0.85 mm` inner land + `1.1 × 0.9 mm` EPDM/PU groove + `0.95 mm` unbroken outer skin at `R = 48.0 mm`), a sheltered external gravity drain weep mouth exiting above the `15°` convex `wind_tunnel` dome (`32 mm` vertical anti-blowback isolation, zero holes through the `wind_tunnel` deck), and an integral wet/dry upper `M14` bore partition (`Ø 8.0 mm` stud bore) with an `8 mm`-deep PU water-block potting well for the transducer pigtail. Three unused bottom `M14` studs seal with closed-bottom **`M14` blind cap nuts** (`ID 12 × 1.0 mm` EPDM seat); the South cable leg uses one open-bottom **`M14` pass-through ring nut**.
<br clear="right">

</details>

<details>
<summary><b>9. crown_base</b> · Lower crown PCB tray & M14 leg socket ring (y = 171.2..189.8 mm)</summary>

<img src="../hardware/releases/v1/enclosure/renders/crown_base.png" width="320" align="right" alt="9. crown_base">

**Files:** [`crown_base.stl`](../hardware/releases/v1/enclosure/crown_base.stl) · [`crown_base.step`](../hardware/releases/v1/enclosure/crown_base.step)

Lower `crown` PCB tray (`y = 171.2..189.8 mm`) with a shallow convex anti-multipath underside (all four `29°` tilted ceiling barrels removed). Open on top so you can seat the four `ID 15 × 1.5 mm` stud face O-rings, tighten the four top `M14 × 1.75` ring locknuts (`3.0 mm` below the `crown` PCB), plug `J2..J5` and `J1` through the N/E/S/W PCB notches, and lock on `crown.stl` via the upper `Ø 88 mm` O-ring and 8-lug Push-Turn-Click bayonet (`20.5°` turn).
<br clear="right">

</details>

<details>
<summary><b>10. crown</b> · Removable top piezo rain & UV dome lid (y = 186.5..198.0 mm)</summary>

<img src="../hardware/releases/v1/enclosure/renders/crown.png" width="320" align="right" alt="10. crown">

**Files:** [`crown.stl`](../hardware/releases/v1/enclosure/crown.stl) · [`crown.step`](../hardware/releases/v1/enclosure/crown.step)

Removable top piezo rain & UV dome lid (`y = 186.5..198.0 mm`). Locks onto `crown_base.stl` via an 8-lug internal Push-Turn-Click bayonet. **Two crown tops** (both on the `crown` print plate): `crown` (**default**) is a 1-piece **4-spoke PA12 spider frame** whose 4 radial structural ribs (`45°/135°/225°/315°`, `0.8 mm` acoustic air gap underneath) hold the centered zero-lip sapphire bezel (`Ø 20.9 × 0.8 mm` pocket for a stock uncoated `Ø 20.0 × 1.5 mm` double-domed sapphire watch crystal in a `0.4 mm` watch L-gasket, horizon view ≤ −3°, no M22 nut, [drawing](../hardware/releases/v1/enclosure/drawings/sapphire_dome.svg)) and recessed inner/outer shelves bonding the `0.8 mm` white FR-4 `rain_ring` PCB (`OD 87.2 / ID 27.2 mm`, 4× `Ø 27 mm` `CEB-27D44` piezos dry underneath at E/N/W/S) with flush silicone-free flexible PU sealant (`Sikaflex-291i/221` in `0.6 mm` CTE shear channels). [`crown_ptfe`](../hardware/releases/v1/enclosure/crown_ptfe.stl) (alternative) is the solid PA12 dome lid for a turned flanged PTFE diffuser dome (lathe or CNC hemisphere, `18 × 1.0 mm` O-ring + M22 nut; [lathe drawing](../hardware/releases/v1/enclosure/drawings/ptfe_dome_lathe.svg) / [STEP](../hardware/releases/v1/enclosure/ptfe_dome_lathe.step), [CNC drawing](../hardware/releases/v1/enclosure/drawings/ptfe_dome_cnc.svg) / [STEP](../hardware/releases/v1/enclosure/ptfe_dome_cnc.step); [renders](../hardware/releases/v1/enclosure/renders/crown_ptfe.png), [CNC](../hardware/releases/v1/enclosure/renders/crown_dome_cnc.png)).
<br clear="right">

</details>

<details>
<summary><b>11. mast_shims</b> · Four pairs of split reducer half-shells (1 / 2 / 3 / 4 mm wall, 31 mm tall) for Ø 30–32, 28–30, 26–28 and…</summary>

**Files:** [`mast_shims.stl`](../hardware/releases/v1/enclosure/mast_shims.stl) · [`mast_shims.step`](../hardware/releases/v1/enclosure/mast_shims.step)

Four pairs of split reducer half-shells (`1 / 2 / 3 / 4 mm` wall, `31 mm` tall) for `Ø 30–32`, `28–30`, `26–28` and `24–26 mm` poles.

</details>

<details>
<summary><b>12. transducer_adapters</b> · Four concentric Ø 10 × 7 mm → Ø 14 × 9 mm adapter sleeves for optional Ø 10 mm transducers</summary>

**Files:** [`transducer_adapters.stl`](../hardware/releases/v1/enclosure/transducer_adapters.stl) · [`transducer_adapters.step`](../hardware/releases/v1/enclosure/transducer_adapters.step)

Four printed concentric adapter sleeves (`Ø 14.0 × 9.0 mm` OD with `2.0 mm` rear pin shoulder) that seat optional `Ø 10 × 7 mm` transducers at the exact same `D = 55.0 mm` radiating plane as the default `Ø 14 × 9 mm` Same Sky `CUSA-TR65-065-2200-TH68` cans inside the universal RIBBON-BLADE v5 legs.

</details>


---

## 5-Board 4-Layer PCB Stack on One Breakaway Panel (`hardware/releases/v1/`)

All five active 4-layer `1.6 mm` PCBs (`crown`, `main`, `probe`, `power`, `dome`) are packed onto one **`124.0 × 97.5 mm` closed-frame mouse-bite breakaway panel** (`0 DRC errors`, 75 consolidated BOM lines, 199 SMT placements, 5 mm rails/crossbars, fiducials and tooling holes; the `rain_ring` 0.8 mm 2-layer board is ordered separately). `dome_legacy` keeps its own single-board release but is not panelled or ordered. The round `dome` uses two opposite outline-following chord tabs. `power` has a compliant tab only on its left edge: every other edge is blocked by SMT courtyards (best bottom-edge courtyard clearance 0.54 mm), so this residual mechanical limitation is recorded in `panel_support.json` rather than hidden by a violating tab. Each board also has its own release folder (Gerbers, BOM, CPL).

| Panel Top (`panel/renders/top.svg`) | Panel Bottom (`panel/renders/bottom.svg`) |
| :---: | :---: |
| ![Panel Top](../hardware/releases/v1/panel/renders/top.svg) | ![Panel Bottom](../hardware/releases/v1/panel/renders/bottom.svg) |

<details>
<summary><b>1. main</b> · 32.0 × 52.0 mm</summary>

4-pole terminal `J1` (`12–32 V` + `RS-485 A/B`), `1.1 A` / `60 V` PTC fuse, `SMAJ36A` TVS, `SM712` RS-485 TVS, `J5` power-board cable (`VIN_PROT` out, `+5V` / `+12V_HEAT` in), `SS14` Schottky (USB back-feed block), socketed `Seeed XIAO ESP32-C6`, `SP3485EN` RS-485 transceiver (separate TX / RX / DE, `390 Ω` fail-safe bias, optional `120 Ω` terminator `R26`), `LSM6DS3TR-C` IMU, crown reset / boot / IRQ lines, `SW1` service button on `GPIO1`, and `ADS1115` power monitor (`1 Ω` probe CO₂ heater shunt + `+12V_HEAT` / `+5V` rails).

[`hardware/releases/v1/main/`](../hardware/releases/v1/main/) · [Top SVG](../hardware/releases/v1/main/renders/top.svg) · [Bottom SVG](../hardware/releases/v1/main/renders/bottom.svg) · [circuit source (SKiDL)](../hardware/circuits/variants/v1/main.py)

</details>

<details>
<summary><b>2. crown</b> · 60 × 60 mm (N/E/S/W M14 wire-access notches)</summary>

`STM32G431RBT6` I²C peripheral (`0x2A`, firmware `0.4.0` in `crown/`, reflashed by the ESP32 through the ROM I²C bootloader; SWD debug port `J12` (Tag-Connect TC2030-NL footprint, optional: a blank crown is flashed by the station)), 4× `UCC27524` H-bridge drivers + `BAV99` T/R isolation (4-cycle `100 µs` bursts), transducer headers `J2..J5` (1 = A, 2 = B), AC-coupled receive → `74HC4052` → `TLV9062` → STM32 PGA / ADC, 4× piezo headers (`J6..J9`) + charge amplifier, `AS3935` + `MA5532-AE` lightning antenna (SPI), `MMC5983MA` compass, `XC6206` 3.3 V LDO, center 4-pin B2B socket `J10` (`to dome`).

[`hardware/releases/v1/crown/`](../hardware/releases/v1/crown/) · [Top SVG](../hardware/releases/v1/crown/renders/top.svg) · [Bottom SVG](../hardware/releases/v1/crown/renders/bottom.svg) · [circuit source (SKiDL)](../hardware/circuits/variants/v1/crown.py)

</details>

<details>
<summary><b>3. dome</b> · Ø 15.6 mm round (backup: dome_legacy, Ø 13.6 mm)</summary>

Elevated UV, visible & NIR micro-PCB under the stock uncoated `Ø 20.0 × 1.5 mm` double-domed sapphire watch crystal in the 4-spoke spider `crown` (alternative: flanged PTFE dome diffuser in `crown_ptfe`): `GUVB-C21SD` (`D1`, UV-B), `TSL25911FN` (`U2`) and `GUVA-C22SD` (`D2`, UV-A) in a row on `F.Cu`, with the `TLV9062` transimpedance stage, `ADS1115` (0x49) and resistors (all below the 1.0 mm sensor tops); every ceramic capacitor and the 4-pin B2B header `J1` on `B.Cu`. The backup `dome_legacy` (Ø 13.6 mm, `LTR-390UV-01` + `TSL25911FN` + `GUVB-C31SM`) uses the same riser.

[`hardware/releases/v1/dome/`](../hardware/releases/v1/dome/) · [Top SVG](../hardware/releases/v1/dome/renders/top.svg) · [Bottom SVG](../hardware/releases/v1/dome/renders/bottom.svg) · [circuit source (SKiDL)](../hardware/circuits/variants/v1/dome.py)

</details>

<details>
<summary><b>4. probe</b> · 14.0 × 56.0 mm</summary>

Vertical pagoda stem, bottom to top: `SHT40-AD1F-R2` (`Temp/RH`) between slot 1 and slot 2, `SGP41-D-R4` ($\text{VOC}/\text{NO}_x$) + `BMP585` barometer, slot 3 (`y = 31.6..32.8 mm`), `SCD41-D-R2` ($\text{CO}_2$, `y = 39.2 mm`) with the backside `0.42 W` parallel heater (`2× 680 Ω 1206` on `+12V_HEAT`) + `TH1` NTC, and the `LM2903`/`AO3400A` `−8.1 °C` thermostat relocated into the vacated upper `J2` zone (`y = 48.5..55.3 mm`, `35–41 mm` above `SHT40`); `In1.Cu` ground plane is cut across both upper slot bridges (slots 2 and 3) to form a 2-stage thermal-isolation cascade.

[`hardware/releases/v1/probe/`](../hardware/releases/v1/probe/) · [Top SVG](../hardware/releases/v1/probe/renders/top.svg) · [Bottom SVG](../hardware/releases/v1/probe/renders/bottom.svg) · [circuit source (SKiDL)](../hardware/circuits/variants/v1/probe.py)

</details>

<details>
<summary><b>5. power</b> · 28.5 × 21.5 mm</summary>

Two-rail supply lying flat under `main` (power stages on top, small-signal parts on the bottom): `U1` `TPS54360` `4.5–60 V`, `3.5 A / 17.5 W` buck at `610 kHz` (EN divider `330k/47k`: starts at about `9.2 V`, stops at about `8.1 V`, and keeps EN below its `8.4 V` absolute maximum at the `58.1 V` TVS clamp) (`10 µH / 4.5 A` `FXL0630-100-M` molded inductor, 2× `47 µF`) → `+5V` (sized for both the `<= 0.8 A` electronics load and up to `2.05 A` input current for the `+12V` boost, `<= 2.85 A` total); `U2` `MT3608` `1.2 MHz`, `4 A`-switch `+5V → +12.07 V` boost (unified `10 µH` `FXL0630-100-M`, `SS36`, 2× `22 µF 25 V`, and `0.75 A / 33 V` `1812` PTC `F1`) → `+12V_HEAT` (delivers up to `0.75 A / 9.0 W` continuous for the `0.42 W` probe CO₂ heater, crown ultrasonic H-bridge drivers, and optional V2.1 face de-icers on spare crown `J11`, holds regulated `12.07 V` even down to `12.0 V` roof input, and isolates external shorts via `F1` so `+5V` electronics stay up); `U3` `AP2112K-3.3` LDO → `+3V3_PROBE`, a dedicated rail for the probe sensors (SCD41 measurement peaks no longer load the XIAO regulator). 10-pin JST-SH `J1` along the top edge (half of it past `main`'s edge; plug it before fitting `main`), cabled to `main J5`; switch nodes, VIN and outputs are top-layer copper pours.

[`hardware/releases/v1/power/`](../hardware/releases/v1/power/) · [Top SVG](../hardware/releases/v1/power/renders/top.svg) · [circuit source (SKiDL)](../hardware/circuits/variants/v1/power.py)

</details>
