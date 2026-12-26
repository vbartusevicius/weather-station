"""JLCPCB closed-frame mouse-bite panel geometry and assembly-preservation checks."""

import csv
import json
import math
import sys
from pathlib import Path

import pcbnew
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "hardware/scripts"))
import panelize
import release

PANEL_BOARDS = tuple(b for b in release.BOARDS if b not in panelize.SEPARATE_BOARDS)
PANEL = REPO / "hardware/releases" / release.RELEASE / "panel" / "panel.kicad_pcb"


def mm(v):
    return pcbnew.ToMM(v)


def panel():
    return pcbnew.LoadBoard(str(PANEL))


def mouse_holes(pcb):
    out = []
    for fp in pcb.GetFootprints():
        if fp.GetReference() != "MOUSE_BITES":
            continue
        for pad in fp.Pads():
            out.append((mm(pad.GetPosition().x), mm(pad.GetPosition().y), mm(pad.GetDrillSize().x)))
    return out


def rows(holes):
    parent = list(range(len(holes)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for i, (x1, y1, _) in enumerate(holes):
        for j in range(i):
            x2, y2, _ = holes[j]
            dx, dy = abs(x1 - x2), abs(y1 - y2)
            if (dx < 0.03 and abs(dy - panelize.HOLE_PITCH) < 0.08) or (dy < 0.03 and abs(dx - panelize.HOLE_PITCH) < 0.08):
                ri, rj = root(i), root(j)
                if ri != rj:
                    parent[rj] = ri
    groups = {}
    for i, hole in enumerate(holes):
        groups.setdefault(root(i), []).append(hole)
    return list(groups.values())


def test_mouse_bite_rows_are_compliant():
    holes = mouse_holes(panel())
    assert holes
    assert all(abs(h[2] - 0.6) < 0.01 for h in holes)
    for row in rows(holes):
        assert len(row) >= 5, row
        xs, ys = [h[0] for h in row], [h[1] for h in row]
        horizontal = max(xs) - min(xs) >= max(ys) - min(ys)
        vals = sorted(xs if horizontal else ys)
        gaps = [vals[i + 1] - vals[i] - 0.6 for i in range(len(vals) - 1)]
        assert min(gaps) >= 0.348, (row, gaps)
        assert vals[-1] - vals[0] + 1.2 >= panelize.TAB_H - 1e-6


def test_closed_frame_fiducials_tooling_and_outline():
    pcb = panel()
    edges = []
    for d in pcb.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and isinstance(d, pcbnew.PCB_SHAPE):
            edges.append(tuple(mm(v) for v in (d.GetStart().x, d.GetStart().y, d.GetEnd().x, d.GetEnd().y)))
    xs = [v for e in edges for v in (e[0], e[2])]
    ys = [v for e in edges for v in (e[1], e[3])]
    assert max(xs) - min(xs) >= 70 and max(ys) - min(ys) >= 70
    # Exact settled frame: 5 mm rails/crossbars around the x 7..117 / y 7..90.5 board opening.
    for x in (5.0, 119.0):
        assert any(abs(sx - x) < 0.06 and abs(ex - x) < 0.06 for sx, sy, ex, ey in edges), x
    for y in (5.0, 92.5):
        assert any(abs(sy - y) < 0.06 and abs(ey - y) < 0.06 for sx, sy, ex, ey in edges), y
    fid = [fp for fp in pcb.GetFootprints() if fp.GetReference().startswith("FID_")]
    with open(PANEL.parent / "panel_cpl_jlc.csv") as f:
        bottom_smt = any(r["Layer"] == "Bottom" for r in csv.DictReader(f))
    assert sum(not f.GetReference().startswith("FID_B") for f in fid) == 3
    assert sum(f.GetReference().startswith("FID_B") for f in fid) == (3 if bottom_smt else 0)
    assert len(fid) == 3 + (3 if bottom_smt else 0)
    tools = [fp for fp in pcb.GetFootprints() if fp.GetReference().startswith("TOOLING")]
    assert len(tools) == 4
    assert all(abs(mm(list(fp.Pads())[0].GetDrillSize().x) - 2.0) < 0.01 for fp in tools)
    for fp in fid + tools:
        assert fp.IsExcludedFromBOM() and fp.IsExcludedFromPosFiles()


def test_holes_clear_copper_and_component_courtyards():
    pcb = panel()
    holes = mouse_holes(pcb)
    hand_refs = {panelize.offset_ref(b, p["ref"]) for b in PANEL_BOARDS for p in release.parts(b) if p.get("assembly") == "hand"}
    copper, courtyards = [], []
    for fp in pcb.GetFootprints():
        if fp.GetReference() in ("MOUSE_BITES",) or fp.GetReference().startswith(("TOOLING", "FID_")):
            continue
        fp.BuildCourtyardCaches()
        boxes = []
        for side in (0, 1):
            cy = fp.GetCachedCourtyard(side)
            if cy.OutlineCount():
                boxes.append(cy.BBox())
        pads = list(fp.Pads())
        if boxes:
            sel = boxes
            pad_margin = 0.0
        elif pads:
            sel = [p.GetBoundingBox() for p in pads]
            pad_margin = 0.3
        else:
            continue
        if fp.GetReference() not in hand_refs:
            courtyards.append((min(mm(b.GetLeft()) for b in sel) - pad_margin, min(mm(b.GetTop()) for b in sel) - pad_margin,
                               max(mm(b.GetRight()) for b in sel) + pad_margin, max(mm(b.GetBottom()) for b in sel) + pad_margin))
        for pad in pads:
            if pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                b = pad.GetBoundingBox()
                copper.append((mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())))
    for item in pcb.GetTracks():
        b = item.GetBoundingBox()
        copper.append((mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())))

    def dist(box, x, y):
        return math.hypot(max(box[0] - x, x - box[2], 0.0), max(box[1] - y, y - box[3], 0.0))

    for x, y, drill in holes:
        assert all(dist(b, x, y) - drill / 2 >= 0.3 - 1e-6 for b in copper), (x, y)
        assert all(dist(b, x, y) - drill / 2 >= 1.0 - 1e-6 for b in courtyards), (x, y)


def test_support_distances_and_two_sides_except_documented_power_limit():
    support = json.loads((PANEL.parent / "panel_support.json").read_text())
    assert set(support) == set(PANEL_BOARDS)
    for bname in PANEL_BOARDS:
        assert support[bname]["tabs"] >= 1
        if bname != "power":
            assert support[bname]["tabs"] >= 2, support[bname]
            assert len(support[bname]["sides"]) >= 2, support[bname]
        assert support[bname]["max_point_to_tab_mm"] <= 46.0, support[bname]
        assert support[bname]["centroid_offset_mm"] <= 30.0, support[bname]
    if len(support["power"]["sides"]) < 2:
        pytest.xfail("power board has compliant positions only on its left edge; best bottom-edge courtyard clearance is 0.54 mm")


def test_panel_cpl_is_sum_of_board_cpls_and_pad_nets_match():
    expected_refs = []
    board_cpl = {}
    for bname in PANEL_BOARDS:
        path = REPO / "hardware/releases" / release.RELEASE / bname / f"{bname}_cpl_jlc.csv"
        with open(path) as f:
            board_cpl[bname] = list(csv.DictReader(f))
        expected_refs += [panelize.offset_ref(bname, r["Designator"]) for r in board_cpl[bname]]
    with open(PANEL.parent / "panel_cpl_jlc.csv") as f:
        got = list(csv.DictReader(f))
    assert sorted(r["Designator"] for r in got) == sorted(expected_refs)
    by_ref = {r["Designator"]: r for r in got}
    for bname, rows_ in board_cpl.items():
        for row in rows_:
            g = by_ref[panelize.offset_ref(bname, row["Designator"])]
            if bname == "dome":
                # The dome copy is physically rotated -90 degrees in KiCad coordinates;
                # bottom-side CPL angles mirror in the opposite direction.
                shift = 90 if row["Layer"] == "Top" else -90
                expected_rotation = str((int(row["Rotation"]) + shift) % 360)
            else:
                expected_rotation = row["Rotation"]
            assert g["Layer"] == row["Layer"] and g["Rotation"] == expected_rotation

    pcb = panel()
    for index, bname in enumerate(PANEL_BOARDS):
        src = pcbnew.LoadBoard(str(REPO / "hardware/layout" / release.VARIANT / bname / f"{bname}.kicad_pcb"))
        prefix = "" if index == 0 else f"{bname.upper()}_"
        for sfp in src.GetFootprints():
            pfp = pcb.FindFootprintByReference(panelize.offset_ref(bname, sfp.GetReference()))
            assert pfp is not None, (bname, sfp.GetReference())
            spads = {p.GetNumber(): p for p in sfp.Pads()}
            ppads = {p.GetNumber(): p for p in pfp.Pads()}
            assert set(spads) == set(ppads)
            for number, spad in spads.items():
                net = spad.GetNetname()
                assert ppads[number].GetNetname() == (prefix + net if net else "")
