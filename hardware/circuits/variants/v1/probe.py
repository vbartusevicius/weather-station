"""V1 pagoda probe board (14.0 x 56.0 mm, 4 layers, 1.6 mm, vertical stem in the pagoda probe sleeve), bottom to top:
  - J1 (bottom): 10-pin JST-SH from main J3, then milled slot 1 (base-bay side)
  - U3: Sensirion SHT40-AD1F-R2 thermo-hygrometer between the two milled slots, then slot 2 (heater side, In1 ground
    plane cut in its side bridges)
  - U2 + U5: Sensirion SGP41-D-R4 VOC/NOx sensor + Bosch BMP585 barometer (thunder pressure waves)
  - U1 (top): Sensirion SCD41-D-R1 photoacoustic true CO2 sensor with the backside closed-loop 0.42 W heater
    (B.Cu behind U1): 2x 680R 1206 in parallel on +12V_HEAT + TH1 10k NTC + LM2903 + AO3400A, -7.6 C setpoint

RIBBON-BLADE v5: the J2 reflector T-socket and its HEAT_SW / NTC_SENSE pair are deleted (direct-path wind legs,
no reflector heater board); the 14 x 56 mm outline is unchanged so probe_sleeve needs no change.
"""

from blocks import probe_sensors
from common import block, part, power, power_flag, src
from skidl import Net

from variants.v1.main import PROBE_LINK, wire

JST_SH10_SIDE = "Connector_JST:JST_SH_SM10B-SRSS-TB_1x10-1MP_P1.00mm_Horizontal"


def build():
    gnd = power("GND")
    v3 = Net("+3V3_PROBE")   # dedicated LDO rail from the power board (through main J5 -> J3)
    v5 = Net("+12V_HEAT")   # the probe only uses 12 V for its heater
    heat_rtn = Net("CO2_HEAT_RTN")
    sda = Net("I2C_SDA")
    scl = Net("I2C_SCL")
    for n in (gnd, v3, v5):
        power_flag(n)

    nets = {
        "GND": gnd, "+12V_HEAT": v5, "CO2_HEAT_RTN": heat_rtn,
        "+3V3_PROBE": v3, "I2C_SDA": sda, "I2C_SCL": scl,
    }
    block("int_main")
    # side entry: a plug in a top-entry header is taller than the pocket in the probe sleeve
    j1 = part("Connector", "Conn_01x10_Pin", "Main board", JST_SH10_SIDE,
              src(mpn="SM10B-SRSS-TB(LF)(SN)", mfr="JST", lcsc="C160409", source="10-pin JST-SH cable from main J3"),
              ref="J1")
    wire(j1, PROBE_LINK, nets)

    probe_sensors.build(gnd, v3, sda, scl, v5, heat_rtn)


NET_CLASSES = {
    "SELV-PROBE": [
        "GND", "+3V3_PROBE", "+12V_HEAT", "CO2_HEAT_SW", "CO2_HEAT_RTN", "CO2_NTC",
        "CO2_VSET", "CO2_GATE", "I2C_SDA", "I2C_SCL", "Net-*",
    ],
    "PROBE-Power": ["CO2_HEAT_SW", "CO2_HEAT_RTN", "+12V_HEAT", "+3V3_PROBE"],
}
