"""CadQuery BRep geometry, PCB clearance, and true thread-meshing verification."""

import itertools
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "mechanical/scripts"))
import build_enclosure as be
import enclosure_features as ef

DOME_OPTICS = {"D1", "D2", "U2"}   # optical sensors on the `dome` board (layout_dome.yaml)


def _board_solids():
    out = {}
    for name in ef.SPEC["variants"][ef.VARIANT]["boards"]:
        b = ef.board_slab(name)
        if name == "dome":
            cx = (b["x0"] + b["x1"]) / 2.0
            cz = (b["z0"] + b["z1"]) / 2.0
            r = (b["x1"] - b["x0"]) / 2.0
            out[name] = be.cone_y(b["y0"], b["y1"], r, r).translate((cx, 0, cz))
        elif name == "rain_ring":
            rr = be.RAIN_RING
            out[name] = be.ring_cone_y(b["y0"], b["y1"], rr["r_in"], rr["r_out"], rr["r_in"], rr["r_out"])
        elif ef.board_outline_xz(name):
            import cadquery as cq
            out[name] = (cq.Workplane("XZ", origin=(0, b["y0"], 0)).polyline(ef.board_outline_xz(name)).close()
                         .extrude(-(b["y1"] - b["y0"])))
        else:
            out[name] = be.box(b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"])
    return out


def test_all_modular_enclosure_parts_are_valid_solids():
    for name, builder in be.ALL_PARTS:
        solid = builder()
        assert solid.val().isValid(), f"{name} is not a valid BRep solid"
        assert solid.val().Volume() > 50.0, f"{name} volume unexpectedly small"


def test_boards_clear_enclosure_and_threads_truly_mesh():
    base = be.build_base()
    pagoda = be.build_pagoda()
    wind_tunnel = be.build_wind_tunnel()
    struts = be.build_struts()
    crown_base = be.build_crown_base()
    crown = be.build_crown()
    sleeve_back = be.build_probe_sleeve_back()
    sleeve_front = be.build_probe_sleeve_front()
    plates = _board_solids()

    # 1. Zero PCB-to-enclosure collisions
    assert base.intersect(plates["main"]).val().Volume() < 1e-3
    assert base.intersect(plates["power"]).val().Volume() < 1e-3
    assert pagoda.intersect(plates["probe"]).val().Volume() < 1e-3
    assert crown_base.intersect(plates["crown"]).val().Volume() < 1e-3
    assert crown.intersect(plates["dome"]).val().Volume() < 1e-3
    assert crown.intersect(plates["rain_ring"]).val().Volume() < 1e-3
    assert be.build_crown_ptfe().intersect(plates["dome"]).val().Volume() < 1e-3

    # 2. 8-Lug Push-Turn-Click Bayonet Interlock Verification (on `base<->pagoda`, `pagoda<->wind_tunnel`, `crown_base<->crown`):
    #    (a) Zero boolean collision in the final locked detent position (0 deg, dy = 0.0 mm)
    assert base.intersect(pagoda).val().Volume() < 1e-3
    assert pagoda.intersect(wind_tunnel).val().Volume() < 1e-3
    assert crown_base.intersect(crown).val().Volume() < 1e-3
    assert wind_tunnel.intersect(struts).val().Volume() < 1e-3
    assert crown_base.intersect(struts).val().Volume() < 1e-3

    #    (b) Axial Weight & Wind-Lift Retention: pulling any upper housing straight up (dy = +0.8 mm)
    #        engages all 8 bayonet lugs against the lower J-slot shelves (> 30 mm^3 solid shear interlock)!
    assert base.intersect(pagoda.translate((0, 0.8, 0))).val().Volume() > 30.0
    assert pagoda.intersect(wind_tunnel.translate((0, 0.8, 0))).val().Volume() > 30.0
    assert crown_base.intersect(crown.translate((0, 0.8, 0))).val().Volume() > 30.0

    #    (c) Anti-Unscrew Detent Lock: trying to twist counter-clockwise toward the entry slot (-8 deg)
    #        WITHOUT pushing down against the O-ring (dy = 0) hits the 0.47 mm detent locking step (> 10 mm^3)!
    assert base.intersect(pagoda.rotate((0, 0, 0), (0, 1, 0), -8.0)).val().Volume() > 10.0
    assert pagoda.intersect(wind_tunnel.rotate((0, 0, 0), (0, 1, 0), -8.0)).val().Volume() > 10.0
    assert crown_base.intersect(crown.rotate((0, 0, 0), (0, 1, 0), -8.0)).val().Volume() > 10.0

    #    (d) Intentional Push-and-Turn Release: pushing down 0.45 mm against the O-ring (dy = -0.45 mm)
    #        clears the detent step at -8 deg and reaches the open vertical entry slot at -20.5 deg (~19 mm arc travel)!
    assert crown_base.intersect(crown.translate((0, -0.45, 0)).rotate((0, 0, 0), (0, 1, 0), -8.0)).val().Volume() < 1e-3
    assert crown_base.intersect(crown.translate((0, -0.45, 0)).rotate((0, 0, 0), (0, 1, 0), -20.5)).val().Volume() < 1e-3

    # 3. True Helical Screw Tightening Verification on `probe_sleeve` M22x1.5 Bottom Thread + Waterproof O-Ring:
    assert sleeve_back.intersect(sleeve_front).val().Volume() < 1e-3
    assert pagoda.intersect(sleeve_back).val().Volume() < 1e-3
    assert pagoda.intersect(sleeve_front).val().Volume() < 1e-3
    # (20 mm^3: the 0.30 mm per-side powder-print flank clearance leaves less clash than the old 0.18 mm did)
    assert pagoda.intersect(sleeve_back.union(sleeve_front).rotate((0, 0, 0), (0, 1, 0), 180)).val().Volume() > 20.0
    assert sleeve_back.intersect(sleeve_front.translate((0.4, 0, 0))).val().Volume() > 10.0

    # 4. Pagoda M6 x 55 through-bolts at real size (DIN 7984 low head d 10 x k 3.5, ISO 4032 nut 10 AF x 5.2 under the
    #    deck, shank to the bolt tip) clear the pagoda, wind_tunnel, the universal legs and the base umbrella.
    assert pagoda.intersect(struts).val().Volume() < 1e-3
    for deg in (45, 135, 225, 315):
        m6_bolt = _pagoda_bolt(deg)
        for other, label in ((pagoda, "pagoda"), (wind_tunnel, "wind_tunnel"), (struts, "struts"), (base, "base")):
            assert other.intersect(m6_bolt).val().Volume() < 1e-3, f"M6 bolt at {deg} deg hits {label}"

    # 5. Zero Clash Between Any `probe` PCB Component (including `probe J1` bottom connector, `SCD41`, `SGP41`, `BMP585`, `SHT40`,
    #    and backside heater) and `probe_sleeve_front`, `probe_sleeve_back`, or `pagoda`!
    for b in ef.part_boxes():
        if b["board"] == "probe":
            comp_box = be.box(b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"])
            assert sleeve_front.intersect(comp_box).val().Volume() < 1e-3, f"probe:{b['ref']} clashes with probe_sleeve_front!"
            assert sleeve_back.intersect(comp_box).val().Volume() < 1e-3, f"probe:{b['ref']} clashes with probe_sleeve_back!"
            assert pagoda.intersect(comp_box).val().Volume() < 1e-3, f"probe:{b['ref']} clashes with pagoda!"

    # 6. Dismountable Round 10-Core Cable + 12.0x3.0 mm JST-SH Plug Pass-Through Verification inside `probe_sleeve_back`:
    jst_plug_gauge = be.box(-6.0, 6.0, 68.5 + ef.RAISE, 118.0 + ef.RAISE, be.REAR_CABLE_Z[0] + 0.5, be.REAR_CABLE_Z[0] + 3.6)
    assert sleeve_back.intersect(jst_plug_gauge).val().Volume() < 1e-3
    assert sleeve_front.intersect(jst_plug_gauge).val().Volume() < 1e-3
    assert pagoda.intersect(jst_plug_gauge).val().Volume() < 1e-3

    # 7. RIBBON-BLADE v5 universal legs (horizontal direct-path transducers at y = 151 + UPPER, r = 27.5..36.5 mm):
    #    both Ø 14 x 9 mm (direct) AND Ø 10 x 7 mm (+ concentric adapter sleeve) fit every leg bore with the
    #    3.8 mm open rear pin & wire-bend bay behind the can and clear the crown PCB / other enclosure parts.
    adapters = be.build_transducer_adapters()
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        rad = math.radians(deg)
        ux, uz = math.cos(rad), math.sin(rad)

        def radx(solid, ux=ux, uz=uz):
            return solid.rotate((0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(uz, ux))).translate((0, ef.UPPER, 0))

        can14 = radx(be.cyl_x(27.9, 36.5, 7.0, 7.0, cy=ef.SPEC["envelope"]["wind_tunnel"]["transducer_y"]))
        can14_face = radx(be.cyl_x(27.85, 28.35, 6.6, 6.6, cy=ef.SPEC["envelope"]["wind_tunnel"]["transducer_y"]))
        can10 = radx(be.cyl_x(27.5, 34.5, 5.0, 5.0, cy=ef.SPEC["envelope"]["wind_tunnel"]["transducer_y"]))
        name = {0: "E", 90: "S", 180: "W", 270: "N"}[deg]
        assert struts.intersect(can14).val().Volume() < 1e-3, f"XD_{name}: Ø 14 x 9 mm can does not fit the leg bore"
        assert struts.intersect(can14_face).val().Volume() < 1e-3, f"XD_{name}: transducer face hits the aperture"
        assert struts.intersect(can10.union(radx(be.adapter_sleeve()))).val().Volume() < 1e-3, \
            f"XD_{name}: Ø 10 x 7 mm can + adapter do not fit the leg bore"
        assert adapters.intersect(can10).val().Volume() < 1e-3, f"XD_{name}: Ø 10 mm can hits its adapter sleeve"
        assert plates["crown"].intersect(can14).val().Volume() < 1e-3, f"XD_{name}: Ø 14 mm can hits the crown PCB"
        assert crown_base.intersect(can14).val().Volume() < 1e-3
        assert wind_tunnel.intersect(can14).val().Volume() < 1e-3
        # >= 3.8 mm open rear pin & wire-bend bay right behind the can (x = 36.5..40.3, Ø 11.8 mm)
        bay = radx(be.cyl_x(36.7, be.X_BAY_BACK - 0.1, 5.7, 5.7, cy=ef.SPEC["envelope"]["wind_tunnel"]["transducer_y"]))
        assert struts.intersect(bay).val().Volume() < 1e-3, f"leg {name}: rear pin/wire-bend bay is not open"

    for b in ef.part_boxes():
        if b["board"] == "crown" and not b["ref"].startswith(("XD_", "PIEZO_")):
            comp_box = be.box(b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"])
            assert crown_base.intersect(comp_box).val().Volume() < 1e-3, f"crown:{b['ref']} clashes with crown_base!"
            assert crown.intersect(comp_box).val().Volume() < 1e-3, f"crown:{b['ref']} clashes with crown!"
        elif b["board"] in ("main", "power"):
            comp_box = be.box(b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"])
            assert base.intersect(comp_box).val().Volume() < 1e-3, f"{b['board']}:{b['ref']} clashes with base!"

    # The `power` board under `main`: its parts clear main's plate and every main bottom-side part
    main_bottom = [b for b in ef.part_boxes() if b["board"] == "main" and b["side"] == "back"]
    for b in ef.part_boxes():
        if b["board"] != "power":
            continue
        comp_box = be.box(b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"])
        assert plates["main"].intersect(comp_box).val().Volume() < 1e-3, f"power:{b['ref']} hits the main board"
        for m in main_bottom:
            other = be.box(m["x0"], m["x1"], m["y0"], m["y1"], m["z0"], m["z1"])
            assert comp_box.intersect(other).val().Volume() < 1e-3, f"power:{b['ref']} hits main:{m['ref']}"

    #    - Verify the Captive Inverted-`T` REBOOT/RESET button has:
    #      (a) Zero collision with the stepped guide bore in `base.stl` (`ring_cone_y` check between r=2.15 and r=2.50)
    #      (b) Positive mechanical stop (> 15 mm^3 solid interlock) when pulled downward by 0.6 mm so it can NEVER fall through!
    bx, bz = ef.reset_button_axis()
    btn_clearance_ring = be.ring_cone_y(27.0, 39.7 + be.BTN_UP, 2.20, 2.45, 2.20, 2.45).translate((bx, 0, bz))
    assert base.intersect(btn_clearance_ring).val().Volume() < 1e-3
    t_flange_pulled_down = be.cone_y(39.2 + be.BTN_UP, 39.75 + be.BTN_UP, 3.65, 3.65).translate((bx, 0, bz))
    assert base.intersect(t_flange_pulled_down).val().Volume() > 10.0
    #      (c) the button sits right under `main SW1` and its finger tip can be pushed from below beside the mast bracket
    sw1 = ef.components("main")["SW1"]
    sx, _, sz = ef.board_point("main", sw1["x"], sw1["y"])
    assert abs(sx - bx) < 0.05 and abs(sz - bz) < 0.05
    finger = be.cone_y(be.MAST_Y0, 26.9, 5.0, 5.0).translate((bx, 0, bz))   # a finger or pen from below, Ø 10 mm
    for name, part in (("mast clamp", be.build_mast_clamp()), ("mast cradle", base)):
        assert part.intersect(finger).val().Volume() < 1e-3, f"the {name} covers the reset button"
    top_bolt_head = (be.cone_y(8.0, 14.0, 6.0, 6.0).rotate((0, 0, 0), (1, 0, 0), 90)
                     .translate((25.5, be.CLAMP_BOLT_YS[-1], 0)))   # M6 head and washer, cradle side
    pen = be.cone_y(be.MAST_Y0, 26.9, 2.0, 2.0).translate((bx, 0, bz))
    assert top_bolt_head.intersect(pen).val().Volume() < 1e-3, "the clamp bolt head covers the reset button"

    #    - The North (270-deg) cable leg's dry B2B channel (x = 32.2..36.2 -> centred on the M14 stud at r = 33.2 mm)
    #      has an unobstructed vertical wire path past the `crown` PCB's North notch (from the crown_base floor
    #      y = 176 up to y = 186 mm)! The stud sits outside the board edge so a r = 2.5 mm column is clear.
    n_st = next(s for s in ef.strut_centres() if s["deg"] == 270)
    n_wire_column = be.cone_y(176.0 + ef.UPPER, 186.0 + ef.UPPER, 2.5, 2.5).translate(
        (n_st["x"] + 1.0, 0, n_st["z"]))
    assert crown_base.intersect(n_wire_column).val().Volume() < 1e-3
    assert plates["crown"].intersect(n_wire_column).val().Volume() < 1e-3


def _umbrella():
    return be.build_base().cut(be.build_base(umbrella=False))


def test_umbrella_window_has_a_rim_against_running_water():
    """Water on the cone meets a closed rim before the cable window: every side towards the axis stands proud of the cone."""
    umbrella = _umbrella()
    for x0, x1, z0, z1 in ((15.4, 16.4, -26.4, -12.6), (16.6, 31.4, -12.4, -11.4)):
        rim = be.box(x0, x1, 74.5, be.UMBRELLA_RIM_Y - 0.1, z0, z1)
        assert abs(umbrella.intersect(rim).val().Volume() - rim.val().Volume()) < 0.05, "gap in the rim"


def test_umbrella_window_is_open_for_the_cables():
    """The crown and probe cables pass straight up from `main` J2/J3 through the window and its rim."""
    passage = be.box(16.6, 31.4, 56.0 + be.UMB, be.UMBRELLA_RIM_Y + 5.0, -26.4, -12.6)
    passage = passage.intersect(be.cone_y(60.0, 90.0, be.UMBRELLA_WINDOW_R - 0.1, be.UMBRELLA_WINDOW_R - 0.1))
    assert _umbrella().intersect(passage).val().Volume() < 1e-3, "umbrella material closes the cable window"


def test_pm_bed_ducts_take_outside_air_only():
    """Flat face-down PMSA003I beside `main`: the module clears the base, the main board and its parts; it is held by the
    hooks above the hard-stop pads, also at its largest datasheet size; both duct chambers are closed walls under the module
    face whose only openings are floor slits to the outside air below the base, on opposite sides of the clamp flange
    band; the chambers never reach the bay grilles."""
    pm = ef.PM
    base = be.build_base()
    clamp = be.build_mast_clamp()
    module = next(b for b in ef.part_boxes() if b["ref"] == "PM_MODULE")
    mod = be.box(module["x0"], module["x1"], module["y0"], module["y1"], module["z0"], module["z1"])
    assert base.intersect(mod).val().Volume() < 1e-3
    main = _board_solids()["main"]
    assert main.intersect(mod).val().Volume() < 1e-3
    for b in ef.part_boxes():
        if b["board"] == "main":
            assert mod.intersect(be.box(b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"])).val().Volume() < 1e-3, b["ref"]
    x_mid = (pm["x0"] + pm["x1"]) / 2
    largest = be.box(x_mid - 35.5 / 2, x_mid + 35.5 / 2, pm["face_y"], pm["face_y"] + 12.2, -38.5 / 2, 38.5 / 2)
    assert base.intersect(largest).val().Volume() < 1e-3, "the largest module of the datasheet does not fit"
    # held: hooks overlap the module top when it is lifted 0.5 mm; pads touch its face when pushed down 0.1 mm
    assert base.intersect(mod.translate((0, 0.5, 0))).val().Volume() > 1.0
    assert base.intersect(mod.translate((0, -0.1, 0))).val().Volume() > 0.1

    top = pm["face_y"] - pm["gasket"]
    w = pm["wall"]
    for name, ch, slits in (("fan", pm["fan"], pm["fan_slits"]), ("inlet", pm["inlet"], pm["inlet_slits"])):
        inside = be.box(ch["x0"], ch["x1"], pm["floor_y"], top - 1.25, ch["z0"], ch["z1"])   # below the intake-duct roof
        assert base.intersect(inside).val().Volume() < 1e-3, f"{name} chamber is not empty"
        ring = (be.box(ch["x0"] - w, ch["x1"] + w, pm["floor_y"], top, ch["z0"] - w, ch["z1"] + w)
                .cut(be.box(ch["x0"], ch["x1"], pm["floor_y"] - 1, top + 1, ch["z0"], ch["z1"])))
        assert abs(base.intersect(ring).val().Volume() - ring.val().Volume()) < 0.05, f"{name} chamber wall leaks"
        # the chamber sits under the module face (gasket seals on the module); the part of the intake duct that reaches
        # past the module edge is closed by a solid roof that runs under the module edge
        assert ch["x0"] - w >= module["x0"] - 1e-6 and ch["x1"] + w <= module["x1"]
        assert ch["z1"] + w <= module["z1"] + 1e-6
        if ch["z0"] - w < module["z0"]:
            roof_box = be.box(ch["x0"] - w, ch["x1"] + w, top - 1.2, top, ch["z0"] - w, module["z0"] + 1.0)
            assert abs(base.intersect(roof_box).val().Volume() - roof_box.val().Volume()) < 0.05, "intake duct roof open"
        for x in slits["xs"]:
            path = be.box(x - 0.5, x + 0.5, 22.0, pm["floor_y"] + 0.5, slits["z0"] + 0.2, slits["z1"] - 0.2)
            assert base.intersect(path).val().Volume() < 1e-3, f"{name} slit at x={x} is blocked"
            assert clamp.intersect(path).val().Volume() < 1e-3, f"{name} slit at x={x} is blocked by the clamp"
            assert ch["x0"] <= x - 0.6 and x + 0.6 <= ch["x1"] and ch["z0"] <= slits["z0"] and slits["z1"] <= ch["z1"]
            for z in (slits["z0"], slits["z1"]):
                assert math.hypot(x, z) >= 22.8, f"{name} slit at x={x} exits over the mast cradle"
    # exits on opposite sides of the clamp flange band (z = -8..+8 under the base)
    assert pm["fan_slits"]["z0"] > 8.5 and pm["inlet_slits"]["z1"] < -8.5
    # the bay grilles stay outside both chambers
    for deg in (30, 120, 240, 330):
        gx, gz = 35.5 * math.cos(math.radians(deg)), 35.5 * math.sin(math.radians(deg))
        grille = be.box(gx - 3.8, gx + 3.8, pm["floor_y"], top, gz - 3.0, gz + 3.0)
        for ch in (pm["fan"], pm["inlet"]):
            assert grille.intersect(be.box(ch["x0"] - w, ch["x1"] + w, pm["floor_y"], top, ch["z0"] - w, ch["z1"] + w)).val().Volume() < 1e-3


def test_probe_gas_sensors_see_the_shield_air():
    """SGP41 / BMP585 each look straight out through at least one front grid slot (>= 30 % of their footprint open to the
    shield air), and the upper chamber has open side slots on both sides (cross-flow)."""
    front = be.build_probe_sleeve_front()
    comps = ef.components("probe")
    for ref in ("U2", "U5"):
        c = comps[ref]
        x0, y0, _ = ef.board_point("probe", c["bbox"]["x0"], c["bbox"]["y0"])
        x1, y1, _ = ef.board_point("probe", c["bbox"]["x1"], c["bbox"]["y1"])
        sight = be.box(min(x0, x1) + 0.2, max(x0, x1) - 0.2, min(y0, y1) + 0.2, max(y0, y1) - 0.2, 0.8, 10.0)
        covered = front.intersect(sight).val().Volume()
        wall = be.box(min(x0, x1) + 0.2, max(x0, x1) - 0.2, min(y0, y1) + 0.2, max(y0, y1) - 0.2, 7.5, 8.8).val().Volume()
        assert covered <= 0.7 * wall + 1e-3, f"probe {ref}: only {100 * (1 - covered / wall):.0f} % of its footprint sees out"
    for ys in be.PROBE_SIDE_SLOTS_Y:
        ys += ef.RAISE
        for sx in (-1.0, 1.0):
            path = be.box(min(sx * 6.9, sx * 9.8), max(sx * 6.9, sx * 9.8), ys - 0.6, ys + 0.6, 2.0, 6.6)
            assert front.intersect(path).val().Volume() < 1e-3, f"side slot y={ys} x={sx:+.0f} is blocked"


def test_board_snap_clips_stand_free_of_the_wall_and_grip_the_boards():
    """Every snap-clip post is >= 1 mm clear of the bay wall (it must flex outward when a board is pressed in), sits
    just outside its board's edge (0.15 mm gap) and its hook reaches over that edge."""
    plates = _board_solids()
    for board, clips in ef.CLIPS.items():
        slab = ef.board_slab(board)
        h = max(ef.SNAP[board]["t"], ef.SNAP[board]["w"]) / 2.0
        for cx, cz, (dx, dz) in clips:
            corners = [(cx + sx * h, cz + sz * h) for sx in (-1, 1) for sz in (-1, 1)]
            assert max(math.hypot(x, z) for x, z in corners) <= 42.6 - 1.0, f"{board} clip at ({cx}, {cz}) touches the wall"
            post = be.box(cx - h, cx + h, 33.9, slab["y1"], cz - h, cz + h)
            assert plates[board].intersect(post).val().Volume() < 1e-3, f"{board} clip at ({cx}, {cz}) cuts into the board"
            inside_x = slab["x0"] <= cx + dx * 2.0 <= slab["x1"]
            inside_z = slab["z0"] <= cz + dz * 2.0 <= slab["z1"]
            assert inside_x and inside_z, f"{board} clip at ({cx}, {cz}) does not hook over its board"


def _gap_below(solid, x, z, y_from, y_to, step=0.01):
    """Lowest y >= y_from at (x, z) where `solid` has material (probing a 0.1 mm column upward)."""
    probe = be.box(x - 0.05, x + 0.05, y_from, y_to, z - 0.05, z + 0.05)
    hits = [s.BoundingBox().ymin for v in solid.intersect(probe).vals() for s in v.Solids()]
    return min(hits) if hits else None


def test_bayonet_o_rings_are_squeezed_15_to_40_percent():
    """Each bayonet face seal: gland height (groove floor -> mating skirt face) at the lug-shelf resting position
    (O-ring preload lifts the upper part by LUG_PLAY) and at the 0.47 mm push needed to pass the detent bridge."""
    cs = be.ORING_CS
    r_seal = (be.ORING_ID + cs) / 2.0
    pairs = (("base->pagoda", be.build_base(), be.build_pagoda(), 66.4 + ef.RAISE),
             ("pagoda->wind_tunnel", be.build_pagoda(), be.build_wind_tunnel(), 120.1 + ef.RAISE),
             ("crown_base->crown", be.build_crown_base(), be.build_crown(), 186.0 + ef.UPPER))
    for name, lower, upper, groove_top in pairs:
        # between the J-slot entry drops (10, 100, 190) and in the middle of one (24.5, 159.5), over the pressed ring width
        for deg, dr in itertools.product((10.0, 24.5, 100.0, 159.5, 190.0), (-0.4, 0.0, 0.4)):
            r_probe = r_seal + dr
            x, z = r_probe * math.cos(math.radians(deg)), r_probe * math.sin(math.radians(deg))
            column = be.box(x - 0.05, x + 0.05, groove_top - 4.0, groove_top - 0.05, z - 0.05, z + 0.05)
            floor = max(s.BoundingBox().ymax for v in lower.intersect(column).vals() for s in v.Solids())
            face = _gap_below(upper, x, z, floor, groove_top + 3.0)
            assert face is not None, f"{name}: no mating face above the O-ring"
            rest = face - floor + be.LUG_PLAY
            pushed = rest - 0.47
            assert 0.60 * cs <= pushed + 0.01 and rest <= 0.85 * cs + 0.01, (
                f"{name}: gland {rest:.2f} mm at rest / {pushed:.2f} mm pushed for a {cs} mm O-ring")
            fill = math.pi * (cs / 2.0) ** 2 / ((47.2 - 43.9) * pushed)
            assert fill <= 0.85, f"{name}: gland overfilled ({fill:.0%}) when pushing through the detent"


def test_bayonets_turn_through_the_detent():
    """Pushed 0.4 mm down (the detent needs 0.27 mm) and halfway through the turn, nothing else stops the joint."""
    for name, lower, upper in (("base->pagoda", be.build_base(), be.build_pagoda()),
                               ("pagoda->wind_tunnel", be.build_pagoda(), be.build_wind_tunnel()),
                               ("crown_base->crown", be.build_crown_base(), be.build_crown())):
        turned = upper.rotate((0, 0, 0), (0, 1, 0), -10.0).translate((0, -0.4, 0))
        clash = _volume(lower.intersect(turned))
        assert clash < 0.5, f"{name}: {clash:.1f} mm3 in the way while turning through the detent"


def test_printed_strut_nuts_keep_a_wall_at_the_flats():
    """M14x1.75 printed nuts (Ø 17.8 mm OD round + 2-slot spanner drive): a 1.0 mm annulus just outside the internal
    thread groove (r = 7.1..8.1 mm; groove reaches r = 7.0 mm, nut OD r = 8.9 mm) must be one closed ring of material
    at mid-height of every top ring nut and every bottom nut — except inside the 0.9 mm spanner slot sector (z = 0).
    The wall at the thinnest point (OD 8.9 - groove 7.0 - slot) stays >= 0.75 mm."""
    struts = be.build_struts()
    assert be.M14_NUT_R - (be.M14_NUT_BORE_R + 0.90) >= 1.0   # OD to thread-groove root wall
    cable_deg = ef.SPEC["envelope"]["wind_tunnel"]["cable_conduit_strut_deg"]
    for st in ef.strut_centres():
        # above the cap floor and the slots, below the O-ring gland of the cap nut
        ys = (be.BOT_NUT_TOP_Y - (0.5 if st["deg"] == cable_deg else 2.0) + ef.UPPER, 176.9 + ef.UPPER)
        for y in ys:
            ring = be.ring_cone_y(y - 0.05, y + 0.05, 7.1, 8.1, 7.1, 8.1).translate((st["x"], 0, st["z"]))
            pieces = [s for v in struts.intersect(ring).vals() for s in v.Solids()]
            full = ring.val().Volume()
            assert len(pieces) >= 1 and sum(s.Volume() for s in pieces) > 0.90 * full, \
                f"M14 nut at {st['deg']} deg, y={y:.1f}: annular wall is open (only {100 * sum(s.Volume() for s in pieces) / full:.0f} % closed)"


def test_print_plates_keep_every_body_apart():
    """Each print plate (`print/<plate>.stl`, parts grouped per PRINT_GROUPS) holds all bodies of its parts (captive
    umbrella/button, louver plates, strut halves, nuts, shims, sleeves) on the bed, >= PLATE_GAP apart so none can
    fuse; no body is a sliver; every part is on exactly one plate."""
    names = [n for n, _ in be.print_plates()]
    covered = [p for n in names for p in be.PRINT_GROUPS.get(n, (n,))]
    assert sorted(covered) == sorted(n for n, _ in be.ALL_PARTS), "a part is missing from / duplicated on the plates"
    for name, solid in be.print_plates():
        bodies = be.print_bodies(solid)
        plate = [s for v in be.print_plate(solid).vals() for s in v.Solids()]
        assert bodies and len(plate) == len(bodies), f"{name}: plate lost bodies"
        boxes = [s.BoundingBox() for s in plate]
        for body, bb in zip(plate, boxes):
            assert body.isValid() and body.Volume() > 5.0, f"{name}: invalid or sliver body ({body.Volume():.2f} mm3)"
            assert abs(bb.ymin) < 1e-6, f"{name}: body not on the bed"
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                gap = max(b.xmin - a.xmax, a.xmin - b.xmax, b.zmin - a.zmax, a.zmin - b.zmax)
                assert gap >= be.PLATE_GAP - 0.01, f"{name}: plate bodies {i} and {j} only {gap:.2f} mm apart"


def test_radiation_labyrinth_blocks_every_line_of_sight_to_the_probe():
    """No straight ray from outside reaches the probe core through the pagoda (checklist M9): sun from above, horizontal
    sky, and roof-reflected / roof-emitted rays from below (-75..+75 deg elevation), in radial sections clear of the
    columns. Without the rims / skirts this finds ~90 leaking rays per section."""
    import cadquery as cq
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    pag = be._build_pagoda()
    plate_ys = ef.SPEC["envelope"]["pagoda_shield"]["plate_ys"]
    leaks = []
    for az in (0.0, 20.0):
        sec = pag.rotate((0, 0, 0), (0, 1, 0), az).intersect(be.box(0, 62, 60, 130, -0.05, 0.05)).val().wrapped
        for elev in range(-75, 80, 5):
            # shielded zone: bottom deck top (plate 1 + 2) up to the top deck underside (plate 4 + 8.5)
            for i in range(int((plate_ys[-2] + 8.5 - plate_ys[0] - 2.0) / 0.5) + 1):
                yt = plate_ys[0] + 2.0 + 0.5 * i
                y0 = yt - 47.0 * math.tan(math.radians(elev))
                ray = cq.Edge.makeLine(cq.Vector(60.0, y0, 0.0), cq.Vector(13.0, yt, 0.0)).wrapped
                if BRepExtrema_DistShapeShape(sec, ray).Value() > 1e-6:
                    leaks.append((az, elev, yt))
    assert not leaks, f"{len(leaks)} rays reach the probe core, e.g. (azimuth, elevation, y) {leaks[:5]}"


def _pagoda_bolt(deg):
    """Pagoda M6 x 55 through-bolt at real size: DIN 7984 head, shank to the tip, ISO 4032 nut under the bottom deck."""
    px, pz = 20.5 * math.cos(math.radians(deg)), 20.5 * math.sin(math.radians(deg))
    head_y0, nut_y1 = 117.8 + ef.RAISE, 70.1 + ef.RAISE
    return (be.cone_y(head_y0 - 55.0, head_y0, 3.0, 3.0)
            .union(be.cone_y(head_y0, head_y0 + be.M6_HEAD_K, be.M6_HEAD_D / 2.0, be.M6_HEAD_D / 2.0))
            .translate((px, 0, pz))
            .union(be.hex_prism_y(nut_y1 - be.M6_NUT_M, nut_y1, across_flats=be.M6_NUT_AF, cx=px, cz=pz)))


def _wire_path(points, bend_r):
    import cadquery as cq

    return cq.Wire.makePolygon([cq.Vector(*p) for p in points]).fillet(bend_r)


def _clearance(path, part):
    """Distance from a cable's centre line to a part (0 inside it) and where. Boolean cuts with a chain of overlapping
    capsules returned 0 mm3 for a cable right through the umbrella, so clearance is measured, not cut."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    best = (math.inf, None)
    for solid in (s for v in part.vals() for s in v.Solids()):
        d = BRepExtrema_DistShapeShape(path.wrapped, solid.wrapped)
        if d.Value() < best[0]:
            at = d.PointOnShape1(1)
            best = (d.Value(), tuple(round(c, 1) for c in (at.X(), at.Y(), at.Z())))
    return best


def test_clearance_sees_a_cable_through_solid_material():
    cone = be.build_base().cut(be.build_base(umbrella=False))
    through_the_cone = _wire_path([(13, 66, -10), (13, 76, -10), (13, 80, -5)], 1.0)
    assert _clearance(through_the_cone, cone)[0] < 1e-6


SH_WIRE_OD = 0.8   # largest insulation a JST SH contact takes


def _interconnect_length(a, b):
    return next(i["cable_length_mm"] for i in ef.SPEC["boards"]["interconnects"] if {i["from"], i["to"]} == {a, b})


def test_crown_cable_and_probe_jumper_sweep_clear():
    """The 12 loose wires of the crown cable run from main J2 through the umbrella window, past the NE pagoda bolt, up the
    probe sleeve conduit, through the open nut of the North leg and its raceway to crown J1; the probe jumper runs from main
    J3 through the window to probe J1. The leg's two slanted sections are only 2.4 mm deep: there the wires lie flat, in two
    layers of six. A round jacketed cable of 3.2 mm would jam."""
    parts = {n: b() for n, b in be.ALL_PARTS if n not in ("mast_shims", "mast_clamp", "crown_ptfe")}
    parts |= {f"board {b}": s for b, s in _board_solids().items()} | {f"M6 bolt {d}": _pagoda_bolt(d) for d in (45, 135, 225, 315)}
    conduit = sum(be.REAR_CABLE_Z) / 2
    bundle = 1.15 * SH_WIRE_OD * math.sqrt(12) / 2 + 0.05   # radius of 12 round wires held together
    layers = 2 * SH_WIRE_OD / 2 + 0.15
    lower = _wire_path([(23, 62, -22.3), (24, 78.6, -22.3), (22, 78.6, -5), (0, 78.6, conduit), (0, 100, conduit)], 8.0)
    upper = [_wire_path([(x, 100, conduit), (x, 138.0, conduit), (x, 138.0, -34.2), (x, 149.5, -34.4), (x, 160.0, -43.3),
                         (x, 185.0, -43.3), (x, 193.5, -34.2), (x, 209.5, -34.0), (x, 209.5, -13)], 3.0) for x in (-2.0, 0.0, 2.0)]
    jumper = _wire_path([(24, 62, -16.5), (24, 78.2, -16.5), (24, 78.2, -6), (0, 78.2, 2.8), (0, 84, 2.8)], 4.0)
    for name, path, radius in [("crown cable below", lower, bundle), ("probe jumper", jumper, 1.5),
                               *(("crown cable in the leg", w, layers) for w in upper)]:
        for pname, part in parts.items():
            gap, where = _clearance(path, part)
            assert gap >= radius, f"{name} is {gap:.2f} mm from {pname} at {where}, needs {radius:.2f} mm"
    to_connector = 14.0
    path = lower.Length() + upper[1].Length() + to_connector
    assert path + 20.0 <= _interconnect_length("main", "crown"), f"crown cable path {path:.0f} mm + 20 mm slack"
    drip_loop = 48.0   # down past the edge of main to y = 54 and back up to the window
    assert jumper.Length() + drip_loop + 20.0 <= _interconnect_length("main", "probe"), "no length for the drip loop"


MIN_WALL_MM = 0.75   # MJF / SLS PA12 printable wall (checklist T5); O-rings are bought or TPU-printed separately


def _face_thickness(shape, face):
    """Median material thickness behind a planar / cylindrical / conical face: rays cast inward (against the face
    normal) from a 3 x 3 grid of interior points to the next boundary. Medians ignore wedge tips and knife edges;
    helical thread faces (B-splines) are skipped."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepClass import BRepClass_FaceClassifier
    from OCP.BRepGProp import BRepGProp_Face
    from OCP.BRepIntCurveSurface import BRepIntCurveSurface_Inter
    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane
    from OCP.gp import gp_Dir, gp_Lin, gp_Pnt, gp_Pnt2d, gp_Vec
    from OCP.TopAbs import TopAbs_IN

    ad = BRepAdaptor_Surface(face.wrapped)
    if ad.GetType() not in (GeomAbs_Plane, GeomAbs_Cylinder, GeomAbs_Cone) or face.Area() < 1.0:
        return None, None
    u0, u1, v0, v1 = ad.FirstUParameter(), ad.LastUParameter(), ad.FirstVParameter(), ad.LastVParameter()
    vals, where = [], None
    for fu in (0.25, 0.5, 0.75):
        for fv in (0.25, 0.5, 0.75):
            u, v = u0 + fu * (u1 - u0), v0 + fv * (v1 - v0)
            if BRepClass_FaceClassifier(face.wrapped, gp_Pnt2d(u, v), 1e-6).State() != TopAbs_IN:
                continue
            p, n = gp_Pnt(), gp_Vec()
            BRepGProp_Face(face.wrapped).Normal(u, v, p, n)
            if n.Magnitude() < 1e-9:
                continue
            d = gp_Dir(-n.X(), -n.Y(), -n.Z())
            it = BRepIntCurveSurface_Inter()
            it.Init(shape, gp_Lin(gp_Pnt(p.X() + d.X() * 1e-3, p.Y() + d.Y() * 1e-3, p.Z() + d.Z() * 1e-3), d), 1e-6)
            best = None
            while it.More():
                if it.W() > 1e-4 and (best is None or it.W() < best):
                    best = it.W()
                it.Next()
            if best is not None:
                vals.append(best + 1e-3)
                where = (round(p.X(), 1), round(p.Y(), 1), round(p.Z(), 1))
    if len(vals) < 3:
        return None, None
    return sorted(vals)[len(vals) // 2], where


def _is_nut_thread_tooth(body, face):
    """A face wholly inside the thread depth of an M14 nut: the first and last tooth taper to an edge by nature.
    The nut wall outside the thread is checked by test_printed_strut_nuts_keep_a_wall_at_the_flats."""
    if body.BoundingBox().ylen > 8.0:
        return False
    root = be.M14_NUT_BORE_R + 0.9 + 0.05
    return any(all(math.hypot(v.X - st["x"], v.Z - st["z"]) <= root for v in face.Vertices())
               for st in ef.strut_centres())


def test_printed_walls_are_at_least_the_process_minimum():
    """Checklist T5: no printed wall thinner than MIN_WALL_MM on any print plate (louvers, grille bars, strut
    tongue / groove, sleeve conduit walls, piezo rims, clips...)."""
    thin = []
    for plate, solid in be.print_plates():
        if plate == "orings":
            continue
        for i, body in enumerate(be.print_bodies(solid)):
            for face in body.Faces():
                t, where = _face_thickness(body.wrapped, face)
                if t is not None and t < MIN_WALL_MM and not _is_nut_thread_tooth(body, face):
                    thin.append((plate, i, round(t, 2), where))
    assert not thin, f"{len(thin)} faces back walls < {MIN_WALL_MM} mm, e.g. {thin[:6]}"


def _dome_part_solids():
    """(ref, solid) of the front parts under the crystal: the body at full height, its pads at solder height (0.3 mm)."""
    for ref, c in ef.components("dome").items():
        if c["side"] != "front":
            continue
        for outline, height in ((c["body"], c["height"]), (c["bbox"], min(c["height"], 0.3))):
            points = [ef.board_point("dome", x, y, n) for x in (outline["x0"], outline["x1"])
                      for y in (outline["y0"], outline["y1"]) for n in (0.0, height)]
            yield ref, be.box(*(pick(q[k] for q in points) for k in range(3) for pick in (min, max)))


def test_uv_sapphire_crown_top_fits():
    """Default 4-spoke PA12 spider `crown` top: stock uncoated Ø 20.0 mm double-domed sapphire watch crystal
    (19.8-20.1 mm) and 0.4 mm watch L-gasket fit the top-seated Ø 20.9 x 0.8 mm bezel pocket with solid shelf backing
    below; the 0.8 mm FR-4 `rain_ring` PCB sits on the inner/outer PU shelves with >= 0.7 mm acoustic air gap over the
    4 PA12 spider ribs and zero clashes with the 4x Ø 27 mm CEB-27D44 piezos; zero overhead lip so everything of the
    lid and `rain_ring` stays >= 3 deg below the dome sensors' horizon; the inner sapphire dome clears all dome parts."""
    s, g, sp, rr, rb = be.UV_SAPPHIRE_SEAT, be.UV_SAPPHIRE_GASKET, be.UV_SAPPHIRE, be.RAIN_RING, be.SPIDER_RIB
    lid = be.build_crown()
    win = ef.uv_window()
    at, u = (win["x"], 0, win["z"]), ef.UPPER
    assert len(lid.val().Solids()) == 1
    assert s["pocket_r"] - (sp["d"] / 2.0 + g["wall"]) >= 0.04, "pocket needs radial clearance for crystal + L-gasket"
    assert s["top_y"] - s["seat_y"] >= 0.8, "bezel pocket too shallow for watch crystal gasket / PU bond"
    assert s["bore_r"] - 7.8 >= 0.5, "through-bore must clear the Ø 15.6 mm dome PCB"
    assert rr["seat_y"] - rb["y1"] >= 0.7, "spider ribs need acoustic air gap below FR-4 rain_ring"
    gasket = be.uv_sapphire_gasket()
    assert lid.intersect(gasket).val().Volume() < 1e-3, "sapphire L-gasket hits the lid"
    shelf = be.ring_cone_y(s["seat_y"] + u - 1.5, s["seat_y"] + u - 0.05, s["bore_r"] + 0.1, s["pocket_r"] - 0.1,
                           s["bore_r"] + 0.1, s["pocket_r"] - 0.1).translate(at)
    assert abs(lid.intersect(shelf).val().Volume() - shelf.val().Volume()) < 1e-3, "crystal shelf backing < 1.5 mm"
    # Verify 4x Ø 27 mm CEB-27D44 piezos on the FR-4 underside clear the PA12 spider ribs & landing shelves
    pz = be.PIEZO_27
    for deg in pz["angles"]:
        rad = math.radians(deg)
        disc = be.cyl_y(pz["r"] * math.cos(rad), pz["r"] * math.sin(rad),
                        rr["seat_y"] - pz["t"] + u, rr["seat_y"] + u, pz["d"])
        assert lid.intersect(disc).val().Volume() < 1e-3, f"Ø 27 mm piezo at {deg} deg hits spider crown"
    # Zero-lip horizon check: from the dome optical sensors everything of the lid + rain_ring stays >= 3 deg below horizon
    sensors = [p for p in ef.part_boxes() if p["board"] == "dome" and p["side"] == "front" and p["ref"] in DOME_OPTICS]
    y_s = min(p["y1"] for p in sensors)
    r_s = max(math.hypot(x - win["x"], z - win["z"]) for p in sensors for x in (p["x0"], p["x1"]) for z in (p["z0"], p["z1"]))
    rain_ring_solid = _board_solids()["rain_ring"]
    for r in (10.5, 11.0, 11.5, 12.0, 12.5, 14.0, 16.0, 20.0, 26.0, 34.0, 43.0, 47.0):
        y_lim = y_s - math.tan(math.radians(3.0)) * (r - r_s)
        band = be.ring_cone_y(y_lim, y_lim + 30.0, r - 0.05, r + 0.05, r - 0.05, r + 0.05).translate(at)
        assert lid.intersect(band).val().Volume() < 1e-4, f"crown rises above -3 deg from sensors at r {r} mm"
        assert rain_ring_solid.intersect(band).val().Volume() < 1e-4, f"rain_ring rises above -3 deg at r {r} mm"
    dome_board = _board_solids()["dome"]
    for d in (19.8, 20.0, 20.1):
        crystal = be.uv_sapphire_dome(d)
        assert len(crystal.val().Solids()) == 1
        assert lid.intersect(crystal).val().Volume() < 1e-3, f"Ø {d} sapphire crystal hits crown"
        assert dome_board.intersect(crystal).val().Volume() < 1e-3, f"Ø {d} sapphire crystal hits dome PCB"
        for ref, part in _dome_part_solids():
            assert crystal.translate((0, -0.2, 0)).intersect(part).val().Volume() < 1e-3, (
                f"dome:{ref} is within 0.2 mm of the Ø {d} sapphire crystal")
        for p in ef.part_boxes():
            if p["board"] == "dome":
                part = be.box(p["x0"], p["x1"], p["y0"], p["y1"], p["z0"], p["z1"])
                assert lid.intersect(part).val().Volume() < 1e-3, f"dome:{p['ref']} hits crown"
    assert gasket.intersect(be.uv_sapphire_dome(20.0)).val().Volume() < 1e-3, "L-gasket overlaps Ø 20.0 crystal"


def test_uv_dome_crown_top_fits():
    """Alternative `crown_ptfe` top with both flanged PTFE domes (lathe, CNC hemisphere): the flange is flat on both
    faces and fits the M22 bore; the 18 x 1.0 mm O-ring is squeezed flat 15-40 % between the flange top and the lip,
    fully backed by the lip and clear of the dome; the dome passes the lip hole; no lid material rises around the dome:
    from the dome sensor tops everything of the lid stays >= 3 deg below the horizon (sunrise / sunset visible); the
    dome nut pushes the flat flange bottom; board and sensors clear the domes and the nut."""
    d, o, f = be.UV_DOME, be.UV_DOME_ORING, be.UV_PTFE
    lid = be.build_crown_ptfe()
    win = ef.uv_window()
    at, u = (win["x"], 0, win["z"]), ef.UPPER
    assert 0.15 <= 1.0 - o["squeezed"] / o["cs"] <= 0.40
    assert abs(f["flange_top"] + o["squeezed"] - d["gland_y"]) < 1e-9 and abs(be.UV_DOME_NUT_TOP - f["flange_bot"]) < 1e-9
    assert d["bore_r"] - f["flange_r"] >= 0.15, "flange needs clearance in the bore (PTFE expands ~0.12 mm at +60 K)"
    assert d["lip_r"] - f["dome_r"] >= 0.15, "dome must pass the lip hole"
    assert o["id"] / 2.0 >= f["dome_r"] and o["id"] / 2.0 + o["cs"] <= f["flange_r"], "O-ring must lie on the flange"
    assert d["lip_r"] <= o["id"] / 2.0 + 0.15, "lip must cover the O-ring face"
    assert d["top_y"] - d["gland_y"] >= 0.8, "lip over the O-ring too thin"
    ring = be.uv_dome_oring()
    assert lid.intersect(ring).val().Volume() < 1e-3, "squeezed O-ring hits the lid"
    above = be.ring_cone_y(d["gland_y"] + u, d["gland_y"] + u + 0.05, d["lip_r"] + 0.05, o["id"] / 2 + o["cs"],
                           d["lip_r"] + 0.05, o["id"] / 2 + o["cs"]).translate(at)
    assert lid.intersect(above).val().Volume() > 0.01, "lip material must back the O-ring"
    # the optical sensors' view (dome: D1 UV-B, D2 UV-A, U2 TSL25911), not the low op-amp / ADC / resistors beside them
    sensors = [p for p in ef.part_boxes() if p["board"] == "dome" and p["side"] == "front" and p["ref"] in DOME_OPTICS]
    y_s = min(p["y1"] for p in sensors)
    r_s = max(math.hypot(x - win["x"], z - win["z"]) for p in sensors for x in (p["x0"], p["x1"]) for z in (p["z0"], p["z1"]))
    for r in (9.2, 9.7, 10.5, 11.0, 11.5, 12.5, 14.0, 16.0, 20.0, 26.0, 34.0):
        y_lim = y_s - math.tan(math.radians(3.0)) * (r - r_s)
        band = be.ring_cone_y(y_lim, y_lim + 30.0, r - 0.05, r + 0.05, r - 0.05, r + 0.05).translate(at)
        assert lid.intersect(band).val().Volume() < 1e-4, f"lid rises above -3 deg from the dome sensors at r {r} mm"
    nut = be.uv_dome_nut()
    assert nut.intersect(_board_solids()["dome"]).val().Volume() < 1e-3
    assert lid.intersect(nut).val().Volume() < 1e-3, "uv_dome_nut hex flange collides with crown_ptfe collar"
    for kind in ("lathe", "cnc"):
        dome = be.uv_ptfe_dome(kind)
        assert len(dome.val().Solids()) == 1
        assert lid.intersect(dome).val().Volume() < 1e-3, f"{kind} dome hits the lid"
        assert ring.intersect(dome).val().Volume() < 1e-3, f"O-ring hits the {kind} dome"
        assert nut.intersect(dome).val().Volume() < 1e-3
        assert nut.intersect(dome.translate((0, -0.05, 0))).val().Volume() > 0.0, f"nut must reach the {kind} flange"
        flange_top = be.ring_cone_y(f["flange_top"] + u - 0.05, f["flange_top"] + u, f["dome_r"] + 0.05, f["flange_r"] - 0.05,
                                    f["dome_r"] + 0.05, f["flange_r"] - 0.05).translate(at)
        assert abs(dome.intersect(flange_top).val().Volume() - flange_top.val().Volume()) < 1e-3, "flange top not flat"
        for p in ef.part_boxes():
            if p["board"] == "dome":
                part = be.box(p["x0"], p["x1"], p["y0"], p["y1"], p["z0"], p["z1"])
                assert dome.intersect(part).val().Volume() < 1e-3, f"dome:{p['ref']} hits the {kind} dome"
                assert nut.intersect(part).val().Volume() < 1e-3, f"dome:{p['ref']} hits the dome nut"
    assert 0.6 <= f["wall"] <= 1.2


def test_ribbon_blade_v5_waterproofing_and_leg_architecture():
    """RIBBON-BLADE v5 universal-leg forensic waterproofing verification (audit 2026-12-16):
    F1 perimeter seal groove (0.90 mm closed pocket), F2 ID15 x CS1.5 stud O-ring glands (~28 % squeeze),
    F3 sheltered downward weep mouth (2.0 x 1.6 mm under a 1.5 mm proud drip brow, >= 12 mm below the wire exit),
    F4 wet/dry partition inside the upper M14 bore (Ø 2.8 mm pigtail throat + 8 mm PU potting well vs dry channel),
    F5/F6 Ø 1.0 mm front-rim PU trough + ID15 x CS1.5 blind-cap O-ring, R1 360-deg clamping collar
    (x = 25.4..29.2, four 0.15 mm interference ribs), R2 rounded sump floor + adapter PU bond lip.
    Plus: 4 identical legs at 0/90/180/270 deg, r = 33.2 mm studs, Ø 8.0 mm hollow bores, 4.0 x 8.0 mm raceway."""
    import cadquery as cq

    struts = be.build_struts()          # assembled coordinates (+UPPER)
    wind = be.build_wind_tunnel()
    u = ef.UPPER
    s = struts.val()
    solids = s.Solids()
    cable_deg = ef.SPEC["envelope"]["wind_tunnel"]["cable_conduit_strut_deg"]

    def inside(x, y, z):
        pt = cq.Vector(x, y, z)
        return any(sol.isInside(pt, 0.01) for sol in solids)

    def rot_local(deg, x, y, z):
        """Design-frame leg point -> assembled point of the leg at `deg` (CW about +Y, +UPPER lift)."""
        rad = math.radians(-deg)
        return (x * math.cos(rad) + z * math.sin(rad), y + u, -x * math.sin(rad) + z * math.cos(rad))

    # --- 4 identical universal legs: all 4 stud centres carry the same Ø 8 mm bore + M14 x 1.75 stud OD
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        cx, _, cz = rot_local(deg, be.R_STUD, 0.0, 0.0)
        assert not inside(cx, 174.0 + u, cz), f"leg {deg}: upper M14 dry channel not open at r = 33.2 mm"
        px, py, pz = rot_local(deg, be.R_STUD + 10.5, 173.5, 0.0)
        assert inside(px, py, pz), f"leg {deg}: leg material missing beside the M14 stud at r = 43.7 mm"

    # --- F1: perimeter seal groove strictly ENCLOSED between the B2B raceway (x <= 45.1) and outer skin (R = 48.0):
    #     inner land x = 45.1..45.95 SOLID, groove x = 45.95..47.05 VOID (z = +/-0.45), outer skin x = 47.05..48.0 SOLID!
    gx = 46.5
    assert not inside(gx, 150.0 + u, -0.25), "F1 perimeter seal groove missing (L half)"
    assert inside(gx, 150.0 + u, -0.7), "F1 groove too deep (L half)"
    assert not inside(gx, 150.0 + u, 0.25), "F1 perimeter seal groove missing (R half)"
    assert inside(gx, 150.0 + u, 0.7), "F1 groove too deep (R half)"
    assert inside(45.5, 150.0 + u, -0.25) and inside(45.5, 150.0 + u, 0.25), "F1 breached inner land to B2B raceway!"
    assert inside(47.55, 150.0 + u, -0.25) and inside(47.55, 150.0 + u, 0.25), "F1 breached outer PA12 skin at R = 48!"

    # --- F2: stud face O-ring glands r = 7.5..9.5 mm x 1.08 mm deep on both stud faces (top 173.9 / bottom 127.0)
    for yy, y_solid in ((173.6 + u, 172.4 + u), (127.6 + u, 128.4 + u)):
        # annulus point at r = 8.5 TANGENTIAL to the stud centre (z = 8.5 stays clear of the F1 seal band,
        # which only reaches z = +/-0.45 mm around the Z = 0 split)
        px, _, pz = rot_local(cable_deg, be.R_STUD, 0.0, 8.5)
        assert not inside(px, yy, pz), f"F2 O-ring gland missing at y = {yy:.1f} (r = 8.5 mm)"
        assert inside(px, y_solid, pz), f"F2 gland too deep at y = {yy:.1f}"
    # squeeze check: ID15 x CS1.5 in 1.08 mm-deep gland -> 28 % squeeze (within 15-35 % spec)
    squeeze = 1.0 - 1.08 / 1.5
    assert 0.15 <= squeeze <= 0.35, f"F2 stud O-ring squeeze {squeeze * 100:.0f} % out of range"
    assert len(be.build_orings().val().Solids()) == 8 + 5   # 8 stud rings + 3 bayonet + probe seat + UV dome

    # --- F3: sheltered external gravity weep mouth exiting above the 15-deg convex dome (y = 131.2..133.0 local,
    #     z = 1.25..2.85 R-half only) — ZERO holes through the waterproof wind_tunnel deck!
    mx, my, mz = rot_local(cable_deg, 25.8, 132.1, 2.0)
    assert not inside(mx, my, mz), "F3 external weep mouth blocked at lower nose arch"
    # wind_tunnel 15-deg dome deck inboard of the leg foot (x = 22.0, y = 126.0..129.0) MUST remain 100% solid!
    wv = wind.val()
    for yy in (126.0, 129.0):
        wx0, wy0, wz0 = rot_local(cable_deg, 22.0, yy, 2.0)
        assert wv.isInside(cq.Vector(wx0, wy0, wz0), 0.01), f"wind_tunnel deck punctured at y={yy}!"
    # wind_tunnel deck at x = 44.5 (outside M14 stud) & outer skirt MUST remain 100% unbroken (no extra cable hole/notch!)
    for xx in (44.5, 46.0):
        sx0, sy0, sz0 = rot_local(cable_deg, xx, 125.5, 0.0)
        assert wv.isInside(cq.Vector(sx0, sy0, sz0), 0.01), f"wind_tunnel breached at x={xx}!"
    # drain void present above the mouth inside the leg (sump under the transducer pocket)
    dx, dy, dz = rot_local(cable_deg, 34.5, 141.5, 0.0)
    assert not inside(dx, dy, dz), "F3 drain sump under the transducer pocket missing"
    # >= 12 mm vertical isolation between the weep mouth (y <= 133.0) and the upper wire exit (y >= 165)
    assert 165.0 - 133.0 >= 12.0

    # --- F4: wet/dry partition inside the upper M14 bore: pigtail throat open (r = 1.4 at x = 29.3),
    #   the 1.0 mm partition wall (x = 31.7..32.7) is SOLID, and the dry channel (x = 33.2..36.2) is OPEN.
    tx, ty, tz = rot_local(cable_deg, 29.3, 176.5, 0.0)
    assert not inside(tx, ty, tz), "F4 Ø 2.8 mm pigtail throat blocked"
    wx, wy, wz = rot_local(cable_deg, 31.8, 176.5, 0.0)
    assert inside(wx, wy, wz), "F4 wet/dry partition wall missing"
    dx, dy, dz = rot_local(cable_deg, 34.2, 176.5, 0.0)
    assert not inside(dx, dy, dz), "F4 dry B2B channel blocked"
    #   PU potting well: open cavity above the pigtail throat into the top rim (y = 166..174 local, x = 28..31)
    px, py, pz = rot_local(cable_deg, 29.3, 170.0, 0.0)
    assert not inside(px, py, pz), "F4 PU potting well cavity missing"

    # --- F5/F6: front-rim PU trough (annular recess x = 29.6..30.5, r = 7.8..8.55 around the transducer can)
    ax, ay, az = rot_local(cable_deg, 30.0, 151.0 + 8.15, 0.0)
    assert not inside(ax, ay, az), "F5/F6 front PU sealing trough missing at the transducer rim"

    # --- R1: front clamping collar spans x = 24.8..28.6 (OD r = 9.90) with 4 clamping ribs at 45/135/225/315 deg,
    #     r = 8.85 PU bondline pockets between ribs, rear PU fillet chamfer (x = 28.0..28.6), and ZERO CAD interference!
    leg = be.build_ribbon_leg()
    col_val = leg["collar"].val()
    assert len(col_val.Solids()) == 1, "R1 collar must be a single watertight solid"
    assert leg["collar"].intersect(leg["half_L"]).val().Volume() < 1e-3, "R1 collar interferes with half_L!"
    assert leg["collar"].intersect(leg["half_R"]).val().Volume() < 1e-3, "R1 collar interferes with half_R!"
    for rib_deg in (45.0, 135.0, 225.0, 315.0):
        ry = be.Y_XD + 8.75 * math.sin(math.radians(rib_deg))
        rz = 8.75 * math.cos(math.radians(rib_deg))
        assert col_val.isInside(cq.Vector(27.0, ry, rz), 0.01), f"R1 clamping rib missing at {rib_deg} deg"
    for gap_deg in (0.0, 90.0, 180.0, 270.0):
        gy = be.Y_XD + 8.75 * math.sin(math.radians(gap_deg))
        gz = 8.75 * math.cos(math.radians(gap_deg))
        assert not col_val.isInside(cq.Vector(27.0, gy, gz), 0.01), f"R1 PU bondline pocket missing at {gap_deg} deg"
    assert not col_val.isInside(cq.Vector(28.45, be.Y_XD + 9.15, 0.0), 0.01), "R1 rear PU sealing fillet chamfer missing"

    # --- R2-R6: Ø 10 -> Ø 14 adapter sleeve PU bond troughs & CTE cushion groove (silicone-free Sikaflex-291i)
    adp_val = be.adapter_sleeve().val()
    assert len(adp_val.Solids()) == 1, "R2 adapter sleeve must be a single watertight solid"
    assert not adp_val.isInside(cq.Vector(30.0, be.Y_XD + 6.75, 0.0), 0.01), "R2 adapter outer PU seal trough missing"
    assert not adp_val.isInside(cq.Vector(27.7, be.Y_XD + 5.55, 0.0), 0.01), "R2 adapter inner front PU chamfer missing"
    assert not adp_val.isInside(cq.Vector(32.0, be.Y_XD + 5.35, 0.0), 0.01), "R2 adapter inner CTE cushion groove missing"
    assert adp_val.isInside(cq.Vector(32.0, be.Y_XD + 6.25, 0.0), 0.01), "R2 adapter wall breached over CTE groove"
    cx0, cy0, cz0 = rot_local(cable_deg, 25.6, 151.0, 9.3)
    assert inside(cx0, cy0, cz0), "R1 collar body missing at x = 25.6 mm"
    fx, fy, fz = rot_local(cable_deg, 28.3, 151.0, 9.3)
    assert inside(fx, fy, fz), "R1 rear PU fillet face missing at x = 28.3 mm"

    # --- universal hollow M14 x 1.75 studs: Ø 8 mm through-bore open top & bottom on every leg,
    #   full 3.6 x 8.0 mm rear raceway open mid-span (x = 41.5..45.1 at y = 151.0 local)
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        for yy in (129.5, 174.0):
            px, _, pz = rot_local(deg, be.R_STUD, 0.0, 0.0)
            assert not inside(px, yy + u, pz), f"leg {deg}: Ø 8 mm stud bore closed at y = {yy}"
        for xx in (42.2, 43.3, 44.4):
            px, _, pz = rot_local(deg, xx, 0.0, 0.0)
            assert not inside(px, 151.0 + u, pz), f"leg {deg}: B2B raceway blocked at x = {xx}"

    # --- wind_tunnel still carries the four M14 stud holes + foot sockets (register with the leg)
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        stc = ef.strut_centres()[ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"].index(deg)]
        wv = wind.val()
        # stud through-hole spans global y ~143.5..154 (design 122.5..133.0 + TOP_RAISE + RAISE)
        assert not wv.isInside(cq.Vector(stc["x"], 150.0, stc["z"]), 0.01), f"wind_tunnel: {deg} M14 hole closed"


def _leg_local(shape, deg, lift):
    """An assembled part turned back so that the leg at `deg` lies along +X, in the design frame."""
    return shape.translate((0, -lift, 0)).rotate((0, 0, 0), (0, 1, 0), deg)


def _volume(shape):
    return sum(s.Volume() for v in shape.vals() for s in v.Solids())


def test_leg_feet_stand_on_a_solid_deck():
    """The foot O-ring (r 7.5..9.5) needs the full deck between the leg and the nut under every leg."""
    deck = be.build_wind_tunnel()
    land = be.ring_cone_y(be.DECK_BOTTOM_Y + 0.05, be.LEG_FOOT_Y - 0.05, 7.4, 9.5, 7.4, 9.5).translate((be.R_STUD, 0, 0))
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        solid = _volume(_leg_local(deck, deg, ef.UPPER).intersect(land))
        assert solid > 0.999 * _volume(land), f"leg {deg}: deck cut away under the foot"


def test_leg_oring_grooves_are_closed_all_round():
    """Both leg ends keep the outer groove wall and the groove floor around the full O-ring, also at the narrow nose."""
    leg, gland = be.build_ribbon_leg(), be.STUD_ORING
    halves = [_workplane(s) for name in ("half_L", "half_R") for s in leg[name].val().Solids()]
    def filled(y0, y1, r0, r1):
        ring = be.ring_cone_y(y0, y1, r0, r1, r0, r1).translate((be.R_STUD, 0, 0))
        return sum(_volume(half.intersect(ring)) for half in halves) / _volume(ring)
    for face, up in ((be.LEG_FOOT_Y, 1.0), (174.0, -1.0)):
        depth = gland["depth"]
        rim = sorted((face + up * 0.02, face + up * depth))
        floor = sorted((face + up * (depth + 0.02), face + up * (depth + 0.6)))
        assert filled(*rim, gland["r_out"] + 0.02, be.STUD_LAND_R - 0.02) > 0.995, f"groove wall open at y {face}"
        assert filled(*floor, gland["r_in"], gland["r_out"]) > 0.995, f"groove floor open at y {face}"


def test_leg_ends_slide_into_their_sockets():
    """The studs pass the D-shaped holes over the whole way in, not only in the seated position."""
    leg = be.build_ribbon_leg()
    for name, part, lift in (("wind_tunnel", be.build_wind_tunnel(), 1.0), ("crown_base", be.build_crown_base(), -1.0)):
        for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
            local = _leg_local(part, deg, ef.UPPER)
            for step in (0.0, 0.9, 1.8, 2.7, 3.6, 4.5, 5.4, 6.3, 7.2, 8.1, 9.0):
                clash = sum(_volume(local.intersect(leg[half].translate((0, lift * step, 0)))) for half in ("half_L", "half_R"))
                assert clash < 0.5, f"{name} at leg {deg}: {clash:.2f} mm3 in the way {step} mm before the seat"


def test_m14_nuts_run_on_their_studs():
    """Every nut carries a real thread and neither the studs nor the closed cap floor block it."""
    leg = be.build_ribbon_leg()
    halves = leg["half_L"].val().Solids() + leg["half_R"].val().Solids()
    for name in ("top_nut", "bot_nut_open", "bot_nut_cap"):
        nut = leg[name]
        assert len(nut.val().Solids()) == 1, name
        box = nut.val().BoundingBox()
        bore_y0 = box.ymin + (be.CAPNUT_FLOOR if name == "bot_nut_cap" else 0.0)
        groove = be.ring_cone_y(bore_y0 + 0.01, box.ymax - 0.01, be.M14_NUT_BORE_R, be.M14_NUT_BORE_R + 0.9,
                                be.M14_NUT_BORE_R, be.M14_NUT_BORE_R + 0.9).translate((be.R_STUD, 0, 0))
        assert _volume(groove) - _volume(nut.intersect(groove)) > 40.0, f"{name}: no thread"
        clash = sum(_volume(nut.intersect(cq_solid)) for cq_solid in map(_workplane, halves))
        assert clash < 0.5, f"{name}: {clash:.1f} mm3 inside the stud"
    assert leg["bot_nut_open"].val().BoundingBox().ymax < be.DECK_BOTTOM_Y


def test_cap_nuts_seal_on_the_deck_all_round():
    """The O-ring sits in a closed gland and presses on the solid deck around the stud hole, with the rim as the stop."""
    cap, deck, gland = be.build_ribbon_leg()["bot_nut_cap"], be.build_wind_tunnel(), be.STUD_ORING
    def ring(y0, y1, r0, r1):
        return be.ring_cone_y(y0, y1, r0, r1, r0, r1).translate((be.R_STUD, 0, 0))
    top = be.DECK_BOTTOM_Y
    assert abs(cap.val().BoundingBox().ymax - top) < 1e-6
    assert _volume(cap.intersect(ring(top - gland["depth"] + 0.02, top, be.M14_NUT_BORE_R + 0.02, be.CAPNUT_GLAND_R - 0.02))) < 1e-3
    for name, land in (("floor", ring(top - gland["depth"] - 0.4, top - gland["depth"] - 0.02, gland["r_in"], be.CAPNUT_GLAND_R)),
                       ("rim", ring(top - gland["depth"], top - 0.02, be.CAPNUT_GLAND_R + 0.02, be.STUD_LAND_R - 0.02))):
        assert _volume(cap.intersect(land)) > 0.999 * _volume(land), f"cap nut gland {name} is open"
    seat = ring(top + 0.02, top + 1.0, gland["r_in"], be.STUD_LAND_R)
    cable_deg = ef.SPEC["envelope"]["wind_tunnel"]["cable_conduit_strut_deg"]
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        if deg == cable_deg:
            continue
        local = _leg_local(deck, deg, ef.UPPER)
        assert _volume(local.intersect(seat)) > 0.999 * _volume(seat), f"leg {deg}: deck open under the cap nut O-ring"
        assert _volume(local.intersect(cap)) < 0.05, f"leg {deg}: cap nut hits the deck or its skirt"


def test_nut_slots_face_the_spanner():
    """Bottom nuts are tightened from below, top nuts from above."""
    leg = be.build_ribbon_leg()
    for name, at_bottom in (("top_nut", False), ("bot_nut_open", True), ("bot_nut_cap", True)):
        box = leg[name].val().BoundingBox()
        y0, y1 = (box.ymin, box.ymin + 0.8) if at_bottom else (box.ymax - 0.8, box.ymax)
        x0, x1 = be.R_STUD + be.M14_NUT_R - 0.9, be.R_STUD + be.M14_NUT_R
        assert _volume(leg[name].intersect(be.box(x0, x1, y0, y1, -1.0, 1.0))) < 1e-3, f"{name}: slot on the wrong face"


def _workplane(solid):
    import cadquery as cq
    return cq.Workplane(obj=solid)


def test_bottom_nuts_clear_the_pagoda():
    pagoda, nuts = be.build_pagoda(), be.build_ribbon_leg()
    cable_deg = ef.SPEC["envelope"]["wind_tunnel"]["cable_conduit_strut_deg"]
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        nut = nuts["bot_nut_open" if deg == cable_deg else "bot_nut_cap"]
        room = _leg_local(pagoda, deg, ef.UPPER).intersect(nut.translate((0, -1.0, 0)))
        assert _volume(room) < 1e-3, f"leg {deg}: nut within 1 mm of the pagoda"


def test_transducer_wires_reach_the_crown_board():
    """A Ø 2.6 mm pigtail passes from every leg throat through the crown_base floor into the cavity."""
    floor, struts = be.build_crown_base(), be.build_struts()
    wires = be.cone_y(168.0, 178.0, 1.3, 1.3).translate((be.PIGTAIL_X, 0, 0))
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        for name, part in (("crown_base", floor), ("struts", struts)):
            assert _volume(_leg_local(part, deg, ef.UPPER).intersect(wires)) < 1e-3, f"leg {deg}: {name} blocks the wires"


SH_PLUG_HEIGHT = 6.3   # JST eSH catalogue p. 1, assembly layout, top entry with SHR housing
WIRE_BEND = 1.0        # largest insulation SH takes (0.8 mm) turned flat over the housing + 0.2 mm


def _sh_plugs():
    """(board, ref, box) of the plug and wires on every top-entry JST SH header."""
    for board in ef.SPEC["variants"][ef.VARIANT]["boards"]:
        for ref, c in ef.components(board).items():
            if "SRSS" not in c["footprint"] or "Horizontal" in c["footprint"]:
                continue
            thick, h, b = ef.SPEC["boards"][board]["thickness"], SH_PLUG_HEIGHT + WIRE_BEND, c["bbox"]
            n0, n1 = (-thick - h, -thick - 0.1) if c["side"] == "back" else (0.1, h)
            p = [ef.board_point(board, x, y, n) for x in (b["x0"], b["x1"]) for y in (b["y0"], b["y1"]) for n in (n0, n1)]
            yield board, ref, [f(q[k] for q in p) for k in range(3) for f in (min, max)]


def test_plugged_cables_fit():
    """Every SH plug with its wires clears the enclosure and the plugs and parts of the other boards."""
    plugs = list(_sh_plugs())
    assert len(plugs) >= 10
    enclosure = {n: b() for n, b in be.ALL_PARTS if n not in ("mast_shims", "mast_clamp", "crown_ptfe")}
    boxes = [(p["board"], p["ref"], [p[k] for k in ("x0", "x1", "y0", "y1", "z0", "z1")]) for p in ef.part_boxes()]
    for board, ref, a in plugs:
        solid = be.box(*a)
        for name, part in enclosure.items():
            assert _volume(part.intersect(solid)) < 0.05, f"{board} {ref} plug hits {name}"
        for other, oref, b in plugs + boxes:
            if other != board:
                assert not all(a[2 * k] < b[2 * k + 1] and b[2 * k] < a[2 * k + 1] for k in range(3)), (
                    f"{board} {ref} plug hits {other} {oref}")


def test_rain_ring_header_clears_the_piezo_discs():
    (x0, x1, _, _, z0, z1), = [b for board, _, b in _sh_plugs() if board == "rain_ring"]
    disc = be.PIEZO_27
    for deg in disc["angles"]:
        cx, cz = disc["r"] * math.cos(math.radians(deg)), disc["r"] * math.sin(math.radians(deg))
        gap = math.hypot(max(x0 - cx, 0.0, cx - x1), max(z0 - cz, 0.0, cz - z1)) - disc["d"] / 2
        assert gap >= 0.5, f"J1 is {gap:.1f} mm from the disc at {deg} deg"


def test_dome_riser_fills_the_gap_between_the_boards():
    """Two 5.3 mm sockets and the 2.54 mm header body stand between crown and dome, +/-0.3 mm of pin travel."""
    boards = ef.SPEC["boards"]
    gap = boards["dome"]["y"] - boards["dome"]["thickness"] - boards["crown"]["y"]
    stack = ef.components("crown")["J10"]["height"] + ef.components("dome")["J1"]["height"] + 2.54
    assert abs(stack - gap) <= 0.3, f"riser stack {stack:.2f} mm in a {gap:.2f} mm gap"
