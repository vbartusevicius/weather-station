# AeroMet V1 — Building: Ordering, Printing, Weatherproofing & Harnesses

Part details: [hardware.md](hardware.md). After assembly: first flash and bring-up in [CALIBRATION.md](../CALIBRATION.md).

## Ordering: 3D printing (JLC3DP) and PCB / PCBA (AISLER, PCBWay, Eurocircuits, JLCPCB)

### 1. Ordering the Structural Plastic Parts (upload the 8 plates in `enclosure/print/`)

| Method | Process & Material to Select | Surface / Slicer Settings | Why |
| :--- | :--- | :--- | :--- |
| **Option A: JLC3DP Industrial Printing (Recommended)** | **MJF (Multi-Jet Fusion) `PA12-HP Nylon`** or **SLS `PA1172 / PA12 Nylon`**<br>*(Do NOT pick standard SLA 8000/9000 resin — UV sunlight makes SLA resin brittle outdoors)* | **Color:** Natural Grey (or Dyed Black for `base`/`mast_clamp`), then spray outside of `pagoda`/`crown` with 2 coats of **white UV-resistant acrylic/polyurethane clear-coat**.<br>*Upload the print plates from `enclosure/print/` (`base.stl`, `pagoda.stl`, `struts.stl`, …: each part's bodies laid out `≥ 6 mm` apart on the bed): the assembled `base.stl`, `pagoda.stl`, `struts.stl` and `mast_shims.stl` contain several bodies only `0.1–0.4 mm` apart that would fuse.* | MJF/SLS `PA12` has `100%` isotropic z-strength (threads and bayonet lugs never delaminate), `±0.15 mm` accuracy, and survives `-40..+120 °C`. |
| **Option B: Local FDM Printer (or JLC3DP FDM)** | **UV-Stabilized `ASA` Filament** (`Polymaker Polylite ASA` White / Titanium Grey) | **Nozzle:** `0.4 mm` · **Layer height:** `0.16 mm` (`0.12 mm` on threads)<br>**Wall loops:** `4` (`1.6 mm`) · **Top/Bottom shells:** `5` · **Infill:** `35%` Gyroid<br>**Supports:** expect supports for the base clip hooks, the crown_base transducer barrels and the umbrella; lay the 8 C-strut halves flat on their backs. | `ASA` is inherently UV-stable and weather-resistant; `0.16 mm` layers print the `45°` `M12 × 1.75` and `M22 × 1.5` helical threads cleanly. |

**FDM print orientation** (MJF / SLS need no supports and print the plates as laid out; prefer them for `wind_tunnel`: its deck underside is the sealing face of the cap nuts, and FDM prints it as an `88 mm` bridge that must be sanded flat and coated):

| Plate | Orientation | Supports |
| :--- | :--- | :--- |
| `base` | open bay up | clip hooks, cable window edge; print the umbrella and reset button upside down |
| `pagoda` | each louver plate upside down (blade top on the bed) | the labyrinth skirts and drip lips |
| `wind_tunnel` | cone up | none (bayonet slots bridge) |
| `probe_sleeve` | each half on its flat inner face | none |
| `mast_clamp` | ears flat | none; shims standing up |
| `struts` | RIBBON-BLADE v5 leg halves flat on their `Z = 0` split faces; `M14` ring/cap nuts & Front Clamping Collars flat; `Ø 10` adapters standing | under the cap-nut flanges |
| `crown` | `crown_base` floor down, `crown` lid dome up | lid bayonet lugs only (no tilted barrels!) |
| `orings` | flat | none (TPU) |

### 2. Ordering / Printing the Elastomeric O-Rings (`orings.stl`)

- **Option A — Standard Off-the-Shelf Silicone-Free EPDM Rubber O-Rings (Best Long-Term Seal):**
  - `3×` **`ID 90 mm × CS 2.0 mm`** (`OD 94 mm`, EPDM 70A) for `base ↔ pagoda`, `pagoda ↔ wind_tunnel`, and `crown_base ↔ crown` bayonet joints (the glands are sized for `2.0 mm`).
  - `8×` **`ID 15 mm × CS 1.5 mm`** (EPDM 70A) for the top and bottom `M14` universal-leg stud face seals (`1.08 mm` groove depth → `28%` squeeze).
  - `3×` more **`ID 15 mm × CS 1.5 mm`** (EPDM 70A) in the flange groove of the three closed-bottom `M14` blind cap nuts sealing the unused E/S/W bottom bores; tighten each nut until its rim touches the deck. Before fitting, measure the printed groove depth of legs and cap nuts: `1.00–1.25 mm` is good; if it is shallower, scrape it, do not force the nut. These three are not in `orings.stl`: buy them, or print three more leg rings.
  - `8×` **`ID 13 mm × CS 1.0 mm`** (`20%` squeeze in the `0.8 mm` gap, EPDM 60A, strictly silicone-free) radial acoustic decoupling rings for the 4× `Ø 14 × 9 mm` transducer cans (plus `Ø 1.0 mm` EPDM cord or silicone-free `Sikaflex-291i` PU bead in the `Z = 0` perimeter sealing groove of each leg).
  - `1×` **`ID 21 mm × CS 1.5 mm`** (`OD 24 mm`, EPDM 70A) for the `probe_sleeve ↔ pagoda` bottom M22 bulkhead.
  - `1×` **`ID 18 mm × CS 1.0 mm`** (`OD 20 mm`, EPDM 70A), squeezed flat on the PTFE dome flange if using the alternative `crown_ptfe` top (the default 4-spoke spider `crown` uses a `0.4 mm` watch L-gasket + flexible silicone-free PU sealant `Sikaflex-291i/221` for the sapphire crystal and `rain_ring` PCB).
- **Option B — 3D-Printing `orings.stl`:**
  - **Local FDM:** Print `orings.stl` in **TPU 90A or 95A** (`0.12 mm` layer height, `100%` concentric infill, `3` wall loops, `25 mm/s` speed).
  - **JLC3DP:** Upload `orings.stl` and select **DLP Flexible Resin / Elastomer (Shore 70A–80A Black)**.

### 3. Ordering the PCBs and assembly

### Which files to upload where

Every board folder (and `panel/`) carries the same set; pick by fab house:

| File | AISLER | PCBWay | Eurocircuits | JLCPCB |
| :--- | :---: | :---: | :---: | :---: |
| `<board>_odb.zip`: ODB++ (layers, drills, netlist, components with MPN) | **PCB + assembly** (Gerbers cannot be assembled there) | accepted | accepted | — |
| `<board>_gerbers.zip`: Gerber X2 + Excellon PTH / NPTH + IPC-D-356 netlist | bare boards | **PCB** | **PCB** | **PCB** |
| `<board>_bom.csv`: qty, designators, value, package, SMD / THT, manufacturer, MPN, LCSC, assembly | (read from the ODB++) | **BOM** | **BOM** | — |
| `<board>_cpl.csv`: KiCad position file, mm, both sides | (read from the ODB++) | **centroid** | **CPL** | — |
| `<board>_bom_jlc.csv` / `_cpl_jlc.csv`: LCSC numbers, JLC rotations | — | — | — | **BOM / CPL** |
| `<board>_hand_fit.csv`: parts JLCPCB does not stock | — | — | — | hand-fit |

- **Panel or single boards?** The breakaway `panel` suits JLCPCB and PCBWay ("panel by customer"). AISLER and
  Eurocircuits panelise themselves: order the active five boards (plus `rain_ring` or legacy alternatives where needed) individually there (each folder has the full set).
- **Parts:** the generic BOM lists every part by MPN. The `assembly` column marks the few that JLCPCB does not stock
  (`AS3935`, `MA5532-AE`, `GUVB-C21SD`, `GUVA-C22SD`, XIAO): turn-key houses usually source them by MPN; otherwise
  supply them or fit them by hand.
- **Rotations:** `_cpl.csv` uses KiCad's convention (what PCBWay and Eurocircuits expect from a KiCad design);
  `_cpl_jlc.csv` is already corrected for JLCPCB's footprints. Check the placement preview of each house.
- **Same board settings everywhere:** 4 layers, FR-4, `1.6 mm`, ENIG, 1 oz outer / 0.5 oz inner, tented vias (below).

#### Breakaway panel (`hardware/releases/v1/panel/`) at JLCPCB

1. **PCB Fabrication Settings (`panel/panel_gerbers.zip`):**
   - **Base Material:** `FR-4` · **Layers:** `4` · **Dimensions:** panel `124.0 × 97.5 mm` ("Panel by Customer"; the panel already includes 5 mm rails, fiducials and tooling holes)
   - **PCB Thickness:** **`1.6 mm`** *(required — `probe_sleeve` slots, snap-clips and standoffs are sized for `1.6 mm`)*
   - **Surface Finish:** **`ENIG (Immersion Gold)`** *(essential for outdoor corrosion resistance on `probe`, `dome`, and `crown` instead of HASL tin/lead)*
   - **Order remark for assembly:** `No board wash or ultrasonic cleaning (open gas, humidity and pressure sensors). Reflow the bottom side first and the top side with SCD41 last.`
   - **Impedance Control:** `Yes` → **`JLC04161H-7628`** (`4-layer 1.6 mm` standard stackup)
   - **Copper Weight:** `1 oz` outer / `0.5 oz` inner (main board `VIN` / heater power tracks are `0.4 mm`, sized for `0.5 oz` inner layers) · **Via Covering:** **`Tented`** (or **Epoxy Filled & Capped** for maximum moisture protection)

#### SCD41 CO2 sensor sourcing and fallback hand-fit

**First choice — JLCPCB pre-order / My Parts Lib, checked live 2026-12-26** (`https://jlcpcb.com/parts/2nd/Sensors/Gas_Sensors_3296` and the part page): `SCD41-D-R1` / `C3659362` is an Extended part shown as **stock 186**, **estimated lead time 3 days**, **estimated unit price `$20.3916`**, minimum 1, with a **Pre-order** action. The direct part page notes that purchased parts are stored in the buyer's JLCPCB parts library for future PCBA orders and cannot be shipped separately. `SCD41-D-R2` / `C3659294` was shown as **stock 1**, lead time 9 days, estimated `$18.6981`, so do not use it for five panels. `-D-R1` and `-D-R2` are the same SCD41 sensor in different factory reel quantities (60 vs 600 pcs), not different electrical parts. Pre-order at least **7** pieces for the 5-panel EVT build (5 + assembly attrition/spares), wait until they appear in **My Parts Lib**, select/match `probe U1` there in the PCBA parts page, and re-check stock/price immediately before payment because these values are live vendor data.

**Fallback — owner hand-fit only if the pre-order route is unavailable.** The LGA pads are hidden, so this is a controlled hot-plate rework, not an iron job:

1. Observe ESD and MSL3 handling. Do **not** remove, wet, imprint or obstruct the white protective membrane on the metal cap; the notched membrane corner is the pin-1 marker. Do not shear the cap.
2. If JLCPCB leaves solder bumps on the empty pads, level them first with a fine soldering-iron tip, wick and no-clean flux while the sensor is absent. Clean the empty board if needed, then let it dry fully. After the sensor is placed there is **no board wash**.
3. Flux the PCB pads with a thin layer of no-clean flux. If paste is needed, use only a very thin, even film on the pads; excess paste floats or skews the large LGA. Align the pin-1 notch/corner to the board pin-1 mark using the silk/fab outline.
4. Use a temperature-controlled hot plate from below, with a thermocouple on the PCB beside U1. Follow Sensirion's current maximum reflow envelope: average ramp-up **< 3 °C/s**, time above `220 °C` liquidus **< 60 s**, peak **≤ 245 °C for < 30 s**, ramp-down **< 4 °C/s** while above liquidus. Treat `235 °C` as the conservative process target because older SCD4x revisions used that lower maximum. Never use vapor-phase reflow. If hot air is needed to start collapse, use low flow around the part, never a hot jet onto the membrane.
5. Let the board cool without force air directly into the sensor. Do not wash, ultrasonic-clean, or solvent-clean after placement. Keep conformal coating off the membrane/aperture as marked. Expect minor temporary CO2 accuracy deviation after reflow; Sensirion states full accuracy returns within at most five days.
6. Verify by I2C scan/readout rather than visual joint inspection: a missing or non-answering SCD41 must not stop the rest of the station. Firmware publishes `air_quality.co2_ppm` as `null` and the Web UI shows `—`; the regression is `test_pipeline_missing_sensors_publish_null_not_defaults` (`station/tests/unit/test_station/test_main.cpp`).

2. **Weatherproofing Exposed PCBs (`probe`, `dome`, `crown`) & Universal Leg Sealing:**
   - After assembly and testing, brush or spray a **non-silicone polyurethane or acrylic conformal coating** (`Humiseal 1A33`, `Electrolube URC` or `MG Chemicals 419D` acrylic) across both sides of `main`, `power`, `probe`, `crown`, and the underside of `dome`. Solder the disc wires to `rain_ring` first, then coat all of its bare copper: `TP1`–`TP4`, the `J1` solder joints and the ring tracks (not the inside of `J1`). Keep it out of all connectors, the `main` `J1` terminal, the XIAO sockets and the `SW1` button.
   - **Universal leg waterproofing (all 4 legs, strictly silicone-free `Sikaflex-291i` PU):** (a) apply `2×` coats of UV-blocking non-silicone PU/acrylic clearcoat on all MJF PA12 surfaces including `Z = 0` mating faces and drain interiors (or `5`-perimeter `100%`-infill ASA + internal epoxy wipe); (b) run a continuous `Ø 1.0 mm` EPDM cord or `Sikaflex-291i` bead in the `Z = 0` perimeter groove around the dry B2B raceway and both `M14` stud bosses, let the cord run out through the leg end faces and trim it flush, **and coat the full `Z = 0` faces of both leg ends (the last `6 mm` at top and bottom) with `Sikaflex-291i`, wiped flush in the O-ring grooves: the cord alone does not stop water that enters the seam beside the O-ring, and the open North nut would let it drip into the station**; (c) pot the `8 mm`-deep upper transducer pigtail water-block well (strip `10 mm` jacket so PU seals individual strands against capillary wicking); (d) apply a continuous `Sikaflex-291i` fillet in the `0.75 mm` front transducer/adapter rim trough, inside the Front Clamping Collar's 4 PU bondline pockets + `0.6 mm` rear sealing chamfer, inside the `Ø 10` adapter's inner front chamfer / `0.35 mm` CTE cushion groove & outer trough (if using `Ø 10` cans — absorbs `0.08 mm` Al/PA12 CTE over `ΔT = 90 K`), and on the last 2 turns of every `M14` nut before torquing (`product/reviews/waterproofing-audit-2026-12-16.md`).
   - **Tighten the `M14` nuts by hand force only:** two opposite `2.2 mm` wide, `0.9 mm` deep slots take an adjustable two-pin spanner (`Ø 2 mm` pins) or a `2 mm` steel strip `17 mm` wide with a central notch `14 mm` wide and `2.5 mm` deep (the stud end stands proud of the slots; cut it deeper where a cable passes). Fit the four bottom nuts from below **before** the pagoda goes on, and the four top nuts from above **before** the crown board goes in.
   - **Keep-Out Windows (`F.SilkS` / `B.SilkS` boxes marked on the boards):** Keep conformal coating **OFF** the optical/gas/pressure apertures of `SHT40` (`probe U3`), `SCD41` (`probe U1`), `SGP41` (`probe U2`), `BMP585` (`probe U5`), the light sensors on top of `dome` (`D1`, `D2`, `U2`), and the connector pins (`J1..J11`).
   - Fill the `2.0 mm` sealant groove (`y = 77.2..79.2 mm`) inside `probe_sleeve_front` + `probe_sleeve_back` with a **silicone-free sealant** (PTFE grease such as `Krytox GPL 205`, or a 2-part polyurethane potting resin) before closing the two sleeve halves around the `probe` PCB.
   - **Never use silicone (RTV, silicone grease, Molykote 111) anywhere inside the station:** siloxane vapours permanently poison the `SGP41` MOX gas sensor and drift the `SHT40` (Sensirion handling guidelines).

### 4. Mast, Cables & Harnesses

* **Mast:** hollow tube, `Ø 32–34 mm` outside (or `Ø 24–32 mm` with `mast_shims`), **inside diameter ≥ `18 mm`**: the
  cable-gland dome nut reaches below the pole stop into the tube and the supply / RS-485 cable runs down inside it
  (e.g. `33.7 × 3.2 mm` steel pipe, ID `27.3 mm`).
* **Harnesses** (all JST pin 1 ↔ pin 1, straight-through):

| Harness | Ends | Length | Conductors / pinout |
| :--- | :--- | :--- | :--- |
| Crown cable | main `J2` ↔ crown `J1`, JST SH 12-pin (`SHR-12V-S-B`) | `300 mm`, 12 **loose** 28–30 AWG wires, insulation `≤ 0.8 mm`. No round jacket: the raceway in the leg is only `2.4 mm` deep in its slanted sections | 1–2 `+12V_HEAT`, 3–4 `GND`, 5 `+5V`, 6 `GND`, 7 `SDA`, 8 `GND`, 9 `SCL`, 10 `CROWN_IRQ`, 11 `CROWN_NRST`, 12 `CROWN_BOOT0`; lay flat, in two layers of six, into the open `Z = 0` clamshell raceway of the North (`270°`) universal leg before closing |
| Probe jumper | main `J3` ↔ probe `J1`, JST SH 10-pin (`SHR-10V-S-B`) | `130 mm` | 1–2 `+12V_HEAT`, 3–6 `GND`, 7 `+3V3_PROBE`, 8 `CO2_HEAT_RTN`, 9 `SDA`, 10 `SCL` |
| Power jumper | main `J5` ↔ power `J1`, JST SH 10-pin (`SHR-10V-S-B`) | `60 mm` | 1–2 `VIN_PROT`, 3–4 `GND`, 5–6 `+5V`, 7–8 `+12V_HEAT`, 9 `GND`, 10 `+3V3_PROBE` |
| PM sensor | main `J4` JST ZH 6-pin (`ZHR-6`) → PMSA003I `2 × 5` `1.27 mm` IDC | `100 mm` | ZH 1 `+5V` → module 1+2, ZH 2 `GND` → 3+4, ZH 3 `SDA` → 9, ZH 4 `SCL` → 7; module 5, 6, 8, 10 open |
| Transducers ×4 | crown `J2..J5` JST SH 2-pin (`SHR-02V-S-B`) | pigtail; feed the crimped wires through the `Ø 3.4 mm` floor hole first, then push them into the housing (the housing does not pass) | 1 = A, 2 = B (driven differentially, neither is ground; keep all four the same way round) |
| Rain ring cable | crown `J6` ↔ `rain_ring J1`, JST SH 2-pin (`SHR-02V-S-B` both ends) | `60 mm` twisted | 1 = `PIEZO_IN`, 2 = `GND`; combines all 4× `CEB-27D44` discs via the `rain_ring` `B.Cu` open C-arc pair |

* **XIAO:** cut the header pins to `3–4 mm` and flash it over USB **before** `main` goes into the case: its USB-C socket
  faces away from `J1` and cannot be reached there. Later updates go over Wi-Fi.
* **Antenna:** plug the U.FL antenna (`C152350`) into the XIAO **before** seating it in its sockets. The firmware always uses
  the external antenna, so without it Wi-Fi hardly works. Stick the antenna to the inner bay wall above the umbrella, away
  from `main`.
* **Cable gland:** LAPP `S2507` for a cable of `Ø 3.5–7 mm`, with the brass locknut `52103000` (`15 mm` across flats). The
  `17 mm` plastic locknut does not fit the hex seat.
* **Dome riser:** crown `J10` and dome `J1` are the same socket, joined by a loose `1 × 4` pin header with its pins cut to
  `4.0–4.5 mm` on both sides. The sockets are **not keyed**: put dome `J1` pin 1 over crown `J10` pin 1 and check
  `3V3`–`GND` with a meter before power-up. Turned round, `3V3` meets `SCL`.
* **UV photodiodes (`GUVB-C21SD`, `GUVA-C22SD`):** before reflow, confirm with a diode tester that the marked side is the
  cathode; it belongs on pad 2.
* **Crown programming:** the first flash or a recovery needs a `TC2030-CTX-NL` cable and an ST-Link on crown `J12`. Try the
  I2C update from the XIAO on one crown before assembling all of them.
* **UV cover, `rain_ring` PCB & hand-fit parts:** the default crown (`crown.stl`) is the 4-spoke PA12 spider lid with a
  stock uncoated double-domed sapphire watch crystal `Ø 20.0 × 1.5 mm` (`drawings/sapphire_dome.svg`; order transparent
  WITHOUT AR coating — watch AR coatings cut UV-B) seated in a `0.4 mm` watch L-gasket, plus the separate `0.8 mm`
  2-layer white-soldermask FR-4 **`rain_ring`** PCB (`hardware/releases/v1/rain_ring/`, order separately from the
  `1.6 mm` 4-layer panel) bonded flush with flexible silicone-free PU sealant (`Sikaflex-291i/221`) in the `0.6 mm`
  radial shear channels. The alternative solid PA12 `crown_ptfe` top takes a custom-turned flanged PTFE dome
  (`ptfe_dome_lathe.step` / `ptfe_dome_cnc.step`). `AS3935-BQFT`,
  `MA5532-AE`, `GUVB-C21SD` and `GUVA-C22SD` are not stocked by JLCPCB: buy them (Digi-Key / Mouser) and either
  consign them to JLCPCB or use its Global Sourcing so they are placed with the rest; see `REVIEW_CHECKLIST.md` B2 / B5
  for current stock, prices and the per-station budget. `SCD41-D-R1` is the JLCPCB pre-order exception documented
  above, not a routine hand-fit part.

### 5. Final Assembly Order

**Directions:** everything follows the North leg, the one with the open nut and the crown cable. Turn the `crown` board so that
its silkscreen **N** points to that leg, and the **N** of `rain_ring` to the N of `crown`. The boards also fit turned by 90°,
and the wind direction would then be wrong. The lock marks of base, pagoda and `wind_tunnel` stand in one line. The three
bayonet joints lock **counter-clockwise** seen from above; the M22 and M14 threads are normal right-hand threads.

The order matters: some parts only pass before the next one is fitted. Dry-fit every joint without sealant first.

1. **Base:** fit the reset button and the cable gland with the supply cable. Then fit `power` and `main` with the power
   jumper. `J1` has its wire holes at the edge of the board. Seen from above with North up, its wires are, from West to East:
   **`B-`, `A+`, `GND`, `+V` (12–32 V)**. Check them twice, because in reverse order the supply reaches the RS-485 pins. Wiring `J1`
   before `main` is clipped in is easier. Then fit the PM sensor on its `2.0 mm` foam. Leave the
   umbrella out until step 7.
2. **Probe:** plug the probe jumper into `probe` `J1`, close the two sleeve halves around the board, and lower the sleeve
   into the pagoda's **bottom deck from above**, before stacking the louver plates (it does not pass from below). Put the
   `21 × 1.5 mm` ring on it and screw it in, about three turns.
3. **Pagoda:** stack the louver plates and fit the four `M6` through-bolts.
4. **Legs:** thread the transducer wires, lay the crown cable in the North leg, and close the halves with sealant and the
   front collars. Put the O-rings in and push the feet into the `wind_tunnel` deck. Fit the bottom nuts: the open nut on
   the North leg, cap nuts on the other three. The 12-pin housing passes the open nut only **on end**, not flat.
5. **Crown tray:** put the top O-rings in, lower `crown_base` over the four studs, feed the wires through and tighten the
   four top nuts. Then clip in the `crown` board and plug in its cables.
6. **Join `wind_tunnel` to the pagoda:** put a `90 × 2.0 mm` ring in the groove of the lower part (also in steps 7 and 8), run the crown cable down the rear conduit of the probe sleeve, push down, and turn
   until it clicks.
7. **Join the pagoda to the base:** hold the pagoda just above the base and pass the crown cable and the probe jumper through
   the window of the loose umbrella. Plug them into `main` `J2` and `J3`, and loop the slack **below** both sockets, so that water
   on a cable drips off before it reaches them. Lead the antenna cable up through the gap at the edge of the umbrella. Set the
   umbrella in turned by 10°, and lock it counter-clockwise. Keep both cables clear of the north-east `M6` bolt of the pagoda: its
   tip ends `1.8 mm` above the rim of the window and can cut them. Push the pagoda down, and turn until it clicks.
8. **Cover:** fit the dome riser and `dome`, plug in the rain cable, and lock the crown lid.
9. **Mast:** put the top `M6` clamp bolt on the east side in from the cradle side (head next to the reset button hole, nut on the
   clamp). From the other side its tip blocks the pen that presses the reset button.
