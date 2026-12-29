"""Build the 10-part modular ASA roof weather station enclosure with true meshing threads:
  1.  `base.stl/.step`:               Lower IP66 electronics bay + rear mast cradle + M90x1.8 top male thread & O-ring groove
                                      + sealed duct bed for the flat PMSA003I particulate module beside the `main` board
  2.  `mast_clamp.stl/.step`:         Detachable front half-moon pole clamp saddle with flat M6 bolt/washer faces
  3.  `orings.stl/.step`:             4-piece elastomeric gasket set (3x full-perimeter Ø 90 mm housing seals + 1x JGS1 dome seal)
  4.  `probe_sleeve_back.stl/.step`:  Rear clamshell half for `probe` PCB (side grooves; no snap features)
  5.  `probe_sleeve_front.stl/.step`: Front clamshell half for `probe` PCB (side tongues into the rear grooves; the halves are held by the M22 thread
      and the pagoda / wind_tunnel bores, no snap features)
  6.  `pagoda.stl/.step`:             5-plate Stevenson shield with M90x1.8 bottom female thread, M90x1.8 top male thread,
                                      and an enclosed vertical cable conduit through all 5 plates at the 45-deg NE strut axis
  7.  `wind_tunnel.stl/.step`:        15-deg convex anti-multipath snow/rain-shedding deck dome (no reflector heater PCB)
                                      with M90x1.8 bottom female thread, 4x M14 stud through-holes + anti-rotation
                                      D-key flats + leg foot sockets at r = 33.2 mm (0/90/180/270 deg)
  8.  `struts.stl/.step`:             4x identical universal RIBBON-BLADE v5 legs (each = Z = 0 split Left/Right halves
                                      + 1-piece Front Clamping Collar + hollow M14x1.75 studs (Ø 8.0 mm bore) with
                                      4x top open M14 ring nuts + 3x closed-bottom M14 blind cap nuts + 1x open
                                      M14 cable nut on the 270-deg North cable leg) + M22x1.5 UV dome nut
  9.  `crown_base.stl/.step`:         Lower ultrasonic transducer & `crown` PCB tray with M90x1.8 top male thread & O-ring groove
  10. `crown.stl/.step`:              Removable top piezo rain & JGS1 UV window lid with M90x1.8 bottom female thread & M22 JGS1 collar
"""

import math
import sys
from pathlib import Path

import cadquery as cq
import enclosure_features as ef
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
from OCP.gp import gp_Dir, gp_Pnt

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "hardware/circuits"))
from product_spec import load_spec

SPEC = load_spec()
VARIANT = SPEC["active_variant"]
OUTER_R = ef.OUTER_R
WALL = ef.WALL
INNER_R = OUTER_R - WALL
RAISE = ef.RAISE          # base bay grown by this much; parts above it are built in the design frame and lifted
TOP_RAISE = ef.TOP_RAISE  # wind_tunnel deck, struts, crown_base, crown: lifted a further TOP_RAISE (crown-cable gap)
UPPER = ef.UPPER
BTN_UP = 10.0             # main board lift (reset button pin lengthened by the same)
UMBRELLA_RIM_Y = 76.0     # top of the rim round the umbrella's cable window
UMBRELLA_WINDOW_R = 40.5  # the window ends 1 mm inside the rim (r = 41.5), or its outer corner leaves a 0.35 mm wall
UMB = 13.0                # umbrella lift inside the taller bay (clears the main J1 terminal by 1.3 mm)

# Bayonet face seals use standard 90 x 2.0 mm O-rings (EPDM/NBR 70A). The gland floor sits 1.5 mm below the mating
# skirt face in the modelled (lugs centred) position: 25 % squeeze there; the O-ring lifts the upper part 0.20 mm
# onto the lug shelves (gland 1.70 mm = 15 % squeeze, which is the preload that keeps the lugs in the detent);
# pushing down 0.47 mm to pass the detent bridge compresses it to 1.23 mm (38 %, 77 % gland fill).
ORING_CS = 2.0
ORING_ID = 90.0   # r 45..47: outside the bayonet entry slots, which open the sealing face up to r 45.4
ORING_FLOOR_BELOW_SEAT = -1.5
LUG_PLAY = 0.20           # pocket floor (y0 + 1.45) to lug bottom (y0 + 1.65)

# Pagoda through-bolts: 4x DIN 7984 M6 x 55 low-head socket cap screws (head d 10.0 x k 3.5 mm) + ISO 4032 nuts
# (10 AF x 5.2 mm). A standard ISO 4762 head (k = 6 mm) would hit the reflector board corners.
M6_HEAD_D, M6_HEAD_K = 10.0, 3.5
M6_NUT_AF, M6_NUT_M = 10.0, 5.2
LOUVER_T = 1.6            # pagoda louver blade thickness normal to its surface (was 0.71 mm)
# Radiation labyrinth between louvers (no straight line of sight from outside to the probe, for sky AND roof rays):
# an upturned rim on each blade's inner edge (r 24.2..25.8, up to py + 7.0) and a down-skirt under the blade / top
# deck above (r 30.0..31.4, down to py + 5.0). The skirt bottom lies below the line from the lowest entry point
# (blade top at r = 48, py - 2.2) over the rim top, so every ray that clears the rim hits the skirt.
LOUVER_RIM = (24.2, 25.8, 7.0)      # r_in, r_out, top above plate y
LOUVER_TIP_R = 20.4                 # blade underside thinner than 0.8 mm inside this radius (12.3 deg wedge): trimmed
# Probe-sleeve rear conduit for the crown cable (12 loose wires): 4.1 mm deep, >= 0.8 mm walls to the PCB seat and back
REAR_CABLE_Z = (-5.8, -1.7)
# UV / rain crown tops over the `dome` and `crown` boards (two interchangeable tops on the `crown` print plate):
#  - `crown` (default): 1-piece 4-spoke PA12 spider frame holding the centered zero-lip sapphire crystal bezel
#    (stock uncoated Ø 20.0 mm double-domed sapphire watch crystal in a 0.4 mm watch L-gasket, horizon view <= -3 deg,
#    no M22 retainer nut) and recessed inner/outer shelves bonding the 0.8 mm white FR-4 `rain_ring` acoustic PCB
#    (OD 87.2 / ID 27.2 mm, 4x Ø 27 mm CEB-27D44 piezos bonded dry on the underside at E/N/W/S, 0.8 mm acoustic air
#    gap over the 4 radial PA12 spider ribs at 45/135/225/315 deg, sealed flush with flexible silicone-free PU).
#  - `crown_ptfe` (alternative): solid PA12 dome lid with a low flush collar around a flanged PTFE diffuser dome
#    (M22x1.5 nut + 18 x 1.0 O-ring), in UV_PTFE_LATHE (cylinder + flat top) or UV_PTFE_CNC (hemisphere) shapes.
UV_DOME = {"gland_y": 196.9, "lip_r": 9.1, "bore_r": 10.40, "top_y": 197.8}
UV_DOME_ORING = {"id": 18.0, "cs": 1.0, "squeezed": 0.75}       # 18 x 1.0 mm face seal, 25 % squeeze
# PTFE diffuser domes (virgin white PTFE, 0.8 mm wall: ~10-12 % diffuse transmission, spectrally flat 250-2500 nm).
# Common flange: Ø 20.4 x 1.5 mm, flat on both faces; dome Ø 17.8 mm rising from the flange top through the lip hole.
UV_PTFE = {"flange_r": 10.2, "flange_t": 1.5, "dome_r": 8.9, "wall": 0.8}
UV_PTFE["flange_top"] = UV_DOME["gland_y"] - UV_DOME_ORING["squeezed"]   # O-ring face
UV_PTFE["flange_bot"] = UV_PTFE["flange_top"] - UV_PTFE["flange_t"]      # on the dome nut
UV_PTFE_LATHE = {"height": 6.0, "edge_r": 2.0}   # cylinder + flat top (2 mm edge radius), height above the flange top
UV_PTFE_CNC = {}                                 # hemisphere centred on the flange top plane
UV_DOME_NUT_TOP = UV_PTFE["flange_bot"]
# Default `crown` (4-spoke PA12 spider + 0.8 mm FR-4 `rain_ring` + top-seated Ø 20.0 mm double-domed sapphire crystal):
# Ø 20.9 mm recessed pocket (r 10.45) 0.8 mm deep (seat_y 197.0..top_y 197.8) over an Ø 17.2 mm through-bore (r 8.60,
# clears the Ø 15.6 mm dome PCB by 0.8 mm radial); 0.4 mm watch L-gasket seats the crystal bottom edge at y = 197.4.
UV_SAPPHIRE_SEAT = {"seat_y": 197.0, "top_y": 197.8, "pocket_r": 10.45, "bore_r": 8.60, "outer_r": 13.0, "chamfer_r": 11.8}
UV_SAPPHIRE_GASKET = {"wall": 0.40, "foot": 0.40, "h": 0.80, "r_in_foot": 9.00}
UV_SAPPHIRE = {"d": 20.0, "edge_t": 1.5, "rise": 2.5, "seat_rim": 0.6,
               "y0": UV_SAPPHIRE_SEAT["seat_y"] + UV_SAPPHIRE_GASKET["foot"]}
RAIN_RING = {"seat_y": 195.2, "t": 0.8, "top_y": 196.0, "r_in": 13.6, "r_out": 43.6,
             "shelf_in_r": 15.0, "shelf_out_r": 42.4, "rim_r": 44.2}
SPIDER_RIB = {"y0": 193.1, "y1": 194.4, "w": 3.4, "angles": (45.0, 135.0, 225.0, 315.0)}
PIEZO_27 = {"d": 27.0, "r": 28.7, "angles": (0.0, 90.0, 180.0, 270.0), "t": 0.52}

# RIBBON-BLADE v5 universal direct-path leg radial stackup inside Ø 96.0 mm (R = 48.0) at Y_XD = 151.0 mm:
#   27.5..36.5 mm:  transducer can (Ø 14x9 direct OR Ø 10x7 in the concentric adapter sleeve)
#   36.5..40.3 mm:  3.8 mm open rear pin & wire-bend bay (Ø 11.8 mm cavity behind the can stop shoulder)
#   40.3..41.5 mm:  1.2 mm solid watertight bulkhead (isolates the drained transducer bay from the dry raceway)
#   41.5..45.1 mm:  3.6 x 8.0 mm = 28.8 mm² board-to-board wire raceway (pre-crimped 28 AWG JST-SH passes)
#   45.1..48.0 mm:  2.9 mm solid outer PA12 wall enclosing the F1 perimeter seal groove (x = 45.95..47.05)
#                   between a 0.85 mm inner land (45.1..45.95) and a 0.95 mm unbroken outer skin (47.05..48.0)!
Y_XD = SPEC["envelope"]["wind_tunnel"]["transducer_y"]      # 151.0 mm design frame
R_FACE = SPEC["envelope"]["wind_tunnel"]["transducer_radius"]  # 27.5 mm: D = 55.0 mm direct face-to-face span
X_CAN_BACK = R_FACE + 9.0   # 36.5 mm rear of the Ø 14 x 9 mm can
X_BAY_BACK = 40.3           # 3.8 mm deep rear pin & wire-bend bay
X_RACE_IN = 41.5            # 1.2 mm watertight bulkhead (40.3..41.5)
X_RACE_OUT = 45.1           # 3.6 x 8.0 mm board-to-board raceway (41.5..45.1)
R_STUD = SPEC["envelope"]["wind_tunnel"]["strut_radius"]   # 33.2 mm M14x1.75 hollow stud centre
STUD_HOLE_FLAT_X, STUD_FLAT_X = 30.5, 30.8   # anti-rotation flats: 0.3 mm play
BORE_R = 4.0                # Ø 8.0 mm bottom hollow bore on ALL 4 identical legs
M14_NUT_R = 8.90            # printed M14 nut OD (33.2 + 8.9 = 42.1 < 42.5 crown_base cavity!)
M14_NUT_BORE_R = 6.10
PIGTAIL_X, PIGTAIL_HOLE_R = 29.3, 1.7   # transducer wires: leg throat axis and its hole through the crown_base floor
# Stud face O-rings (audit F2): ID 15 x CS 1.5 mm EPDM in r 7.5..9.5 grooves, depth 1.08 mm -> 28 % squeeze, 82 % fill.
STUD_ORING = {"r_in": 7.5, "r_out": 9.5, "depth": 1.08, "cs": 1.5, "id": 15.0}
STUD_LAND_R = 10.4        # round land that closes the O-ring groove on both leg ends (the nose is narrower) and cap nuts
STUD_LAND_T = 3.0
# Blind cap nut (audit F6): the stud's D-flat opens its hollow bore, so the end face cannot seal. A flange carries the
# same O-ring and gland as the leg foot and presses it on the solid deck around the stud hole; the rim is the hard stop.
CAPNUT_FLANGE_T = 2.6
NUT_CHAMFER = 0.4         # thread lead-in at the open nut mouths
CAPNUT_GLAND_R = 9.35     # outer wall only: the stud centres the ring, an inner lip would leave 0.5 mm to the thread
CAPNUT_FLOOR = 2.0        # the 0.9 mm deep spanner slot keeps a >= 1.0 mm web to the bore
CAPNUT_TIP_GAP = 0.5      # stud tip to cap floor
# Bottom stud joint (design frame): the nuts pull up against the underside of the solid deck
DECK_BOTTOM_Y, LEG_FOOT_Y = 124.5, 127.0
STUD_TIP_Y, STUD_THREAD_YS = 119.6, (120.3, 122.05, 123.8)
BOT_NUT_TOP_Y = DECK_BOTTOM_Y - 0.1
LOUVER_SKIRT = (30.0, 31.4, 5.0)    # r_in, r_out, bottom above the plate below
CLAMP_TRAVEL = 2.0        # mast clamp closing travel left between the clamp and base faces on a Ø 34 pole
CLAMP_EAR_T = 5.0         # clamp ear thickness (bolt seats at z = -8, clear of the PMSA003I floor slits at z <= -9.8)
MAST_Y0 = SPEC["envelope"]["mast_socket"]["y_start"]   # -12: 40 mm clamp, 31 mm pole engagement (pole stop y = 19)
CLAMP_BOLT_YS = (-5.5, 7.5, 20.5)     # 3 rows x 2 M6 bolts along the 40 mm tall clamp (13 mm pitch: ISO 7089 washers)
CROWN_VENT_DEGS, CROWN_VENT_R = (45, 135, 225, 315), 14.0   # crown_base floor breather grilles (dome/cavity venting)
# crown PCB edge clips (design-frame x, z, hook direction): W, N, S, E straight edges of the 60 x 60 mm board
CROWN_CLIPS = ((-30.75, -15.0, (1, 0)), (-15.0, -30.75, (0, 1)), (-15.0, 30.75, (0, -1)), (30.75, 15.0, (-1, 0)))
# Pagoda top-piece weep grilles: 3 slits 1.2 mm wide, radial centres PAGODA_VENT_R + offsets
PAGODA_VENT_R, PAGODA_VENT_OFFSETS, PAGODA_VENT_W = 35.5, (-2.4, 0.0, 2.4), 1.2
# Reset button: pin r 2.15 / flange r 3.65 in bore r 2.55 / counterbore r 4.05 = 0.40 mm radial (powder-print fit)
BTN_PIN_R, BTN_FLANGE_R, BTN_BORE_R, BTN_CBORE_R = 2.15, 3.65, 2.55, 4.05
# Printed thread flank clearance per side (MJF / SLS PA12: ~+-0.3 mm; 0.18-0.20 mm binds in powder prints)
THREAD_CLEARANCE = 0.30
STRUT_NUT_POCKET_R = 9.2   # M14 nut (r = 8.9) clearance pocket radius in the crown_base floor
MIN_THREAD_VOLUME = 10.0   # mm3; the CAD kernel can return a thread boolean unchanged without raising


def cone_y(y0, y1, r0, r1):
    """Solid frustum/cylinder along the vertical +Y axis from y0 to y1."""
    h = y1 - y0
    if abs(r0 - r1) < 1e-4:
        return cq.Workplane("XZ", origin=(0, y0, 0)).circle(r0).extrude(-h)
    return (cq.Workplane("XZ", origin=(0, y0, 0)).circle(r0)
            .workplane(offset=-h).circle(r1).loft(combine=True))


def ring_cone_y(y0, y1, r0_in, r0_out, r1_in, r1_out):
    """Hollow conical frustum along +Y."""
    outer = cone_y(y0, y1, r0_out, r1_out)
    inner = cone_y(y0 - 0.05, y1 + 0.05, r0_in, r1_in)
    return outer.cut(inner)


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .transformed(offset=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
            .box(x1 - x0, y1 - y0, z1 - z0))


def cyl_y(x, z, y0, y1, diameter):
    return cone_y(y0, y1, diameter / 2.0, diameter / 2.0).translate((x, 0, z))


def cyl_x(x0, x1, r0, r1=None, cy=Y_XD, cz=0.0):
    """Solid frustum/cylinder along the radial +X axis (transducer can axis) from x0 to x1."""
    r1 = r0 if r1 is None else r1
    h = x1 - x0
    if abs(r0 - r1) < 1e-4:
        return cq.Workplane("YZ", origin=(x0, cy, cz)).circle(r0).extrude(h)
    return (cq.Workplane("YZ", origin=(x0, cy, cz)).circle(r0)
            .workplane(offset=h).circle(r1).loft(combine=True))


def ring_x(x0, x1, r_in, r_out, cy=Y_XD, cz=0.0):
    """Hollow tube along the radial +X axis."""
    return cyl_x(x0, x1, r_out, r_out, cy, cz).cut(cyl_x(x0 - 0.05, x1 + 0.05, r_in, r_in, cy, cz))


def hex_prism_y(y0, y1, across_flats=15.4, cx=0.0, cz=0.0):
    """Regular hexagonal prism along Y (vertical axis) centered at (cx, cz)."""
    r_circ = across_flats / math.sqrt(3.0)
    pts = [(cx + r_circ * math.cos(math.radians(60 * k)),
            cz + r_circ * math.sin(math.radians(60 * k))) for k in range(6)]
    return cq.Workplane("XZ", origin=(0, y0, 0)).polyline(pts).close().extrude(-(y1 - y0))


def _helical_thread_solid_y(y_start, pitch, turns, r_base, depth, w_base, w_crest, cx=0.0, cz=0.0):
    """Build a true 3D right-hand helical spiral thread solid along +Y (`y(θ) = y_start + (P / 2π) * θ`)
    using OpenCascade `BRepOffsetAPI_MakePipeShell` with a constant +Y Frenet binormal so the trapezoidal
    thread tooth advances axially by `pitch` for every 360-deg clockwise turn!"""
    height = pitch * turns
    spine = cq.Wire.makeHelix(
        pitch=pitch, height=height, radius=r_base,
        center=cq.Vector(cx, y_start, cz), dir=cq.Vector(0, 1, 0), lefthand=False,
    )
    r_ov = r_base - 0.25
    r_tip = r_base + depth
    poly = BRepBuilderAPI_MakePolygon()
    poly.Add(gp_Pnt(cx, y_start - w_base / 2.0, cz + r_ov))
    poly.Add(gp_Pnt(cx, y_start - w_crest / 2.0, cz + r_tip))
    poly.Add(gp_Pnt(cx, y_start + w_crest / 2.0, cz + r_tip))
    poly.Add(gp_Pnt(cx, y_start + w_base / 2.0, cz + r_ov))
    poly.Close()
    ps = BRepOffsetAPI_MakePipeShell(spine.wrapped)
    ps.SetMode(gp_Dir(0, 1, 0))
    ps.Add(poly.Wire())
    ps.Build()
    ps.MakeSolid()
    return cq.Workplane(obj=cq.Shape.cast(ps.Shape()))


def _checked_thread(before, after, sign):
    """Return `after`, or fail when the boolean did not add (`sign` +1) or remove (-1) the thread."""
    change = sign * (after.val().Volume() - before.val().Volume())
    if change < MIN_THREAD_VOLUME:
        raise ValueError(f"thread boolean changed only {change:.1f} mm3")
    return after


def add_external_thread_y(body, y_centres, r_root, depth=0.95, half_base=0.62, half_crest=0.18, cx=0.0, cz=0.0):
    """Add a true right-hand helical external (male) screw thread along +Y protruding from `r_root` to `r_root + depth`."""
    pitch = round(y_centres[1] - y_centres[0], 4) if len(y_centres) > 1 else 1.8
    y_min = y_centres[0] - half_base
    y_max = y_centres[-1] + half_base
    y_start = y_centres[0] - 0.25 * pitch
    turns = (y_max - y_start) / pitch + 0.35
    helix = _helical_thread_solid_y(
        y_start, pitch, turns, r_base=r_root, depth=depth,
        w_base=2.0 * half_base, w_crest=2.0 * half_crest, cx=cx, cz=cz,
    )
    clip = cone_y(y_min, y_max, r_root + depth + 1.0, r_root + depth + 1.0).translate((cx, 0, cz))
    return _checked_thread(body, body.union(helix.intersect(clip)), 1)


def cut_internal_thread_y(body, y_centres, r_minor, depth=0.95, half_base=0.62, half_crest=0.18, clearance=None, cx=0.0, cz=0.0):
    """Cut a matching true right-hand helical internal (female) screw groove into a bore of radius `r_minor`.
    Starts exactly 1.000 full pitch below `y_start` of the male thread so the male and female helices are
    100% phase-locked around all 360 degrees and advance by +P/2 when rotated by 180 degrees!"""
    pitch = round(y_centres[1] - y_centres[0], 4) if len(y_centres) > 1 else 1.8
    clearance = THREAD_CLEARANCE if clearance is None else clearance
    hb = half_base + clearance
    hc = half_crest + clearance
    y_min = y_centres[0] - hb - 0.5 * pitch
    y_max = y_centres[-1] + hb + 0.5 * pitch
    y_start = y_centres[0] - 1.25 * pitch
    turns = (y_max - y_start) / pitch + 0.5
    groove = _helical_thread_solid_y(
        y_start, pitch, turns, r_base=r_minor, depth=depth,
        w_base=2.0 * hb, w_crest=2.0 * hc, cx=cx, cz=cz,
    )
    clip = cone_y(y_min, y_max, r_minor + depth + 1.0, r_minor + depth + 1.0).translate((cx, 0, cz))
    return _checked_thread(body, body.cut(groove.intersect(clip)), -1)


def arc_sector_y(y0, y1, r_in, r_out, deg0, deg1, steps=6):
    """Annular sector prism along +Y from `y0` to `y1`, spanning radius `r_in..r_out` and angle `deg0..deg1`."""
    pts_out = [(r_out * math.cos(math.radians(deg0 + (deg1 - deg0) * k / steps)),
                r_out * math.sin(math.radians(deg0 + (deg1 - deg0) * k / steps))) for k in range(steps + 1)]
    pts_in = [(r_in * math.cos(math.radians(deg1 - (deg1 - deg0) * k / steps)),
               r_in * math.sin(math.radians(deg1 - (deg1 - deg0) * k / steps))) for k in range(steps + 1)]
    return cq.Workplane("XZ", origin=(0, y0, 0)).polyline(pts_out + pts_in).close().extrude(-(y1 - y0))


def add_external_bayonet_y(body, y0, r_root=44.0, r_lug=45.15, n_lugs=8):
    """Add 8 symmetric external bayonet lugs (every 45 deg around `r_root`) for a short-stroke (`20.5 deg` = ~18 mm arc travel)
    Push-Turn-Click Bayonet Interlock that compresses the full-perimeter O-ring without twisting internal wires!"""
    for k in range(n_lugs):
        deg_c = k * (360.0 / n_lugs)
        lug = arc_sector_y(y0 + 1.65, y0 + 3.25, r_root - 0.3, r_lug, deg_c - 4.8, deg_c + 4.8)
        body = body.union(lug)
    return body


def cut_internal_bayonet_y(body, y0, r_minor=44.18, r_slot=45.40, n_lugs=8):
    """Cut 8 matching internal J-slot bayonet channels into a female skirt (`r_minor = 44.18 mm`):
      1. Vertical Entry Drop-Slot (`deg_c - 26.5 .. deg_c - 14.5 deg`, open at bottom `y0 - 0.5 .. y0 + 4.00 mm`)
      2. Over-Center Detent Ridge / Cam Bridge (`deg_c - 15.0 .. deg_c - 5.8 deg`, floor at `y0 + 1.92 mm` — 0.27 mm higher
         than the bottom of the lug at `y0 + 1.65 mm`, so the lug must be pushed down 0.45 mm against the O-ring to pass!)
      3. Locked Detent Pocket (`deg_c - 6.0 .. deg_c + 6.0 deg`, floor drops to `y0 + 1.45 mm` so the O-ring snaps the lug
         into the pocket where the 0.47 mm detent step prevents accidental unscrewing, while the `y0..y0+1.45 mm` lower shelf
         holds the full weight and wind lift of the upper assembly!)
    """
    for k in range(n_lugs):
        deg_c = k * (360.0 / n_lugs)
        pocket = arc_sector_y(y0 + 1.45, y0 + 4.00, r_minor - 0.3, r_slot, deg_c - 6.0, deg_c + 6.0)
        bridge = arc_sector_y(y0 + 1.92, y0 + 4.00, r_minor - 0.3, r_slot, deg_c - 15.0, deg_c - 5.8)
        entry = arc_sector_y(y0 - 0.50, y0 + 4.00, r_minor - 0.3, r_slot, deg_c - 26.5, deg_c - 14.5)
        body = body.cut(pocket.union(bridge).union(entry))
    return body


def snap_clip(cx, cz, dx, dz, t, w, reach, y_root, y_hook, hook_h=1.6, ramp=0.8):
    """Free-standing snap clip: a beam `t` thick (in the hook direction) and `w` wide from `y_root` (0.7 mm sunk into
    the floor) up past the hook, and a hook reaching `reach` from the beam centre toward the board (direction dx, dz),
    its underside at `y_hook`. The hook top is a lead-in ramp (tip only `ramp` mm tall) so a board pressed down cams the
    beam outward instead of landing on a flat ledge (tip 0.8 mm tall: >= the 0.75 mm printed-wall minimum)."""
    y_top = y_hook + hook_h
    beam = cq.Workplane("XY").polyline([(-t / 2, y_root - 0.7), (t / 2, y_root - 0.7), (t / 2, y_top + 0.2),
                                        (-t / 2, y_top + 0.2)]).close().extrude(w / 2, both=True)
    hook = cq.Workplane("XY").polyline([(-t / 2, y_hook), (reach, y_hook), (reach, y_hook + ramp), (t / 2, y_top),
                                        (-t / 2, y_top)]).close().extrude(w / 2, both=True)
    angle = -math.degrees(math.atan2(dz, dx))   # local +x -> hook direction
    return beam.union(hook).rotate((0, 0, 0), (0, 1, 0), angle).translate((cx, 0, cz))


def cut_lock_triangles_y(body, y_base, y_tip, half_w=1.5, depth=0.60):
    """Engrave 4 cardinal lock-alignment triangles (at 0, 90, 180, 270 deg around `r = OUTER_R`):
      - `y_tip > y_base`: Triangle-UP (▲) on the lower part's top edge pointing up at the seam
      - `y_tip < y_base`: Triangle-DOWN (▼) on the upper part's bottom edge pointing down at the seam
    When the two mating parts are twisted into their locked bayonet detent, ▲ and ▼ align tip-to-tip!"""
    # Always wind the 3 vertices counter-clockwise in XY so OpenCascade's face normal is strictly +Z!
    pts = [(-half_w, y_base), (half_w, y_base), (0.0, y_tip)] if y_tip > y_base else [(-half_w, y_base), (0.0, y_tip), (half_w, y_base)]
    tri_cutter = (
        cq.Workplane("XY", origin=(0, 0, -(OUTER_R - depth)))
        .polyline(pts)
        .close()
        .extrude(-2.5)
    )
    for deg in (0, 90, 180, 270):
        body = body.cut(tri_cutter.rotate((0, 0, 0), (0, 1, 0), deg))
    return body


def build_base(umbrella=True):
    """Part 1: Rear Mast Cradle (y=0..34, z>=-1) with Solid Flat Clamping Ears (for nut + washer)
    + Sealed Lower Electronics Bell Housing (y=34..70.2) with Single Center IP68 M12/PG7 Cable-Gland Bulkhead,
    Full-Perimeter O-Ring Groove (y=65.2..66.4), and 8-Lug Push-Turn-Click External Bayonet Rim (y=66.4..70.2)."""
    mast_ir = SPEC["envelope"]["mast_socket"]["inner_diameter"] / 2.0
    mast_or = SPEC["envelope"]["mast_socket"]["outer_diameter"] / 2.0

    # 1. Rear half-moon mast cradle (y = 0..34, z >= -1.0) + solid flat clamping ears (x = -33..+33, y = 0..28, z = -1..+8.0)
    #    The socket starts at MAST_Y0 (= -12): 31 mm of pole engagement up to the pole stop at y = 19.
    cradle_cyl = cone_y(MAST_Y0, 34.0, mast_or, mast_or).cut(box(-40.0, 40.0, MAST_Y0 - 0.5, 30.0, -40.0, -1.0))
    flange = box(-33.0, 33.0, MAST_Y0, 28.0, -1.0, 8.0)
    neck = cone_y(28.0, 35.0, mast_or, OUTER_R)
    # flat ear pockets end at y = 28.0 where the neck cone starts: ending them higher (30.5) left a knife-edge wedge of
    # cone wall that the PMSA003I exhaust slits cut into zero-thickness slivers (non-manifold mesh, see-through in a slicer)
    rear_ear_flat = (
        box(-35.0, -19.2, MAST_Y0 - 0.5, 28.0, 8.0, 30.0)
        .union(box(19.2, 35.0, MAST_Y0 - 0.5, 28.0, 8.0, 30.0))
    )
    body = cradle_cyl.union(flange).union(neck).cut(rear_ear_flat)

    # 2. Lower electronics bay cylinder (y = 34..66.4) + 8-lug bayonet male spigot (y = 66.4..69.65: 0.45 mm under the pagoda deck, the detent needs 0.27 mm) + O-ring groove
    #    (all raised by RAISE = 15 mm: the bay is 15 mm taller than the original 34..70 design)
    bay_outer = cone_y(34.0, 66.4 + RAISE, OUTER_R, OUTER_R).union(cone_y(66.4 + RAISE, 69.65 + RAISE, 44.0, 44.0))
    oring_groove = ring_cone_y(ORING_FLOOR_BELOW_SEAT + 66.9 + RAISE, 66.4 + RAISE, 43.9, OUTER_R - 0.8,
                               43.9, OUTER_R - 0.8)
    body = body.union(bay_outer).cut(oring_groove)
    body = add_external_bayonet_y(body, 66.4 + RAISE, r_root=44.0, r_lug=45.15, n_lugs=8)
    body = cut_lock_triangles_y(body, y_base=61.9 + RAISE, y_tip=64.3 + RAISE)

    # 3. Cut internal electronics cavity (y = 34.5..70.2, radius = 42.6 mm)
    cavity = cone_y(34.5, 70.2 + RAISE, 42.6, 42.6)
    body = body.cut(cavity)

    # 4. Stepped Center Bore for Mast Pole + IP68 M12x1.5 / PG7 Box-Wire Compression Cable Gland (Single Center Hole Only):
    mast_bore = cone_y(MAST_Y0 - 0.1, 19.0, mast_ir, mast_ir)
    gland_chamber = cone_y(18.8, 30.0, 13.0, 13.0)
    center_gland_hole = cone_y(29.5, 36.0, 6.1, 6.1)
    locknut_hex_seat = hex_prism_y(33.0, 35.0, across_flats=15.4)
    body = body.cut(mast_bore).cut(gland_chamber).cut(center_gland_hole).cut(locknut_hex_seat)

    # 5. Cut 6x M6 clearance bolt holes (Ø 6.4 mm at x = +/-25.5, 3 rows) on the solid flat clamping ears
    for xb in (-25.5, 25.5):
        for yb in CLAMP_BOLT_YS:
            bolt = (cq.Workplane("XY", origin=(0, 0, -10.0))
                    .center(xb, yb)
                    .circle(3.2)
                    .extrude(30.0))
            body = body.cut(bolt)

    # 6. Add 4 internal PCB standoffs supporting `main` (bottom of `main` is at y = 45.3) + 4 corner snap-fit retention clips
    #    Start at `y = 33.8 mm` (`0.70 mm` embedded into the `y = 34.5 mm` floor) so they are 100% fused into `base.stl`!
    #    The same posts + corner snap clips hold the `power` board flat 1 mm above the floor under `main`.
    for board in ("main", "power"):
        top_y = SPEC["boards"][board]["y"]
        bot_y = top_y - SPEC["boards"][board]["thickness"]
        for st in ef.standoffs(board):
            post = cone_y(33.8, bot_y, 1.65, 1.65).translate((st["x"], 0, st["z"]))
            body = body.union(post)
        s = ef.SNAP[board]
        for cx, cz, (dx, dz) in ef.CLIPS[board]:   # free-standing edge clips (see `ef.CLIPS`, `ef.SNAP`)
            # post centre 0.9 mm from the board edge; the hook reaches `overlap` over it
            body = body.union(snap_clip(cx, cz, dx, dz, s["t"], s["w"], 0.9 + s["overlap"], 33.8, top_y + ef.HOOK_GAP))

    # 7. Cut 4x 4-slit 1.2 mm anti-spider micro-grilles through the bottom overhang (`r = 32..40 mm`)
    #    + 4x lowest-point perimeter condensation weep slots at the floor corner (`y = 34.4..35.3 mm`)!
    #    (30/330 deg under `main`, 120/240 deg beside the PMSA003I bed, clear of its duct chambers)
    for deg in (30, 120, 240, 330):
        rad = math.radians(deg)
        sx, sz = 35.5 * math.cos(rad), 35.5 * math.sin(rad)
        for offset in (-3.0, -1.0, 1.0, 3.0):   # 1.2 mm slits, 0.8 mm bars (printable minimum)
            slit = box(sx - 3.8, sx + 3.8, 30.5, 36.5, sz + offset - 0.6, sz + offset + 0.6)
            body = body.cut(slit)
        wx, wz = 41.8 * math.cos(rad), 41.8 * math.sin(rad)
        weep = box(wx - 2.0, wx + 2.0, 34.4, 35.4, wz - 2.0, wz + 2.0)
        body = body.cut(weep)

    # 8. Gravity-Return Captive Inverted-`T` REBOOT / FACTORY-RESET Button & Stepped Counterbore Boss (`ef.reset_button_axis()`,
    #    under `main SW1`, clear of the mast saddle, the clamp flange band and the `main` standoffs):
    #    - No O-ring (so zero friction prevents `SW1`'s 1.5 N spring + gravity from returning the button!).
    #    - `btn_boss` (`y = 29.2..40.0 mm, Ø 10.4 mm OD`) has a stepped through-bore:
    #      * Lower guide bore (`y = 24.0..37.8 mm, r = 2.55 mm` = Ø 5.1 mm ID)
    #      * Upper T-flange counterbore (`y = 37.8..40.5 mm, r = 4.05 mm` = Ø 8.1 mm ID), forming a 1.50 mm-wide
    #        internal annular stop shelf at `y = 37.8 mm` so the T-button drops in from above and can NEVER fall through!
    #    - The Inverted-`T` Button Pin (`t_button`, with 0.40 mm radial and 0.40 mm vertical sliding clearance so it is
    #      a separate non-touching manifold shell in `base.stl`/`base.step`!) has:
    #      * Bottom protruding finger tip (`y = 27.0..38.10 mm, r = 2.15 mm` = Ø 4.3 mm)
    #      * Wide `T`-retaining flange (`y = 38.10..39.50 mm, r = 3.65 mm` = Ø 7.3 mm) resting above the `y = 37.80 mm` shelf
    #      * Top actuator tip (`y = 39.50..41.05 mm, r = 1.80 mm` = Ø 3.6 mm) sitting 0.25 mm below `SW1` on B.Cu (`y = 41.30 mm`)!
    #    (boss, bore, counterbore and button pin are BTN_UP = 10 mm taller since `main` sits 10 mm higher)
    bx, bz = ef.reset_button_axis()
    up = BTN_UP
    btn_boss = cone_y(29.2, 42.0 + up, 5.2, 5.2).translate((bx, 0, bz))
    btn_bottom_flat = cone_y(24.0, 29.2, 5.6, 5.6).translate((bx, 0, bz))
    btn_lower_bore = cone_y(24.0, 44.0 + up, BTN_BORE_R, BTN_BORE_R).translate((bx, 0, bz))
    btn_upper_counterbore = cone_y(39.80 + up, 44.0 + up, BTN_CBORE_R, BTN_CBORE_R).translate((bx, 0, bz))
    t_button = (cone_y(27.0, 40.20 + up, BTN_PIN_R, BTN_PIN_R)
                .union(cone_y(40.20 + up, 41.50 + up, BTN_FLANGE_R, BTN_FLANGE_R))
                .union(cone_y(41.50 + up, 43.55 + up, 1.80, 1.80))
                .translate((bx, 0, bz)))
    body = body.union(btn_boss).cut(btn_bottom_flat).cut(btn_lower_bore).cut(btn_upper_counterbore).union(t_button)

    # 9. Removable Conical "Umbrella" Drip Canopy (`y = 57.25..62.0 mm, r = 0..42.0 mm`) + 4 Click-Detent Wall Grooves:
    #    - 4 horizontal bayonet grooves on the inner wall of `base.stl` (`at 0, 90, 180, 270 deg`):
    #      * Lower support shelf (`y = 56.20..57.15 mm, r = 40.2..42.65 mm`) with a soft `0.30 mm` click-detent bump
    #        at `deg + 4.5..6.2` that clicks behind the tab edge when rotated into the locked position (`deg - 6..+4`),
    #        plus a solid rotation end-stop wall at `deg - 7.5`!
    #      * Upper keeper lip (`y = 58.65..59.55 mm, r = 40.2..42.65 mm, deg - 8.5..+4.5`) with a drop-in entry gap
    #        at `deg + 5..+15` so you drop the umbrella in, twist 10 deg until it clicks, or twist back 10 deg to lift out!
    #    - The Umbrella's 4 locking tabs are a smooth, continuous extension of the 1.25 mm-thick conical shell itself
    #      out to `r = 42.0 mm` (no boxy step!), and the cable pass-through window (`13.0 x 11.0 mm`) is >2x smaller!
    for deg in (0, 90, 180, 270):
        lower_shelf = arc_sector_y(55.90 + UMB, 56.90 + UMB, 40.2, 42.65, deg - 9.0, deg + 12.0)
        click_bump = arc_sector_y(56.90 + UMB, 57.18 + UMB, 40.5, 42.65, deg + 4.8, deg + 6.5)
        end_stop = arc_sector_y(56.90 + UMB, 59.05 + UMB, 40.2, 42.65, deg - 9.0, deg - 6.8)
        upper_keeper = arc_sector_y(59.05 + UMB, 59.95 + UMB, 40.2, 42.65, deg - 9.0, deg + 4.5)
        body = body.union(lower_shelf).union(click_bump).union(end_stop).union(upper_keeper)

    # Continuous conical shell sloping smoothly from (r=2.0, y=62.0) to (r=41.9, y=58.50) with 1.25 mm uniform thickness
    # and >= 0.25 mm vertical & angular clearance from the 4 wall grooves so the Removable Umbrella is a 100% separate
    # non-touching shell (`Split to Objects`) inside `base.stl`!
    umbrella_full = cone_y(58.50 + UMB, 62.0 + UMB, 41.9, 2.0).cut(cone_y(57.25 + UMB, 60.75 + UMB, 41.9, 0.5))
    outer_trim = ring_cone_y(56.5 + UMB, 60.0 + UMB, 39.0, 42.4, 39.0, 42.4)
    for deg in (0, 90, 180, 270):
        outer_trim = outer_trim.cut(arc_sector_y(56.0 + UMB, 60.5 + UMB, 38.8, 42.0, deg - 5.8, deg + 3.8))
    umbrella_cable_window = box(16.5, 31.5, 56.0 + UMB, UMBRELLA_RIM_Y + 1.0, -26.5, -12.5).intersect(
        cone_y(56.0 + UMB, UMBRELLA_RIM_Y + 1.0, UMBRELLA_WINDOW_R, UMBRELLA_WINDOW_R))   # over `main J2/J3` (crown + probe cables)
    # a raised rim keeps the water that runs down the cone out of the window
    window_rim = (box(15.3, 32.7, 58.0 + UMB, UMBRELLA_RIM_Y, -27.7, -11.3)
                  .intersect(cone_y(58.0 + UMB, UMBRELLA_RIM_Y, 41.5, 41.5))
                  .cut(cone_y(57.25 + UMB, 60.75 + UMB, 41.9, 0.5)))
    umbrella_shell = umbrella_full.cut(outer_trim).union(window_rim).cut(umbrella_cable_window)
    if umbrella:   # removable drip canopy (left out for the bay-floor render)
        body = body.union(umbrella_shell)

    # 10. Duct bed for the flat, face-down PMSA003I on the left half of the bay (see `ef.PM`).
    return add_pm_bed(body)


def add_pm_bed(body):
    """Two sealed duct chambers under the PMSA003I face + floor exit slits, hard-stop pads and two snap hooks:
      - Fan chamber (`x = -35.8..-15.6, z = -3.0..+17.8`) exhausts through 7 floor slits at the rear-left (`z = 9.8..17.4`).
      - Inlet chamber (`x = -34.6..-26.4, z = -15.0..-4.6`) draws through 3 floor slits at the front-left (`z = -14.6..-9.8`).
      - The chamber walls stop 1.0 mm under the module face: a 2.0 mm closed-cell foam gasket on the wall tops is squeezed
        to 1.0-1.4 mm by the hooks, so the chambers only connect the module openings to the outside air below the base.
      - The clamp flange band (`z = -8..+8`, `y < 28`) sits between the two exits under the base: no exhaust recirculation."""
    pm = ef.PM
    top = pm["face_y"] - pm["gasket"]
    w = pm["wall"]
    for ch in (pm["fan"], pm["inlet"]):
        frame = (box(ch["x0"] - w, ch["x1"] + w, pm["floor_y"] - 0.1, top, ch["z0"] - w, ch["z1"] + w)
                 .cut(box(ch["x0"], ch["x1"], pm["floor_y"] - 0.2, top + 0.1, ch["z0"], ch["z1"])))
        body = body.union(frame)
    roof = pm["inlet_roof"]
    body = body.union(box(pm["inlet"]["x0"] - w, pm["inlet"]["x1"] + w, top - 1.2, top, roof["z0"], roof["z1"]))
    for px, pz in pm["pads"]:
        body = body.union(cone_y(pm["floor_y"] - 0.1, pm["face_y"], 1.5, 1.5).translate((px, 0, pz)))
    hx0, hx1 = pm["hooks_x"]
    zh, t, lip = pm["z_half"], pm["hook_t"], pm["hook_lip"]
    for sz in (-1.0, 1.0):
        z_in, z_out = sz * (zh + pm["hook_gap"]), sz * (zh + pm["hook_gap"] + t)
        post = box(hx0, hx1, pm["floor_y"] - 0.1, pm["hook_y"] + 1.2, min(z_in, z_out), max(z_in, z_out))
        hook = box(hx0, hx1, pm["hook_y"], pm["hook_y"] + 1.2, min(sz * (zh - lip), z_out), max(sz * (zh - lip), z_out))
        body = body.union(post).union(hook)
        if sz > 0:   # the +z post stands just off the fan-chamber wall: joined solid up to the wall top instead of a
            #          gap that fuses at random in a powder print (its flexing length then starts at the wall top)
            wall_z = pm["fan"]["z1"] + w
            body = body.union(box(hx0, hx1, pm["floor_y"] - 0.1, top, wall_z - 0.1, z_in + 0.1))
    for slits, ch in ((pm["fan_slits"], pm["fan"]), (pm["inlet_slits"], pm["inlet"])):
        for x in slits["xs"]:
            body = body.cut(box(x - pm["slit_w"] / 2.0, x + pm["slit_w"] / 2.0, 26.0, pm["floor_y"] + 0.1,
                                slits["z0"], slits["z1"]))
    return body


def build_mast_clamp():
    """Part 2: Detachable Front Half-Moon Pole Clamp Saddle (y=0..28.0, z<=-1.5)
    with Solid Flat Bolt/Washer Seating Faces (x = -33..+33, z = -8.0)."""
    mast_ir = SPEC["envelope"]["mast_socket"]["inner_diameter"] / 2.0
    mast_or = SPEC["envelope"]["mast_socket"]["outer_diameter"] / 2.0

    # The clamp face sits CLAMP_TRAVEL behind the base face (z = -1.0) on a Ø 34 pole, so tightening the M6 bolts can
    # pull it CLAMP_TRAVEL closer: direct grip on Ø 32..34 mm poles, smaller poles with `mast_shims`.
    face = -1.0 - CLAMP_TRAVEL
    half_cyl = cone_y(MAST_Y0, 28.0, mast_or, mast_or).intersect(box(-40.0, 40.0, MAST_Y0 - 0.5, 29.0, -40.0, face))
    flange = box(-33.0, 33.0, MAST_Y0, 28.0, face - CLAMP_EAR_T, face)
    ear_flat_cut = (
        box(-35.0, -19.2, MAST_Y0 - 0.5, 28.5, -25.0, face - CLAMP_EAR_T)
        .union(box(19.2, 35.0, MAST_Y0 - 0.5, 28.5, -25.0, face - CLAMP_EAR_T))
    )
    body = half_cyl.union(flange).cut(cone_y(MAST_Y0 - 0.1, 29.0, mast_ir, mast_ir)).cut(ear_flat_cut)

    for xb in (-25.5, 25.5):
        for yb in CLAMP_BOLT_YS:
            bolt = (cq.Workplane("XY", origin=(0, 0, -15.0))
                    .center(xb, yb)
                    .circle(3.2)
                    .extrude(20.0))
            body = body.cut(bolt)

    return body


MAST_SHIMS = (1.0, 2.0, 3.0, 4.0)   # shim wall t: bore Ø (34 - 2t); with 2.0 mm clamp travel each covers 2 mm of pole Ø (24..32)


def build_mast_shims():
    """Part 11: Printable split reducer shims for poles smaller than Ø 32 mm (one pair per size, 170-deg half
    shells, as tall as the pole engagement of the mast bore). Laid out side by side next to the mast socket."""
    mast_ir = SPEC["envelope"]["mast_socket"]["inner_diameter"] / 2.0
    out = None
    for k, t in enumerate(MAST_SHIMS):
        for side in (0, 1):
            shell = ring_cone_y(MAST_Y0, 19.0, mast_ir - t, mast_ir - 0.15, mast_ir - t, mast_ir - 0.15)
            shell = shell.intersect(arc_sector_y(MAST_Y0 - 1.0, 20.0, 1.0, mast_ir + 1.0, 5.0, 175.0, steps=24))
            shell = shell.rotate((0, 0, 0), (0, 1, 0), 180.0 * side).translate((60.0 + 40.0 * k, 0, 0))
            out = shell if out is None else out.union(shell)
    return out


def _build_probe_sleeve_cyl_ends(z_min, z_max):
    """Build half of:
      - Bottom Split-Cylinder M22x1.5 Male Helical Threaded Spigot (y = 68.5..75.5, r_root = 10.4 mm) + wide Ø 26.8 mm
        upper sealing flange (y = 74.4..75.5) that screws directly into `pagoda`'s waterproof bottom bulkhead deck!
      - Internal Blind Pocket (`y = 68.0..76.25, x = -7.05..+7.05, z = +0.6..+5.1 mm`) that encloses `probe J1`
        100% INSIDE the solid front wall of `probe_sleeve_front` (zero external notch or hole — only open at the
        bottom `y = 68.5 mm` inside `base.stl` where the cable plugs in from below)!
      - Immediately above `J1` (`y = 76.25..80.2 mm`), both `probe_sleeve_front` (`z = +0.70 mm`) and `probe_sleeve_back`
        (`z = -0.70 mm`) pinch within `0.10 mm` of the `probe` PCB (`z = -0.60..+0.60 mm`) with a Grease / Glue Groove
        (`y = 77.2..79.2 mm`) so zero water can ever drip down onto the `main` board!
      - Wide Dismountable Rear Cable Pass-Through Duct (`x = -6.3..+6.3 mm, z = -4.3..-0.95 mm`) for the round 10-core cable!"""
    bot_cyl = cone_y(68.5, 74.4, 10.4, 10.4).union(cone_y(74.4, 75.5, 13.4, 13.4))
    bot_cyl = add_external_thread_y(bot_cyl, (69.8, 71.3, 72.8), r_root=10.4, depth=0.65, half_base=0.45, half_crest=0.14)
    pcb_close_slot = box(-7.15, 7.15, 68.0, 76.5, -0.90, 0.90)
    # Blind internal pocket (`z = +0.6..+5.1 mm`, leaving a solid >2.5 mm front wall at z = +5.1..+10.4 mm!)
    j1_blind_pocket = box(-7.05, 7.05, 68.0, 76.25, 0.8, 5.1)
    crown_cable_duct = box(-6.3, 6.3, 68.0, 76.5, *REAR_CABLE_Z)
    bot_cyl = bot_cyl.cut(pcb_close_slot).cut(j1_blind_pocket).cut(crown_cable_duct)

    # Top smooth press-fit cylindrical spigot (y = 113.5..118.0, r = 10.4 mm smooth, 0.4 mm lead-in taper at top, stop shoulder at y = 113.5..114.5)
    top_cyl = (cone_y(113.5, 114.5, 12.4, 12.4)
               .union(cone_y(114.5, 117.4, 10.4, 10.4))
               .union(cone_y(117.4, 118.0, 10.4, 10.0)))
    top_pcb_close = box(-7.15, 7.15, 113.0, 119.0, -0.90, 0.90)
    top_j2_window = box(-5.5, 5.5, 111.0, 119.0, 0.8, 3.6)
    top_cable_duct = box(-6.3, 6.3, 113.0, 119.0, *REAR_CABLE_Z)
    top_cyl = top_cyl.cut(top_pcb_close).cut(top_j2_window).cut(top_cable_duct)

    half_clip = box(-15.0, 15.0, 68.0, 119.5, z_min, z_max)
    return bot_cyl.union(top_cyl).intersect(half_clip)


def build_probe_sleeve_back():
    return _build_probe_sleeve_back().translate((0, RAISE, 0))


REAR_CABLE_CHANNEL = box(-6.3, 6.3, 68.0, 119.0, *REAR_CABLE_Z)


def _build_probe_sleeve_back():
    """Part 4: Rear Clamshell Sleeve for `probe` PCB (y=68.5..118.0, z=-5.0..-0.05):
      - Between `y = 68.5..80.2 mm`, the inner wall hugs the `probe` PCB back face at `z = -0.70 mm`
        (`0.10 mm` gap from `z = -0.60 mm`!) with a grease/glue reservoir groove at `y = 77.2..79.2 mm`!
      - Dedicated `12.6 x 3.35 mm` Vertical Rear Cable Conduit (`x = -6.3..+6.3 mm, z = -4.3..-0.95 mm`) running
        the full height so a round 10-core cable passes through with or without its 10-pin JST-SH connector!"""
    # Mid section: box widened to x = +/-9.9 and a deeper back (z = -6.5 around the conduit), both trimmed to the
    # r = 10.35 mm circle so it still passes the pagoda hub bore (r 10.58) when the sleeve is screwed in.
    envelope = cone_y(75.0, 114.0, 10.35, 10.35)
    shell = box(-9.9, 9.9, 75.0, 114.0, -4.8, -0.05).union(box(-7.1, 7.1, 75.0, 114.0, -6.7, -4.0)).intersect(envelope)
    back_dead_air = box(-6.9, 6.9, 80.2, 113.0, -1.8, -0.90)     # merges with the conduit (no film wall)
    back_grease_groove = box(-7.0, 7.0, 77.2, 79.2, -1.8, -0.8)
    pcb_seat = box(-7.15, 7.15, 68.0, 119.0, -0.90, 0.1)
    rear_cable_channel = REAR_CABLE_CHANNEL
    left_groove = box(-8.95, -7.95, 75.5, 113.5, -1.2, 0.1)   # 0.8 mm land to the PCB seat
    right_groove = box(7.95, 8.95, 75.5, 113.5, -1.2, 0.1)
    body = shell.cut(back_dead_air).cut(back_grease_groove).cut(pcb_seat).cut(left_groove).cut(right_groove)
    return body.union(_build_probe_sleeve_cyl_ends(-15.0, -0.05)).cut(pcb_seat).cut(rear_cable_channel).cut(back_grease_groove)


PROBE_FRONT_SLOTS_Y = (93.0, 96.5, 100.0, 103.5, 107.0, 110.5)  # 3.5 mm grid: SGP41 + BMP585 (96.5), SCD41 (103.5..110.5)
PROBE_SIDE_SLOTS_Y = (92.0, 95.5, 99.0, 102.5, 106.0, 109.5)


def build_probe_sleeve_front():
    return _build_probe_sleeve_front().translate((0, RAISE, 0))


def _build_probe_sleeve_front():
    """Part 5: Front Clamshell Sleeve for `probe` PCB (y=68.5..118.0, z=+0.05..+8.8):
      - Solid Enclosed Lower Shroud (`y = 75.0..77.2, z = +0.05..+6.5 mm`) completely covering `probe J1` on the front
        so there is ZERO external notch or opening!
      - Immediately above `J1` (`y = 76.25..80.2 mm`, below `SHT40`), the inner wall hugs the `probe` PCB front face at `z = +0.70 mm`
        (`0.10 mm` gap from `z = +0.60 mm`!) with a grease/glue reservoir groove at `y = 77.2..79.2 mm`!
      - Upper gas chamber (`y = 89.2..113.0 mm`) around the `SGP41`, `BMP585` and (topmost, heated) `SCD41`: one uniform
        grid of 6 front slots (`12 x 1.2 mm`, 3.5 mm pitch; the slot at `y = 96.5` lies right over the SGP41 hot plate and
        the BMP585 gel port), plus 6 side slots in each side wall so the shield airflow crosses the chamber."""
    j1_cover_shroud = box(-9.2, 9.2, 75.0, 77.4, 0.05, 6.5)
    lower_hood = box(-9.2, 9.2, 75.0, 89.2, 0.05, 3.4)
    upper_hood = box(-9.2, 9.2, 87.8, 114.5, 0.05, 8.8)
    shell = j1_cover_shroud.union(lower_hood).union(upper_hood)

    pcb_seat = box(-7.15, 7.15, 68.0, 119.0, -0.1, 0.90)
    j1_blind_pocket = box(-7.05, 7.05, 68.0, 76.25, 0.8, 5.1)
    j2_top_clear = box(-5.5, 5.5, 111.0, 119.5, 0.8, 3.6)
    front_grease_groove = box(-7.0, 7.0, 77.2, 79.2, 0.8, 2.0)
    upper_gas_chamber = box(-7.15, 7.15, 89.2, 113.6, 0.85, 7.7)   # flush with the PCB seat; clears SCD41 at y_board=39.2 (y_enc 113.25)
    lower_sht_chamber = box(-7.15, 7.15, 80.2, 87.8, 0.85, 2.3)
    sht45_venturi = box(-3.8, 0.8, 80.2, 84.8, 0.85, 4.2).union(box(-9.5, 9.5, 80.5, 84.5, 1.0, 2.1))

    left_tongue = box(-8.85, -8.05, 75.8, 113.2, -0.95, 0.25)   # 0.8 mm tongue in the 1.0 mm back groove
    right_tongue = box(8.05, 8.85, 75.8, 113.2, -0.95, 0.25)

    body = (
        shell
        .cut(pcb_seat)
        .cut(upper_gas_chamber)
        .cut(lower_sht_chamber)
        .cut(sht45_venturi)
        .union(left_tongue)
        .union(right_tongue)
    )
    for ys in PROBE_FRONT_SLOTS_Y:
        body = body.cut(box(-6.0, 6.0, ys - 0.6, ys + 0.6, 7.0, 9.2))
    for ys in PROBE_SIDE_SLOTS_Y:  # cross-flow through both side walls (x = +/-7.4..9.2)
        for sx in (-1.0, 1.0):
            body = body.cut(box(min(sx * 7.0, sx * 9.6), max(sx * 7.0, sx * 9.6), ys - 0.8, ys + 0.8, 1.8, 6.8))

    return (body.union(_build_probe_sleeve_cyl_ends(0.05, 15.0))
            .cut(pcb_seat)
            .cut(j1_blind_pocket)
            .cut(j2_top_clear)
            .cut(front_grease_groove))


def build_pagoda():
    return _build_pagoda().translate((0, RAISE, 0))


def _build_pagoda():
    """Part 6: Heavy-Duty Bolted 5-Plate Stevenson Pagoda Assembly (`pagoda.stl/.step`, y=66.5..123.8):
      - Heavy-Duty 5.0 mm-Thick Waterproof Bottom Bulkhead Deck (`y = 68.5..73.5, r = 10.58..48.0 mm`):
        Completely seals off `base.stl` below from wind-driven rain in the pagoda louvers above, supports the full
        weight of the upper station, and carries a Central M22x1.5 Internal Thread (`y = 68.5..73.5`) + O-Ring #5 Seat
        (`y = 73.4..74.4, r = 10.2..13.2 mm`) where the bottom of `probe_sleeve` screws in watertight!
      - 4x M6 x 55 DIN 7984 stainless through-bolt columns (`r = 20.5 mm at 45/135/225/315 deg`, Ø 6.2 mm bores, ISO 4032
        nut pockets at the bottom and recessed low-head seats at the top) clamping the pagoda stack
      - Seamless Top Cap & M90x1.8 Threaded Collar (`y = 114.5..123.8`): The 5th louver merges seamlessly with zero gap
        into the top M90x1.8 threaded collar and central spider hub (`y = 114.5..116.0`), where the top M22x1.5 hex nut
        (`y = 115.8..118.4`) clamps the top of `probe_sleeve`!
    """
    skirt = ring_cone_y(66.9, 73.5, 44.18, OUTER_R, 44.18, OUTER_R)
    skirt = cut_internal_bayonet_y(skirt, 66.4, r_minor=44.18, r_slot=45.40, n_lugs=8)

    # Heavy-Duty 3.5 mm-Thick Full-Circle Waterproof Bottom Bulkhead Deck (y = 70.1..73.5, r = 10.58..48.0 mm)
    # + Raised Central Boss (y = 68.5..74.2, r = 10.58..15.0 mm) with O-Ring #2 groove (y = 73.4..74.8, r = 10.5..13.6)
    # and True Meshing M22x1.5 Internal Threads (y = 69.8, 71.3, 72.8)!
    bot_deck = ring_cone_y(70.1, 73.5, 13.5, OUTER_R, 13.5, OUTER_R)
    bot_shed_cone = ring_cone_y(73.5, 74.6, 13.5, 44.5, 13.5, 22.0)
    bot_hub = ring_cone_y(67.8, 74.4, 10.58, 15.0, 10.58, 15.0)
    bot_hub = cut_internal_thread_y(bot_hub, (69.8, 71.3, 72.8),
                                    r_minor=10.58, depth=0.65, half_base=0.45, half_crest=0.14)
    bot_hub = bot_hub.cut(cone_y(67.7, 68.6, 11.4, 10.5))   # thread lead-in chamfer (no 0.6 mm lip at the bore mouth)
    bot_oring_seat = cone_y(73.4, 74.8, 13.6, 13.6)
    body = skirt.union(bot_deck).union(bot_shed_cone).union(bot_hub.cut(bot_oring_seat))

    # Bottom column base pads (y = 73.0..74.2, r = 5.0 mm) + Interlocking Male Spigot Endings (y = 73.8..75.4, r = 3.1..3.95 mm)
    # placed at r = 20.5 mm so pagoda M6 bolts and the r = 29.5 mm square wind_tunnel struts never collide!
    for deg in (45, 135, 225, 315):
        rad = math.radians(deg)
        px, pz = 20.5 * math.cos(rad), 20.5 * math.sin(rad)
        base_pad = cone_y(72.5, 74.2, 5.0, 5.0).translate((px, 0, pz))
        male_tip = cone_y(73.8, 75.4, 3.95, 3.95).translate((px, 0, pz))
        body = body.union(base_pad).union(male_tip)

    # 4 Lower Stackable Thin (1.6 mm wall) Conical Louver Rings (`plate_ys = 74, 85, 96, 107 mm`)
    # Each spacer column (`exact Ø 10.0 mm OD / Ø 6.2 mm ID` at r = 20.5 mm) has a Female Socket Bottom (`r = 4.1..5.0 mm`)
    # and a Male Spigot Top (`r = 3.1..3.95 mm`) so every column segment locks snugly into the next before bolting!
    for idx, py in enumerate(SPEC["envelope"]["pagoda_shield"]["plate_ys"][:4]):
        # 12.3-deg conical blade, LOUVER_T thick normal to its surface (radial offset = t / sin(slope)); the upper
        # surface is unchanged, the extra material hangs below it.
        dr = LOUVER_T / math.sin(math.atan(5.2 / 23.8))
        louver_blade = ring_cone_y(py - 2.2, py + 3.0, OUTER_R - dr, OUTER_R, 24.2 - dr, 24.2)
        drip_lip = ring_cone_y(py - 4.5, py - 2.0, OUTER_R - 1.8, OUTER_R, OUTER_R - 1.8, OUTER_R)
        # the blade's inner underside tapers to a knife edge: trim it where it is < 0.8 mm (r < LOUVER_TIP_R)
        louver_blade = louver_blade.cut(cone_y(py - 3.0, py + 3.5, LOUVER_TIP_R, LOUVER_TIP_R))
        rim = ring_cone_y(py + 2.0, py + LOUVER_RIM[2], LOUVER_RIM[0], LOUVER_RIM[1], LOUVER_RIM[0], LOUVER_RIM[1])
        plate_ring = louver_blade.union(drip_lip).union(rim)
        if idx > 0:   # skirt under this blade, reaching down toward the blade below
            below = SPEC["envelope"]["pagoda_shield"]["plate_ys"][idx - 1]
            plate_ring = plate_ring.union(ring_cone_y(below + LOUVER_SKIRT[2], py + 1.5, LOUVER_SKIRT[0],
                                                      LOUVER_SKIRT[1], LOUVER_SKIRT[0], LOUVER_SKIRT[1]))
        y_bot = 74.35 if idx == 0 else (py - 0.65)
        y_top_shoulder = (py + 10.2) if idx < 3 else 115.35
        for deg in (45, 135, 225, 315):
            rad = math.radians(deg)
            px, pz = 20.5 * math.cos(rad), 20.5 * math.sin(rad)
            col_main = cone_y(y_bot, y_top_shoulder, 5.0, 5.0).translate((px, 0, pz))
            female_sock = cone_y(y_bot - 0.1, y_bot + 1.25, 4.1, 4.1).translate((px, 0, pz))
            male_spigot = cone_y(y_top_shoulder - 0.3, y_top_shoulder + 1.25, 3.95, 3.95).translate((px, 0, pz))
            boss = col_main.union(male_spigot).cut(female_sock)
            ux, uz = math.cos(rad), math.sin(rad)
            web = (cq.Workplane("XZ", origin=(0, py + 3.0, 0))
                   .polyline([(19.0 * ux - 2.2 * uz, 19.0 * uz + 2.2 * ux),
                              (25.0 * ux - 2.2 * uz, 25.0 * uz + 2.2 * ux),
                              (25.0 * ux + 2.2 * uz, 25.0 * uz - 2.2 * ux),
                              (19.0 * ux + 2.2 * uz, 19.0 * uz - 2.2 * ux)])
                   .close().extrude(2.2))
            plate_ring = plate_ring.union(boss).union(web)
        body = body.union(plate_ring)

    # 5th (Topmost) Louver + Continuous 360-deg Solid Top Structural Bulkhead (`y = 115.5..120.1 mm`)
    top_drip_lip = ring_cone_y(113.5, 116.0, OUTER_R - 1.8, OUTER_R, OUTER_R - 1.8, OUTER_R)
    top_structural_deck = (
        ring_cone_y(115.5, 118.8, 44.8, OUTER_R, 10.55, OUTER_R)
        .union(ring_cone_y(117.0, 120.1, 10.55, OUTER_R, 10.55, OUTER_R))
    )
    top_oring_groove = ring_cone_y(ORING_FLOOR_BELOW_SEAT + 120.6, 120.1, 43.9, OUTER_R - 0.8, 43.9, OUTER_R - 0.8)
    top_spigot = ring_cone_y(119.8, 123.9, 42.6, 44.0, 42.6, 44.0)
    center_refl_well = cone_y(118.2, 124.2, 14.5, 14.5)
    top_cap = (top_drip_lip.union(top_structural_deck)
               .cut(center_refl_well)
               .union(ring_cone_y(114.6, 118.4, 10.55, 13.4, 10.55, 13.4))
               .cut(top_oring_groove)
               .union(top_spigot))
    top_skirt_py = SPEC["envelope"]["pagoda_shield"]["plate_ys"][3]
    top_cap = top_cap.union(ring_cone_y(top_skirt_py + LOUVER_SKIRT[2], 117.5, LOUVER_SKIRT[0], LOUVER_SKIRT[1],
                                        LOUVER_SKIRT[0], LOUVER_SKIRT[1]))
    top_cap = add_external_bayonet_y(top_cap, 120.1, r_root=44.0, r_lug=45.15, n_lugs=8)
    top_cap = cut_lock_triangles_y(top_cap, y_base=115.7, y_tip=118.1)
    body = body.union(top_cap)

    for deg in (45, 135, 225, 315):
        rad = math.radians(deg)
        px, pz = 20.5 * math.cos(rad), 20.5 * math.sin(rad)
        top_well_boss = cone_y(115.5, 120.6, M6_HEAD_D / 2.0 + 1.1, M6_HEAD_D / 2.0 + 1.1).translate((px, 0, pz))
        top_female_sock = cone_y(115.4, 116.8, 4.1, 4.1).translate((px, 0, pz))
        bolt_head_well = cone_y(117.8, 121.0, M6_HEAD_D / 2.0 + 0.3, M6_HEAD_D / 2.0 + 0.3).translate((px, 0, pz))
        m6_bore = cone_y(68.0, 121.6, 3.1, 3.1).translate((px, 0, pz))
        body = body.union(top_well_boss).cut(top_female_sock).cut(bolt_head_well).cut(m6_bore)

    # 4x Sheltered Ventilation & Moisture-Weep Micro-Grilles in `pagoda`'s Top Piece (`at 0, 90, 180, 270 deg`, `r = 32.5..38.5 mm`, `y = 114.8..120.2 mm`)
    # so any moisture or condensation entering through the C-shaped struts or joints dissipates downward into the 5th louver space!
    # (r = PAGODA_VENT_R: outside the louver skirt ring r 30.0..31.4 hanging under the top piece; at r 30.5 the slits
    #  sliced that ring into slivers)
    for deg in (0, 90, 180, 270):
        rad = math.radians(deg)
        gx, gz = PAGODA_VENT_R * math.cos(rad), PAGODA_VENT_R * math.sin(rad)
        for off in PAGODA_VENT_OFFSETS:
            if deg in (90, 270):
                vent_slit = box(gx - 3.5, gx + 3.5, 114.8, 120.2, gz + off - 0.6, gz + off + 0.6)
            else:
                vent_slit = box(gx + off - 0.6, gx + off + 0.6, 114.8, 120.2, gz - 3.5, gz + 3.5)
            body = body.cut(vent_slit)

    body = cut_lock_triangles_y(body, y_base=70.1, y_tip=67.7)
    return body


def build_wind_tunnel():
    return _build_wind_tunnel().translate((0, RAISE, 0))


def _leg_footprint_prism(y0, y1, clearance=0.3):
    """Prism of the RIBBON-BLADE v5 universal leg foot outline (widened by `clearance`), extruded over y0..y1:
    used to cut the leg root sockets in `wind_tunnel` (top face) and `crown_base` (underside)."""
    c = clearance
    pts = [(24.4 - c, -(9.116 + c)), (26.5 - c, -(12.6 + c)), (49.6, -(11.6 + c)),
           (49.6, 11.6 + c), (26.5 - c, 12.6 + c), (24.4 - c, 9.116 + c)]
    wp = cq.Workplane("XZ", origin=(0, y1, 0)).moveTo(*pts[0])
    for pt in pts[1:]:
        wp = wp.lineTo(*pt)
    land = cone_y(y0, y1, STUD_LAND_R + c, STUD_LAND_R + c).translate((R_STUD, 0, 0))
    return wp.close().extrude(y1 - y0).union(land).intersect(cone_y(y0 - 0.05, y1 + 0.05, OUTER_R + c, OUTER_R + c))


def _stud_hole(y0, y1):
    """M14 hollow stud through-hole: Ø 14.2 mm bore (stem r 5.92 + thread crest 6.82 clears) with the
    anti-rotation D-flat (`x < 30.5 mm`) matching the leg's D-keyed stud."""
    return cone_y(y0, y1, 7.1, 7.1).translate((R_STUD, 0, 0)).cut(
        box(-5.0, STUD_HOLE_FLAT_X, y0 - 0.1, y1 + 0.1, -10.0, 10.0))


def _build_wind_tunnel():
    """Part 7: Anti-Multipath Convex Deck Dome (`wind_tunnel.stl/.step`, y=120.1..135.4):
      - Outer Bottom Skirt (y = 120.1..125.0) with 8-Lug Internal Push-Turn-Click Bayonet J-Slots
        locking onto `pagoda.stl` and compressing O-Ring #3 at the widest radius!
      - 15-deg convex snow/rain-shedding dome (y = 127.0..134.6 + cap to deck_dome_apex_y = 135.4 mm):
        no flat reflector cone and NO reflector heater PCB (direct-path RIBBON-BLADE v5 legs)!
      - 4x M14 stud through-holes (Ø 14.2 mm + anti-rotation D-flat) in the solid 2.5 mm deck (nuts below it), leg foot
        sockets (flat O-ring lands at y = 127.0 mm for the ID 15 x CS 1.5 mm EPDM stud face seals, audit F2)
        and the sheltered downward weep reservoirs under each leg's drip-brow mouth (audit F3) at
        r = 33.2 mm on 0/90/180/270 deg!
    """
    # The bayonet skirt stays on the pagoda joint; the skirt is TOP_RAISE taller so the deck (and everything that
    # bolts onto it) sits TOP_RAISE higher, leaving a 10.4 mm crown-cable / service gap above the pagoda top deck.
    # Unbroken 360-deg outer bayonet skirt (ZERO notches): the Crown <-> Main cable routes cleanly INSIDE the
    # North leg's hollow M14 threaded stud bore (r = 33.2 mm, Ø 8.0 mm bore), sealed by the F2 stud face O-ring.
    outer_skirt = ring_cone_y(120.6, 125.0 + TOP_RAISE, 44.18, OUTER_R, 44.18, OUTER_R)
    outer_skirt = cut_internal_bayonet_y(outer_skirt, 120.1, r_minor=44.18, r_slot=45.40, n_lugs=8)

    # Solid deck plate + 15-deg convex anti-multipath dome (r = 36.5 at y = 127 -> r = 8.0 at y = 134.6, cap to apex 135.4)
    upper = (cone_y(DECK_BOTTOM_Y, LEG_FOOT_Y, OUTER_R, OUTER_R)
             .union(cone_y(127.0, 134.6, 36.5, 8.0))
             .union(cone_y(134.6, 135.4, 8.0, 0.5)))

    # Leg foot socket: flat land at y = 127.0 mm (flushes with the leg bottom face so the F2 stud face O-ring gets
    # its exact 1.08 mm gland). ZERO holes through the waterproof deck outside the 4x M14 stud bores (F3 weep
    # mouths exit externally above the 15-deg convex dome so rain sheds outside, never into the pagoda cavity!).
    foot = _leg_footprint_prism(127.0, 131.0, clearance=0.3)   # above the dome everywhere over the stud land
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        cut = _stud_hole(122.5, 133.0).union(foot).rotate((0, 0, 0), (0, 1, 0), -deg)
        upper = upper.cut(cut, clean=False)

    body = outer_skirt.union(upper.translate((0, TOP_RAISE, 0)))
    return cut_lock_triangles_y(body, y_base=123.9, y_tip=121.5)


def uv_retainer_nut(top_y):
    """M22x1.5 UV-dome retainer nut (design frame): 22 mm AF hex y 190.1..191.0 (1.0 mm over the crown plugs for
    their wires), external thread at y 191.2..192.7
    (meshes with the `crown` PTFE lid), smooth barrel up to `top_y` (UV_DOME_NUT_TOP)."""
    win = ef.uv_window()
    hexa = hex_prism_y(190.1, 191.0, across_flats=22.0, cx=win["x"], cz=win["z"]).cut(
        cone_y(189.5, 193.5, 8.2, 8.2).translate((win["x"], 0, win["z"])))
    barrel = ring_cone_y(190.4, top_y, 8.2, 10.20, 8.2, 10.20).translate((win["x"], 0, win["z"]))
    return add_external_thread_y(hexa.union(barrel), (191.2, 192.7), r_root=10.20, depth=0.70, half_base=0.45,
                                 half_crest=0.14, cx=win["x"], cz=win["z"])


def build_struts():
    return _build_struts().translate((0, UPPER, 0))


def make_m14_nut(y0, y1, ys, blind_bottom=False, drive_at_bottom=False):
    """Printed M14x1.75 nut (Ø 17.8 mm OD -> r = 8.9 mm; 33.2 + 8.9 = 42.1 < 42.5 crown_base cavity wall!)
    with true meshing helical thread and a 2-slot spanner drive on the outer face.
    `blind_bottom=True` closes the bottom into a waterproof cap nut for the 3 unused E/S/W bottom stud bores; its top
    flange carries the F6 O-ring. `drive_at_bottom` puts the slots on the lower face, for nuts reached from below."""
    # The thread is cut in a taller blank that is trimmed afterwards: on the short nut the boolean removes nothing.
    blank = ring_cone_y(y0 - 5.0, y1 + 5.0, M14_NUT_BORE_R, M14_NUT_R, M14_NUT_BORE_R, M14_NUT_R).translate((R_STUD, 0, 0))
    blank = cut_internal_thread_y(blank, ys, r_minor=M14_NUT_BORE_R, depth=0.90, half_base=0.55, half_crest=0.16,
                                  cx=R_STUD, cz=0.0)
    n = blank.intersect(box(R_STUD - 10.0, R_STUD + 10.0, y0, y1, -10.0, 10.0))
    if blind_bottom:
        flange_y0 = y1 - CAPNUT_FLANGE_T
        flange = ring_cone_y(flange_y0, y1, M14_NUT_R - 0.5, STUD_LAND_R, M14_NUT_R - 0.5, STUD_LAND_R)
        gland = cone_y(y1 - STUD_ORING["depth"], y1 + 0.1, CAPNUT_GLAND_R, CAPNUT_GLAND_R)
        n = (n.union(cone_y(y0, y0 + CAPNUT_FLOOR, M14_NUT_R, M14_NUT_R).translate((R_STUD, 0, 0)))
             .union(flange.translate((R_STUD, 0, 0))).cut(gland.translate((R_STUD, 0, 0))))
    else:
        mouth_r = M14_NUT_BORE_R + 0.94   # just past the thread root: ending exactly on it leaves gaps in the mesh
        lead_in = (cone_y(y0, y0 + NUT_CHAMFER, mouth_r, M14_NUT_BORE_R)
                   .union(cone_y(y1 - NUT_CHAMFER, y1, M14_NUT_BORE_R, mouth_r)))
        n = n.cut(lead_in.translate((R_STUD, 0, 0)))
    # 2-slot spanner drive on the outer face
    slot_y0, slot_y1 = (y0 - 0.2, y0 + 0.9) if drive_at_bottom else (y1 - 0.9, y1 + 0.2)
    n = n.cut(box(R_STUD - 9.2, R_STUD + 9.2, slot_y0, slot_y1, -1.1, 1.1))
    return n


def _b2b_raceway(z_half=4.0):
    """Universal board-to-board wire raceway present in ALL 4 legs: 3.6 x 8.0 mm (28.8 mm²) mid-span
    (x = 41.5..45.1 mm) sweeping smoothly into BOTH hollow M14 stud bores — bottom Ø 8.0 mm stud bore
    (x = 32.2..36.2 mm, >= 1.7 mm clear of the x = 30.5 anti-rotation D-flat) and upper dry 4.0 x 8.0 mm stud
    channel (x = 32.2..36.2 mm, audit F4: >= 1.0 mm clear of the potted pigtail well)."""
    pts = [
        (32.2, 118.0), (32.2, 128.5), (X_RACE_IN, 139.0), (X_RACE_IN, 164.0),
        (32.2, 172.5), (32.2, 182.5),
        (36.2, 182.5), (36.2, 172.5), (X_RACE_OUT, 164.0), (X_RACE_OUT, 139.0),
        (36.2, 128.5), (36.2, 118.0),
    ]
    wp = cq.Workplane("XY").moveTo(*pts[0])
    for pt in pts[1:]:
        wp = wp.lineTo(*pt)
    return wp.close().extrude(2 * z_half).translate((0, 0, -z_half))


def _perimeter_seal_groove(z0, z1):
    """F1 (P0): continuous Z = 0 perimeter sealing groove (`1.1 mm` wide band) around the dry zone that holds the
    B2B raceway and both M14 stud bosses — cut `0.45 mm` deep into each half's split face -> `0.90 mm` closed
    pocket for Ø 1.0 mm EPDM cord or silicone-free Sikaflex-291i PU bead. Strictly enclosed inside the outer PA12
    wall: 0.85 mm solid inner land (x = 45.1..45.95) to the B2B raceway AND 0.95 mm unbroken outer skin
    (x = 47.05..48.00) to OUTER_R = 48.0 mm! (Where the band crosses the drained transducer bay / pin bay voids
    the groove simply interrupts; the F5 PU rim trough seals that seam sector.) At both ends the band leaves through the
    face, outboard of the stud O-ring (and inside it at the lower nose), so it never opens into the O-ring groove."""
    outer = [(27.0, 123.8), (45.2, 123.8), (47.05, 128.6), (47.05, 172.4),
             (45.2, 180.2), (27.0, 180.2), (27.4, 170.0), (27.4, 163.0),
             (28.6, 160.5), (28.6, 134.0), (26.3, 131.0), (26.3, 128.6)]
    inner = [(28.1, 124.9), (44.1, 124.9), (45.95, 129.3), (45.95, 171.7),
             (44.1, 179.1), (28.1, 179.1), (28.3, 169.6), (28.3, 162.3),
             (29.7, 159.8), (29.7, 134.7), (27.4, 131.6), (27.4, 129.3)]
    wp = cq.Workplane("XY").moveTo(*outer[0])
    for pt in outer[1:]:
        wp = wp.lineTo(*pt)
    band = wp.close().extrude(z1 - z0).translate((0, 0, z0))
    wp = cq.Workplane("XY").moveTo(*inner[0])
    for pt in inner[1:]:
        wp = wp.lineTo(*pt)
    band = band.cut(wp.close().extrude(z1 - z0).translate((0, 0, z0)))
    # The upper nose branch stops below the crown_base pigtail hole: a cord there would bypass the potted wire throat.
    return band.cut(box(20.0, 30.0, 171.0, 182.0, z0 - 0.1, z1 + 0.1))


def build_ribbon_leg():
    """ONE universal RIBBON-BLADE v5 leg (design frame, built along +X for the 0-deg East leg; rotated -deg for
    the other three). Returns a dict of separate bodies: `half_L` (z <= 0), `half_R` (z >= 0), `collar`,
    `top_nut`, `bot_nut_open`, `bot_nut_cap`. ALL 5 forensic waterproofing-audit P0 fixes (F1..F6) + R1 included:
      - F1: full-height stepped outer rain-labyrinth (y = 127..174, two stages) + continuous Z = 0 perimeter
        sealing groove (1.1 mm x 0.45 mm per half) around the dry raceway + both M14 stud bosses
      - F2: top & bottom stud face O-ring grooves for ID 15 x CS 1.5 mm EPDM (r 7.5..9.5, depth 1.08 -> 28 % squeeze)
      - F3: 20-deg gravity drain sump -> downward-facing 2.0 x 1.6 mm weep mouth in the lower root shadow
        (y = 127.5..129.5), shielded by a 1.5 mm proud drip brow; R >= 1 mm sump floor roll; >= 12 mm vertical
        isolation from the upper wire exit
      - F4: integral 1.0 mm partition wall inside the upper M14 bore splitting the transducer pigtail
        (Ø 2.8 mm throat + 8 mm-deep PU potting well, y = 166..174) from the dry Crown<->Main B2B channel
      - F5: 0.7 mm annular PU sealing trough at the front transducer rim (x = 27.5..28.5) bridging the Z = 0 seam
      - F6: ID 15 x CS 1.5 mm EPDM O-ring between the flange of the 3x M14 blind cap nuts and the solid deck
      - R1: 1-piece Front Clamping Collar (x = 24.8..28.6, 3.8 mm grip) with 4 internal clamping ribs at
        45/135/225/315 deg (r = 8.655 crest on the r = 8.65 split nose spigot, r = 8.85 PU bondline pockets
        between ribs) + 0.6 mm 45-deg rear PU sealing fillet chamfer (x = 28.0..28.6)
    """
    slices = [
        # (y, x_inner_nose, x_outer_raw, hw_nose, hw_mid, hw_outer)
        (127.0, 24.4, 49.6, 10.6, 12.6, 11.6),
        (134.0, 26.2, 49.6,  9.9, 11.2, 10.6),
        (142.0, 26.6, 49.6, 10.1, 11.0, 10.4),
        (151.0, 26.6, 49.6, 10.2, 11.1, 10.4),
        (160.0, 26.6, 49.6, 10.1, 11.0, 10.4),
        (168.0, 26.2, 49.6,  9.9, 11.2, 10.6),
        (174.0, 24.4, 49.6, 10.6, 12.6, 11.6),
    ]
    slices_desc = list(reversed(slices))
    y_prev = slices_desc[0][0]
    wp = cq.Workplane("XZ", origin=(0, y_prev, 0))
    for i, (yl, xi, xo, hwn, hwm, hwo) in enumerate(slices_desc):
        if i > 0:
            wp = wp.workplane(offset=(y_prev - yl))
            y_prev = yl
        pts = [(xi, -hwn * 0.86), (xi + 2.4, -hwm), (xo, -hwo), (xo, hwo), (xi + 2.4, hwm), (xi, hwn * 0.86)]
        wp = wp.polyline(pts).close()
    full = wp.loft(combine=True, ruled=False).intersect(cone_y(126.5, 174.5, OUTER_R, OUTER_R))

    for y0, y1 in ((LEG_FOOT_Y, LEG_FOOT_Y + STUD_LAND_T), (174.0 - STUD_LAND_T, 174.0)):
        full = full.union(cone_y(y0, y1, STUD_LAND_R, STUD_LAND_R).translate((R_STUD, 0, 0)))

    # Split circular nose spigot (r = 8.65, x = 26.2..28.8; wall = 0.85 mm over the r = 7.8 transducer bore)
    # gripped 360-deg by the Front Clamping Collar (R1), nested in a clean annular collar-receiving recess
    # (x = 24.8..28.8, r = 8.65..10.15) with a 0.10 mm axial gap to the collar lip (x = 26.1) -> 0.000 mm3 overlap!
    full = full.union(cyl_x(26.2, 28.8, 8.65, 8.65), clean=False)
    full = full.cut(ring_x(24.8, 28.8, 8.65, 10.15), clean=False)

    # Top & bottom printed M14x1.75 hollow threaded studs (r_root = 5.92) with anti-rotation D-flats (STUD_FLAT_X)
    stem_bot = cone_y(STUD_TIP_Y, 128.4, 5.92, 5.92).translate((R_STUD, 0, 0))
    stem_top = cone_y(172.6, 178.6, 5.92, 5.92).translate((R_STUD, 0, 0))
    full = full.union(stem_bot).union(stem_top)
    full = add_external_thread_y(full, STUD_THREAD_YS, r_root=5.92, depth=0.90, half_base=0.55,
                                 half_crest=0.16, cx=R_STUD)
    full = add_external_thread_y(full, (176.0, 177.75), r_root=5.92, depth=0.90, half_base=0.55,
                                 half_crest=0.16, cx=R_STUD)
    # The flat is cut after the threads, otherwise their ridges cross it and the stud does not enter the D-shaped holes.
    for y0, y1 in ((118.0, LEG_FOOT_Y), (174.0, 180.0)):
        full = full.cut(box(-5.0, STUD_FLAT_X, y0, y1, -10.0, 10.0), clean=False)

    # 1. Transducer bore (x = 27.5..36.8, r = 7.8) + front acoustic aperture (r = 6.2) + the GENEROUS 3.8 mm deep
    #    rear pin & wire-bend bay (x = 36.4..40.3, r = 5.9) behind the positive can stop shoulder at x = 36.8!
    full = full.cut(cyl_x(24.5, 27.8, 6.2, 6.2), clean=False)
    full = full.cut(cyl_x(27.5, 36.8, 7.8, 7.8), clean=False)
    full = full.cut(cyl_x(36.4, X_BAY_BACK, 5.9, 5.9), clean=False)
    # F5: 0.75 mm annular silicone-free PU sealing trough around the transducer can (x = 29.6..30.5, r = 7.8..8.55,
    # keeping a 0.80 mm solid PA12 bridge behind the x = 28.8 collar step and >= 2.5 mm solid leg wall outside)
    full = full.cut(ring_x(29.6, 30.5, 7.8, 8.55), clean=False)

    # 2. F4: upper M14 stud bore split by an integral 1.0 mm partition wall into:
    #    - WET transducer pigtail throat Ø 2.8 mm (r = 1.4) at x = 29.7, y = 165..178.8 (the y = 166..174 section
    #      is the 8 mm-deep PU water-block potting well killing capillary core-wicking)
    #    - DRY Crown<->Main B2B channel (raceway top extension, x = 32.2..36.2, z = +/-4.0)
    pigtail_throat = cone_y(165.0, 178.8, 1.4, 1.4).translate((PIGTAIL_X, 0, 0))
    full = full.cut(pigtail_throat, clean=False)
    #    relaxed upward wire chute from the rear pin bay into the pigtail throat
    xd_wire_chute = (cq.Workplane("XY")
                     .moveTo(28.0, 166.8).lineTo(31.0, 166.8)
                     .lineTo(X_BAY_BACK, 158.8).lineTo(X_BAY_BACK, 153.5)
                     .lineTo(X_CAN_BACK + 0.5, 155.5)
                     .close().extrude(5.0).translate((0, 0, -2.5)))
    full = full.cut(xd_wire_chute, clean=False)

    # 3. F3: 20-deg gravity drain sump under the transducer chamber + pin bay (smooth R >= 1 mm floor roll)
    #    -> sheltered external weep channel sloping downward at ~28 deg to exit strictly OUTSIDE through the
    #    inner lower nose arch (y = 131.2..133.0 mm) right above the 15-deg convex wind_tunnel dome (y ~ 130 mm)
    #    — ZERO holes through the waterproof wind_tunnel deck, and 32 mm vertical isolation from the upper
    #    pigtail throat (y = 165 mm, >> 12 mm anti-blowback requirement!).
    sump_roll = cyl_x(27.8, 36.8, 1.2, 1.2, cy=137.0, cz=0.0)          # R >= 1 mm sump floor roll
    # External weep slot shifted +z (1.25..2.85 mm, R half only) -> >= 0.80 mm clear of the Z = 0 F1 seal groove
    # (z <= 0.45 mm), >= 1.2 mm clear of the bottom M14 bore (x >= 29.2), and >= 3.1 mm above the bottom F2 O-ring.
    weep_pts = [(24.5, 131.2), (24.5, 133.0), (28.8, 138.4), (28.8, 136.0), (26.2, 131.2)]
    wp = cq.Workplane("XY").moveTo(*weep_pts[0])
    for pt in weep_pts[1:]:
        wp = wp.lineTo(*pt)
    weep_channel = wp.close().extrude(1.6).translate((0, 0, 1.25))
    drain = (cq.Workplane("XY")
             .moveTo(X_BAY_BACK - 0.2, 148.0).lineTo(36.0, 144.8)     # top edge reaches INTO the pin bay void
             .lineTo(27.8, 138.4).lineTo(27.8, 136.0)                 # >= 1.2 mm clear of nose skin; feeds weep chute
             .lineTo(X_BAY_BACK - 0.2, 143.6)
             .close().extrude(4.0).translate((0, 0, -1.6)))           # z -1.6..2.4 -> overlaps the weep channel
    full = full.cut(drain, clean=False).cut(sump_roll, clean=False).cut(weep_channel, clean=False)

    # 4. F2: top & bottom stud face O-ring grooves — ID 15 x CS 1.5 mm EPDM (r = 7.5..9.5, depth 1.08 mm)
    o = STUD_ORING
    full = full.cut(ring_cone_y(174.0 - o["depth"], 174.2, o["r_in"], o["r_out"], o["r_in"], o["r_out"])
                    .translate((R_STUD, 0, 0)), clean=False)
    full = full.cut(ring_cone_y(126.9, 127.0 + o["depth"], o["r_in"], o["r_out"], o["r_in"], o["r_out"])
                    .translate((R_STUD, 0, 0)), clean=False)

    # 5. Universal board-to-board raceway (all 4 legs) + bottom Ø 8.0 mm hollow M14 stud bore (cable entry / blind
    #    cap nuts): Crown <-> Main harness enters strictly through the North M14 bore (sealed by F2 stud O-ring).
    raceway = _b2b_raceway(z_half=4.0)
    bot_bore = cone_y(STUD_TIP_Y - 0.5, 131.0, BORE_R, BORE_R).translate((R_STUD, 0, 0))
    full = full.cut(bot_bore, clean=False).cut(raceway, clean=False)

    # VERIFY 1: 360-deg sidewall enclosure around spigot (r = 8.2 at x = 27.8), transducer pocket & rear pin bay!
    solid_val = full.val()
    for d in (0, 30, 60, 90, 120, 150, 180, 210, 240, 300, 330):
        sy, sz = Y_XD + 8.2 * math.sin(math.radians(d)), 8.2 * math.cos(math.radians(d))
        if not solid_val.isInside(cq.Vector(27.8, sy, sz), 0.01):
            raise AssertionError(f"Leg spigot breach at (27.8, {sy:.1f}, {sz:.1f}) deg={d}!")
        py = Y_XD + 9.3 * math.sin(math.radians(d))
        pz = 9.3 * math.cos(math.radians(d))
        for px in (29.2, 31.5, 34.5, 36.4, 39.0):
            if d == 90 and px < 39.0:
                continue   # open wire chute sector (upward pigtail path)
            if d == 270 and 32.0 <= px <= 38.0:
                continue   # sheltered gravity-drain void sector (weep channel)
            if not solid_val.isInside(cq.Vector(px, py, pz), 0.01):
                raise AssertionError(f"Leg sidewall breach at ({px:.1f}, {py:.1f}, {pz:.1f}) deg={d}!")
    # VERIFY 2: rear pin-bay depth >= 3.8 mm open cavity right behind the transducer can
    for px in (37.2, 38.5, 39.8, 40.0):
        if solid_val.isInside(cq.Vector(px, Y_XD, 0.0), 0.01):
            raise AssertionError(f"Rear pin bay blocked at x={px:.1f}!")
    if not solid_val.isInside(cq.Vector(40.9, Y_XD, 0.0), 0.01):
        raise AssertionError("Watertight rear bulkhead missing at x=40.9!")

    # SLICE along the radial Z = 0 plane -> Left Half (z <= 0) & Right Half (z >= 0)
    half_L = full.intersect(box(-60.0, 60.0, 118.0, 182.0, -25.0, 0.0), clean=False)
    half_R = full.intersect(box(-60.0, 60.0, 118.0, 182.0, 0.0, 25.0), clean=False)

    def _drop_slivers(wp, min_vol=1.0):
        """Cutting can detach microscopic fragments (<= 1 mm3) at seam/thread/groove boundaries — drop them so
        each half is one clean, printable solid."""
        sols = [s for s in wp.val().Solids() if s.Volume() > min_vol]
        return cq.Workplane(obj=sols[0] if len(sols) == 1 else cq.Compound.makeCompound(sols))

    # Alignment pins in solid outer corners (x = 42.8, y = 170.6 & 130.4) — >= 1.5 mm clear of BOTH raceway and F1, 0.6 mm from the F2 gland
    pin_top = cq.Workplane("XY", origin=(42.8, 170.6, -0.5)).circle(1.4).extrude(2.9)
    pin_bot = cq.Workplane("XY", origin=(42.8, 130.4, -0.5)).circle(1.4).extrude(2.9)
    sock_top = cq.Workplane("XY", origin=(42.8, 170.6, -0.2)).circle(1.65).extrude(2.9)
    sock_bot = cq.Workplane("XY", origin=(42.8, 130.4, -0.2)).circle(1.65).extrude(2.9)
    all_voids = raceway.union(xd_wire_chute).union(pigtail_throat).union(bot_bore).union(drain)
    for name, p_solid in (("pin_top", sock_top), ("pin_bot", sock_bot)):
        overlap = p_solid.intersect(all_voids).val().Volume()
        if overlap > 1e-4:
            raise AssertionError(f"{name} collides with wire/drain path (overlap={overlap:.3f} mm3)!")

    # F1: continuous 1.1 mm x 0.90 mm closed perimeter seal groove strictly inside the 2.9 mm outer wall
    # (0.85 mm inner land to raceway, 0.95 mm unbroken outer skin to R = 48.0 mm — zero breach to air or raceway!).
    seal_L = _perimeter_seal_groove(-0.45, 0.10)
    seal_R = _perimeter_seal_groove(-0.10, 0.45)
    half_L = _drop_slivers(half_L.union(pin_top, clean=False).union(pin_bot, clean=False)
              .cut(seal_L, clean=False))
    half_R = _drop_slivers(half_R.cut(sock_top, clean=False).cut(sock_bot, clean=False)
              .cut(seal_R, clean=False))

    # R1: 1-piece Front Clamping Collar (x = 24.8..28.6 grip, 3.8 mm axial length, OD r = 9.90 mm -> >= 1.05 mm wall,
    # 0.000 mm3 CAD overlap with the r = 8.65 split nose spigot and r = 10.15 receiving pocket):
    #   - Base internal bore r = 8.85 mm (0.20 mm radial silicone-free Sikaflex-291i PU bondline pocket)
    #   - 4 internal axial clamping ribs at 45/135/225/315 deg (45 deg off the Z = 0 split seam so both halves clamp
    #     evenly inward; r = 8.655 mm crest = line-to-line 0.005 mm CAD fit -> positive MJF +/-0.15 mm 4-point clamp,
    #     with lead-in ramp x = 28.0..28.4)
    #   - 0.60 x 0.60 mm 45-deg rear PU sealing fillet chamfer (x = 28.0..28.6, r = 8.85 -> 9.45 mm)
    #   - 1.3 mm front acoustic lip (x = 24.8..26.1, 0.5 mm entry bevel leaving >= 0.80 mm flat lip behind)
    collar = (cyl_x(24.8, 28.6, 9.90, 9.90)
              .cut(cyl_x(24.6, 26.3, 6.15, 6.15))
              .cut(cyl_x(26.1, 28.8, 8.85, 8.85))
              .cut(cyl_x(24.7, 25.3, 6.65, 6.15))      # 0.5 mm front acoustic entry bevel
              .cut(cyl_x(28.0, 28.65, 8.85, 9.50)))    # 0.6 mm 45-deg rear PU sealing fillet chamfer
    for rib_deg in (45.0, 135.0, 225.0, 315.0):
        # 18-deg wedge rib spanning r = 8.655..9.05 from x = 26.1..28.0 with a 0.35 mm lead-in ramp to x = 28.35
        a0, a1 = math.radians(rib_deg - 9.0), math.radians(rib_deg + 9.0)
        am = math.radians(rib_deg)
        r_in, r_out = 8.655, 9.10
        # Workplane("YZ") at x = 26.1: local (X, Y) = global (Y, Z) centered at (Y_XD, 0)
        rib_pts = [
            (Y_XD + r_in * math.sin(a0), r_in * math.cos(a0)),
            (Y_XD + r_in * math.sin(am), r_in * math.cos(am)),
            (Y_XD + r_in * math.sin(a1), r_in * math.cos(a1)),
            (Y_XD + r_out * math.sin(a1), r_out * math.cos(a1)),
            (Y_XD + r_out * math.sin(a0), r_out * math.cos(a0)),
        ]
        rib = cq.Workplane("YZ", origin=(26.1, 0, 0)).polyline(rib_pts).close().extrude(1.9)
        collar = collar.union(rib, clean=False)
    collar = collar.cut(cyl_x(24.7, 28.7, 8.655, 8.655), clean=False)   # exact circular r = 8.655 rib crest ID

    top_nut = make_m14_nut(175.6, 179.0, (176.0, 177.75), blind_bottom=False)
    bot_nut_open = make_m14_nut(BOT_NUT_TOP_Y - 3.4, BOT_NUT_TOP_Y, STUD_THREAD_YS, drive_at_bottom=True)
    cap_y0 = STUD_TIP_Y - CAPNUT_TIP_GAP - CAPNUT_FLOOR
    bot_nut_cap = make_m14_nut(cap_y0, DECK_BOTTOM_Y, STUD_THREAD_YS, blind_bottom=True, drive_at_bottom=True)

    return {"half_L": half_L, "half_R": half_R, "collar": collar,
            "top_nut": top_nut, "bot_nut_open": bot_nut_open, "bot_nut_cap": bot_nut_cap}


def _build_struts():
    """Part 8: 4x IDENTICAL Universal RIBBON-BLADE v5 legs (`struts.stl/.step`), each = Z = 0 split Left/Right
    halves + 1-piece Front Clamping Collar + 1x top open M14x1.75 ring nut + 1x bottom M14 nut
    (open cable nut ONLY on the 270-deg North cable leg; closed-bottom waterproof blind cap nuts on E/S/W)
    + the printable M22x1.5 UV-dome retainer nut (used with the alternative `crown_ptfe` top)."""
    leg = build_ribbon_leg()
    cable_deg = ef.SPEC["envelope"]["wind_tunnel"]["cable_conduit_strut_deg"]
    bodies = []
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        bot = leg["bot_nut_open"] if deg == cable_deg else leg["bot_nut_cap"]
        for key in ("half_L", "half_R", "collar", "top_nut"):
            bodies.append(leg[key].rotate((0, 0, 0), (0, 1, 0), -deg).val())
        bodies.append(bot.rotate((0, 0, 0), (0, 1, 0), -deg).val())

    # Printable M22x1.5 UV-dome retainer nut (hex y 190.1..191.0, thread at the bottom, smooth barrel up to the
    # dome rim around the dome board) inside `struts.stl` so the leg halves, M14 nuts and this nut print together.
    bodies.append(uv_retainer_nut(UV_DOME_NUT_TOP).val())
    # A COMPOUND (not a boolean union!): the two half-shells share the Z = 0 split plane and the nuts sit
    # thread-meshed on the studs — a fuse would glue them into unprintable single bodies.
    return cq.Workplane(obj=cq.Compound.makeCompound(bodies))


def build_crown_base():
    return _build_crown_base().translate((0, UPPER, 0))


def _build_crown_base():
    """Part 9: Smooth Anti-Multipath Crown PCB Tray (`crown_base.stl/.step`, y=171.2..189.8) — notch-free,
    NO tilted transducer barrels (the RIBBON-BLADE v5 legs hold the transducers horizontally at y = 151 mm):
      - 4x M14 stud through-holes (Ø 14.2 mm + anti-rotation D-flat) at r = 33.2 mm on 0/90/180/270 deg
      - 4x M14 top ring-nut seat pockets in the cavity floor + leg top-face sockets (flat lands at
        y = 174.02 mm for the F2 ID 15 x CS 1.5 mm EPDM stud face O-rings)
      - Diagonal (45-deg rotated) `crown` PCB Standoffs (posts at r = 16 mm clear the M14 nuts at r = 24.3..42.1 mm!)
    """
    shroud = cone_y(174.0, 186.0, OUTER_R, OUTER_R).union(cone_y(186.0, 189.8, 44.0, 44.0))
    oring_groove = ring_cone_y(ORING_FLOOR_BELOW_SEAT + 186.5, 186.0, 43.9, OUTER_R - 0.8, 43.9, OUTER_R - 0.8)
    # Smooth convex anti-multipath underside boss (r = 10 -> 33 mm, dips 2.6 mm into the gap): the universal
    # leg top faces sit flush at y = 174 mm, so the boss is clipped clear of every leg footprint (0.4 mm
    # clearance) and only protrudes into the four DIAGONAL sectors between the legs.
    boss = cone_y(171.5, 174.1, 10.0, 33.0)
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        boss = boss.cut(_leg_footprint_prism(170.0, 174.4, clearance=0.4)
                        .rotate((0, 0, 0), (0, 1, 0), -deg), clean=False)
    body = shroud.union(boss).cut(oring_groove)
    body = add_external_bayonet_y(body, 186.0, r_root=44.0, r_lug=45.15, n_lugs=8)
    body = cut_lock_triangles_y(body, y_base=181.6, y_tip=184.0)

    cavity = cone_y(175.8, 190.2, 42.5, 42.5)
    body = body.cut(cavity)

    crown_bot_y = SPEC["boards"]["crown"]["y"] - SPEC["boards"]["crown"]["thickness"]
    top_socket = _leg_footprint_prism(173.9, 174.02, clearance=0.3)
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        cut = (_stud_hole(170.0, 176.5)
               .union(cone_y(175.2, 176.4, STRUT_NUT_POCKET_R, STRUT_NUT_POCKET_R).translate((R_STUD, 0, 0)))
               # rim slot: the pocket's outer edge (33.2 + 9.2 = 42.4) nearly touches the cavity wall (r = 42.5);
               # vent the pocket rim into the cavity so no ~0.2 mm sliver web is left between them
               .union(box(41.6, 44.5, 175.0, 176.6, -2.0, 2.0))
               .union(top_socket)
               # transducer pigtail: the floor continues the leg's Ø 2.8 mm throat, inside the F2 O-ring
               .union(cone_y(173.0, 176.5, PIGTAIL_HOLE_R, PIGTAIL_HOLE_R).translate((PIGTAIL_X, 0, 0)))
               .rotate((0, 0, 0), (0, 1, 0), -deg))
        body = body.cut(cut, clean=False)

    for st in ef.standoffs("crown"):
        post = cone_y(175.8, crown_bot_y, 1.7, 1.7).translate((st["x"], 0, st["z"]))
        body = body.union(post)

    # 4x 3-slit 1.2 mm downward-facing breather grilles through the floor (r = 14 mm, between the 4 transducer barrels).
    # The space under the JGS1 window is open to this cavity through the retainer nut bore, so it breathes with it and dries out
    # after a dew night instead of trapping moisture (same principle as the base bay grilles; rain cannot fall upward).
    for deg in CROWN_VENT_DEGS:
        for off in (-2.0, 0.0, 2.0):   # 1.2 mm slits, 0.8 mm bars
            slit = box(-3.0, 3.0, 173.8, 176.0, CROWN_VENT_R + off - 0.6, CROWN_VENT_R + off + 0.6)
            body = body.cut(slit.rotate((0, 0, 0), (0, 1, 0), 90.0 - deg))

    # 4x Snap-Fit Retention Clips over straight edges of the 60 x 60 mm `crown` PCB (rotationally symmetric, >= 11 mm
    # from the strut nut pockets and the transducer barrels): (clip x, clip z, hook direction toward the board)
    s = ef.SNAP["crown"]
    edge = ef.CROWN_CLIP_EDGE - 30.0   # post centre -> board edge
    for cx, cz, (dx, dz) in CROWN_CLIPS:
        body = body.union(snap_clip(cx, cz, dx, dz, s["t"], s["w"], edge + s["overlap"], ef.CROWN_FLOOR_Y,
                                    SPEC["boards"]["crown"]["y"] + ef.HOOK_GAP))

    return body


def build_crown():
    """Part 10 (default crown top): 1-piece 4-spoke PA12 spider crown for `rain_ring` FR-4 + Ø 20.0 mm sapphire crystal."""
    return _build_crown("sapphire_spider").translate((0, UPPER, 0))


def build_crown_ptfe():
    """Part 10b (alternative crown top): solid PA12 lid with M22x1.5 collar for the flanged PTFE diffuser dome."""
    return _build_crown("ptfe").translate((0, UPPER, 0))


def _build_crown(cover="sapphire_spider"):
    """Part 10: Removable Top Piezo Rain & UV Cover (`crown.stl/.step` default 4-spoke spider + sapphire bezel,
    `crown_ptfe.stl/.step` alternative solid PA12 PTFE dome lid):
      - Open on the bottom with an 8-lug internal Push-Turn-Click bayonet locking onto `crown_base.stl` over O-Ring #3.
      - `sapphire_spider` (default): outer bayonet skirt + recessed outer PU shelf (r 42.4..44.2) + flush beveled rim
        (y 196.0) connected by 4 radial structural spider ribs (45/135/225/315 deg, y 193.1..194.4, 0.8 mm acoustic air
        gap below `rain_ring`) to the centered zero-lip sapphire bezel hub (Ø 20.9 x 0.8 mm pocket over Ø 17.2 bore,
        horizon view <= -3 deg, no M22 retainer nut). Bonds the 0.8 mm white FR-4 `rain_ring` PCB (4x Ø 27 mm CEB-27D44
        piezos dry underneath at E/N/W/S) with flexible silicone-free PU sealant in 0.6 mm radial shear channels.
      - `ptfe` (alternative): solid 1.0 mm PA12 rain diaphragm (4x 20 mm piezo pockets) + Ø 20.8 M22 bore + 18 x 1.0 mm
        face-seal O-ring under a 0.9 mm lip for the turned flanged PTFE dome.
    """
    skirt = ring_cone_y(186.5, 190.6, 44.18, OUTER_R, 44.18, OUTER_R)
    skirt = cut_internal_bayonet_y(skirt, 186.0, r_minor=44.18, r_slot=45.40, n_lugs=8)
    win = ef.uv_window()
    at = (win["x"], 0, win["z"])

    if cover == "sapphire_spider":
        rr, s, rb = RAIN_RING, UV_SAPPHIRE_SEAT, SPIDER_RIB
        outer_wall = ring_cone_y(190.5, rr["seat_y"], rr["shelf_out_r"], OUTER_R, rr["shelf_out_r"], OUTER_R)
        outer_bevel = ring_cone_y(rr["seat_y"], rr["top_y"], rr["rim_r"], OUTER_R, rr["rim_r"], 46.2)
        outer_ring = skirt.union(outer_wall).union(outer_bevel)
        outer_ring = cut_lock_triangles_y(outer_ring, y_base=189.4, y_tip=187.0)
        outer_ring = outer_ring.union(ring_cone_y(191.2, rr["seat_y"], 42.8, 44.0, rr["shelf_out_r"], 44.0))

        hub = (cone_y(190.4, s["top_y"] - 0.5, s["outer_r"], s["outer_r"])
               .union(cone_y(s["top_y"] - 0.5, s["top_y"], s["outer_r"], s["chamfer_r"]))
               .translate(at))
        inner_shelf = ring_cone_y(192.4, rr["seat_y"], s["outer_r"] - 0.5, s["outer_r"] + 0.5,
                                  s["outer_r"] - 0.5, rr["shelf_in_r"]).translate(at)
        hub = hub.union(inner_shelf)

        body = outer_ring.union(hub)
        for deg in rb["angles"]:
            rib = box(12.2, 43.2, rb["y0"], rb["y1"], -rb["w"] / 2.0, rb["w"] / 2.0)
            gus_in = box(12.2, 14.8, rb["y0"] - 1.0, rb["y1"] + 0.8, -rb["w"] / 2.0, rb["w"] / 2.0)
            gus_out = box(40.5, 43.2, rb["y0"] - 1.0, rb["y1"] + 0.8, -rb["w"] / 2.0, rb["w"] / 2.0)
            body = body.union(rib.union(gus_in).union(gus_out).rotate((0, 0, 0), (0, 1, 0), deg))

        bore = cone_y(190.0, s["seat_y"] + 0.01, s["bore_r"], s["bore_r"]).translate(at)
        pocket = cone_y(s["seat_y"], s["top_y"] + 0.5, s["pocket_r"], s["pocket_r"]).translate(at)
        return body.cut(bore).cut(pocket)

    # Alternative solid PA12 PTFE dome lid (`crown_ptfe`)
    dome_rim = cone_y(190.5, 194.8, OUTER_R, 37.0)
    dome_diaphragm = cone_y(194.8, 196.4, 37.0, 14.0)
    dome_apex = cone_y(196.4, 198.0, 14.0, 9.0)
    dome = dome_rim.union(dome_diaphragm).union(dome_apex)
    body = skirt.union(dome)
    body = cut_lock_triangles_y(body, y_base=189.4, y_tip=187.0)

    cavity = (
        cone_y(190.2, 190.6, 44.18, 42.5)
        .union(cone_y(190.5, 193.8, 42.5, 36.5))
        .union(cone_y(193.8, 195.3, 36.5, 14.2))
    )
    body = body.cut(cavity)

    for deg in (45, 135, 225, 315):
        rad = math.radians(deg)
        px, pz = 25.0 * math.cos(rad), 25.0 * math.sin(rad)
        pad_boss = cone_y(193.8, 195.2, 10.3, 10.3).translate((px, 0, pz)).intersect(dome)
        pad_rim = ring_cone_y(193.0, 193.8, 10.0, 10.8, 10.0, 10.8).translate((px, 0, pz))
        body = body.union(pad_boss).union(pad_rim)

    d = UV_DOME
    collar = (cone_y(191.05, d["top_y"] - 0.5, 13.0, 13.0).union(cone_y(d["top_y"] - 0.5, d["top_y"], 13.0, 11.5))
              .translate(at))
    cut = cone_y(190.0, d["gland_y"], d["bore_r"], d["bore_r"]).union(
        cone_y(d["gland_y"] - 0.01, d["top_y"] + 0.5, d["lip_r"], d["lip_r"]))
    body = body.union(collar).cut(cone_y(d["top_y"], d["top_y"] + 3.0, 14.5, 14.5).translate(at))
    body = body.cut(cut.translate(at))
    body = cut_internal_thread_y(body, (191.2, 192.7),
                                 r_minor=10.40, depth=0.70, half_base=0.45, half_crest=0.14,
                                 cx=win["x"], cz=win["z"])
    return body


def rain_ring_pu_seals():
    """Flush silicone-free flexible PU sealant fillets in the 0.6 mm radial shear channels around `rain_ring`."""
    rr = RAIN_RING
    inner = ring_cone_y(rr["seat_y"] - 0.05 + UPPER, rr["top_y"] + 0.02 + UPPER,
                        UV_SAPPHIRE_SEAT["outer_r"] - 0.02, rr["r_in"] + 0.02,
                        UV_SAPPHIRE_SEAT["outer_r"] - 0.02, rr["r_in"] + 0.02)
    outer = ring_cone_y(rr["seat_y"] - 0.05 + UPPER, rr["top_y"] + 0.02 + UPPER,
                        rr["r_out"] - 0.02, rr["rim_r"] + 0.02,
                        rr["r_out"] - 0.02, rr["rim_r"] + 0.02)
    return inner.union(outer)


def uv_dome_nut():
    """Dome retainer nut in its assembled position (default; printed on the struts plate)."""
    return uv_retainer_nut(UV_DOME_NUT_TOP).translate((0, UPPER, 0))


def uv_sapphire_gasket():
    """Standard 0.4 mm-wall Hytrel/nylon watch crystal L-gasket seating the Ø 20.0 mm sapphire crystal in `crown_sapphire`."""
    s, g, win = UV_SAPPHIRE_SEAT, UV_SAPPHIRE_GASKET, ef.uv_window()
    r_out = UV_SAPPHIRE["d"] / 2.0 + g["wall"]
    r_in_wall = UV_SAPPHIRE["d"] / 2.0
    foot = ring_cone_y(s["seat_y"] + UPPER, s["seat_y"] + g["foot"] + UPPER, g["r_in_foot"], r_out, g["r_in_foot"], r_out)
    wall = ring_cone_y(s["seat_y"] + g["foot"] + UPPER, s["seat_y"] + g["h"] + UPPER, r_in_wall, r_out, r_in_wall, r_out)
    return foot.union(wall).translate((win["x"], 0, win["z"]))


def sapphire_dome_profile(d=None):
    """Half section (x = radius, y up from the crystal bottom edge) of an off-the-shelf uncoated double-domed sapphire
    watch crystal: list of ("line", (x, y)) / ("arc", (mid), (end)) steps starting at (r_in, 0)."""
    sp = UV_SAPPHIRE
    r = (sp["d"] if d is None else d) / 2.0
    et, h = sp["edge_t"], sp["rise"]
    r_in = r - sp["seat_rim"]
    R_out = (r * r + h * h) / (2.0 * h)
    yc_out = et + h - R_out
    mid_out = (r * 0.5, yc_out + math.sqrt(R_out * R_out - (r * 0.5) ** 2))
    R_in = (r_in * r_in + h * h) / (2.0 * h)
    yc_in = h - R_in
    mid_in = (r_in * 0.5, yc_in + math.sqrt(R_in * R_in - (r_in * 0.5) ** 2))
    steps = [
        ("line", (r, 0.0)),
        ("line", (r, et)),
        ("arc", mid_out, (0.0, et + h)),
        ("line", (0.0, h)),
        ("arc", mid_in, (r_in, 0.0)),
    ]
    return (r_in, 0.0), steps


def uv_sapphire_dome(d=None):
    """Uncoated double-domed sapphire watch crystal in its assembled position inside `crown_sapphire`."""
    win = ef.uv_window()
    start, steps = sapphire_dome_profile(d)
    wp = cq.Workplane("XY").moveTo(*start)
    for step in steps:
        wp = wp.lineTo(*step[1]) if step[0] == "line" else wp.threePointArc(step[1], step[2])
    return wp.close().revolve(360.0, (0, 0, 0), (0, 1, 0)).translate((win["x"], UV_SAPPHIRE["y0"] + UPPER, win["z"]))


def uv_dome_oring():
    """18 x 1.0 mm O-ring squeezed flat between the dome flange top and the collar lip, assembled position."""
    d, o, win = UV_DOME, UV_DOME_ORING, ef.uv_window()
    widen = o["cs"] * (o["cs"] / o["squeezed"] - 1.0)               # constant-area widening of the squeezed section,
    r0, r1 = o["id"] / 2.0, o["id"] / 2.0 + o["cs"] + widen          # outward (the dome wall at r 8.9 centres the ID)
    return ring_cone_y(d["gland_y"] - o["squeezed"] + UPPER, d["gland_y"] + UPPER, r0, r1, r0, r1).translate(
        (win["x"], 0, win["z"]))


def ptfe_dome_profile(kind):
    """Half section (x = radius, y up from the flange bottom) of the PTFE dome, `kind` = "lathe" or "cnc":
    list of ("line", (x, y)) / ("arc", (mid), (end)) steps starting at (r_in, 0), closed back to the start."""
    f = UV_PTFE
    fr, tf, R, w = f["flange_r"], f["flange_t"], f["dome_r"], f["wall"]
    ri = R - w
    c45 = math.cos(math.radians(45.0))
    steps = [("line", (fr, 0.0)), ("line", (fr, tf)), ("line", (R, tf))]
    if kind == "lathe":
        h, e = tf + UV_PTFE_LATHE["height"], UV_PTFE_LATHE["edge_r"]
        ei = e - w
        steps += [("line", (R, h - e)), ("arc", (R - e + e * c45, h - e + e * c45), (R - e, h)), ("line", (0.0, h)),
                  ("line", (0.0, h - w)), ("line", (ri - ei, h - w)),
                  ("arc", (ri - ei + ei * c45, h - w - ei + ei * c45), (ri, h - w - ei))]
    else:
        steps += [("arc", (R * c45, tf + R * c45), (0.0, tf + R)), ("line", (0.0, tf + ri)),
                  ("arc", (ri * c45, tf + ri * c45), (ri, tf))]
    return (ri, 0.0), steps


def _ptfe_dome(kind):
    """PTFE dome solid in its own (lathe) frame: flange bottom at y = 0, axis +y."""
    start, steps = ptfe_dome_profile(kind)
    wp = cq.Workplane("XY").moveTo(*start)
    for step in steps:
        wp = wp.lineTo(*step[1]) if step[0] == "line" else wp.threePointArc(step[1], step[2])
    return wp.close().revolve(360.0, (0, 0, 0), (0, 1, 0))


def uv_ptfe_dome(kind="lathe"):
    """PTFE dome (`lathe` default, or `cnc` hemisphere) in its assembled position on the dome nut under the collar."""
    win = ef.uv_window()
    return _ptfe_dome(kind).translate((win["x"], UV_PTFE["flange_bot"] + UPPER, win["z"]))


def build_orings():
    """Part 3: Elastomeric O-Ring & Gasket Set (`orings.stl/.step` — standard EPDM/NBR 70A, or TPU 95A prints):
      1.-3. `base <-> pagoda`, `pagoda <-> wind_tunnel`, `crown_base <-> crown`: 90 x 2.0 mm O-rings, shown
            uncompressed on their gland floors (they overlap the mating skirt by the 0.5 mm design squeeze)
      4. Bottom Center `probe_sleeve <-> pagoda` waterproof bulkhead O-ring (y = 73.5..74.35, r = 10.6..13.1 mm)
      5. UV dome O-ring 18 x 1.0 mm squeezed flat between the dome flange and the `crown` lip (assembled position)
    """
    def bayonet_ring(seat_y):   # uncompressed 90 x 2.0 mm O-ring resting on its gland floor
        y = seat_y + ORING_FLOOR_BELOW_SEAT + ORING_CS / 2.0
        return cq.Workplane(obj=cq.Solid.makeTorus((ORING_ID + ORING_CS) / 2.0, ORING_CS / 2.0,
                                                   cq.Vector(0, y, 0), cq.Vector(0, 1, 0)))

    ring_base = bayonet_ring(66.9)
    ring_probe_bot = ring_cone_y(73.5, 74.35, 10.6, 13.1, 10.6, 13.1)
    ring_wt = bayonet_ring(120.6)
    ring_crown = bayonet_ring(186.5).translate((0, TOP_RAISE, 0))
    ring_dome = uv_dome_oring().translate((0, -RAISE, 0))
    # F2: 8x ID 15 x CS 1.5 mm EPDM stud face O-rings (top & bottom of each of the 4 M14 legs), uncompressed on
    # their groove floors (groove floor = land + 1.08 mm gland -> 28 % squeeze, 82 % fill)
    stud_rings = None
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        for y_c in (126.98 + STUD_ORING["depth"] - STUD_ORING["cs"] / 2.0,
                    174.02 - STUD_ORING["depth"] + STUD_ORING["cs"] / 2.0):
            ring = cq.Workplane(obj=cq.Solid.makeTorus((STUD_ORING["id"] + STUD_ORING["cs"]) / 2.0,
                                                       STUD_ORING["cs"] / 2.0,
                                                       cq.Vector(R_STUD, y_c + TOP_RAISE, 0), cq.Vector(0, 1, 0)))
            ring = ring.rotate((0, 0, 0), (0, 1, 0), -deg)
            stud_rings = ring if stud_rings is None else stud_rings.union(ring)
    return (ring_base.union(ring_probe_bot).union(ring_wt).union(ring_crown).union(ring_dome)
            .union(stud_rings).translate((0, RAISE, 0)))


def adapter_sleeve():
    """Ø 10 x 7 mm -> Ø 14 x 9 mm concentric adapter sleeve (design frame, +X leg axis): the optional
    Ø 10 x 7 mm transducer drops onto the same D = 55.0 mm face plane inside the universal leg bore.
    Includes R2-R6 waterproofing & CTE provisions for silicone-free Sikaflex-291i elastic PU bonding:
      - Outer PU seal trough (x = 29.6..30.5, r = 6.50..7.00 mm) mating with the leg's F5 annular PU trough
      - Inner front 45-deg PU sealing chamfer (x = 27.5..28.3, r = 5.15 -> 5.95 mm)
      - Inner mid-length elastic PU CTE cushion groove (x = 30.8..33.3, r = 5.15 -> 5.50 mm; 0.35 mm radial
        bondline absorbs 0.08 mm Al/PA12 CTE differential over ΔT = 90 K at 23 % strain; wall >= 1.35 mm)."""
    return (cyl_x(R_FACE, X_CAN_BACK, 7.0, 7.0)
            .cut(cyl_x(R_FACE - 0.1, R_FACE + 7.3, 5.15, 5.15))
            .cut(cyl_x(R_FACE + 7.2, X_CAN_BACK + 0.2, 3.6, 3.6))    # rear pigtail guide r3.6 from 34.7; Ø10x7 ends 34.5
            .cut(ring_x(29.6, 30.5, 6.50, 7.05))                     # outer PU trough matching leg F5 (x = 29.6..30.5)
            .cut(cyl_x(R_FACE - 0.05, R_FACE + 0.80, 5.95, 5.15))    # inner front 45-deg PU bond chamfer
            .cut(ring_x(30.8, 33.3, 5.10, 5.50)))                    # inner elastic PU CTE cushion groove (wall >= 1.35)


def build_transducer_adapters():
    """Part 12: 4x concentric Ø 10 x 7 mm -> Ø 14 x 9 mm adapter sleeves in assembled coordinates inside
    the 4 universal legs (y = 151.0 + UPPER, r = 27.5..36.5 mm) — only needed with Ø 10 mm transducers."""
    out = None
    for deg in ef.SPEC["envelope"]["wind_tunnel"]["strut_angles_deg"]:
        sleeve = adapter_sleeve().rotate((0, 0, 0), (0, 1, 0), -deg).translate((0, UPPER, 0))
        out = sleeve if out is None else out.union(sleeve)
    return out


ALL_PARTS = (
    ("base", build_base),
    ("mast_clamp", build_mast_clamp),
    ("orings", build_orings),
    ("probe_sleeve_back", build_probe_sleeve_back),
    ("probe_sleeve_front", build_probe_sleeve_front),
    ("pagoda", build_pagoda),
    ("wind_tunnel", build_wind_tunnel),
    ("struts", build_struts),
    ("crown_base", build_crown_base),
    ("crown", build_crown),
    ("mast_shims", build_mast_shims),
    ("transducer_adapters", build_transducer_adapters),
    ("crown_ptfe", build_crown_ptfe),
)


def print_bodies(solid):
    """Separate printable bodies of a part, largest first."""
    return sorted((s for v in solid.vals() for s in v.Solids()), key=lambda s: -s.Volume())


PLATE_GAP = 6.0       # mm between bodies on a print plate (MJF/SLS fuse gaps < ~0.5 mm; FDM needs room for brims)
PLATE_WIDTH = 220.0   # row length before starting a new row


def print_plate(solid):
    """All bodies of a part laid out on the print bed (y = 0), in rows, >= PLATE_GAP apart: captive or stacked bodies
    (umbrella, reset button, louver plates, strut halves, nuts, shims) can never print fused, yet each part stays
    a single file to upload."""
    placed, x, z, row_depth = [], 0.0, 0.0, 0.0
    for body in print_bodies(solid):
        bb = body.BoundingBox()
        if x > 0.0 and x + bb.xlen > PLATE_WIDTH:
            x, z, row_depth = 0.0, z + row_depth + PLATE_GAP, 0.0
        placed.append(body.translate(cq.Vector(x - bb.xmin, -bb.ymin, z - bb.zmin)))
        x += bb.xlen + PLATE_GAP
        row_depth = max(row_depth, bb.zlen)
    return cq.Workplane(obj=cq.Compound.makeCompound(placed))


# Print plates combine parts that are printed / ordered together (one upload each); every other part has its own.
PRINT_GROUPS = {
    "crown": ("crown", "crown_ptfe", "crown_base"),
    "mast_clamp": ("mast_clamp", "mast_shims"),
    "probe_sleeve": ("probe_sleeve_front", "probe_sleeve_back"),
    "struts": ("struts", "transducer_adapters"),
}


def print_plates():
    """(plate name, combined solid) for every print file in `print/`: the groups above + every ungrouped part."""
    builders = dict(ALL_PARTS)
    grouped = {p for parts in PRINT_GROUPS.values() for p in parts}
    for name, _ in ALL_PARTS:
        group = next((g for g, parts in PRINT_GROUPS.items() if parts[0] == name), None)
        if group:
            solids = [builders[p]() for p in PRINT_GROUPS[group]]
            yield group, cq.Workplane(obj=cq.Compound.makeCompound([s for w in solids for v in w.vals() for s in v.Solids()]))
        elif name not in grouped:
            yield name, builders[name]()


def export_parts(out_dir):
    """Assembly-position STL/STEP per part, plus `print/<plate>.stl`: the bodies laid out flat for printing
    (grouped per PRINT_GROUPS)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print_dir = out_dir / "print"
    print_dir.mkdir(exist_ok=True)
    for old in print_dir.glob("*.stl"):
        old.unlink()
    for name, builder in ALL_PARTS:
        solid = builder()
        cq.exporters.export(solid, str(out_dir / f"{name}.stl"))
        cq.exporters.export(solid, str(out_dir / f"{name}.step"))
        print(f"Exported {name}.stl/.step -> {out_dir.relative_to(REPO)}")
    for plate, solid in print_plates():
        cq.exporters.export(print_plate(solid), str(print_dir / f"{plate}.stl"))
        print(f"Exported print/{plate}.stl ({len(print_bodies(solid))} bodies)")
    # Turned (not printed) part: STEP in the lathe frame for the CNC quote, STL in the assembled position
    for stale in ("ptfe_diffuser", "crown_dome", "crown_window", "crown_sapphire", "ptfe_dome", "ptfe_dome_flanged"):
        for ext in (".step", ".stl"):
            (out_dir / f"{stale}{ext}").unlink(missing_ok=True)
    for kind in ("lathe", "cnc"):
        cq.exporters.export(_ptfe_dome(kind), str(out_dir / f"ptfe_dome_{kind}.step"))
        cq.exporters.export(uv_ptfe_dome(kind), str(out_dir / f"ptfe_dome_{kind}.stl"))
        print(f"Exported ptfe_dome_{kind}.step (lathe frame) / .stl (assembled) -> {out_dir.relative_to(REPO)}")


if __name__ == "__main__":
    export_parts(REPO / "mechanical/build" / VARIANT)
