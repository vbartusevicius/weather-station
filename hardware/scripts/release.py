"""Package a fabrication release from the stored layouts (`eda` container)."""

import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import assembly_drawing
import fab_outputs
import jlc_parts
import order_parts
import panelize
import pcbnew
import yaml

REPO = Path("/work")
sys.path.insert(0, str(REPO / "hardware/circuits"))
from product_spec import load_spec

SPEC = load_spec()
VARIANT = SPEC["active_variant"]
BOARDS = tuple(SPEC["variants"][VARIANT]["boards"])
LEGACY = tuple(SPEC["variants"][VARIANT].get("legacy_boards", ()))   # alternatives: own release folder + on the panel
RELEASE = SPEC["product"]["release"]


def assembly_parts_path():
    variant_list = REPO / "hardware/circuits/variants" / VARIANT / "assembly_parts.yaml"
    return variant_list if variant_list.exists() else REPO / "hardware/product/assembly_parts.yaml"


def run(*cmd):
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def layout_path(board):
    return REPO / "hardware/layout" / VARIANT / board / f"{board}.kicad_pcb"


def parts(board):
    return json.loads((REPO / "hardware/build" / VARIANT / board / "parts.json").read_text())


# Live = fresh JLCPCB / EasyEDA records and stock (local releases). CI sets JLC_LIVE=0 and checks against the
# committed snapshot hardware/product/jlc_reference.json: GitHub runners get blocked by lceda.cn / JLCPCB, and stock
# changes daily, so a live CI check fails at random.
LIVE = os.environ.get("JLC_LIVE", "1") != "0"


def assembly_checks(board, *, live=LIVE):
    return jlc_parts.check_board(pcbnew.LoadBoard(str(layout_path(board))), parts(board), live=live)


def gate(board, out, checks):
    report = out / "drc.json"
    run("kicad-cli", "pcb", "drc", "--format", "json", "--output", str(report),
        str(layout_path(board)))
    drc = json.loads(report.read_text())
    errors = [v for v in drc["violations"] if v["severity"] == "error"]
    unsourced = [p["ref"] for p in parts(board)
                 if not (p["assembly"] == "jlc" and p["lcsc"].startswith("C")
                         or p["assembly"] == "hand" and p["mpn"] or p["assembly"] == "none")]
    problems = [f"{len(errors)} DRC errors"] * bool(errors) \
        + [f"{len(drc['unconnected_items'])} unrouted"] * bool(drc["unconnected_items"]) \
        + [f"unsourced parts {unsourced}"] * bool(unsourced) \
        + [f"{c.ref} ({c.lcsc}): {problem}" for c in checks for problem in c.problems]
    return problems


def gerber_layers(pcb):
    copper = [pcbnew.LayerName(layer) for layer in pcb.GetEnabledLayers().CuStack()]
    return copper + ["F.Mask", "B.Mask", "F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "Edge.Cuts"]


def fab_files(board, out):
    """ODB++, Gerbers + drills + IPC-D-356, generic BOM / CPL (fab_outputs.py)."""
    fab_outputs.export_fab(layout_path(board), parts(board), out, board,
                           gerber_layers(pcbnew.LoadBoard(str(layout_path(board)))))


def assembly_files(board, out, checks):
    checks = [c for c in checks if c.assembly == "jlc"]
    by_ref = {p["ref"]: p for p in parts(board)}
    with open(out / f"{board}_bom_jlc.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writerows(jlc_parts.jlc_bom_rows(by_ref.values()))
    pcb = pcbnew.LoadBoard(str(layout_path(board)))
    with open(out / f"{board}_cpl_jlc.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in checks:
            layer = "Bottom" if pcb.FindFootprintByReference(c.ref).IsFlipped() else "Top"
            w.writerow([c.ref, f"{c.placement.x:.3f}mm", f"{c.placement.y:.3f}mm", layer, c.placement.rotation])
    turned, bottom = [], []
    with open(out / f"{board}_assembly_check.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "LCSC", "Manufacturer part", "JLCPCB footprint", "Layer",
                    "KiCad rotation", "JLCPCB rotation", "Stock", "Library", "Result"])
        for c in checks:
            fp = pcb.FindFootprintByReference(c.ref)
            kicad = round(fp.GetOrientationDegrees()) % 360
            layer = "Bottom" if fp.IsFlipped() else "Top"
            w.writerow([c.ref, c.lcsc, by_ref[c.ref]["mpn"], c.jlc_footprint, layer, kicad,
                        c.placement.rotation, c.stock, c.library, "lands pin for pin"])
            if c.placement.rotation != kicad:
                turned.append(c.ref)
            if fp.IsFlipped():
                bottom.append(c.ref)
    with open(out / f"{board}_hand_fit.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Manufacturer part", "Notes"])
        for p in sorted(by_ref.values(), key=lambda p: p["ref"]):
            if p["assembly"] == "hand":
                w.writerow([p["ref"], p["value"], p["mpn"], p["source"]])
    return turned, bottom


def release_board(board, root):
    out = root / board
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    checks = assembly_checks(board)
    problems = gate(board, out, checks)
    if problems:
        shutil.rmtree(out)
        return problems, ([], []), []
    for suffix in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        shutil.copy(layout_path(board).with_suffix(suffix), out)
    fab_files(board, out)
    assembly_drawing.write(board, out / f"{board}_assembly.pdf")   # hand-assembly drawing (every part labelled)
    placement = assembly_files(board, out, checks)
    step = REPO / "hardware/build" / VARIANT / board / f"{board}.step"
    run("kicad-cli", "pcb", "export", "step", "--grid-origin", "--subst-models", "--force",
        "--output", str(step), str(layout_path(board)))
    shutil.copy(step, out)
    run("python3", str(REPO / "hardware/scripts/render_board.py"), board, "release")
    renders = REPO / "hardware/build" / VARIANT / board / "render/release"
    shutil.copytree(renders, out / "renders", ignore=shutil.ignore_patterns("drc.json", "zoom_*"))
    return [], placement, checks


def write_readme(root):
    """Write the release-package README from the released panel, not a hand-maintained copy."""
    panel_size = "124.0 × 97.5 mm"
    panel_pcb = root / "panel" / "panel.kicad_pcb"
    if panel_pcb.exists():
        pcb = pcbnew.LoadBoard(str(panel_pcb))
        box = pcb.GetBoardEdgesBoundingBox()
        panel_size = f"{(box.GetWidth() - 100000) / 1e6:.1f} × {(box.GetHeight() - 100000) / 1e6:.1f} mm"
    text = f"""# AeroMet V1 Hardware Release Package (5-Board Panel + Separate rain_ring + 13-Part Enclosure)

Generated by `python3 hardware/scripts/build.py` (`release.py`) from `hardware/layout/v1/` and `mechanical/`: per-board
KiCad DRC reports (`<board>/drc.json`), ODB++ (AISLER; also PCBWay / Eurocircuits), Gerber X2 + drills + IPC-D-356
netlist, a generic MPN BOM and placement file (PCBWay, Eurocircuits), JLCPCB BOM / CPL, hand-fit lists,
STEP models and renders; every JLCPCB SMT part verified pin-for-pin against its EasyEDA footprint. Which file goes to
which fab house: [`docs/building.md`](../../../docs/building.md#3-ordering-the-pcbs-and-assembly). Design status and open prototype checks:
[`REVIEW_CHECKLIST.md`](../../../REVIEW_CHECKLIST.md); commissioning: [`CALIBRATION.md`](../../../CALIBRATION.md).

| Board | Size | Layers | Thickness | Role in the Station | Folder |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **Breakaway Panel (`panel`)** | **`{panel_size}`** | **4** | **`1.6 mm`** | **Five active board designs (`main`, `crown`, `dome`, `probe`, `power`) on one closed-frame mouse-bite panel, double-sided assembly. `dome_legacy` is not on the panel. Panel fiducials, tooling holes, rails and crossbars are already in the Gerbers.** | **`panel/`** |
| **1. `main`** | `32.0 × 52.0 mm` | 4 | `1.6 mm` | Right half of the base bay: 4-pole terminal `J1` (`12–32 V` + `RS-485 A/B`), `1.1 A` / `60 V` PTC, `SMAJ36A` TVS, `SS16` reverse-polarity diode, socketed `XIAO ESP32-C6`, `SP3485EN` RS-485 (separate TX / RX / DE, `390 Ω` fail-safe bias, `PSM712` TVS, optional `120 Ω` `R26`), `LSM6DS3TR-C` IMU, `ADS1115` heater monitor, `SW1` service button, crown control lines. Power nets `0.4 mm`. | `main/` |
| **2. `crown`** | `60 × 60 mm` (notched) | 4 | `1.6 mm` | `STM32G431RBT6` (I²C peripheral `0x2A`): 4× `UCC27524` H-bridge transducer drivers on `+12V_HEAT` with `BAV99` T/R isolation, `74HC4052` + `TLV9062` receive chain into the OPAMP1 PGA biased at VREF (PA3), piezo charge amplifier (22k / 1 nF anti-alias), `AS3935` + `MA5532-AE` on SPI1, `MMC5983MA` compass, `XC6206` LDO, dome socket `J10`, spare `+12V_HEAT` `J11`, SWD footprint `J12`. | `crown/` |
| **3. `dome`** | `Ø 15.6 mm` round | 4 | `1.6 mm` | UV / visible / NIR micro-PCB under the default stock uncoated `Ø 20.0 × 1.5 mm` double-domed sapphire crystal in the 4-spoke spider `crown` (alternative: flanged PTFE dome diffuser in `crown_ptfe`): `GUVB-C21SD` UV-B + `GUVA-C22SD` UV-A photodiodes, `TLV9062`, `ADS1115` (0x49), `TSL25911FN`, 4-pin B2B header `J1`. | `dome/` |
| `dome_legacy` | `Ø 13.6 mm` round | 4 | `1.6 mm` | Backup dome, same riser: `LTR-390UV-01` (discontinued), `TSL25911FN`, `GUVB-C31SM` (obsolete). Released separately (not on the panel, not in the order files). | `dome_legacy/` |
| **4. `probe`** | `14.0 × 56.0 mm` | 4 | `1.6 mm` | Vertical pagoda stem, bottom to top: `J1`, slot, `SHT40-AD1F-R2`, slot (no ground plane in its bridges), `SGP41-D-R4` + `BMP585`, `SCD41-D-R1` with the backside `0.42 W` heater and `LM2903` `−7.6 °C` thermostat. | `probe/` |
| **5. `power`** | `28.5 × 21.5 mm` | 4 | `1.6 mm` | Flat under `main`: 2× `TPS54360` (`743 kHz`) → `+5V` electronics and `+12V_HEAT` (probe heater, transducer drive), `AP2112K-3.3` → `+3V3_PROBE`, 10-pin JST-SH `J1` to main `J5`. | `power/` |
| **6. `rain_ring`** | `Ø 87.2 / ID 27.2 mm` | 2 | **`0.8 mm`** | **Ordered separately (white soldermask, 0% top copper):** acoustic rain roof bonded flush into the default 4-spoke PA12 spider `crown`; 4× `Ø 27 mm` `CEB-27D44` piezos on `B.Cu` (E/N/W/S, SW `AS3935` zone copper-free) wired via open C-arc traces to `J1` → `crown J6`. | `rain_ring/` |

Enclosure (`enclosure/`): assembled-position STL / STEP per part, `print/<plate>.stl` (8 print plates, the only files to
print), renders, and purchase drawings in `drawings/`: `sapphire_dome.svg` (default UV / light cover: stock uncoated
`Ø 20.0 × 1.5 mm` double-domed sapphire crystal for the 4-spoke spider `crown` top) and `ptfe_dome_lathe.svg` /
`ptfe_dome_cnc.svg` (alternative flanged PTFE domes for `crown_ptfe`, matching `ptfe_dome_<kind>.step` in the lathe frame).

Hand assembly: every board folder has `<board>_assembly.pdf`: one page per populated side (bottom mirrored, as seen
from below), every part with reference + value, a red dot on pin 1 (ICs, connectors, diodes), `[H]` on hand-fitted
parts, same value = same colour, large parts dashed (fit them last), and a value list with quantities and references.

Print process: the enclosure is designed for MJF / SLS PA12 (powder nylon, ~±0.3 mm), but **no part of it has been
printed yet** (no tested process). Design rules it follows (`mechanical/tests/test_print_rules.py`): snap beams ≤ 2.5 %
strain, hook undersides ≥ 0.3 mm above the board with a lead-in ramp, printed threads 0.30 mm flank clearance per side,
separate bodies on one plate ≥ 0.3 mm apart (reset button 0.40 mm), engraved marks ≥ 0.6 mm deep and ≥ 3 mm. Check on the
first print: clip snap force, thread fit (strut M12 + locknuts, probe sleeve M22, dome / window nuts M22), the three
bayonet joints locking, the reset button and umbrella moving freely, and the lock marks being readable.

## Parts orders for self-assembly (one complete station)

Generated by `hardware/scripts/order_parts.py` with every release (`release.py`); `hardware/tests/test_order_files.py`
fails when they differ from a fresh export. Live stock check: `python3 hardware/scripts/order_parts.py --check`.

| File | Upload to | Column mapping |
| :--- | :--- | :--- |
| `order_lcsc.csv` | lcsc.com → **BOM Tool** → Upload BOM | `LCSC Part Number` → *LCSC Part #*, `Quantity` → *Quantity*; optional `Manufacturer Part Number` → *MPN*, `Designators` → *Designator*, `Value` / `Footprint` → *Comment* / *Footprint*. Set the multiplier to 1 (one station); LCSC rounds each line up to its minimum order. |
| `order_elsewhere.csv` | by hand, per shop | electronics the LCSC store does not sell: `Mouser` / `Digi-Key` / `TME` columns (several numbers per shop separated by ` / `, the first preferred) + `Other sources`. General hardware (fasteners, O-rings, cable gland, coating, UV cover) and printed parts are only in `assembly_parts.csv` (column `Category`) |

`order_lcsc.csv` merges the active panel boards into one line per LCSC number (designators `board:ref`) and adds the off-board
parts whose `Part` names an LCSC number. `dome_legacy` is not panelled or ordered. JLCPCB numbers the LCSC store does not stock are swapped for verified store
numbers in `hardware/product/lcsc_store.yaml` (the board BOMs keep the JLCPCB numbers). Parts the LCSC store does not sell (Sensirion SCD41 / SGP41 / SHT40, AS3935) are listed in
`order_elsewhere.csv` with a verified distributor (TME / Farnell / RS) from the `elsewhere:` section of that file; for the Sensirion parts those lines are fallback/spare sources when JLCPCB assembly is used. Run `--check` before ordering:
store stock changes daily, and the check lists every line that cannot be ordered as it stands.
"""
    (root / "README.md").write_text(text)


def main(version, boards=BOARDS + LEGACY):
    root = REPO / "hardware/releases" / version
    root.mkdir(parents=True, exist_ok=True)
    failed = False
    board_checks = {}
    for board in boards:
        problems, (turned, bottom), checks = release_board(board, root)
        board_checks[board] = checks
        if problems:
            failed = True
            print(f"{board}: NOT released:", flush=True)
            for problem in problems:
                print(f"  {problem}", flush=True)
        else:
            print(f"{board}: released; every JLC part lands pin for pin. Rotation differs from KiCad's "
                  f"for {', '.join(turned) or 'none'}; bottom side: {', '.join(bottom) or 'none'} "
                  "(confirm these in JLCPCB's placement preview)")
    if not failed and set(BOARDS) <= set(boards):
        # legacy boards keep their single-board releases but are not panelled or ordered
        panel_boards = BOARDS
        panel_problems = panelize.build_panel(VARIANT, panel_boards, root, board_checks)
        if panel_problems:
            failed = True
            for problem in panel_problems:
                print(f"  {problem}")
    with open(root / "assembly_parts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Qty", "Category", "Part", "Description", "Source"])
        for p in yaml.safe_load(assembly_parts_path().read_text()):
            w.writerow([p["item"], p["qty"], p["category"], p["part"], p["description"], p["source"]])
    enclosure = REPO / "mechanical/build" / VARIANT
    if enclosure.exists():
        # print plates are regrouped over time (PRINT_GROUPS): drop plates the CAD build no longer produces
        shutil.rmtree(root / "enclosure" / "print", ignore_errors=True)
        shutil.rmtree(root / "enclosure" / "drawings", ignore_errors=True)
        # parts / renders renamed or retired in the CAD build (e.g. crown_dome -> crown) must not linger in the release
        for sub in ("", "renders"):
            for old in (root / "enclosure" / sub).glob("*.*"):
                if old.suffix in (".stl", ".step", ".png") and not (enclosure / sub / old.name).exists():
                    old.unlink()
        shutil.copytree(enclosure, root / "enclosure", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("fit_*.png", "front_legend.png", "*.3mf", "*_obj.zip"))
        for colour_model in (*(root / "enclosure").glob("*.3mf"), *(root / "enclosure").glob("*_obj.zip")):
            colour_model.unlink()   # colour 3D-print formats are no longer produced
    if not failed:
        order_parts.write(root)   # order_lcsc / order_elsewhere.csv for self-assembly
    write_readme(root)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else RELEASE, tuple(sys.argv[2:]) or BOARDS + LEGACY))
