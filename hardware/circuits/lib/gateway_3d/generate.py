"""STEP models for the project parts KiCad ships no 3D model for.

The STEP files next to this script are library assets referenced by
hardware/scripts/layout.py; rerun after changing a body size (`cad` container):

    python3 hardware/circuits/lib/gateway_3d/generate.py
"""

from pathlib import Path

import cadquery as cq

OUT_DIR = Path(__file__).resolve().parent

C_CHARCOAL = cq.Color(0.11, 0.11, 0.13)
C_BLACK = cq.Color(0.06, 0.06, 0.08)
C_SILVER = cq.Color(0.46, 0.48, 0.52)
C_ALU = cq.Color(0.56, 0.58, 0.62)
C_SHIELD = cq.Color(0.50, 0.51, 0.54)
C_COPPER = cq.Color(0.55, 0.26, 0.10)
C_GOLD = cq.Color(0.75, 0.60, 0.18)
C_BLACK_PCB = cq.Color(0.025, 0.025, 0.03)
C_GREEN_TERM = cq.Color(0.08, 0.46, 0.20)
C_IVORY = cq.Color(0.76, 0.74, 0.68)
C_WHITE = cq.Color(0.82, 0.82, 0.84)
C_GREEN_FUSE = cq.Color(0.08, 0.30, 0.15)

PARTS = {
    "TerminalBlock_Kefa_KF142R-5.08-2P": (11.7, 14.2, 11.1),
    "LED_SK6805-EC15_1.5x1.5mm": (1.5, 1.5, 0.65),
    "Sensirion_SHT45_DFN-4": (1.5, 1.5, 0.5),
    "Bosch_BMP581_LGA-10": (2.0, 2.0, 0.75),
    "Bosch_BMP585_LGA-9": (3.25, 3.25, 1.96),
    "Sensirion_SGP41_DFN-6": (2.4, 2.4, 0.9),
    "Vishay_VEML7700-TT": (6.8, 2.35, 3.0),
    "LiteOn_LTR-390UV-01": (2.0, 2.0, 0.7),
    "AMS_TSL25911FN": (2.0, 2.4, 0.65),
    "GenUV_GUVB-C31SM": (2.0, 2.3, 1.4),
    "ST_LIS2MDLTR_LGA-12": (2.0, 2.0, 0.7),
    "ST_LSM6DS3TR-C_LGA-14": (2.5, 3.0, 0.86),
    "ScioSense_AS3935_QFN-16": (4.0, 4.0, 0.9),
    "TI_SN74LVC2G04_SOT-23-6": (2.9, 2.8, 1.15),
    "HX_PM2.54-1x4P-RA-SMD": (10.16, 8.5, 2.5),
    "MEMSIC_MMC5603NJ_WLCSP-4": (0.8, 0.8, 0.5),
}


def _export_asm(name: str, parts: list[tuple[cq.Workplane, cq.Color]]) -> Path:
    asm = cq.Assembly()
    for idx, (solid, color) in enumerate(parts):
        asm.add(solid, name=f"p{idx}", color=color)
    step_path = OUT_DIR / f"{name}.step"
    asm.save(str(step_path), exportType="STEP")
    print(f"  {name} -> {step_path.name}")
    return step_path


def _merged(shapes: list[cq.Workplane]) -> cq.Workplane:
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound([s.val() for s in shapes])])


def _box(w: float, d: float, h: float, at: tuple[float, float, float] = (0, 0, 0)) -> cq.Workplane:
    return cq.Workplane("XY").box(w, d, h, centered=(True, True, False)).translate(at)


def make_leadless(name: str, w: float, d: float, h: float):
    """Moulded sensor or chip without leads, with its pin 1 dot."""
    dot = min(w, d) * 0.1
    mark = cq.Workplane("XY").circle(dot).extrude(0.01).translate((-w / 2 + 3 * dot, d / 2 - 3 * dot, h))
    _export_asm(name, [(_box(w, d, h), C_CHARCOAL), (mark, C_IVORY)])


def make_gull_wing(name: str, pins: int, pitch: float, span: float, body: tuple[float, float, float]):
    """SOIC / VSSOP turned as these footprints are, pin 1 front left; `span` is lead tip to lead tip."""
    w, d, h = body
    rows = [pitch * (k - (pins / 2 - 1) / 2) for k in range(pins // 2)]
    lead, reach = pitch * 0.33, (span - w) / 2
    leads = [_box(reach + 0.1, lead, 0.2, (side * (w / 2 + reach / 2), y, 0.0)) for side in (-1, 1) for y in rows]
    leads += [_box(0.2, lead, h * 0.5, (side * (w / 2 + 0.1), y, 0.0)) for side in (-1, 1) for y in rows]
    mark = cq.Workplane("XY").circle(0.25).extrude(0.01).translate((-w / 2 + 0.6, d / 2 - 0.6, h))
    parts = [(_box(w, d, h - 0.1, (0, 0, 0.1)), C_CHARCOAL), (_merged(leads), C_SILVER), (mark, C_IVORY)]
    _export_asm(name, [(shape.rotate((0, 0, 0), (0, 0, 1), 90), colour) for shape, colour in parts])


def make_sot23():
    leads = [_box(0.6, 0.4, 0.15, at) for at in ((0.9, -0.95, 0), (0.9, 0.95, 0), (-0.9, 0, 0))]
    _export_asm("AOS_AO3400A_SOT-23", [(_box(1.3, 2.9, 1.0, (0, 0, 0.1)), C_CHARCOAL), (_merged(leads), C_SILVER)])


def make_top_entry_header(name: str, poles: int, pitch: float, size: tuple[float, float, float], centre_y: float = 0.0):
    """JST SMT header, mating face up: open shroud with its pins. `centre_y`: body centre from the footprint origin."""
    w, d, h = size
    shroud = _box(w, d, h).cut(_box(w - 1.0, d - 1.2, h - 0.8, (0, 0, 0.8)))
    pins = [_box(0.3, 0.3, h - 1.2, (pitch * (k - (poles - 1) / 2), 0, 0.8)) for k in range(poles)]
    at = (0, centre_y, 0)
    _export_asm(name, [(shroud.translate(at), C_IVORY), (_merged(pins).translate(at), C_SILVER)])


def make_scd41():
    w, d, h = 10.1, 10.1, 6.5
    can = _box(8.5, 8.5, h - 0.8, (0, 0, 0.8)).edges("|Z").fillet(0.6)
    _export_asm("Sensirion_SCD41_LGA-20", [(_box(w, d, 0.8), C_GREEN_FUSE), (can, C_GOLD),
                                           (_box(5.0, 5.0, 0.02, (0, 0, h)), C_WHITE)])


def make_smd_header():
    w, d, h = 10.16, 5.0, 2.5
    pins = [_box(0.64, d / 2, 0.4, (2.54 * (k - 1.5), d / 4 * (-1) ** k, 0)) for k in range(4)]
    sockets = _box(w, 2.5, h)
    _export_asm("HX_PZ2.54-1x4P-SMD", [(sockets, C_BLACK), (_merged(pins), C_GOLD)])


def make_kf250():
    """Kefa KF250-3.5-4P push-in terminal (datasheet side view, C475156): the wires enter the sloped front (-y) at
    45 degrees. The body reaches 7.3 mm in front of the pad centre and only 4.7 mm behind it."""
    back, centre_x, width = 4.7, -0.15, 15.6
    profile = [(0, 0), (12.0, 0), (12.0, 7.25), (7.75, 11.7), (1.9, 11.7), (0, 9.2)]   # (depth from the back, height)
    body = (cq.Workplane("YZ").polyline([(back - depth, z) for depth, z in profile]).close()
            .extrude(width / 2, both=True).translate((centre_x, 0, 0)))
    axes = [3.5 * (k - 1.5) for k in range(4)]
    entry = cq.Workplane("XY").circle(1.3).extrude(6.0, both=True).rotate((0, 0, 0), (1, 0, 0), 45)
    for x in axes:
        body = body.cut(entry.translate((x, back - 9.4, 9.9)))
    levers = [_box(2.4, 2.7, 3.3, (x, back - 3.45, 10.0)) for x in axes]
    _export_asm("TerminalBlock_Kefa_KF250-3.5-4P", [(body.cut(_merged(levers)), C_GREEN_TERM), (_merged(levers), C_WHITE)])


def make_antenna():
    """MA5532-AE: ferrite rod with the winding between its two end terminals."""
    w, d, h = 11.7, 3.5, 2.6
    ends = [_box(1.8, d, h, (side * (w - 1.8) / 2, 0, 0)) for side in (-1, 1)]
    winding = _box(w - 3.6, d - 0.6, h - 0.4, (0, 0, 0.2))
    _export_asm("Coilcraft_MA5532", [(_merged(ends), C_CHARCOAL), (winding, C_COPPER)])


def make_uv_diode():
    """GUVA-C22SD / GUVB-C21SD: ceramic COB package with a clear window."""
    die = _box(0.5, 0.5, 0.01, (0, 0, 1.0))
    _export_asm("Genicom_COB2418", [(_box(2.4, 1.8, 1.0), C_WHITE), (die, C_BLACK)])


def make_fuse_2920():
    w, d, h = 7.4, 5.1, 1.5
    ends = [_box(0.9, d + 0.04, h + 0.04, (side * (w - 0.9) / 2, 0, 0)) for side in (-1, 1)]
    _export_asm("Fuse_2920_7451Metric", [(_box(w, d, h), C_GREEN_FUSE), (_merged(ends), C_SILVER)])


def make_fuse_1812():
    w, d, h = 4.5, 3.2, 1.2
    body = cq.Workplane("XY").box(w, d, h, centered=(True, True, False))
    c1 = cq.Workplane("XY").box(0.8, d + 0.04, h + 0.04, centered=(True, True, False)).translate((-w / 2 + 0.4, 0, 0))
    c2 = cq.Workplane("XY").box(0.8, d + 0.04, h + 0.04, centered=(True, True, False)).translate((w / 2 - 0.4, 0, 0))
    _export_asm("Fuse_1812_4532Metric", [(body, C_GREEN_FUSE), (c1, C_SILVER), (c2, C_SILVER)])


def make_xiao(socket_height: float = 5.0):
    """XIAO ESP32C6 on its pin header and sockets; z = 0 is the underside of its board.

    Board 1.2 thick, shield 2.1 and 4.5 overall are caliper measurements
    (github.com/saudadez21/seeed-xiao-esp32c6-cad); the USB-C receptacle is the
    8.9 x 7.3 x 3.2 MTCONN UBF31-0171 of Seeed's own KiCad project."""
    header = 2.5
    pcb, overall, overhang = 1.2, 4.5, 1.37
    w, d = 17.8, 21.0
    shield_w, shield_d, shield_h, shield_y = 10.5, 12.65, 2.1, -3.0
    pin_y = [2.54 * k for k in range(-3, 4)]

    def block(x, y, z, cx, cy, z0):
        return cq.Workplane("XY").box(x, y, z, centered=(True, True, False)).translate((cx, cy, z0))

    def merged(solids):
        return cq.Workplane("XY").newObject([cq.Compound.makeCompound([s.val() for s in solids])])

    board = block(w, d, pcb, 0, 0, 0).edges("|Z").fillet(1.8)
    pads = [block(2.0, 1.7, 0.04, side * (w / 2 - 1.0), y, z)
            for side in (-1, 1) for y in pin_y for z in (-0.04, pcb)]
    edges = [block(0.04, 1.7, pcb, side * (w / 2 + 0.02), y, 0) for side in (-1, 1) for y in pin_y]
    shield = block(shield_w, shield_d, shield_h, 0, shield_y, pcb).faces(">Z").edges().fillet(0.3)

    shell_w, shell_d, shell_h = 8.9, 7.3, overall - pcb
    front = d / 2 + overhang
    usb = (block(shell_w, shell_d, shell_h, 0, front - shell_d / 2, pcb).edges("|Y").fillet(1.2)
           .cut(block(shell_w - 0.6, 6.2, shell_h - 0.6, 0, front - 3.1, pcb + 0.3).edges("|Y").fillet(0.9)))
    tongue = block(6.7, 4.5, 0.7, 0, front - 0.8 - 2.25 - 0.6, pcb + shell_h / 2 - 0.35)
    buttons = [block(2.0, 2.6, 0.6, x, 7.6, pcb) for x in (-6.0, 6.0)]
    plungers = [block(0.9, 1.2, 0.25, x, 7.6, pcb + 0.6) for x in (-6.0, 6.0)]
    antenna = block(7.0, 1.6, 0.03, 0, -d / 2 + 0.7 + 0.1, pcb)

    strip = header + socket_height
    header_width, socket_width = 2.5, 3.05   # socket: Samtec CES
    plastic = [block(across, 17.8, z, x, 0, z0) for x in (-7.62, 7.62)
               for across, z, z0 in ((header_width, header - 0.05, -header + 0.05), (socket_width, socket_height, -strip))]
    pins = [block(0.64, 0.64, pcb + 0.8, x, y, 0) for x in (-7.62, 7.62) for y in pin_y]
    parts = [(board, C_BLACK_PCB), (merged([*pads, *edges, *pins, antenna]), C_GOLD),
             (merged([shield, *plungers]), C_SHIELD), (usb, C_ALU),
             (merged([tongue, *plastic, *buttons]), C_BLACK)]
    _export_asm("XIAO_ESP32C6", parts)


def main():
    print("Generating 3D models:")
    for name, (w, d, h) in PARTS.items():
        make_leadless(name, w, d, h)
    make_gull_wing("TI_CD4052BM96_SOIC-16", 16, 1.27, 6.0, (3.9, 9.9, 1.65))
    make_gull_wing("TI_TLV9062IDR_SOIC-8", 8, 1.27, 6.0, (3.9, 4.9, 1.65))
    make_gull_wing("ON_LM393DR2G_SOIC-8", 8, 1.27, 6.0, (3.9, 4.9, 1.65))
    make_gull_wing("TI_ADS1115_VSSOP-10", 10, 0.5, 4.9, (3.0, 3.0, 1.1))
    make_sot23()
    make_top_entry_header("JST_B6B-ZR-SM4-TF", 6, 1.5, (12.0, 3.7, 5.0), centre_y=0.91)
    make_top_entry_header("JST_BM02B-SRSS-TB", 2, 1.0, (4.0, 2.9, 4.25))
    make_scd41()
    make_smd_header()
    make_kf250()
    make_fuse_1812()
    make_fuse_2920()
    make_antenna()
    make_uv_diode()
    make_leadless("MEMSIC_MMC5983MA_LGA-16", 3.0, 3.0, 1.0)
    make_xiao()
    print(f"\nAll models saved to {OUT_DIR}")


if __name__ == "__main__":
    main()
