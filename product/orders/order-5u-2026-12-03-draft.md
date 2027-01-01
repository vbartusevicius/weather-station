# Procurement Pack (GATED DRAFT) — AeroMet V1 Roof Weather Station (Qty 5 Panels / 5 EVT Builds)

- **Release date:** 2027-01-01 (`crown`, `power`, `dome` and the panel have new layouts; do not order older board files)
- **Order status:** **GATED DRAFT — owner review and checkout quote required before payment; do not pay from this file**
- **Gate basis:** `product/reviews/gate-P2_EVT-2027-01-01.md`; first EVT board order requires only electrical, assembly, supply and owner-safety gates by owner decision of 2026-12-26
- **JLCPCB stock:** `product/orders/stock-jlc-2026-12-28.csv` (every ordered line in stock; `C3659362` 164, pre-order at about `$21.17`)
- **Stock at other shops:** `product/orders/stock-2026-12-26.csv` (101 data rows; no numbered LCSC/JLC line is short at the qty-5 + spare need; C3659362 still requires the documented pre-order step)
- **Estimated production cash:** about **EUR 2,394** for 5 units before vendor checkout/shipping quote differences (`product/economics.yaml`, est.)

---

## Critical assembly warning

**Zero silicone anywhere in the station.** Do not buy RTV silicone or silicone grease: siloxane vapour poisons `SGP41` and drifts `SHT40`. Use silicone-free polyurethane/acrylic conformal coating and PTFE grease or polyurethane sealant only.

## 1. JLCPCB PCB + PCBA order

### Order A — five-board panel

Upload together as one atomic set from `hardware/releases/v1/panel/`:

- `panel_gerbers.zip`
- `panel_bom_jlc.csv`
- `panel_cpl_jlc.csv`

Settings:

- **Panel size:** `124.0 × 97.5 mm` outer frame, customer-panelised closed frame with mouse bites
- **Boards on panel:** `main`, `crown`, `dome`, `probe`, `power` — five different designs, one of each per panel
- **Stackup:** 4-layer FR-4, `1.6 mm`, **ENIG**, `1 oz outer / 0.5 oz inner`, impedance profile `JLC04161H-7628`, tented vias
- **PCBA:** Standard, double-sided, **199 placements = 104 top + 95 bottom**
- **BOM:** 74 consolidated LCSC lines, 33 Basic + 41 Extended
- **Quantity:** 5 panels. Confirm the extra-design fee for 5 designs in checkout before payment.
- **Do not DNP for stock:** no numbered JLC line is short in the 2026-12-26 live check. `MMC5983MA C404329` is now JLC stock 23,931 for need 7; do not use the obsolete December 3 DNP instruction.
- **SCD41 pre-order before PCBA:** `probe U1` is JLC-assembled as `SCD41-D-R1` / `C3659362`. Live JLC check 2026-12-26 showed stock 186, estimated lead time 3 days, estimated `$20.3916`, with a **Pre-order** action. Pre-order at least 7 pieces for five panels, wait for them in **My Parts Lib**, select them for U1, and re-check price/stock before payment. Do not use `C3659294` (`-D-R2`, stock 1). Hand-reflow is only the fallback procedure in `docs/building.md`. JLC-assembled `U402 SGP41` and `U403 SHT40` remain in the panel BOM/CPL.
- **Order remark for assembly:** `No board wash or ultrasonic cleaning (open gas, humidity and pressure sensors). Reflow the bottom side first and the top side with SCD41 last.`
- Inspect the JLC placement preview of every part again before payment, even if an older upload was checked: the layouts are new. Look at bottom-side rotations and the polarized sensor/connector orientations listed in the release output.

Panel support evidence (`panel_support.json`): every panel board has at least two tabs on two sides and maximum point-to-tab distance ≤ 45 mm when measured on the real outlines: main 29.913 mm, crown 43.993 mm, dome 10.744 mm, probe 32.157 mm, power 29.501 mm.

### Order B — rain ring

Upload `hardware/releases/v1/rain_ring/rain_ring_gerbers.zip`, `rain_ring_bom_jlc.csv`, and `rain_ring_cpl_jlc.csv` as a separate small board order:

- 2-layer FR-4, **0.8 mm**, white solder mask if available, ENIG preferred for outdoor exposure
- One SMT connector `J1 C160388`; piezo discs are hand-fitted, not part of PCBA
- Quantity 5 plus any panelization/spares offered without extra tooling cost

`dome_legacy` is **not ordered** and is not on the panel. Its single-board release remains only as a legacy alternative.

## 2. LCSC owner-purchase / spare BOM

`hardware/releases/v1/order_lcsc.csv` is the consolidated self-assembly/spare LCSC BOM for one station, multiplied to the qty-5 need in `stock-2026-12-26.csv` (+10% passive attrition, +2 active/hand-fit spares). Important verified substitutions/status:

- `10 MΩ 0805`: use **`C2778934` / `HV05W8F1005T5E`** (not `C26108`); LCSC 11,000 / JLC 11,130 in stock.
- `1 Ω 0805`: use **`C2758646` / `NQ05W8F100KT5E`** for the LCSC store because `C25271` store stock is zero; same 1 Ω ±1% 125 mW 150 V 0805 rating, 4,800 store stock.
- `47 µF 10 V X5R 1206`: use **`C6119971` / `CGA1206X5R476M100NT`** for the LCSC store because `C96123` store stock is zero; same capacitance/rating/X5R class, 45,270 store stock. JLC assembly stock for the original `C96123` remains sufficient.
- `MMC5983MA C404329`: 23,692 LCSC / 23,931 JLC — no longer critical.
- `STM32G431RBT6 C431633`: 923 LCSC / 936 JLC — sufficient.
- No numbered LCSC line in the stock CSV is below need. Treat lines marked UNKNOWN in the CSV as external distributor lines, not LCSC lines.

## 3. External distributor cart

Quantities below are the qty-5 +2 spare need unless noted. Live details and source URLs are in `stock-2026-12-26.csv`.

| Item | Need | Buy |
| --- | ---: | --- |
| Seeed XIAO ESP32-C6 `113991254` + 1×7 pin headers (or pre-soldered `102010636`) | 7 | Antratek / Seeed direct; the pre-soldered version is out at Digi-Key |
| Samtec **`CES-107-01-G-S`** XIAO sockets (not `-02`: its tails reach 4 mm below the board) | 12 | Digi-Key (230 stock) |
| Samtec `TSW-104-08-G-S` dome riser header, pins cut to 4.0–4.5 mm on both sides | 7 | Digi-Key / Mouser (stock not checked; any 1×4 2.54 mm header with ≥ 4 mm pins on both sides fits) |
| Genicom `GUVB-C21SD` UV-B photodiode | 7 | Digi-Key `2096-GUVB-C21SDCT-ND` (in stock; exact qty not exposed) |
| Genicom `GUVA-C22SD` UV-A photodiode | 7 | Digi-Key `2096-GUVA-C22SDCT-ND` (2,682 stock) |
| ScioSense `AS3935-BQFT` (JLCPCB lists it as discontinued: buy spares now) | 7 | Digi-Key `AS3935-BQFTCT-ND` (1,233 stock) |
| Coilcraft `MA5532-AEB/D` 100 µH antenna | 7 | Coilcraft direct (2,416 stock); Mouser is EU/LT-restricted |
| Same Sky `CUSA-TR65-065-2200-TH68` IP68 ultrasonic transceivers | 22 | Digi-Key `2223-CUSA-TR65-065-2200-TH68-ND` (about 283–298 stock) |
| Same Sky `CEB-27D44` 27 mm piezo rain discs | 22 | Digi-Key `102-1127-ND` (4,114 stock) or Mouser `490-CEB-27D44` |
| Sensirion `SCD41-D-R1` fallback only | 7 | Not needed if the JLCPCB `C3659362` pre-order reaches My Parts Lib. Fallbacks: TME `SCD41-D-R1` (63–68 stock, `$28.53`) or Digi-Key (`$22.39`, in stock). |
| Plantower `PMSA003I` bare module | 7 | Adafruit 4505 direct (in stock; exact qty not public). Mouser `485-4505` has only 4, so do not rely on Mouser alone. |
| Samtec PM harness | 7 | Exact `FFSD-05-D-05.91-01-N` is out; use the same-series longer **`FFSD-05-D-06.00-01-N`** (4,578 Samtec stock), cut to length. |
| Double-domed sapphire 20.0 mm crystal | 7 | McCaw / Jules Borel / equivalent uncoated sapphire; no AR coating. McCaw lists in stock at `$25.95`. |
| `SGP41-D-R4` / `SHT40-AD1F-R2` fallback only | 7 each | Not needed if JLCPCB populates them. Fallbacks: Symmetry `SGP41` 151 stock and `SHT40` 857 stock; TME/Farnell also list stock. |

## 4. Harnesses, fasteners, seals, enclosure, optics

- Crown cable `main J2 ↔ crown J1`: 300 mm, 12 **loose** 28–30 AWG wires, insulation ≤ 0.8 mm, no round jacket, JST SH `SHR-12V-S-B` both ends. The wires lie in the open raceway of the North leg.
- Probe jumper `main J3 ↔ probe J1`: 130 mm; power jumper `main J5 ↔ power J1`: 60 mm. Both 10-pin JST SH, pin 1 to pin 1.
- Rain ring `rain_ring J1 ↔ crown J6`: 60 mm 2-pin JST SH.
- PMSA harness: keep the IDC socket on the module, cut the other end and crimp four wires into `ZHR-6` exactly as `assembly_parts.csv` specifies.
- Fasteners: 4× `M6×55 DIN 7984` low-head screws, 4× ISO 4032 M6 nuts, 6× M6×35 mast bolts, 12× M6 washers, 6× M6 locknuts, plus stainless M3 board screws per `assembly_parts.csv`.
- O-rings per station: 3× `ID 90 × CS 2.0 mm`, 11× `ID 15 × CS 1.5 mm` (8 leg studs, 3 cap nuts), 8× `ID 13 × CS 1.0 mm` (transducers), 1× `ID 21 × CS 1.5 mm`, 1× `ID 18 × CS 1.0 mm` for the alternative PTFE cover.
- Cable gland: LAPP `S2507` (SKINTOP SL-M 12×1.5 black, cable Ø 3.5–7 mm) with the brass locknut `52103000`. Not `S2607`: it clamps only up to Ø 5 mm.
- Enclosure: print/order the 8 plates in `hardware/releases/v1/enclosure/print/` in MJF/SLS PA12 or UV-stabilized ASA. Never use brittle indoor resin. Exterior white/UV-resistant coating is required for PA12.
- Bring-up tools: ST-Link and Tag-Connect `TC2030-CTX-NL` (crown `J12`).
- **Print the pagoda, `wind_tunnel` and `orings` first** and try the bayonet joint before printing the other plates.
- Default optical cover is the sapphire crystal. Ask the shop for its total height, edge thickness and coating first: it needs `Ø 20.0 mm`, `1.0–1.5 mm` edge, `~4 mm` total height, no AR coating. The PTFE dome is an alternative and still needs a real turning/CNC quote.

## 5. Checkout gates before payment

1. Upload the exact atomic panel Gerber/BOM/CPL set and inspect JLCPCB's 3D placement preview.
2. Confirm live checkout totals for the panel, rain_ring, JLC3DP/enclosure, and PTFE alternative; snapshot prices in this pack or a new review.
3. Confirm no substitutions were silently made by JLCPCB for `SGP41`, `SHT40`, `MMC5983MA`, `STM32G431`, the ultrasonic driver, or the power regulators.
4. Commit/tag the exact release used for the order.
5. Keep silicone products out of the same assembly area and order.
