"""12-32 V DC roof input protection and VIN_ADC supply monitor.
The two supply rails (+5V electronics, +12V_HEAT probe heater / transducer drive) come from the separate `power` board
(60 V TPS54360 buck to +5V, MT3608 boost from +5V to +12V_HEAT) over main J5; no 12-32 V conductor leaves the base bay. Every part on VIN is rated >= 60 V (TVS clamp 58.1 V).
RIBBON-BLADE v5: the reflector de-icing heater MOSFET driver (Q1 AO3400A + D3 flyback + gate resistors) is deleted."""

from common import block, part, power_flag, src
from skidl import Net

R0805 = "Resistor_SMD:R_0805_2012Metric"   # 0805: hand soldering
C0805 = "Capacitor_SMD:C_0805_2012Metric"   # 0805: hand soldering
C1206 = "Capacitor_SMD:C_1206_3216Metric"
D_SMA = "Diode_SMD:D_SMA"
FUSE2920 = "Fuse:Fuse_2920_7451Metric"
TERM_KF250_4P = "gateway_fp:TerminalBlock_Kefa_KF250-3.5-4P"


def res(value, fields=None, footprint=R0805, ref=None):
    return part("Device", "R", value, footprint, fields, ref=ref)


def cap(value, fields=None, footprint=C0805, ref=None):
    return part("Device", "C", value, footprint, fields, ref=ref)


def build(gnd):
    """Build the 12-32 V + RS-485 terminal J1 with input protection and the VIN_ADC divider."""
    vin_raw = Net("VIN_RAW")
    vin_fused = Net("VIN_FUSED")
    vin_prot = Net("VIN_PROT")
    rs485_a = Net("RS485_A")
    rs485_b = Net("RS485_B")
    v5 = Net("+5V")
    heat5 = Net("+12V_HEAT")
    vin_adc = Net("VIN_ADC")
    for n in (vin_raw, vin_fused, vin_prot, v5, heat5):
        power_flag(n)

    # --- 4-pole push-in terminal J1 (1=VIN+ Red, 2=GND Black, 3=RS485_A+ White, 4=RS485_B- Yellow) ---
    block("power_in")
    j1 = part("Connector", "Screw_Terminal_01x04", "12-32V + RS485", TERM_KF250_4P,
              src(mpn="KF250-3.5-4P-1", mfr="Cixi Kefa Elec", lcsc="C475156",
                  source="4-pole 3.5 mm push-in spring terminal (1:VIN+ Red, 2:GND Black, 3:RS485_A+ White, 4:RS485_B- Yellow)"),
              ref="J1")
    j1[1] += vin_raw
    j1[2] += gnd
    j1[3] += rs485_a
    j1[4] += rs485_b

    f1 = part("Device", "Polyfuse", "1.1A", FUSE2920,
              src(mpn="2920L110/60MR", mfr="Littelfuse", lcsc="C315903",
                  source="1.1 A hold / 60 V resettable PTC fuse (rated above the 58 V TVS clamp)"),
              ref="F1")
    f1[1] += vin_raw
    f1[2] += vin_fused

    # SMAJ36A: 36 V stand-off (> 32 V max input), 40 V min breakdown, 58.1 V clamp < 60 V TPS54360 rating
    d_tvs = part("Device", "D_Zener", "SMAJ36A", D_SMA,
                 src(mpn="SMAJ36A", mfr="MDD", lcsc="C113967",
                     source="36 V unidirectional TVS surge suppressor on roof DC input (58.1 V clamp)"),
                 ref="D1")
    d_tvs["K"] += vin_prot
    d_tvs["A"] += gnd

    d_rev = part("Device", "D_Schottky", "SS36", D_SMA,
                 src(mpn="SS36", mfr="MDD", lcsc="C16015",
                     source="Reverse-polarity protection Schottky diode (60 V, 3 A)"),
                 ref="D2")
    d_rev["A"] += vin_fused
    d_rev["K"] += vin_prot

    # 100 V X7R MLCC input reservoir: rated above the 58 V TVS clamp (a 50 V part would be over-stressed in a surge)
    c_bulk = part("Device", "C", "2u2 100V", C1206,
                  src(source="100 V X7R ceramic input reservoir on VIN_PROT (-55..+125 C, no electrolyte dry-out)"),
                  ref="C1")
    c_bulk[1] += vin_prot
    c_bulk[2] += gnd

    # --- VIN_ADC 12-32 V Supply Voltage Monitor (100k / 10k -> 11:1 ratio) ---
    block("vin_sense")
    r_vin_top = res("100k", src(source="VIN_PROT 11:1 ADC divider top (32 V -> 2.91 V)"))
    r_vin_top[1] += vin_prot
    r_vin_top[2] += vin_adc
    r_vin_bot = res("10k", src(source="VIN_PROT 11:1 ADC divider bottom"))
    r_vin_bot[1] += vin_adc
    r_vin_bot[2] += gnd
    c_vin_adc = cap("100n 50V", src(source="VIN_ADC filter capacitor"))
    c_vin_adc[1] += vin_adc
    c_vin_adc[2] += gnd

    return {
        "vin_prot": vin_prot,
        "v5": v5,
        "heat5": heat5,
        "vin_adc": vin_adc,
        "rs485_a": rs485_a,
        "rs485_b": rs485_b,
    }
