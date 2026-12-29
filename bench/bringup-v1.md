# EVT Bench Bring-Up & Gate Closure Protocol — AeroMet V1 Roof Weather Station

Generated: 2026-12-03. Bridges `CALIBRATION.md` and the 15 open items in `REVIEW_CHECKLIST.md` (`Q1–Q4`, `Q6`, `N9–N10`, `S1–S5`) into committed evidence under `bench/results/<YYYY-MM-DD>-<test>/`.
Never tick an item in `REVIEW_CHECKLIST.md` or advance `P2_EVT_BENCH_PROOF` in `product/state.yaml` without committed measured data.

## Equipment Required
- Adjustable current-limited bench PSU (`10–32 V / 2 A`), DMM, 4-ch oscilloscope (`>= 100 MHz`)
- ST-Link V2 + Tag-Connect `TC2030-NL` SWD cable (for crown STM32G431 `J12`), USB-C cable, USB-RS485 adapter (`120 Ω` terminator)
- Still-air cardboard hood, calibrated reference thermometer/hygrometer, manual rain gauge, phone compass, garden hose (IP spray test)

---

## Stage 0 — Mechanical Fit, Bayonet O-Rings (`N9`) & Harness Dry-Run
1. Inspect all 8 MJF PA12 print plates: verify `M12` printed strut nuts (`15 mm AF`), `DIN 7984` low-head M6 bolt clearances to `reflector` corners, and clip/snap engagement without cracking.
2. **Test `N9` (Bayonet O-Ring Squeeze & Hose Spray):** Measure actual printed bayonet gland height with calipers using real `ID 90 × CS 2.0 mm` O-rings (target `15–40%` squeeze; flag if print stackup drops squeeze `< 10%`). Assemble empty sealed housing and run a **2-minute garden hose spray test** with paper moisture indicators inside base bay, probe sleeve, and crown (`CALIBRATION.md` step 10a).
3. Lay the 12 loose wires of the crown cable (insulation `<= 0.8 mm`) flat in the North leg and crimp `SHR-12V-S-B` (`M4` physical verification); verify pin-1-to-pin-1 continuity on all 4 harnesses BEFORE powering.

---

## Stage 1 — Power Board, Rails & `+12V_HEAT` Drop-Out (`Q6`, `E16`)
1. Power `main J1` at **`24.0 V`**, **`I_lim = 150 mA`** (XIAO unplugged, crown/probe disconnected):
   - Verify `+5V`, `+12V_HEAT`, and dedicated `+3V3_PROBE` (`AP2112K-3.3`) rails are in spec.
   - Verify reverse-polarity & rail-to-GND resistance.
2. **Test `Q6` (`+12V_HEAT` below `13.5 V`):** Sweep input `32 V -> 12.0 V -> 10.0 V` with reflector heater loaded (`~0.4 A` @ `12 V`); record `TPS54360` near-100% duty dropout voltage, ripple, and actual heater power at `12.0 V`.
3. Flash XIAO ESP32-C6 (`HOST_OK=1 esptool.py --chip esp32c6 write_flash 0x0 usb-flash-firmware.bin`), connect `probe` + `PMSA003I`, verify XIAO `3V3` rail stays steady during ESP32-C6 TX peak + `SCD41` `205 mA` peak (`E16`).
4. **Test `E1` (RS-485 Half-Duplex):** Connect USB-RS485 adapter with `120 Ω` termination at `115200 bps`; verify bidirectional PING/PONG & `$AM` telemetry with zero echo/oscillation.

---

## Stage 2 — Crown STM32G431, Ultrasonic Link (`Q1–Q3`) & Lightning EMI (`Q4`, `N10`)

| Check ID | Procedure | Pass Criterion | Evidence File |
| --- | --- | --- | --- |
| **`Q1`** | Attach ST-Link (`TC2030-NL` on `J12`); flash `crown` firmware; scope `TIM8` H-bridge burst (`21.8 Vpp`, dead-time), `ADC`/`TIM6` `2 MSPS` timing, and `I2C` slave comms to ESP32-C6 | Clean dead-time (zero shoot-through), exact `40 kHz` burst, stable `100 kHz` I2C telemetry | `q1_crown_tim8_scope.png` |
| **`Q2`** | Trigger `CROWN_BOOT0` (`PB8`) + `CROWN_NRST` from ESP32-C6; check the STM32G431 ROM I2C bootloader answers at `0x54` and complete OTA crown re-flash from `CrownImage.hpp` | Confirmed ROM I2C address & 100% repeatable in-field STM32 update without ST-Link | `q2_stm32_i2c_boot.txt` |
| **`Q3`** | Assemble crown + 4 transducers + printed reflector under still-air hood; capture raw `2 MSPS` echo waveforms on all 4 paths (`N->S`, `S->N`, `E->W`, `W->E`) | Real echo amplitude `>= 10×` noise floor (`>= 10 dB` margin); trim preamp gain `R21` if needed; still-air reading `< 0.1 m/s` | `q3_us_echo_waveforms.csv` |
| **`Q4` & `N10`** | Verify `AS3935` SPI auto-tuning (`TUN_CAP` locks `482–518 kHz`). Log `crown.disturbers` for 10 min each under: (a) bursts OFF / heater OFF, (b) bursts ON / heater OFF (`Q4`), (c) bursts ON / reflector heater PWM `1 kHz` ON (`N10`) | Quantify disturber rate delta; confirm whether `AS3935` VDD cap (`100 nF` -> `1 µF`) or blanking window is needed | `q4_n10_as3935_emi.csv` |

---

## Stage 3 — Field Sensor Calibration (`S1–S5`, `CALIBRATION.md`)
1. **`S1` Wind:** Run `car_run` / anemometer sweep across multiple azimuths to map wake attenuation from the 4 struts (`0°/90°/180°/270°`).
2. **`S2` Rain:** Run syringe `drop_test` + side-by-side manual tipping-bucket rain event (`>= 1 mm`); publish measured error before claiming precision.
3. **`S3` T/RH:** Compare `SHT40` against aspirated reference in direct sun & low wind to measure pagoda radiation + base-bay self-heating bias (plus `ice_point` & `salt_rh`).
4. **`S4` UV/Light:** Clear-sky noon check against TEMIS UVI & irradiance; verify `TSL25911` saturation ceiling (`~88 klx`) under PTFE dome.
5. **`S5` Cold Soak (`-15 °C` freezer test):** Verify probe thermostat (`-8.1 °C` ON / `-5.7 °C` OFF) protects `SCD41` and log cold-soak behavior of `SGP41`, `PMSA003I`, and `JST-SH` harnesses.

Commit all captures under `bench/results/<YYYY-MM-DD>-evt-v1/{manifest.yaml, summary.md, ...}` and update `product/state.yaml` + `REVIEW_CHECKLIST.md`.
