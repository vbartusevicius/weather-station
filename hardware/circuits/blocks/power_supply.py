"""Power stages on the `power` board (28.5 x 21.5 mm):
  1. `tps54360`: TI TPS54360DDAR 4.5-60 V, 3.5 A asynchronous buck (datasheet SLVSBB4G section 8.2) producing the
     +5V rail (17.5 W continuous capacity: feeds both electronics <= 0.8 A peak AND the +5V -> +12V_HEAT boost <= 2.05 A).
     f_sw = 610 kHz (RT = 150k Basic, 110 kHz above the AS3935 500 kHz band); catch diode SS36 (60 V, 3 A);
     UVLO 330k / 47k (start ~9.2 V, stop ~8.1 V); L1 = 10 uH FXL0630-100-M (4.5 A Irms, 5.5 A Isat, 68 mOhm max,
     molded shielded, -55..+125 C); COUT = 2x 47 uF 10 V (~40 uF eff); compensation 6k8 / 33 nF / 47 pF (PM >= 50 deg
     from light load up to 2.5 A); FB 27k / 5k1 -> 5.04 V.
  2. `mt3608_boost`: AeroSemi MT3608 1.2 MHz, 4 A internal-switch step-up converter (SOT-23-6, -40..+85 C) boosting
     +5V -> +12.07 V (FB 130k / 6k8 on VREF = 0.6 V, pre-fuse sense) through unified L2 = 10 uH FXL0630-100-M,
     unified D2 = SS36 (60 V, 3 A), 2x 22 uF 25 V output bank, and F1 = JK-mSMD075-33 (0.75 A hold / 1.5 A trip, 33 V
     PTC polyfuse) -> +12V_HEAT. Delivers up to 0.75 A (9.0 W continuous, 18x V1 load and 2x future V2.1 face de-icers),
     holds a rock-solid 12.07 V even on a 12.0 V roof supply, switches at fixed 1.2 MHz (clear of AS3935 500 kHz), and
     isolates +12V_HEAT cable shorts via F1 so +5V electronics stay up."""

from builtins import NC

from common import block, part, src
from skidl import Net

R0805 = "Resistor_SMD:R_0805_2012Metric"   # 0805: hand soldering
C0805 = "Capacitor_SMD:C_0805_2012Metric"   # 0805: hand soldering
C1206 = "Capacitor_SMD:C_1206_3216Metric"
POWERPAD8 = "Package_SO:TI_SO-PowerPAD-8_ThermalVias"
FP_SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"
D_SMA = "Diode_SMD:D_SMA"
L_FXL0630 = "Inductor_SMD:L_Changjiang_FXL0630"
FUSE1812 = "Fuse:Fuse_1812_4532Metric"

# per-rail values: inductor (value, mpn, lcsc, mfr, note), output cap, compensation zero cap, FB divider (top, bottom)
RAILS = {
    5.0: {"l": ("10uH", "FXL0630-100-M", "C167223", "Changjiang Microelectronics",
                "Isat 5.5 A, Irms 4.5 A, 68 mOhm max molded shielded, -55..+125 C (unified L1/L2)"),
          "cout": "47u 10V", "c5": ("33n 50V", "f_z = 742 Hz"), "fb": ("27k", "5k1")},
}


def res(value, source, ref):
    return part("Device", "R", value, R0805, src(source=source), ref=ref)


def cap(value, source, ref, footprint=C0805):
    return part("Device", "C", value, footprint, src(source=source), ref=ref)


def tps54360(name, vin, vout, gnd, u, l, d, c, r, volts=5.0):
    """One TPS54360 buck at `volts` (5.0). `c` = 9 capacitor refs, `r` = 6 resistor refs (stable layout)."""
    block(f"buck_{name}")
    cfg = RAILS[volts]
    tag = name.upper()
    sw, bst, en, fb, rt, comp, cc = (Net(f"{tag}_{n}") for n in ("SW", "BST", "EN", "FB", "RT", "COMP", "CC"))
    ic = part("Regulator_Switching", "TPS54360DDA", "TPS54360DDAR", POWERPAD8,
              src(mpn="TPS54360DDAR", mfr="Texas Instruments", lcsc="C44377",
                  source=f"TPS54360 4.5-60 V input, 3.5 A buck converter ({name} {volts:g} V rail, 610 kHz)"),
              ref=u)
    for pin, net in (("1", bst), ("2", vin), ("3", en), ("4", rt), ("5", fb), ("6", comp), ("7", gnd),
                     ("8", sw), ("9", gnd)):
        ic[pin] += net
    l_val, l_mpn, l_lcsc, l_mfr, l_note = cfg["l"]
    ind = part("Device", "L", l_val, L_FXL0630,
               src(mpn=l_mpn, mfr=l_mfr, lcsc=l_lcsc,
                   source=f"{l_val} molded shielded power inductor, {l_note} (7.3 x 6.8 x 3.0 mm)"),
               ref=l)
    ind[1] += sw
    ind[2] += vout
    diode = part("Device", "D_Schottky", "SS36", D_SMA,
                 src(mpn="SS36", mfr="MDD", lcsc="C16015",
                     source="TPS54360 catch diode (60 V, 3 A Schottky, SW -> GND)"),
                 ref=d)
    diode["K"] += sw
    diode["A"] += gnd
    c5_val, c5_note = cfg["c5"]
    caps = (("2u2 100V", vin, gnd, "TPS54360 input capacitor 1 (100 V X7R, >= 3 uF effective with C2)", C1206),
            ("2u2 100V", vin, gnd, "TPS54360 input capacitor 2", C1206),
            ("100n 100V", vin, gnd, "TPS54360 input high-frequency decoupling (at VIN/GND pins)", C0805),
            ("100n 50V", bst, sw, "TPS54360 bootstrap capacitor (datasheet 0.1 uF)", C0805),
            (cfg["cout"], vout, gnd, "TPS54360 output capacitor 1", C1206),
            (cfg["cout"], vout, gnd, "TPS54360 output capacitor 2", C1206),
            ("100n 50V", vout, gnd, "TPS54360 output high-frequency decoupling", C0805),
            (c5_val, cc, gnd, f"TPS54360 compensation zero capacitor C5 ({c5_note})", C0805),
            ("47p C0G 50V", comp, gnd, "TPS54360 compensation pole capacitor C8 (Basic)", C0805))
    for ref, (val, a, b, source, fp) in zip(c, caps):
        x = cap(val, f"{source} [{name}]", ref, fp)
        x[1] += a
        x[2] += b
    fb_top, fb_bot = cfg["fb"]
    ress = (("330k", vin, en, "TPS54360 EN UVLO top (330k Extended/47k Basic -> ~9.2 V start, OFF at 8.1 V)"),
            ("47k", en, gnd, "TPS54360 EN UVLO bottom"),
            (fb_top, vout, fb, f"TPS54360 FB top: VOUT = 0.8 * (1 + {fb_top} / {fb_bot}) = {volts:.2f} V"),
            (fb_bot, fb, gnd, "TPS54360 FB bottom"),
            ("150k", rt, gnd, "TPS54360 RT: ~610 kHz switching frequency (Basic, clear of 500 kHz AS3935)"),
            ("6k8", comp, cc, "TPS54360 compensation resistor R4 (Basic, f_co ~ 17-20 kHz)"))
    for ref, (val, a, b, source) in zip(r, ress):
        x = res(val, f"{source} [{name}]", ref)
        x[1] += a
        x[2] += b


def mt3608_boost(name, vin, vout, gnd, u, l, d, f, c, r):
    """MT3608 1.2 MHz +5V -> +12.07 V boost converter (0.75 A / 9.0 W continuous) with PTC short-circuit isolation.
    `c` = 5 capacitor refs [C_in_bulk, C_in_hf, C_out1, C_out2, C_out_post_ptc], `r` = 2 FB divider refs [R_top, R_bot]."""
    block(f"boost_{name}")
    tag = name.upper()
    sw = Net(f"{tag}_SW")
    fb = Net(f"{tag}_FB")
    vboost = Net("+12V_BOOST")
    ic = part("Regulator_Switching", "MT3608", "MT3608", FP_SOT23_6,
              src(mpn="MT3608", mfr="XI'AN Aerosemi Tech", lcsc="C84817",
                  source="1.2 MHz 4 A-switch step-up converter (+5V -> +12.07 V, -40..+85 C, 0.75 A / 9 W continuous)"),
              ref=u)
    ic["1"] += sw
    ic["2"] += gnd
    ic["3"] += fb
    ic["4"] += vin   # EN tied to +5V: starts automatically once U1 +5V buck clears UVLO
    ic["5"] += vin
    ic["6"] += NC

    l_val, l_mpn, l_lcsc, l_mfr, l_note = RAILS[5.0]["l"]
    ind = part("Device", "L", l_val, L_FXL0630,
               src(mpn=l_mpn, mfr=l_mfr, lcsc=l_lcsc,
                   source=f"{l_val} molded shielded boost inductor, {l_note} (unified with L1)"),
               ref=l)
    ind[1] += vin
    ind[2] += sw

    diode = part("Device", "D_Schottky", "SS36", D_SMA,
                 src(mpn="SS36", mfr="MDD", lcsc="C16015",
                     source="MT3608 boost rectifier diode (60 V, 3 A Schottky, SW -> +12V_BOOST, unified with D1)"),
                 ref=d)
    diode["A"] += sw
    diode["K"] += vboost

    ptc = part("Device", "Polyfuse", "0.75A", FUSE1812,
               src(mpn="JK-mSMD075-33", mfr="Jinrui", lcsc="C369169",
                   source="0.75 A hold / 1.5 A trip 33 V resettable PTC on +12V_HEAT (-40..+85 C): isolates cable shorts from +5V"),
               ref=f)
    ptc[1] += vboost
    ptc[2] += vout

    caps = (("47u 10V", vin, gnd, "MT3608 +5V input bulk capacitor (unified with U1 COUT)", C1206),
            ("100n 50V", vin, gnd, "MT3608 +5V input high-frequency decoupling (at IN/GND pins)", C0805),
            ("22u 25V", vboost, gnd, "MT3608 +12V_BOOST output capacitor 1 (25 V X7R)", C1206),
            ("22u 25V", vboost, gnd, "MT3608 +12V_BOOST output capacitor 2 (25 V X7R)", C1206),
            ("100n 50V", vout, gnd, "MT3608 +12V_HEAT post-PTC high-frequency output decoupling", C0805))
    for ref, (val, a, b, source, fp) in zip(c, caps):
        x = cap(val, f"{source} [{name}]", ref, fp)
        x[1] += a
        x[2] += b

    # Feedback senses +12V_BOOST (pre-PTC) so output stays regulated at 12.07 V even if F1 trips on an external cable short.
    ress = (("130k", vboost, fb, "MT3608 FB top: VOUT = 0.6 * (1 + 130k / 6.8k) = 12.07 V (Basic)"),
            ("6k8", fb, gnd, "MT3608 FB bottom (Basic, unified with U1 R6)"))
    for ref, (val, a, b, source) in zip(r, ress):
        x = res(val, f"{source} [{name}]", ref)
        x[1] += a
        x[2] += b
