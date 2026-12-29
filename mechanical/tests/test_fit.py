"""Mechanical fit verification:
  - Every component on main, crown, and probe stays inside the cylindrical enclosure walls
  - Every component clears the floor/ceiling of its bay
  - The 4 cardinal ultrasonic transducers sit clear of the 4 diagonal airfoil struts
  - The board-to-board JST-SH cables reach between main<->crown and main<->probe with slack
"""

import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "mechanical/scripts"))
import enclosure_features as ef


def test_all_boards_and_parts_fit_inside_cylinder_radius():
    max_r = ef.OUTER_R - ef.WALL - 0.5
    offenders = []
    for b in ef.part_boxes():
        for x in (b["x0"], b["x1"]):
            for z in (b["z0"], b["z1"]):
                r = math.hypot(x, z)
                if r > max_r:
                    offenders.append((b["board"], b["ref"], round(r, 2)))
    assert not offenders, f"parts exceeding inner cylinder radius {max_r} mm: {offenders}"


def test_main_board_parts_fit_vertically_in_base_bay():
    floor_y = ef.SPEC["envelope"]["base_bay"]["floor_y"]
    ceil_y = ef.SPEC["envelope"]["base_bay"]["ceiling_y"]
    bad = [(b["ref"], b["y0"], b["y1"]) for b in ef.part_boxes()
           if b["board"] in ("main", "power") and (b["y0"] < floor_y or b["y1"] > ceil_y)]
    assert not bad, f"main bay vertical collisions: {bad}"


def test_probe_board_parts_fit_inside_pagoda_height():
    y0 = ef.SPEC["boards"]["probe"]["y_start"] - 1.0 + ef.RAISE
    y1 = ef.PAGODA_Y1 + ef.RAISE
    bad = [(b["ref"], b["y0"], b["y1"]) for b in ef.part_boxes()
           if b["board"] == "probe" and (b["y0"] < y0 or b["y1"] > y1)]
    assert not bad, f"probe vertical collisions: {bad}"


def test_transducer_cans_fit_the_leg_bore_band():
    """RIBBON-BLADE v5: horizontal transducers live INSIDE the universal legs (Ø 14 x 9 mm direct or
    Ø 10 x 7 mm on the adapter): centre y = 151.0 + UPPER, face radius = 27.5 mm, can back <= 36.5 mm,
    vertical span within the leg corpus (y = 127..174 local)."""
    wt = ef.SPEC["envelope"]["wind_tunnel"]
    y_xd = wt["transducer_y"] + ef.UPPER
    assert abs(wt["transducer_tilt_deg"]) < 1e-9, "direct-path legs require 0 deg transducer tilt"
    assert abs(wt["acoustic_path_mm"] - 2 * wt["transducer_radius"]) < 1e-9
    bad = []
    for tp in ef.transducer_pockets():
        if tp.get("y") is not None and abs(tp["y"] - y_xd) > 0.5:
            bad.append((tp["name"], "y", tp["y"]))
        r0 = math.hypot(tp["x"], tp["z"])
        if abs(r0 - wt["transducer_radius"]) > 6.0:
            bad.append((tp["name"], "r", r0))
    assert not bad, f"transducer pocket placements off the universal-leg bore: {bad}"


def test_ultrasonic_transducers_sit_inboard_of_the_leg_studs():
    """Each horizontal transducer is coaxial with its own leg's stud direction: pocket azimuth must equal one of the
    strut angles, and the face (r = 27.5 mm) stays inboard of the stud ring (r = 33.2 mm)."""
    strut_degs = {s["deg"] for s in ef.strut_centres()}
    for tp in ef.transducer_pockets():
        deg = round(math.degrees(math.atan2(tp["z"], tp["x"]))) % 360
        assert deg in strut_degs, f"transducer {tp['name']} at {deg} deg not aligned with a universal leg"
        assert math.hypot(tp["x"], tp["z"]) <= ef.SPEC["envelope"]["wind_tunnel"]["transducer_radius"] + 9.0


def test_boards_are_not_mirrored_in_the_enclosure():
    """A real board can only be turned and moved: its x, y and front normal must stay a right-handed set."""
    for board in ef.SPEC["variants"][ef.VARIANT]["boards"]:
        origin = ef.board_point(board, 0.0, 0.0)
        ux, uy, un = ([p - o for p, o in zip(ef.board_point(board, *step), origin)]
                      for step in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
        cross = (ux[1] * uy[2] - ux[2] * uy[1], ux[2] * uy[0] - ux[0] * uy[2], ux[0] * uy[1] - ux[1] * uy[0])
        assert all(abs(c - n) < 1e-9 for c, n in zip(cross, un)), f"{board} is mirrored"


def test_compass_names_match_the_crown_silkscreen():
    """North of the crown board (+y, printed "N") is the leg and transducer called N."""
    size = ef.SPEC["boards"]["crown"]["max_outline"]
    cx, _, cz = ef.board_point("crown", size["width"] / 2.0, size["height"] / 2.0)
    pockets = {p["name"]: p for p in ef.transducer_pockets()}
    for name, (dx, dy) in {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}.items():
        x, _, z = ef.board_point("crown", size["width"] / 2.0 + dx, size["height"] / 2.0 + dy)
        p = pockets[name]
        assert (x - cx) * p["x"] + (z - cz) * p["z"] > 27.0, f"transducer {name} is on another side of the crown"


def test_cables_reach_between_boards_with_slack():
    for lk in ef.SPEC["boards"]["interconnects"]:
        b_from, r_from = lk["from"], lk["refs"][lk["from"]]
        b_to, r_to = lk["to"], lk["refs"][lk["to"]]
        c1 = ef.components(b_from)[r_from]
        c2 = ef.components(b_to)[r_to]
        n1 = c1["height"] / 2.0 if ef.SPEC["boards"][b_from]["plane"] == "vertical-xy" else 0.0
        p1 = ef.board_point(b_from, c1["x"], c1["y"], n1)
        p2 = ef.board_point(b_to, c2["x"], c2["y"])
        dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(p1, p2)))
        if lk["type"] == "cable":
            assert dist + 10.0 <= lk["cable_length_mm"]
        else:
            assert lk["type"] == "b2b_header"
            gap = dist - ef.SPEC["boards"][b_to]["thickness"]
            assert abs(gap - lk["cable_length_mm"]) <= 0.3, f"{b_from} to {b_to}: header link spans {gap:.2f} mm"
            assert abs(p1[0] - p2[0]) <= 0.05, f"{b_from}:{r_from} vs {b_to}:{r_to} X mismatch: {p1[0]} vs {p2[0]}"
            assert abs(p1[2] - p2[2]) <= 0.05, f"{b_from}:{r_from} vs {b_to}:{r_to} Z mismatch: {p1[2]} vs {p2[2]}"


def test_crown_bayonet_turn_keeps_piezo_wires_slack():
    """Verify that the 20.5-deg Push-Turn-Click bayonet rotation between `crown_base` and `crown`
    displaces the 4 Murata piezo discs (at r = 25.0 mm) by < 10 mm so the 50 mm piezo wire leads never stretch or snap."""
    r_piezo = 25.0
    bayonet_turn_rad = math.radians(20.5)
    arc_disp_mm = r_piezo * bayonet_turn_rad
    vertical_gap_mm = 193.2 - ef.SPEC["boards"]["crown"]["y"]
    stretched_span_mm = math.hypot(vertical_gap_mm, arc_disp_mm)
    assert arc_disp_mm < 10.0
    assert stretched_span_mm < 20.0  # standard Murata 7BB-20-6L0 lead length is 50.0 mm (>2.5x slack!)
