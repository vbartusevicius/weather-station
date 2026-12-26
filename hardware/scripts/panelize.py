"""Build a single breakaway mouse-bite PCB panel combining all boards of a variant."""

from __future__ import annotations

import csv
import itertools
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import fab_outputs
import jlc_parts as jp
import pcbnew

REPO = Path("/work")
SLOT_W = 2.0
RAIL_W = 5.0
TAB_H = 5.0
HOLE_DIA = 0.6
HOLE_PITCH = 0.95
HOLE_Y_OFFS = tuple(i * HOLE_PITCH for i in (-2, -1, 0, 1, 2))
MIN_PANEL = 70.0

# Boards ordered on their own instead of in the 1.6 mm 4-layer panel (`rain_ring` is a 0.8 mm 2-layer white FR-4 ring).
SEPARATE_BOARDS: tuple[str, ...] = ("rain_ring",)

# Boards forced onto the panel rotated -90 deg: the round `dome` boards carry their only mouse-bite chord on the
# board edge, and rotated they present it as a vertical edge that can bite a neighbouring column's long straight
# side (RIBBON-BLADE v5: the `reflector` bridge board that held them horizontally is gone).
FORCED_ROTATION: frozenset[str] = frozenset({"dome", "dome_legacy"})

BOARD_REF_OFFSET = {
    "main": 0,
    "crown": 100,
    "dome": 300,
    "probe": 400,
    "power": 500,
    "dome_legacy": 600,
}


PANEL_POSITIONS = {
    "crown": (7.0, 7.0),
    "main": (85.0, 7.0),
    "power": (24.2, 69.0),
    "probe": (69.0, 34.5),
    "dome": (7.0, 71.0),
}

def offset_ref(board_name: str, ref: str) -> str:
    off = BOARD_REF_OFFSET.get(board_name, 0)
    if off == 0:
        return ref
    m = re.match(r"^([A-Za-z]+)(\d+)$", ref)
    if not m:
        return f"{board_name.upper()}_{ref}"
    return f"{m.group(1)}{int(m.group(2)) + off}"


def run(*cmd: str) -> None:
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def add_edge_line(pcb: pcbnew.BOARD, x0: float, y0: float, x1: float, y1: float) -> None:
    if abs(x0 - x1) < 1e-4 and abs(y0 - y1) < 1e-4:
        return
    seg = pcbnew.PCB_SHAPE(pcb)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetWidth(pcbnew.FromMM(0.1))
    seg.SetStart(pcbnew.VECTOR2I_MM(x0, y0))
    seg.SetEnd(pcbnew.VECTOR2I_MM(x1, y1))
    pcb.Add(seg)


def add_mouse_bite_holes(pcb: pcbnew.BOARD, coords: list[tuple[float, float]]) -> None:
    if not coords:
        return
    fp = pcbnew.FOOTPRINT(pcb)
    fp.SetReference("MOUSE_BITES")
    fp.SetValue("DNP")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetDNP(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    fp.SetPosition(pcbnew.VECTOR2I_MM(0, 0))
    for idx, (x_mm, y_mm) in enumerate(coords, start=1):
        pad = pcbnew.PAD(fp)
        pad.SetNumber(str(idx))
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        pad.SetSize(pcbnew.VECTOR2I_MM(HOLE_DIA, HOLE_DIA))
        pad.SetDrillSize(pcbnew.VECTOR2I_MM(HOLE_DIA, HOLE_DIA))
        pad.SetLayerSet(pad.UnplatedHoleMask())
        pad.SetPosition(pcbnew.VECTOR2I_MM(x_mm, y_mm))
        fp.Add(pad)
    pcb.Add(fp)


def edge_segments(pcb: pcbnew.BOARD, horizontal: bool, coord: float, lo: float, hi: float) -> list:
    """Edge.Cuts line segments lying on y = coord (horizontal) or x = coord, overlapping [lo, hi]: (item, a, b)."""
    out = []
    for d in pcb.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        sx, sy = pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetStart().y)
        ex, ey = pcbnew.ToMM(d.GetEnd().x), pcbnew.ToMM(d.GetEnd().y)
        if horizontal and abs(sy - coord) < 0.08 and abs(ey - coord) < 0.08:
            a, b = sorted((sx, ex))
        elif not horizontal and abs(sx - coord) < 0.08 and abs(ex - coord) < 0.08:
            a, b = sorted((sy, ey))
        else:
            continue
        if b > lo - 0.2 and a < hi + 0.2:
            out.append((d, round(a, 4), round(b, 4)))
    return out


def cut_edge(pcb: pcbnew.BOARD, horizontal: bool, coord: float, centre: float, hw: float) -> bool:
    """Open a TAB_H gap at `centre` in the edge segment covering it (with 0.3 mm margin); False if none does."""
    for d, a, b in edge_segments(pcb, horizontal, coord, centre - hw, centre + hw):
        if a <= centre - hw - 0.3 and b >= centre + hw + 0.3:
            pcb.Delete(d)
            if horizontal:
                add_edge_line(pcb, a, coord, centre - hw, coord)
                add_edge_line(pcb, centre + hw, coord, b, coord)
            else:
                add_edge_line(pcb, coord, a, coord, centre - hw)
                add_edge_line(pcb, coord, centre + hw, coord, b)
            return True
    return False


def tab_clearance(boxes, horizontal: bool, coord: float, centre: float, margin: float = 1.0) -> float:
    """Distance from a tab (its TAB_H mouth on an edge at `coord`) to the nearest part, 0 if within `margin`."""
    hw = TAB_H / 2
    if horizontal:   # tab mouth along x at y = coord
        mx0, mx1, my0, my1 = centre - hw, centre + hw, coord, coord
    else:
        mx0, mx1, my0, my1 = coord, coord, centre - hw, centre + hw
    best = 1e9
    for x0, y0, x1, y1 in boxes:
        dx = max(x0 - mx1, mx0 - x1, 0.0)
        dy = max(y0 - my1, my0 - y1, 0.0)
        best = min(best, (dx * dx + dy * dy) ** 0.5)
    return 0.0 if best < margin else best


def pick_tabs(boxes, horizontal: bool, coords: tuple[float, ...], a: float, b: float, n: int) -> list[float]:
    """Up to n tab centres in [a, b] whose mouths on every edge in `coords` are clear of parts, spread apart."""
    step = 0.25
    cands = [a + i * step for i in range(int((b - a) / step) + 1)]
    ok = [c for c in cands if all(tab_clearance(boxes, horizontal, k, c) > 0.0 for k in coords)]
    if not ok:
        return []
    if n == 1 or len(ok) == 1:
        return [round(min(ok, key=lambda c: abs(c - (a + b) / 2.0)), 4)]
    picks = [round(min(ok, key=lambda c: abs(c - (a + 0.2 * (b - a)))), 4),
             round(min(ok, key=lambda c: abs(c - (a + 0.8 * (b - a)))), 4)]
    return picks if picks[1] - picks[0] >= TAB_H + 2.0 else picks[:1]


def bridge(pcb: pcbnew.BOARD, horizontal: bool, c: float, a: float, b: float, mb: list) -> None:
    """Mouse-bite tab of width TAB_H centred at `c` across the gap between two facing straight edges at a and b
    (horizontal edges at y = a / y = b, or vertical edges at x = a / x = b), with 4 breakaway holes on each side."""
    hw = TAB_H / 2
    if not (cut_edge(pcb, horizontal, a, c, hw) and cut_edge(pcb, horizontal, b, c, hw)):
        raise RuntimeError(f"tab at {c:.2f} does not land on both edges ({a:.2f}, {b:.2f})")
    s = 1.0 if b > a else -1.0
    for side in (-hw, hw):
        if horizontal:
            add_edge_line(pcb, c + side, a, c + side, b)
        else:
            add_edge_line(pcb, a, c + side, b, c + side)
    for d in HOLE_Y_OFFS:
        mb += [(c + d, a + s * 0.15), (c + d, b - s * 0.15)] if horizontal else \
              [(a + s * 0.15, c + d), (b - s * 0.15, c + d)]


def pack_columns(sizes: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float, bool]]:
    """Smallest-area column packing of the boards: every 0 / 90 deg rotation combination, panel heights from the
    tallest board's short side up, first-fit-decreasing into columns of that height (SLOT_W gaps).
    Returns name -> (x0, y0, rotated)."""
    names = list(sizes)
    hi = sum(max(w, h) for w, h in sizes.values())
    best = None
    for bits in range(2 ** len(names)):
        dims = {n: (sizes[n][1], sizes[n][0]) if bits >> i & 1 else sizes[n] for i, n in enumerate(names)}
        tallest = max(h for _w, h in dims.values())
        for step in range(int((min(hi, tallest + 40.0) - tallest) / 0.1) + 1):
            height = round(tallest + 0.1 * step, 1)
            cols: list[list] = []   # [width, used height, [names]]
            for n in sorted(names, key=lambda n: (-dims[n][1], -dims[n][0])):
                w, h = dims[n]
                col = next((c for c in cols if c[1] + SLOT_W + h <= height + 1e-6), None)
                if col:
                    col[0], col[1] = max(col[0], w), col[1] + SLOT_W + h
                    col[2].append(n)
                else:
                    cols.append([w, h, [n]])
            width = sum(c[0] for c in cols) + SLOT_W * (len(cols) - 1)
            used = max(c[1] for c in cols)
            area = width * used
            if best is None or area < best[0] - 1e-6:
                best = (area, cols, dims, bits)
    _area, cols, dims, bits = best
    return [(w, members) for w, _used, members in cols], {n: bool(bits >> names.index(n) & 1) for n in names}


def place_columns(cols, dims) -> dict[str, tuple[float, float, float, float]]:
    """Column structure -> board rectangles (x0, y0, x1, y1), columns left to right, boards stacked top down.
    Boards narrower than their column are horizontally centred: the round `dome` / `dome_legacy` boards only carry
    one mouse-bite chord each and must centre it over the flat edge of the board below (RIBBON-BLADE v5: with the
    `reflector` bridge board gone the two dome chords tab onto each other)."""
    out, x = {}, 0.0
    for width, members in cols:
        y = 0.0
        for n in members:
            w, h = dims[n]
            x0 = round(x + (width - w) / 2, 4)
            out[n] = (x0, round(y, 4), round(x0 + w, 4), round(y + h, 4))
            y += h + SLOT_W
        x += width + SLOT_W
    return out


def board_geometry(brd: pcbnew.BOARD):
    """Straight outline segments and part boxes of a loaded board, relative to its outline's top-left corner."""
    x0, y0, _w, _h = board_edge_bounds(brd)
    segs = []
    for d in brd.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        sx, sy = pcbnew.ToMM(d.GetStart().x) - x0, pcbnew.ToMM(d.GetStart().y) - y0
        ex, ey = pcbnew.ToMM(d.GetEnd().x) - x0, pcbnew.ToMM(d.GetEnd().y) - y0
        if abs(sy - ey) < 0.05:
            segs.append((True, sy, min(sx, ex), max(sx, ex)))
        elif abs(sx - ex) < 0.05:
            segs.append((False, sx, min(sy, ey), max(sy, ey)))
    boxes = [(bx0 - x0, by0 - y0, bx1 - x0, by1 - y0) for bx0, by0, bx1, by1 in part_boxes(brd)]
    return segs, boxes


def flip_geometry(g, dims):
    """Board geometry (segments, part boxes) turned 180 deg inside its w x h outline box."""
    w, h = dims
    segs = [(hz, (h if hz else w) - c, (w if hz else h) - b, (w if hz else h) - a) for hz, c, a, b in g[0]]
    boxes = [(w - x1, h - y1, w - x0, h - y0) for x0, y0, x1, y1 in g[1]]
    return segs, boxes


def tab_plan(rects, geo) -> tuple[list, list[str]]:
    """Tabs for a board arrangement: (horizontal, centre, edge a, edge b, board a, board b) for every facing pair
    of straight edges with part-free tab positions, and the boards left loose."""
    boxes = [(bx0 + r[0], by0 + r[1], bx1 + r[0], by1 + r[1])
             for n, r in rects.items() for bx0, by0, bx1, by1 in geo[n][1]]

    def segs(n, horizontal, coord):
        r = rects[n]
        off_c, off_s = (r[1], r[0]) if horizontal else (r[0], r[1])
        return [(a + off_s, b + off_s) for h, c, a, b in geo[n][0] if h == horizontal and abs(c + off_c - coord) < 0.08]

    parent = {n: n for n in rects}

    def root(n):
        while parent[n] != n:
            n = parent[n]
        return n

    tabs = []
    for a, (ax0, ay0, ax1, ay1) in rects.items():
        for b, (bx0, by0, bx1, by1) in rects.items():
            if a == b:
                continue
            if 0.0 < bx0 - ax1 <= 6.0 and min(ay1, by1) - max(ay0, by0) > TAB_H:     # b right of a
                horizontal, ea, eb, lo, hi = False, ax1, bx0, max(ay0, by0), min(ay1, by1)
            elif 0.0 < by0 - ay1 <= 6.0 and min(ax1, bx1) - max(ax0, bx0) > TAB_H:   # b below a
                horizontal, ea, eb, lo, hi = True, ay1, by0, max(ax0, bx0), min(ax1, bx1)
            else:
                continue
            spans = [(max(a1, a2, lo) + TAB_H / 2 + 0.5, min(b1, b2, hi) - TAB_H / 2 - 0.5)
                     for a1, b1 in segs(a, horizontal, ea) for a2, b2 in segs(b, horizontal, eb)]
            spans = sorted(((s0, s1) for s0, s1 in spans if s1 >= s0), key=lambda s: s[0] - s[1])
            placed = []
            for s0, s1 in spans:
                for c in pick_tabs(boxes, horizontal, (ea, eb), s0, s1, 2 if s1 - s0 > 20.0 else 1):
                    if len(placed) < 2 and all(abs(c - q) > TAB_H + 2.0 for q in placed):
                        tabs.append((horizontal, c, ea, eb, a, b))
                        placed.append(c)
            if placed:
                parent[root(a)] = root(b)
    first = next(iter(rects))
    return tabs, sorted(n for n in rects if root(n) != root(first))


def rotate_board_deg(brd: pcbnew.BOARD, deg: float) -> None:
    center = pcbnew.VECTOR2I_MM(0, 0)
    angle = pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T)
    for fp in brd.GetFootprints():
        fp.Rotate(center, angle)
    for trk in brd.GetTracks():
        trk.Rotate(center, angle)
    for zone in brd.Zones():
        zone.Rotate(center, angle)
    for drw in brd.GetDrawings():
        drw.Rotate(center, angle)


def board_edge_bounds(brd: pcbnew.BOARD) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for d in brd.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and isinstance(d, pcbnew.PCB_SHAPE):
            xs.extend((round(pcbnew.ToMM(d.GetStart().x), 4), round(pcbnew.ToMM(d.GetEnd().x), 4)))
            ys.extend((round(pcbnew.ToMM(d.GetStart().y), 4), round(pcbnew.ToMM(d.GetEnd().y), 4)))
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    return x0, y0, x1 - x0, y1 - y0


def box_distance(box: tuple[float, float, float, float], x: float, y: float) -> float:
    x0, y0, x1, y1 = box
    dx = max(x0 - x, x - x1, 0.0)
    dy = max(y0 - y, y - y1, 0.0)
    return (dx * dx + dy * dy) ** 0.5


def part_boxes(pcb: pcbnew.BOARD, ignore_refs: set[str] | None = None) -> list[tuple[float, float, float, float]]:
    """SMT footprint courtyard extents, falling back to pads plus 0.3 mm body overhang."""
    out = []
    ignore_refs = ignore_refs or set()
    for fp in pcb.GetFootprints():
        if fp.GetReference() in ignore_refs or fp.GetReference().startswith(("MB", "TOOLING", "FID_")) or fp.GetReference() == "MOUSE_BITES":
            continue
        fp.BuildCourtyardCaches()
        bbs = []
        for side in (0, 1):
            courtyard = fp.GetCachedCourtyard(side)
            if courtyard.OutlineCount():
                bbs.append(courtyard.BBox())
        if not bbs:
            pads = list(fp.Pads())
            if not pads:
                continue
            bbs = [p.GetBoundingBox() for p in pads]
            out.append((min(pcbnew.ToMM(b.GetLeft()) for b in bbs) - 0.3,
                        min(pcbnew.ToMM(b.GetTop()) for b in bbs) - 0.3,
                        max(pcbnew.ToMM(b.GetRight()) for b in bbs) + 0.3,
                        max(pcbnew.ToMM(b.GetBottom()) for b in bbs) + 0.3))
        else:
            out.append((min(pcbnew.ToMM(b.GetLeft()) for b in bbs),
                        min(pcbnew.ToMM(b.GetTop()) for b in bbs),
                        max(pcbnew.ToMM(b.GetRight()) for b in bbs),
                        max(pcbnew.ToMM(b.GetBottom()) for b in bbs)))
    return out


def copper_boxes(pcb: pcbnew.BOARD) -> list[tuple[float, float, float, float]]:
    """Axis-aligned bounds of non-zone copper. Zone copper is cleared by rule areas and refilling."""
    boxes = []
    for fp in pcb.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            b = pad.GetBoundingBox()
            boxes.append((pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                          pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())))
    for item in pcb.GetTracks():
        b = item.GetBoundingBox()
        boxes.append((pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                      pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())))
    return boxes


def clear_of_parts(boxes, x: float, c: float, hw: float, margin: float = 1.3) -> bool:
    """True when no part box comes within margin of the tab mouth on vertical edge x."""
    best = 1e9
    for bx0, by0, bx1, by1 in boxes:
        mx0 = mx1 = x
        my0, my1 = c - hw, c + hw
        dx = max(bx0 - mx1, mx0 - bx1, 0.0)
        dy = max(by0 - my1, my0 - by1, 0.0)
        best = min(best, (dx * dx + dy * dy) ** 0.5)
    return best >= margin


def clear_of_copper(boxes, holes: list[tuple[float, float]]) -> bool:
    """Hole edge to non-zone copper at least 0.3 mm (centre distance >= radius + 0.3)."""
    need = HOLE_DIA / 2 + 0.3
    return all(box_distance(b, x, y) >= need for x, y in holes for b in boxes)


def clear_of_part_courtyards(boxes, holes: list[tuple[float, float]]) -> bool:
    """Hole edge to footprint courtyard at least 1.0 mm."""
    need = HOLE_DIA / 2 + 1.0
    return all(box_distance(b, x, y) >= need for x, y in holes for b in boxes)


def pick_tab_centres(parts, copper, edges_x: tuple[float, ...], lo: float, hi: float) -> list[float]:
    """Roughly symmetric part-free vertical tab centres, two below 60 mm of edge and three above."""
    length = hi - lo
    count = 2 if length < 60.0 else 3
    hw = TAB_H / 2
    a, b = lo + hw + 0.5, hi - hw - 0.5
    if b < a:
        return []
    step = 0.25
    cands = [round(a + i * step, 4) for i in range(int((b - a) / step) + 1)]
    ok = []
    for c in cands:
        holes = [(x, c + d) for x in edges_x for d in HOLE_Y_OFFS]
        if clear_of_part_courtyards(parts, holes) and clear_of_copper(copper, holes):
            ok.append(c)
    if not ok:
        return []
    fractions = {1: (0.5,), 2: (0.25, 0.75), 3: (0.2, 0.5, 0.8)}[count]
    picks = []
    for frac in fractions:
        target = lo + frac * length
        choices = [c for c in ok if all(abs(c - q) >= TAB_H + 0.5 for q in picks)]
        if not choices:
            break
        picks.append(min(choices, key=lambda c: (abs(c - target), c)))
    if len(picks) < count and count > 1:
        fallback = [c for c in ok if all(abs(c - q) >= TAB_H + 0.5 for q in picks)]
        if len(picks) == 0 and fallback:
            picks = [round(min(fallback, key=lambda c: abs(c - (lo + length / 2))), 4)]
    return sorted(picks)


def edge_segments_vertical(pcb: pcbnew.BOARD, x: float, lo: float, hi: float) -> list:
    out = []
    for d in pcb.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        sx, sy = pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetStart().y)
        ex, ey = pcbnew.ToMM(d.GetEnd().x), pcbnew.ToMM(d.GetEnd().y)
        if abs(sx - x) < 0.08 and abs(ex - x) < 0.08:
            a, b = sorted((sy, ey))
            if b > lo - 0.2 and a < hi + 0.2:
                out.append((d, round(a, 4), round(b, 4)))
    return out


def vertical_edge_ranges(pcb: pcbnew.BOARD, x: float) -> list[tuple[float, float]]:
    return sorted((a, b) for _d, a, b in edge_segments_vertical(pcb, x, -1e6, 1e6))


def cut_vertical_edge(pcb: pcbnew.BOARD, x: float, centre: float, hw: float) -> bool:
    """Open a mouth in a vertical edge, tolerating outlines split into collinear segments."""
    segs = edge_segments_vertical(pcb, x, centre - hw - 0.3, centre + hw + 0.3)
    intervals = sorted((a, b) for _d, a, b in segs)
    need0, need1 = centre - hw - 0.3, centre + hw + 0.3
    pos = need0
    for a, b in intervals:
        if a > pos + 0.05:
            return False
        pos = max(pos, b)
    if pos < need1 - 0.05:
        return False
    mouth0, mouth1 = centre - hw, centre + hw
    for d, a, b in segs:
        if b < mouth0 - 0.02 or a > mouth1 + 0.02:
            continue
        pcb.Delete(d)
        if a < mouth0:
            add_edge_line(pcb, x, a, x, min(b, mouth0))
        if b > mouth1:
            add_edge_line(pcb, x, max(a, mouth1), x, b)
    return True


def add_tab_keepout_vertical(pcb: pcbnew.BOARD, x: float, c: float) -> None:
    zone = pcbnew.ZONE(pcb)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowTracks(False)
    zone.SetDoNotAllowVias(False)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    zone.SetDoNotAllowZoneFills(True)
    layer_set = pcbnew.LSET()
    for layer in pcb.GetEnabledLayers().CuStack():
        layer_set.AddLayer(layer)
    zone.SetLayerSet(layer_set)
    outline = zone.Outline()
    outline.NewOutline()
    half_y = TAB_H / 2 + 0.25
    half_x = 0.85
    for px, py in ((x - half_x, c - half_y), (x + half_x, c - half_y),
                   (x + half_x, c + half_y), (x - half_x, c + half_y)):
        outline.Append(pcbnew.FromMM(px), pcbnew.FromMM(py))
    pcb.Add(zone)


def bridge_vertical(pcb: pcbnew.BOARD, c: float, xa: float, xb: float,
                    mb: list[tuple[float, float]], hole_edges: tuple[float, ...]) -> None:
    hw = TAB_H / 2
    if not (cut_vertical_edge(pcb, xa, c, hw) and cut_vertical_edge(pcb, xb, c, hw)):
        raise RuntimeError(f"vertical tab at y={c:.2f} does not land on both edges ({xa:.2f}, {xb:.2f})")
    add_edge_line(pcb, xa, c - hw, xb, c - hw)
    add_edge_line(pcb, xa, c + hw, xb, c + hw)
    for x in hole_edges:
        for d in HOLE_Y_OFFS:
            mb.append((x, c + d))
        add_tab_keepout_vertical(pcb, x, c)


def clear_of_parts_h(boxes, y: float, c: float, hw: float, margin: float = 1.3) -> bool:
    best = 1e9
    for bx0, by0, bx1, by1 in boxes:
        mx0, mx1 = c - hw, c + hw
        my0 = my1 = y
        dx = max(bx0 - mx1, mx0 - bx1, 0.0)
        dy = max(by0 - my1, my0 - by1, 0.0)
        best = min(best, (dx * dx + dy * dy) ** 0.5)
    return best >= margin


def pick_tab_centres_h(parts, copper, edges_y: tuple[float, ...], lo: float, hi: float) -> list[float]:
    length = hi - lo
    count = 2 if length < 60.0 else 3
    hw = TAB_H / 2
    a, b = lo + hw + 0.5, hi - hw - 0.5
    if b < a:
        return []
    step = 0.25
    cands = [round(a + i * step, 4) for i in range(int((b - a) / step) + 1)]
    ok = []
    for c in cands:
        holes = [(c + d, y) for y in edges_y for d in HOLE_Y_OFFS]
        if clear_of_part_courtyards(parts, holes) and clear_of_copper(copper, holes):
            ok.append(c)
    if not ok:
        return []
    fractions = {1: (0.5,), 2: (0.25, 0.75), 3: (0.2, 0.5, 0.8)}[count]
    picks = []
    for frac in fractions:
        target = lo + frac * length
        choices = [c for c in ok if all(abs(c - q) >= TAB_H + 0.5 for q in picks)]
        if not choices:
            break
        picks.append(min(choices, key=lambda c: (abs(c - target), c)))
    return sorted(picks)


def edge_segments_horizontal(pcb: pcbnew.BOARD, y: float, lo: float, hi: float) -> list:
    out = []
    for d in pcb.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        sx, sy = pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetStart().y)
        ex, ey = pcbnew.ToMM(d.GetEnd().x), pcbnew.ToMM(d.GetEnd().y)
        if abs(sy - y) < 0.08 and abs(ey - y) < 0.08:
            a, b = sorted((sx, ex))
            if b > lo - 0.2 and a < hi + 0.2:
                out.append((d, round(a, 4), round(b, 4)))
    return out


def horizontal_edge_ranges(pcb: pcbnew.BOARD, y: float) -> list[tuple[float, float]]:
    return sorted((a, b) for _d, a, b in edge_segments_horizontal(pcb, y, -1e6, 1e6))


def cut_horizontal_edge(pcb: pcbnew.BOARD, y: float, centre: float, hw: float) -> bool:
    """Open a mouth in a horizontal edge, tolerating outlines split into collinear segments."""
    segs = edge_segments_horizontal(pcb, y, centre - hw - 0.3, centre + hw + 0.3)
    intervals = sorted((a, b) for _d, a, b in segs)
    need0, need1 = centre - hw - 0.3, centre + hw + 0.3
    pos = need0
    for a, b in intervals:
        if a > pos + 0.05:
            return False
        pos = max(pos, b)
    if pos < need1 - 0.05:
        return False
    mouth0, mouth1 = centre - hw, centre + hw
    for d, a, b in segs:
        if b < mouth0 - 0.02 or a > mouth1 + 0.02:
            continue
        pcb.Delete(d)
        if a < mouth0:
            add_edge_line(pcb, a, y, min(b, mouth0), y)
        if b > mouth1:
            add_edge_line(pcb, max(a, mouth1), y, b, y)
    return True


def add_tab_keepout_horizontal(pcb: pcbnew.BOARD, y: float, c: float) -> None:
    zone = pcbnew.ZONE(pcb)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowTracks(False)
    zone.SetDoNotAllowVias(False)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    zone.SetDoNotAllowZoneFills(True)
    layer_set = pcbnew.LSET()
    for layer in pcb.GetEnabledLayers().CuStack():
        layer_set.AddLayer(layer)
    zone.SetLayerSet(layer_set)
    outline = zone.Outline()
    outline.NewOutline()
    half_x = TAB_H / 2 + 0.25
    half_y = 0.85
    for px, py in ((c - half_x, y - half_y), (c + half_x, y - half_y),
                   (c + half_x, y + half_y), (c - half_x, y + half_y)):
        outline.Append(pcbnew.FromMM(px), pcbnew.FromMM(py))
    pcb.Add(zone)


def bridge_horizontal(pcb: pcbnew.BOARD, c: float, ya: float, yb: float,
                      mb: list[tuple[float, float]], hole_edges: tuple[float, ...]) -> None:
    hw = TAB_H / 2
    if not (cut_horizontal_edge(pcb, ya, c, hw) and cut_horizontal_edge(pcb, yb, c, hw)):
        raise RuntimeError(f"horizontal tab at x={c:.2f} does not land on both edges ({ya:.2f}, {yb:.2f})")
    add_edge_line(pcb, c - hw, ya, c - hw, yb)
    add_edge_line(pcb, c + hw, ya, c + hw, yb)
    for y in hole_edges:
        for d in HOLE_Y_OFFS:
            mb.append((c + d, y))
        add_tab_keepout_horizontal(pcb, y, c)


def add_rail_rect(pcb: pcbnew.BOARD, x0: float, y0: float, x1: float, y1: float) -> None:
    add_edge_line(pcb, x0, y0, x1, y0)
    add_edge_line(pcb, x1, y0, x1, y1)
    add_edge_line(pcb, x1, y1, x0, y1)
    add_edge_line(pcb, x0, y1, x0, y0)


def add_npth(pcb: pcbnew.BOARD, ref: str, x: float, y: float, dia: float) -> None:
    fp = pcbnew.FOOTPRINT(pcb)
    fp.SetReference(ref)
    fp.SetValue("DNP")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetDNP(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    pad = pcbnew.PAD(fp)
    pad.SetNumber("1")
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad.SetSize(pcbnew.VECTOR2I_MM(dia, dia))
    pad.SetDrillSize(pcbnew.VECTOR2I_MM(dia, dia))
    pad.SetLayerSet(pad.UnplatedHoleMask())
    fp.Add(pad)
    fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))
    pcb.Add(fp)


def add_fiducial(pcb: pcbnew.BOARD, ref: str, x: float, y: float, bottom: bool) -> None:
    fp = pcbnew.FOOTPRINT(pcb)
    fp.SetReference(ref)
    fp.SetValue("FIDUCIAL")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetDNP(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    pad = pcbnew.PAD(fp)
    pad.SetNumber("1")
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    pad.SetSize(pcbnew.VECTOR2I_MM(1.0, 1.0))
    pad.SetLocalSolderMaskMargin(pcbnew.FromMM(0.5))
    layers = pcbnew.LSET()
    layers.AddLayer(pcbnew.B_Cu if bottom else pcbnew.F_Cu)
    layers.AddLayer(pcbnew.B_Mask if bottom else pcbnew.F_Mask)
    pad.SetLayerSet(layers)
    fp.Add(pad)
    fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))
    pcb.Add(fp)


def assembled_sides(pcb: pcbnew.BOARD, board_checks: dict[str, list]) -> set[bool]:
    sides = set()
    for bname, checks in board_checks.items():
        for c in checks:
            if c.assembly != "jlc":
                continue
            fp = pcb.FindFootprintByReference(offset_ref(bname, c.ref))
            if fp is not None:
                sides.add(fp.IsFlipped())
    return sides or {False}


def strip_hand_fit_courtyards(pcb: pcbnew.BOARD, refs: set[str]) -> None:
    """Remove courtyard-only graphics from post-separation hand-fit parts in the panel copy."""
    for fp in pcb.GetFootprints():
        if fp.GetReference() not in refs:
            continue
        for item in list(fp.GraphicalItems()):
            if item.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                fp.Remove(item)
        fp.BuildCourtyardCaches()


def add_closed_frame_contour(pcb: pcbnew.BOARD, left_outer: float, left_inner: float,
                             right_inner: float, right_outer: float, top_outer: float,
                             top_inner: float, bottom_inner: float, bottom_outer: float,
                             endcap: float = 0.0) -> None:
    """Closed rectangular 5 mm frame, optionally with small end extensions on the crossbars."""
    if endcap:
        pts = [
            (left_outer - endcap, top_outer), (right_outer + endcap, top_outer),
            (right_outer + endcap, top_inner), (right_outer, top_inner),
            (right_outer, bottom_inner), (right_outer + endcap, bottom_inner),
            (right_outer + endcap, bottom_outer), (left_outer - endcap, bottom_outer),
            (left_outer - endcap, bottom_inner), (left_outer, bottom_inner),
            (left_outer, top_inner), (left_outer - endcap, top_inner),
        ]
        for i, (x0, y0) in enumerate(pts):
            x1, y1 = pts[(i + 1) % len(pts)]
            add_edge_line(pcb, x0, y0, x1, y1)
    else:
        add_edge_line(pcb, left_outer, top_outer, right_outer, top_outer)
        add_edge_line(pcb, right_outer, top_outer, right_outer, bottom_outer)
        add_edge_line(pcb, right_outer, bottom_outer, left_outer, bottom_outer)
        add_edge_line(pcb, left_outer, bottom_outer, left_outer, top_outer)
    add_edge_line(pcb, left_inner, top_inner, right_inner, top_inner)
    add_edge_line(pcb, right_inner, top_inner, right_inner, bottom_inner)
    add_edge_line(pcb, right_inner, bottom_inner, left_inner, bottom_inner)
    add_edge_line(pcb, left_inner, bottom_inner, left_inner, top_inner)


def add_panel_features(pcb: pcbnew.BOARD, x0: float, y0: float, x1: float, y1: float,
                       bottom_smt: bool) -> None:
    """Three non-symmetric fiducials per assembled side and four 2 mm tooling holes."""
    h = y1 - y0
    positions = [
        (x0 + 3.85, y0 + 0.22 * h),
        (x0 + 3.85, y0 + 0.78 * h),
        (x1 - 3.85, y0 + 0.50 * h),
    ]
    for side in sorted({False, bottom_smt}):
        suffix = "B" if side else "F"
        for i, (x, y) in enumerate(positions, 1):
            add_fiducial(pcb, f"FID_{suffix}{i}", x, y, side)
    for i, (x, y) in enumerate((
        (x0 + RAIL_W / 2, y0 + 5.0), (x1 - RAIL_W / 2, y0 + 5.0),
        (x0 + RAIL_W / 2, y1 - 5.0), (x1 - RAIL_W / 2, y1 - 5.0),
    ), 1):
        add_npth(pcb, f"TOOLING{i}", x, y, 2.0)



def fit_circle(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Algebraic circle fit for the faceted round dome outline."""
    import numpy as np
    a = np.array([[x, y, 1.0] for x, y in points])
    b = np.array([-(x * x + y * y) for x, y in points])
    d, e, f = np.linalg.lstsq(a, b, rcond=None)[0]
    cx, cy = -d / 2, -e / 2
    return float(cx), float(cy), float(math.sqrt((d * d + e * e) / 4 - f))


def clip_segment_outside_band(x0, y0, x1, y1, lo, hi):
    """Pieces of a line segment outside the horizontal band [lo, hi], plus band-boundary intersections."""
    ts = [0.0, 1.0]
    if abs(y1 - y0) > 1e-9:
        for yy in (lo, hi):
            t = (yy - y0) / (y1 - y0)
            if 0.0 < t < 1.0:
                ts.append(t)
    ts = sorted({round(t, 9) for t in ts})
    pieces, crossings = [], []
    for a, b in itertools.pairwise(ts):
        tm = (a + b) / 2
        ym = y0 + (y1 - y0) * tm
        if ym < lo - 1e-7 or ym > hi + 1e-7:
            pieces.append((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a,
                           x0 + (x1 - x0) * b, y0 + (y1 - y0) * b))
    if abs(y1 - y0) > 1e-9:
        for yy in (lo, hi):
            t = (yy - y0) / (y1 - y0)
            if 0.0 <= t <= 1.0:
                crossings.append((yy, x0 + (x1 - x0) * t))
    return pieces, crossings


def bridge_round_side_tabs(panel: pcbnew.BOARD, cx: float, cy: float, radius: float,
                           bbox: tuple[float, float, float, float], left_edge_x: float,
                           right_edge_x: float, power_edge_x: float,
                           mb: list[tuple[float, float]], parts, copper, left_row: bool = True) -> list[tuple[float, float]]:
    """Two opposite 5 mm tabs on the round dome: straight five-hole chords, side edges ending on the outline."""
    x0, y0, x1, y1 = bbox
    hw = TAB_H / 2
    band0, band1 = cy - hw, cy + hw
    ymax = 2 * HOLE_PITCH
    inset = radius - math.sqrt(radius * radius - ymax * ymax)
    left_chord = cx - radius + inset
    right_chord = cx + radius - inset
    flat_chords = {}
    for d in panel.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        sx, sy = pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetStart().y)
        ex, ey = pcbnew.ToMM(d.GetEnd().x), pcbnew.ToMM(d.GetEnd().y)
        if abs(sx - ex) < 0.02 and abs(abs(sy - ey) - TAB_H) < 0.25:
            mx, my = sx, (sy + ey) / 2
            if x0 - 0.2 <= mx <= x1 + 0.2 and abs(my - cy) < 0.3:
                flat_chords["left" if mx < cx else "right"] = sx
    left_chord = flat_chords.get("left", left_chord)
    right_chord = flat_chords.get("right", right_chord)
    holes = []
    for x in (left_chord, right_chord):
        holes += [(x, cy + d) for d in HOLE_Y_OFFS]
    holes_left_neighbour = [(power_edge_x, cy + d) for d in HOLE_Y_OFFS] if left_row else []
    holes_right_neighbour = [(right_edge_x, cy + d) for d in HOLE_Y_OFFS]
    all_holes = holes + holes_left_neighbour + holes_right_neighbour
    copper_min = min(box_distance(b, x, y) - HOLE_DIA / 2 for x, y in all_holes for b in copper)
    court_worst = min((box_distance(b, x, y) - HOLE_DIA / 2, x, y, b) for x, y in all_holes for b in parts)
    court_min = court_worst[0]
    if copper_min < 0.3 or court_min < 1.0:
        raise RuntimeError(f"dome chord tabs violate clearance: copper {copper_min:.3f} mm, courtyard {court_min:.3f} mm "
                           f"at hole ({court_worst[1]:.2f},{court_worst[2]:.2f}) box {court_worst[3]}")

    crossings = {"left": {}, "right": {}}
    for d in list(panel.GetDrawings()):
        if d.GetLayer() != pcbnew.Edge_Cuts or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        sx, sy = pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetStart().y)
        ex, ey = pcbnew.ToMM(d.GetEnd().x), pcbnew.ToMM(d.GetEnd().y)
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        if not (x0 - 0.2 <= mx <= x1 + 0.2 and y0 - 0.2 <= my <= y1 + 0.2):
            continue
        if not (mx < cx - 4.0 or mx > cx + 4.0):
            continue
        if max(sy, ey) < band0 - 0.02 or min(sy, ey) > band1 + 0.02:
            continue
        side = "left" if mx < cx else "right"
        if abs(sx - ex) < 0.02 and abs(abs(sy - ey) - TAB_H) < 0.25 and abs((sy + ey) / 2 - cy) < 0.3:
            crossings[side][round(band0, 4)] = sx
            crossings[side][round(band1, 4)] = sx
            panel.Delete(d)
            continue
        pieces, cross = clip_segment_outside_band(sx, sy, ex, ey, band0, band1)
        for yy, xx in cross:
            crossings[side][round(yy, 4)] = xx
        panel.Delete(d)
        for ax, ay, bx, by in pieces:
            add_edge_line(panel, ax, ay, bx, by)

    def side_x(side, yy):
        got = crossings[side].get(round(yy, 4))
        if got is not None:
            return got
        return cx + (1 if side == "right" else -1) * math.sqrt(radius * radius - (yy - cy) ** 2)

    if not (cut_vertical_edge(panel, power_edge_x, cy, hw) and cut_vertical_edge(panel, right_edge_x, cy, hw)):
        raise RuntimeError("dome tab mouths do not land on the power-board/right-rail straight edges")
    points = []
    for side, chord, other in (("left", left_chord, power_edge_x), ("right", right_chord, right_edge_x)):
        for yy in (band0, band1):
            sx = side_x(side, yy)
            add_edge_line(panel, sx, yy, other, yy)
        for d in HOLE_Y_OFFS:
            mb.append((chord, cy + d))
        add_tab_keepout_vertical(panel, chord, cy)
        points.append((chord, cy))
    neighbour_rows = ([power_edge_x] if left_row else []) + [right_edge_x]
    for x in neighbour_rows:
        for d in HOLE_Y_OFFS:
            mb.append((x, cy + d))
        add_tab_keepout_vertical(panel, x, cy)
    return points


def build_panel(
    variant: str,
    boards: tuple[str, ...],
    root: Path,
    board_checks: dict[str, list],
) -> list[str]:
    boards = tuple(b for b in boards if b not in SEPARATE_BOARDS)
    panel_dir = root / "panel"
    shutil.rmtree(panel_dir, ignore_errors=True)
    panel_dir.mkdir(parents=True)

    # Fixed closed-frame arrangement (dome_legacy is released alone but never panelled).
    # Coordinates are the target outline top-left corners in panel mm. Columns: crown | main/power | probe/dome.
    positions = PANEL_POSITIONS
    loaded: dict[str, tuple[pcbnew.BOARD, float, float, float, float]] = {}
    for bname in boards:
        brd = pcbnew.LoadBoard(str(REPO / "hardware/layout" / variant / bname / f"{bname}.kicad_pcb"))
        if bname == "dome":
            rotate_board_deg(brd, 90.0)   # moves edge capacitors off the left/right tab chords
        loaded[bname] = (brd, *board_edge_bounds(brd))
        if bname not in positions:
            raise RuntimeError(f"no fixed closed-frame panel position for {bname}")
    layout = {n: (positions[n][0], positions[n][1], False) for n in boards}

    base_name = boards[0]
    base_path = REPO / "hardware/layout" / variant / base_name / f"{base_name}.kicad_pcb"
    for suffix in (".kicad_pro", ".kicad_dru"):
        shutil.copy(base_path.with_suffix(suffix), panel_dir / f"panel{suffix}")
    panel = loaded[base_name][0]
    # boards with finer per-board rules (dome: 0.45 mm vias, 0.15 mm power neck-downs) set the panel minimum
    settings = panel.GetDesignSettings()
    settings.m_ViasMinSize = min(b[0].GetDesignSettings().m_ViasMinSize for b in loaded.values())
    power_min = re.compile(r"(\(rule power_track_width\n  \(constraint track_width \(min )([\d.]+)mm")
    widths = [float(m.group(2)) for b in boards
              for m in [power_min.search((REPO / "hardware/layout" / variant / b / f"{b}.kicad_dru").read_text())] if m]
    if widths:
        dru = panel_dir / "panel.kicad_dru"
        dru.write_text(power_min.sub(lambda m: f"{m.group(1)}{min(widths)}mm", dru.read_text()))

    placements: list[tuple[str, float, float, float, float, float, float]] = []
    combined_parts: list[dict] = []
    for bname in boards:
        src, bx0, by0, bw, bh = loaded[bname]
        target_x0, target_y0, _rot = layout[bname]
        dx, dy = round(target_x0 - bx0, 4), round(target_y0 - by0, 4)
        vec = pcbnew.VECTOR2I_MM(dx, dy)
        if bname == base_name:   # the panel is the first board's own PCB: move its items in place
            for item in [*src.GetFootprints(), *src.GetTracks(), *src.Zones(), *src.GetDrawings()]:
                item.Move(vec)
        else:
            net_prefix = f"{bname.upper()}_"
            net_map = {"": panel.FindNet("")}
            for net_name in src.GetNetInfo().NetsByName():
                sname = str(net_name)
                if not sname:
                    continue
                pname = f"{net_prefix}{sname}"
                if not panel.FindNet(pname):
                    panel.Add(pcbnew.NETINFO_ITEM(panel, pname))
                net_map[sname] = panel.FindNet(pname)
            for fp in list(src.GetFootprints()):
                src.Remove(fp)
                fp.SetReference(offset_ref(bname, fp.GetReference()))
                for pad in fp.Pads():
                    if net_map.get(pad.GetNetname()):
                        pad.SetNet(net_map[pad.GetNetname()])
                fp.Move(vec)
                panel.Add(fp)
            for item in list(src.GetTracks()) + list(src.Zones()):
                src.Remove(item)
                if net_map.get(item.GetNetname()):
                    item.SetNet(net_map[item.GetNetname()])
                item.Move(vec)
                panel.Add(item)
            for drw in list(src.GetDrawings()):
                src.Remove(drw)
                drw.Move(vec)
                panel.Add(drw)
        placements.append((bname, dx, dy, target_x0, target_y0, bw, bh))
        for p in json.loads((REPO / "hardware/build" / variant / bname / "parts.json").read_text()):
            cp = dict(p)
            cp["ref"] = offset_ref(bname, p["ref"])
            combined_parts.append(cp)

    # Fit the faceted round dome outline after its panel translation.
    dome_bbox = (positions["dome"][0], positions["dome"][1],
                 positions["dome"][0] + loaded["dome"][3], positions["dome"][1] + loaded["dome"][4])
    dome_pts = []
    for d in panel.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and isinstance(d, pcbnew.PCB_SHAPE) and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            sx, sy = pcbnew.ToMM(d.GetStart().x), pcbnew.ToMM(d.GetStart().y)
            ex, ey = pcbnew.ToMM(d.GetEnd().x), pcbnew.ToMM(d.GetEnd().y)
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            if dome_bbox[0] - 0.2 <= mx <= dome_bbox[2] + 0.2 and dome_bbox[1] - 0.2 <= my <= dome_bbox[3] + 0.2:
                dome_pts += [(sx, sy), (ex, ey)]
    dome_cx, dome_cy, dome_r = fit_circle(dome_pts)

    mb_coords: list[tuple[float, float]] = []

    # Closed 5 mm frame. Inner opening is x 7..118.6 / y 7..82.5, with exact 2 mm slots.
    left_inner, right_inner = 5.0, 119.0
    top_inner, bottom_inner = 5.0, 92.5
    left_outer, right_outer = 0.0, 124.0
    top_outer, bottom_outer = 0.0, 97.5
    add_closed_frame_contour(panel, left_outer, left_inner, right_inner, right_outer,
                             top_outer, top_inner, bottom_inner, bottom_outer)

    hand_refs = {p["ref"] for p in combined_parts if p.get("assembly") == "hand"}
    parts_for_tabs = part_boxes(panel, hand_refs)
    copper_for_tabs = copper_boxes(panel)
    tab_counts = {n: 0 for n in boards}
    tab_sides = {n: set() for n in boards}
    tab_points = {n: [] for n in boards}

    def spread_valid(candidates, lo, hi, limit):
        if not candidates:
            return []
        count = min(limit, 2 if hi - lo < 60.0 else 3)
        fractions = {1: (0.5,), 2: (0.25, 0.75), 3: (0.2, 0.5, 0.8)}[count]
        picks = []
        for frac in fractions:
            target = lo + frac * (hi - lo)
            choices = [c for c in candidates if all(abs(c - q) >= TAB_H + 0.5 for q in picks)]
            if choices:
                picks.append(min(choices, key=lambda c: (abs(c - target), c)))
        if not picks:
            picks = [min(candidates, key=lambda c: abs(c - (lo + hi) / 2))]
        return sorted(picks)

    def ranges_cover(ranges, need0, need1):
        pos = need0
        for a, b in sorted(ranges):
            if b < pos - 0.05:
                continue
            if a > pos + 0.05:
                return False
            pos = max(pos, b)
            if pos >= need1 - 0.05:
                return True
        return pos >= need1 - 0.05

    def valid_vertical(edge_x, other_x, lo, hi, holes_on_both):
        edges = (edge_x, other_x) if holes_on_both else (edge_x,)
        hw = TAB_H / 2
        cands = [round(lo + hw + 0.3 + i * 0.25, 4) for i in range(int((hi - lo - 2 * hw - 0.6) / 0.25) + 1)]
        out = []
        ranges = vertical_edge_ranges(panel, edge_x)
        for c in cands:
            if not ranges_cover(ranges, c - hw - 0.25, c + hw + 0.25):
                continue
            holes = [(x, c + d) for x in edges for d in HOLE_Y_OFFS]
            if clear_of_part_courtyards(parts_for_tabs, holes) and clear_of_copper(copper_for_tabs, holes):
                out.append(c)
        return out

    def valid_horizontal(edge_y, other_y, lo, hi, holes_on_both):
        edges = (edge_y, other_y) if holes_on_both else (edge_y,)
        hw = TAB_H / 2
        cands = [round(lo + hw + 0.3 + i * 0.25, 4) for i in range(int((hi - lo - 2 * hw - 0.6) / 0.25) + 1)]
        out = []
        ranges = horizontal_edge_ranges(panel, edge_y)
        for c in cands:
            if not ranges_cover(ranges, c - hw - 0.25, c + hw + 0.25):
                continue
            holes = [(c + d, y) for y in edges for d in HOLE_Y_OFFS]
            if clear_of_part_courtyards(parts_for_tabs, holes) and clear_of_copper(copper_for_tabs, holes):
                out.append(c)
        return out

    def vertical_tabs(bname, edge_x, other_x, lo, hi, side, holes_on_both=False, limit=2, other_board=None, other_side=None):
        edges = (edge_x, other_x) if holes_on_both else (edge_x,)
        centres = spread_valid(valid_vertical(edge_x, other_x, lo, hi, holes_on_both), lo, hi, limit)
        for tc in centres[:limit]:
            bridge_vertical(panel, tc, edge_x, other_x, mb_coords, edges)
            tab_counts[bname] += 1
            tab_sides[bname].add(side)
            tab_points[bname].append((edge_x, tc))
            if other_board:
                tab_counts[other_board] += 1
                tab_sides[other_board].add(other_side)
                tab_points[other_board].append((other_x, tc))
        return len(centres[:limit])

    def horizontal_tabs(bname, edge_y, other_y, lo, hi, side, holes_on_both=False, limit=2, other_board=None, other_side=None):
        edges = (edge_y, other_y) if holes_on_both else (edge_y,)
        centres = spread_valid(valid_horizontal(edge_y, other_y, lo, hi, holes_on_both), lo, hi, limit)
        for tc in centres[:limit]:
            bridge_horizontal(panel, tc, edge_y, other_y, mb_coords, edges)
            tab_counts[bname] += 1
            tab_sides[bname].add(side)
            tab_points[bname].append((tc, edge_y))
            if other_board:
                tab_counts[other_board] += 1
                tab_sides[other_board].add(other_side)
                tab_points[other_board].append((tc, other_y))
        return len(centres[:limit])

    # Rectangular-board support lattice.
    horizontal_tabs("crown", 7.0, top_inner, 7.0, 67.0, "top", limit=2)
    vertical_tabs("crown", 7.0, left_inner, 14.0, 29.0, "left", limit=1)
    vertical_tabs("crown", 7.0, left_inner, 45.0, 60.0, "left", limit=1)
    vertical_tabs("crown", 67.0, 69.0, 34.5, 45.0, "right", holes_on_both=True, limit=1,
                  other_board="probe", other_side="left")
    vertical_tabs("crown", 67.0, 69.0, 45.0, 60.0, "right", holes_on_both=True, limit=1,
                  other_board="probe", other_side="left")

    horizontal_tabs("main", 7.0, top_inner, 85.0, 117.0, "top", limit=2)
    vertical_tabs("main", 117.0, right_inner, 7.0, 59.0, "right", limit=1)
    horizontal_tabs("probe", 90.5, bottom_inner, 69.0, 83.0, "bottom", limit=2)
    horizontal_tabs("power", 90.5, bottom_inner, 24.2, 52.7, "bottom", limit=1)

    # Circular dome: two opposite outline-following tabs, left to power and right to the rail.
    dome_points = bridge_round_side_tabs(panel, dome_cx, dome_cy, dome_r, dome_bbox,
                                         7.0, 24.2, left_inner, mb_coords,
                                         parts_for_tabs, copper_for_tabs, left_row=False)
    tab_counts["dome"] += 2
    tab_sides["dome"].update(("left", "right"))
    tab_points["dome"].extend(dome_points)
    tab_counts["power"] += 1
    tab_sides["power"].add("left")
    tab_points["power"].append((24.2, dome_cy))


    under_supported = sorted(n for n in boards if tab_counts[n] < 2)
    if under_supported:
        print(f"WARNING: boards with fewer than two compliant mouse-bite tabs: {under_supported} ({tab_counts})")

    strip_hand_fit_courtyards(panel, hand_refs)
    panel_checks = jp.check_board(panel, combined_parts)
    add_mouse_bite_holes(panel, mb_coords)
    add_panel_features(panel, left_outer, top_outer, right_outer, bottom_outer,
                       True in assembled_sides(panel, board_checks))
    pcbnew.ZONE_FILLER(panel).Fill(panel.Zones())

    support = {}
    for bname in boards:
        bx0, by0 = positions[bname]
        bw, bh = loaded[bname][3], loaded[bname][4]
        samples = []
        for drawing in panel.GetDrawings():
            if drawing.GetLayer() != pcbnew.Edge_Cuts or not isinstance(drawing, pcbnew.PCB_SHAPE):
                continue
            sx, sy = pcbnew.ToMM(drawing.GetStart().x), pcbnew.ToMM(drawing.GetStart().y)
            ex, ey = pcbnew.ToMM(drawing.GetEnd().x), pcbnew.ToMM(drawing.GetEnd().y)
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            if not (bx0 - 0.2 <= mx <= bx0 + bw + 0.2 and by0 - 0.2 <= my <= by0 + bh + 0.2):
                continue
            length = ((ex - sx) ** 2 + (ey - sy) ** 2) ** 0.5
            steps = max(1, int(length / 0.25) + 1)
            samples += [(sx + (ex - sx) * i / steps, sy + (ey - sy) * i / steps) for i in range(steps + 1)]
        if not samples:
            samples = [(x, y) for x in (bx0, bx0 + bw / 2, bx0 + bw) for y in (by0, by0 + bh / 2, by0 + bh)]
        pts = tab_points[bname]
        if pts:
            farthest = max((min(((x-tx)**2+(y-ty)**2)**0.5 for tx,ty in pts), x, y) for x,y in samples)
            cx = sum(x for x,_ in pts)/len(pts); cy = sum(y for _,y in pts)/len(pts)
            bcx,bcy = bx0+bw/2, by0+bh/2
            support[bname]={"tabs":tab_counts[bname],"sides":sorted(tab_sides[bname]),
                "max_point_to_tab_mm":round(farthest[0],3),"farthest_point":[round(farthest[1],3),round(farthest[2],3)],
                "tab_centroid":[round(cx,3),round(cy,3)],"centroid_offset_mm":round(((cx-bcx)**2+(cy-bcy)**2)**0.5,3)}
        else:
            support[bname]={"tabs":0,"sides":[],"max_point_to_tab_mm":None,"centroid_offset_mm":None}
    (panel_dir / "panel_support.json").write_text(json.dumps(support, indent=2))

    # Keep all panel silkscreen text >= board minimum height (0.60 mm) and clear of pads/edges/overlaps after renumbering.
    min_silk_h = settings.m_MinSilkTextHeight
    for drw in panel.GetDrawings():
        if (
            isinstance(drw, pcbnew.PCB_TEXT)
            and drw.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)
            and drw.GetTextHeight() < min_silk_h
        ):
            drw.SetTextSize(pcbnew.VECTOR2I(min_silk_h, min_silk_h))

    panel_pcb_path = panel_dir / "panel.kicad_pcb"
    drc_report = panel_dir / "drc.json"
    pcbnew.SaveBoard(str(panel_pcb_path), panel)
    for shrink_first in (True, False):
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all",
                        "--output", str(drc_report), str(panel_pcb_path)], capture_output=True, check=False)
        clashing = {
            item["description"].split("Reference field of ")[1].split()[0]
            for v in json.loads(drc_report.read_text())["violations"]
            if v["type"] in ("silk_overlap", "silk_over_copper", "silk_edge_clearance")
            for item in v["items"] if item["description"].startswith("Reference field of ")
        }
        if not clashing:
            break
        for ref_name in clashing:
            fp = panel.FindFootprintByReference(ref_name)
            if fp is None:
                continue
            ref_txt = fp.Reference()
            if shrink_first and ref_txt.GetTextHeight() > min_silk_h:
                ref_txt.SetTextSize(pcbnew.VECTOR2I(min_silk_h, min_silk_h))
            else:
                ref_txt.SetVisible(False)
        pcbnew.SaveBoard(str(panel_pcb_path), panel)

    build_panel_dir = REPO / "hardware/build" / variant / "panel"
    build_panel_dir.mkdir(parents=True, exist_ok=True)
    (build_panel_dir / "parts.json").write_text(json.dumps(combined_parts, indent=2))

    run("kicad-cli", "pcb", "drc", "--format", "json", "--output", str(drc_report), str(panel_pcb_path))
    drc = json.loads(drc_report.read_text())
    errors = [v for v in drc["violations"] if v["severity"] == "error"]
    unrouted = drc["unconnected_items"]
    problems = (
        [f"panel: {len(errors)} DRC errors: {[e['description'] for e in errors[:5]]}"] * bool(errors)
        + [f"panel: {len(unrouted)} unrouted"] * bool(unrouted)
    )
    if problems:
        return problems

    copper = [pcbnew.LayerName(layer) for layer in panel.GetEnabledLayers().CuStack()]
    layers = copper + ["F.Mask", "B.Mask", "F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "Edge.Cuts"]
    # ODB++, Gerbers + drills + IPC-D-356, generic BOM / CPL (same set as every board)
    fab_outputs.export_fab(panel_pcb_path, combined_parts, panel_dir, "panel", layers)

    renders_dir = panel_dir / "renders"
    renders_dir.mkdir(exist_ok=True)
    run("kicad-cli", "pcb", "export", "svg", "--output", str(renders_dir / "top.svg"),
        "--layers", "F.Cu,F.Mask,F.SilkS,Edge.Cuts", "--exclude-drawing-sheet", "--fit-page-to-board", str(panel_pcb_path))
    run("kicad-cli", "pcb", "export", "svg", "--output", str(renders_dir / "bottom.svg"),
        "--layers", "B.Cu,B.Mask,B.SilkS,Edge.Cuts", "--mirror", "--exclude-drawing-sheet", "--fit-page-to-board", str(panel_pcb_path))

    by_ref = {p["ref"]: p for p in combined_parts}
    bom_rows = jp.jlc_bom_rows(by_ref.values())
    with open(panel_dir / "panel_bom_jlc.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writerows(bom_rows)

    cpl_rows = []
    check_rows = []
    unplaced = [f"panel: {c.ref} ({c.lcsc}) has no JLCPCB placement fit: {'; '.join(c.problems) or 'no fit'}"
                for c in panel_checks if c.assembly == "jlc" and c.placement is None]
    for c in panel_checks:
        if c.assembly != "jlc" or c.placement is None:
            continue
        pref = c.ref
        fp = panel.FindFootprintByReference(pref)
        layer = "Bottom" if fp.IsFlipped() else "Top"
        kicad_rot = round(fp.GetOrientationDegrees()) % 360
        cpl_rows.append([pref, f"{c.placement.x:.3f}mm", f"{c.placement.y:.3f}mm", layer, c.placement.rotation])
        check_rows.append([
            pref, c.lcsc, by_ref[pref]["mpn"], c.jlc_footprint, layer,
            kicad_rot, c.placement.rotation, c.stock, c.library, "lands pin for pin",
        ])

    with open(panel_dir / "panel_cpl_jlc.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl_rows)

    with open(panel_dir / "panel_assembly_check.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "LCSC", "Manufacturer part", "JLCPCB footprint", "Layer",
                    "KiCad rotation", "JLCPCB rotation", "Stock", "Library", "Result"])
        w.writerows(check_rows)

    with open(panel_dir / "panel_hand_fit.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Manufacturer part", "Notes"])
        for p in sorted(by_ref.values(), key=lambda item: item["ref"]):
            if p["assembly"] == "hand":
                w.writerow([p["ref"], p["value"], p["mpn"], p["source"]])

    pbb = panel.GetBoardEdgesBoundingBox()
    pw_mm = pcbnew.ToMM(pbb.GetWidth())
    ph_mm = pcbnew.ToMM(pbb.GetHeight())
    print(f"panel ({'+'.join(boards)}): released {pw_mm:.1f}x{ph_mm:.1f}mm breakaway mouse-bite panel "
          f"(0 DRC errors, {len(bom_rows)} consolidated BOM lines, {len(cpl_rows)} SMT placements)")
    return unplaced
