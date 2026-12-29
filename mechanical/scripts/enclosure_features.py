"""Enclosure feature positions taken from the real board layouts (`main`, `crown`, `probe`).

Coordinate system (installed vertical roof cylinder):
  x = West (-) -> East (+), centred at 0.0 (-48.0 .. +48.0 mm)
  y = Vertical height from bottom of mast socket (0.0) -> top of rain/UV dome (198.0 mm)
  z = North (-) -> South (+), centred at 0.0 (-48.0 .. +48.0 mm)
"""

import json
import math
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "hardware/circuits"))
from product_spec import load_spec

SPEC = load_spec()
VARIANT = SPEC["active_variant"]
ENV = SPEC["envelope"]
WALL = SPEC["enclosure"]["wall"]

OUTER_D = ENV["outer_diameter"]
OUTER_R = ENV["outer_radius"]
TOTAL_H = ENV["total_height"]

MAST_Y0 = ENV["mast_socket"]["y_start"]
MAST_Y1 = ENV["mast_socket"]["y_end"]
MAST_OD = ENV["mast_socket"]["outer_diameter"]
MAST_ID = ENV["mast_socket"]["inner_diameter"]

BASE_Y0 = ENV["base_bay"]["y_start"]
BASE_Y1 = ENV["base_bay"]["y_end"]
PAGODA_Y0 = ENV["pagoda_shield"]["y_start"]
PAGODA_Y1 = ENV["pagoda_shield"]["y_end"]
TUNNEL_Y0 = ENV["wind_tunnel"]["y_start"]
TUNNEL_Y1 = ENV["wind_tunnel"]["y_end"]
CROWN_Y0 = ENV["top_crown"]["y_start"]
CROWN_Y1 = ENV["top_crown"]["y_end"]
RAISE = ENV.get("above_base_raise", 0.0)   # parts above the base are placed this much higher
TOP_RAISE = ENV.get("above_pagoda_raise", 0.0)   # wind_tunnel deck and everything above it: a further lift
UPPER = RAISE + TOP_RAISE
TOP_BOARDS = ("crown", "dome", "rain_ring")
BASE_BOARDS = ("main", "power")

MAIN_W = SPEC["boards"]["main"]["max_outline"]["width"]
MAIN_H = SPEC["boards"]["main"]["max_outline"]["height"]
CROWN_W = SPEC["boards"]["crown"]["max_outline"]["width"]
CROWN_H = SPEC["boards"]["crown"]["max_outline"]["height"]
PROBE_W = SPEC["boards"]["probe"]["max_outline"]["width"]
PROBE_H = SPEC["boards"]["probe"]["max_outline"]["height"]


def components(board):
    path = REPO / "hardware/build" / VARIANT / board / f"components_{board}.json"
    return {c["ref"]: c for c in json.loads(path.read_text())}


def layout_plan(board):
    return yaml.safe_load((REPO / f"hardware/circuits/variants/{VARIANT}/layout_{board}.yaml").read_text())


def board_point(board, x, y, n=0.0):
    """Map board coordinates (x, y) + normal offset n (+n = front/top, -n = back/bottom)
    into 3D enclosure (enc_x, enc_y, enc_z) coordinates (supporting optional `rot_deg` in XZ)."""
    cfg = SPEC["boards"][board]
    plane = cfg["plane"]
    w = cfg["max_outline"]["width"]
    h = cfg["max_outline"]["height"]
    if plane == "horizontal-xz":
        u = x - w / 2.0
        v = h / 2.0 - y            # seen from above, board +y points to enclosure -z
        rot_rad = math.radians(cfg.get("rot_deg", 0.0))
        rx = u * math.cos(rot_rad) - v * math.sin(rot_rad)
        rz = u * math.sin(rot_rad) + v * math.cos(rot_rad)
        lift = 0.0 if board in BASE_BOARDS else (UPPER if board in TOP_BOARDS else RAISE)
        return (rx + cfg.get("x_offset", 0.0),
                cfg["y"] + n + lift,
                rz + cfg.get("z_offset", 0.0))
    if plane == "vertical-xy":
        return x - w / 2.0, cfg["y_start"] + y + RAISE, cfg["z"] + n
    raise ValueError(f"Unsupported board plane: {plane}")


def board_to_enc(board, x, y):
    ex, ey, ez = board_point(board, x, y)
    return (ex, ez) if SPEC["boards"][board]["plane"] == "horizontal-xz" else (ex, ey)


def span_box(a, b, **extra):
    return {**extra, "x0": min(a[0], b[0]), "x1": max(a[0], b[0]),
            "y0": min(a[1], b[1]), "y1": max(a[1], b[1]),
            "z0": min(a[2], b[2]), "z1": max(a[2], b[2])}


def board_slab(board):
    cfg = SPEC["boards"][board]
    w, h = cfg["max_outline"]["width"], cfg["max_outline"]["height"]
    return span_box(board_point(board, 0, 0, -cfg["thickness"]),
                    board_point(board, w, h, 0.0), board=board)


def board_slabs(board):
    return [board_slab(board)]


def board_outline_xz(board):
    """Enclosure (x, z) polygon of a horizontal board with a custom `frame.outline` in its layout plan, else None."""
    outline = layout_plan(board)["frame"].get("outline")
    if not outline or SPEC["boards"][board]["plane"] != "horizontal-xz":
        return None
    return [board_to_enc(board, x, y) for x, y in outline]


def bbox_centre(comp):
    b = comp["bbox"]
    return (b["x0"] + b["x1"]) / 2.0, (b["y0"] + b["y1"]) / 2.0


# Plantower PMSA003I particulate module (38.0 x 35.0 x 11.8 mm) lying flat, inlet/fan face DOWN, on the left half of the
# base bay beside the 32 x 52 mm `main` board (Plantower: inlet/outlet face against the host plane). It rests 6 mm above
# the floor on two sealed duct chambers (2.0 mm closed-cell foam gasket held squeezed by two snap hooks). The hooks leave
# room for the largest module of the datasheet (38.5 x 35.5 x 12.2 mm); a nominal one rides up to them on the foam. The
# fan chamber exhausts through floor slits at the rear-left, the inlet chamber draws through slits at the front-left.
# The clamp flange band (z = -8..+8 under the floor) separates the two exits, so exhaust never loops into the inlet.
# Seen from below with the openings edge outward (x = -37), the fan sits at +z and the 3x3 inlet grid at -z.
PM = {
    "x0": -37.0, "x1": -2.0, "z_half": 19.0,         # 35.0 (x) x 38.0 (z) footprint; openings along the x = -37 edge
    "face_y": 45.5, "top_y": 57.3,                   # 11.8 mm tall; face 11.0 mm above the y = 34.5 bay floor (tall ducts)
    "floor_y": 34.5, "wall": 1.2, "gasket": 1.0,     # chamber walls end 1.0 mm below the face (compressed gasket)
    "fan": {"x0": -35.8, "x1": -15.6, "z0": -3.0, "z1": 17.8},     # chamber around the Ø 19 mm fan (centre -26, +8.5)
    "inlet": {"x0": -34.6, "x1": -26.4, "z0": -21.0, "z1": -4.6},  # inlet grid (centre -30.5, -10.6) + roofed intake duct
    "inlet_roof": {"z0": -22.2, "z1": -17.8},                       # roof over the duct part outside the module face
    "fan_slits": {"xs": [-35.0, -32.6, -30.2, -27.8, -25.4, -23.0, -20.6], "z0": 9.8, "z1": 17.4},
    "inlet_slits": {"xs": [-33.6, -31.2, -28.8], "z0": -20.6, "z1": -9.8},
    "slit_w": 1.2,
    "hooks_x": (-24.0, -16.0), "hook_t": 1.6, "hook_lip": 1.0,    # snap hooks over both z ends of the module
    "hook_gap": 0.35, "foam": 2.0,                    # hook post off the nominal module side; uncompressed gasket
    "hook_y": 57.3 + 0.4,                             # hook underside: face_y + 12.2 mm, the tallest module
    "pads": [(-5.0, -12.0), (-5.0, 12.0)],                          # hard stops under the inner edge (= face height)
}


# Snap clips holding the horizontal base-bay boards: (enc x, enc z, hook direction toward the board). Each sits just off
# a board edge (post centre 0.9 mm from it), >= 1 mm clear of the bay wall so its post can flex outward while the board
# is pressed in, and where the hook lands on bare board. 4 per board + the 4 support posts. Beam sizes: `SNAP`.
CLIPS = {
    "main": [(21.5, 26.9, (0, -1)), (7.5, -26.9, (0, 1)), (32.4, 22.0, (-1, 0)), (-1.4, -22.0, (1, 0))],
    "power": [(36.0, 14.9, (0, -1)), (12.5, -8.4, (0, 1)), (8.6, 6.1, (1, 0)), (8.6, -4.0, (1, 0))],   # clear of J1 / between the buck rows
}

# Powder-printed (MJF / SLS PA12) snap features. A cantilever snap of thickness t, free length L (root -> hook) and
# deflection d strains 1.5 t d / L^2 (fixed-guided beam: 3 t d / L^2); PA12 takes <= 2.5 % on repeated snapping (the
# knx-dali-gateway DIN latch at ~28 % nearly broke). `d` = how far the hook overlaps the part it holds. Hook undersides
# start HOOK_GAP above the board (MJF tolerance ~ +-0.3 mm) and have a lead-in ramp, so the board cams the beam outward.
PA12_MAX_STRAIN = 0.025
HOOK_GAP = 0.3
BAY_FLOOR_Y = 34.5             # base bay floor top (clip roots)
CROWN_FLOOR_Y = 175.8          # crown_base cavity floor top, design frame (crown clip roots)
CROWN_CLIP_EDGE = 30.75        # crown clip post centres, |x| or |z| (the 60 x 60 board edge is at 30.0)
SNAP = {   # t: beam thickness in the flex direction, w: width, overlap: hook reach over the board edge
    "main": {"t": 1.5, "w": 1.5, "overlap": 1.1},
    "power": {"t": 1.2, "w": 1.5, "overlap": 0.7},     # was t 1.5, overlap 1.1 on a 7.3 mm beam: 4.6 % strain
    "crown": {"t": 1.2, "w": 2.4, "overlap": 0.65},    # was t 1.5, overlap 1.2 on a 7.1 mm beam: 5.3 % strain
}


def cantilever_strain(t, deflection, length, guided=False):
    return (3.0 if guided else 1.5) * t * deflection / length ** 2


def snap_beams():
    """Every flexing snap feature of the enclosure with the numbers its strain depends on (lengths from the real root:
    the bay / crown_base floor, or for the PMSA003I hooks the duct-chamber wall top their posts are fused to)."""
    beams = []
    for board in ("main", "power"):
        s = SNAP[board]
        top = SPEC["boards"][board]["y"]
        beams.append({"name": f"{board} board clips", "t": s["t"], "deflection": s["overlap"],
                      "length": top + HOOK_GAP - BAY_FLOOR_Y, "hook_gap": HOOK_GAP})
    s = SNAP["crown"]
    beams.append({"name": "crown board clips", "t": s["t"], "deflection": s["overlap"],
                  "length": SPEC["boards"]["crown"]["y"] + HOOK_GAP - CROWN_FLOOR_Y, "hook_gap": HOOK_GAP})
    # PMSA003I hooks hold the module on its 2.0 mm foam gasket, squeezed to 1.0 mm (tallest module, on the hard stops) up
    # to 1.4 mm (nominal module, up against the hooks): the foam's give is the tolerance compliance
    beams.append({"name": "PMSA003I duct hooks", "t": PM["hook_t"], "deflection": PM["hook_lip"] + PM["hook_gap"],
                  "length": PM["hook_y"] - (PM["face_y"] - PM["gasket"]), "hook_gap": PM["foam"] - PM["gasket"]})
    for b in beams:
        b["strain"] = cantilever_strain(b["t"], b["deflection"], b["length"])
    return beams


def part_boxes():
    """3D bounding boxes of all PCB components plus off-board transducers, piezo disc,
    UV optical window, and the PMSA003I particulate module."""
    boxes = []
    for board in SPEC["variants"][VARIANT]["boards"]:
        thick = SPEC["boards"][board]["thickness"]
        for ref, c in components(board).items():
            h = c["height"]
            n0, n1 = (-thick - h, -thick) if c["side"] == "back" else (0.0, h)
            b = c["bbox"]
            corners = [board_point(board, bx, by, n)
                       for bx in (b["x0"], b["x1"])
                       for by in (b["y0"], b["y1"])
                       for n in (n0, n1)]
            boxes.append({
                "board": board, "ref": ref, "side": c["side"], "footprint": c["footprint"],
                "x0": min(p[0] for p in corners), "x1": max(p[0] for p in corners),
                "y0": min(p[1] for p in corners), "y1": max(p[1] for p in corners),
                "z0": min(p[2] for p in corners), "z1": max(p[2] for p in corners),
            })
    # Off-board 4x 40 kHz Ultrasonic Transducers (N, E, S, W horizontal inside the RIBBON-BLADE v5 legs:
    # Ø 14 x 9 mm can axis radial, face at r = 27.5 mm (direct path D = 55.0 mm), rear at r = 36.5 mm,
    # acoustic centre at transducer_y (design frame 151.0 mm + UPPER)!)
    tr_r = ENV["wind_tunnel"]["transducer_radius"]
    y_xd = ENV["wind_tunnel"]["transducer_y"] + UPPER
    for name, deg in ENV["wind_tunnel"]["transducer_angles_deg"].items():
        rad = math.radians(deg)
        ux, uz = math.cos(rad), math.sin(rad)      # radial unit vector
        px, pz = -uz, ux                            # lateral unit vector
        corners = [(ux * r + px * lat, uz * r + ux * lat)
                   for r in (tr_r, tr_r + 9.0) for lat in (-7.3, 7.3)]
        boxes.append({
            "board": "crown", "ref": f"XD_{name}", "side": "back", "footprint": "ULTRASONIC_14MM",
            "x0": min(c[0] for c in corners), "x1": max(c[0] for c in corners),
            "y0": y_xd - 7.3, "y1": y_xd + 7.3,
            "z0": min(c[1] for c in corners), "z1": max(c[1] for c in corners),
        })
    # Off-board Plantower PMSA003I particulate module lying face-down on its duct chambers (left half of the bay)
    boxes.append({
        "board": "pm", "ref": "PM_MODULE", "side": "front", "footprint": "PMSA003I_MODULE",
        "x0": PM["x0"], "x1": PM["x1"], "y0": PM["face_y"], "y1": PM["top_y"], "z0": -PM["z_half"], "z1": PM["z_half"],
    })
    # Off-board 4x Ø 27 mm Same Sky CEB-27D44 piezo rain discs bonded dry to the underside of the 0.8 mm FR-4
    # `rain_ring` PCB at E/N/W/S (0/90/180/270 deg, r = 28.7 mm, y = 194.68..195.20), leaving the SW AS3935 zone open.
    for deg, axis in ((0, "E"), (90, "S"), (180, "W"), (270, "N")):
        rad = math.radians(deg)
        px, pz = 28.7 * math.cos(rad), 28.7 * math.sin(rad)
        boxes.append({
            "board": "rain_ring", "ref": f"PIEZO_{axis}", "side": "back", "footprint": "PIEZO_27MM",
            "x0": px - 13.5, "x1": px + 13.5, "y0": 194.68 + UPPER, "y1": 195.20 + UPPER,
            "z0": pz - 13.5, "z1": pz + 13.5,
        })
    return boxes


def strut_centres():
    r = ENV["wind_tunnel"]["strut_radius"]
    pts = []
    for deg in ENV["wind_tunnel"]["strut_angles_deg"]:
        rad = math.radians(deg)
        pts.append({"deg": deg, "x": round(r * math.cos(rad), 3), "z": round(r * math.sin(rad), 3)})
    return pts


def transducer_pockets():
    r = ENV["wind_tunnel"]["transducer_radius"]
    pts = []
    for name, deg in ENV["wind_tunnel"]["transducer_angles_deg"].items():
        rad = math.radians(deg)
        pts.append({"name": name, "deg": deg, "x": round(r * math.cos(rad), 3), "z": round(r * math.sin(rad), 3)})
    return pts


def reset_button_axis():
    """Enclosure (x, z) of the reset button: right under `main` SW1."""
    sw1 = layout_plan("main")["parts"]["SW1"]
    return board_to_enc("main", sw1["x"], sw1["y"])


def uv_window():
    size = SPEC["boards"]["dome"]["max_outline"]
    cx, _, cz = board_point("dome", size["width"] / 2.0, size["height"] / 2.0)   # optical axis = dome board centre
    return {
        "x": round(cx, 3),
        "z": round(cz, 3),
        "diameter": 18.0,
    }


def standoffs(board):
    """4 mounting bosses per horizontal board."""
    cfg = SPEC["boards"][board]
    w, h = cfg["max_outline"]["width"], cfg["max_outline"]["height"]
    if board == "crown":
        # 4 posts at r = 16 mm, 22.5 deg off the transducer axes: clear of the M14 ring-nut seats on the
        # cardinal axes (inner nut radius 24.3 mm), the floor vents and the PCB notches (rotationally symmetric).
        local_pts = [(w / 2 + 16.0 * math.cos(math.radians(a)), h / 2 + 16.0 * math.sin(math.radians(a)))
                     for a in (22.5, 112.5, 202.5, 292.5)]
        pts = []
        for bx, by in local_pts:
            ex, ey, ez = board_point(board, bx, by)
            pts.append({"x": round(ex, 3), "y": round(ey, 3), "z": round(ez, 3), "bx": bx, "by": by})
        return pts
    pts = []
    for bx in (2.2, w - 2.2):
        for by in (2.2, h - 2.2):
            ex, ey, ez = board_point(board, bx, by)
            pts.append({"x": round(ex, 3), "y": round(ey, 3), "z": round(ez, 3), "bx": bx, "by": by})
    return pts
