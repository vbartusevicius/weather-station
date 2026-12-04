"""V1 0.8 mm white-soldermask FR-4 annular acoustic rain roof ring (OD 87.2 mm / ID 27.2 mm, 2-layer, B.Cu traces only).

Carries four Ø 27 mm soft PZT-5A/5H piezo rain discs (Same Sky CEB-27D44, bonded dry to the underside at E/N/W/S)
wired in parallel via an open C-arc pair on B.Cu (leaving the SW quadrant over the AS3935 MA5532-AE lightning antenna
100% copper-free and brass-free) to a single 2-pin JST-SH header J1 plugging into crown J6 (PIEZO_NE).
Zero copper on F.Cu (smooth white outdoor rain face); zero through-holes so the rain roof stays waterproof.
"""

from common import block, part, power, power_flag, src
from skidl import Net

FP_JST2 = "gateway_fp:JST_BM02B-SRSS-TB"
FP_PZ_PADS = "gateway_fp:Piezo_Wire_Pads_2P"


def build():
    gnd = power("GND")
    piezo_in = Net("PIEZO_IN")
    power_flag(gnd)

    block("int_crown")
    j1 = part("gateway", "BM02B_SRSS", "CROWN_PIEZO", FP_JST2,
              src(mpn="BM02B-SRSS-TB(LF)(SN)", mfr="JST", lcsc="C160388",
                  source="2-pin JST-SH vertical SMD header on B.Cu of rain_ring -> 45 mm twisted cable -> crown J6"),
              ref="J1")
    j1[1] += piezo_in
    j1[2] += gnd

    block("rain_piezos")
    for idx, axis in enumerate(("E", "N", "W", "S"), start=1):
        tp = part("Connector", "Conn_01x02_Pin", f"CEB-27D44_{axis}", FP_PZ_PADS,
                  src(board_only=True,
                      source=f"SMD wire-solder pads on B.Cu for {axis} Same Sky CEB-27D44 piezo disc (1=ceramic +, 2=brass GND)"),
                  ref=f"TP{idx}")
        tp[1] += piezo_in
        tp[2] += gnd


NET_CLASSES = {
    "SELV-RAIN": ["GND", "PIEZO_IN", "Net-*"],
    "RAIN-Power": [],
}
