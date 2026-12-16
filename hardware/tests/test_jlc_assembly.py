"""JLCPCB assembly: every part lands pin-for-pin on JLCPCB's EasyEDA footprint."""

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew
import pytest
from board_variant import BOARDS, VARIANT, build_path, layout_path

REPO = Path(__file__).resolve().parents[2]
RELEASE = REPO / "hardware/releases" / VARIANT
sys.path.insert(0, str(REPO / "hardware/scripts"))
import jlc_parts as jp


@pytest.fixture(scope="module", params=BOARDS)
def board_checks(request):
    board = request.param
    pcb = pcbnew.LoadBoard(str(layout_path(board)))
    parts = json.loads(build_path(board, "parts.json").read_text())
    return parts, jp.check_board(pcb, parts)


def test_every_part_is_checked_and_lands_pin_for_pin(board_checks):
    parts, checks = board_checks
    assert {c.ref for c in checks} == {p["ref"] for p in parts if p["assembly"] != "none"}   # none = copper-only pads
    assert not [f"{c.ref} {c.lcsc}: {p}" for c in checks for p in c.problems]


@pytest.mark.parametrize("board", (*BOARDS, "panel"))
def test_jlc_bom_has_one_row_per_lcsc(board):
    bom_path = RELEASE / board / f"{board}_bom_jlc.csv"
    rows = list(csv.DictReader(bom_path.open()))
    lcscs = [r["LCSC Part #"].strip() for r in rows]
    assert len(lcscs) == len(set(lcscs)), f"{board}_bom_jlc.csv has duplicate LCSC rows"


@pytest.mark.parametrize("board,ref,expected_rot", [
    ("main", "D5", 180),        # SS14 Bottom, KiCad=0 -> JLC Bottom flips across Y-axis (180)
    ("main", "U5", 0),          # LSM6DS3TR-C Bottom, KiCad=180 -> JLC=0
    ("crown", "U10", 0),        # XC6206 SOT-23-3_BR Bottom, KiCad=0 -> JLC=0
    ("crown", "D9", 0),         # BAV99 SOT-23-3_BR Bottom, KiCad=0 -> JLC=0
    ("crown", "U7", 180),       # 74HC4052 SOIC-16_BL Bottom, KiCad=0 -> JLC=180
    ("rain_ring", "J1", 240),   # BM02B-SRSS-TB Bottom, KiCad=-60 (300) -> JLC=240
])
def test_bottom_layer_jlc_cpl_rotations_use_y_axis_mirror(board, ref, expected_rot):
    cpl_path = RELEASE / board / f"{board}_cpl_jlc.csv"
    rows = {r["Designator"]: r for r in csv.DictReader(cpl_path.open())}
    assert rows[ref]["Layer"] == "Bottom"
    assert int(float(rows[ref]["Rotation"])) % 360 == expected_rot


def test_panel_has_zero_silkscreen_or_text_height_warnings():
    pcb = RELEASE / "panel/panel.kicad_pcb"
    with tempfile.NamedTemporaryFile(suffix=".json") as tf:
        subprocess.run(
            ["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", tf.name, str(pcb)],
            capture_output=True, text=True, check=False,
        )
        drc = json.loads(Path(tf.name).read_text())
    bad = [
        f"{v['type']}: {v.get('description', '')}"
        for v in drc.get("violations", [])
        if v["type"] in ("silk_overlap", "silk_over_copper", "silk_edge_clearance", "text_height")
    ]
    assert not bad, f"panel silkscreen DRC warnings: {bad}"
