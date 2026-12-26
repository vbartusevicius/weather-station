# EVT measurement readiness — 2026-12-26

Purpose: what the ordered boards and firmware provide for the first bench measurements. This is an access-path audit, not measured evidence.

## Existing access paths

- Crown firmware captures every ultrasonic burst internally: `crown/src/main.cpp:428-470` drives one selected path, samples ADC1 at exactly `2 MSPS` for `800` unsigned 12-bit ADC samples (`0.40 ms`, `crown/src/main.cpp:29-30`), and `measure_quad` derives SNR/flags/time-of-flight (`crown/src/main.cpp:491-548`).
- Diagnostic raw capture is implemented: `CAPTURE_RAW(channel, gain)` is crown I2C write `0x79`, status is `0x78`, and indexed 32-byte chunks are `0x7A` (`shared/include/crown_protocol.hpp:36-38`, `:115-153`). The crown runs one burst at the requested path/gain in `service_raw_capture` (`crown/src/main.cpp:473-489`); normal wind measurement cannot overlap it because the diagnostic is synchronous, and the normal schedule resumes afterwards.
- The station reads `800` samples as `1600` little-endian bytes in 58 chunks (`28` payload bytes + index/length + CRC-16-CCITT per chunk), with up to three attempts per chunk and a total `2000 ms` deadline (`station/src/crown/RawCapture.cpp:31-109`, `station/src/firmware/drivers/CrownLink.cpp:105-142`). A missing/corrupt chunk or timeout is an error, not partially published data.
- USB console output is `us raw <channel 0..3> <gain 0..4>` (`station/src/firmware/main.cpp:700-727`). The Web API is `GET /api/diag/us-raw?ch=0..3&gain=0..4` (`station/src/firmware/main.cpp:758-781`, route `:1268`). Both return the same CSV: metadata row `fs_hz,channel,gain,sample_count`, then `index,adc_count` rows (`station/src/crown/RawCapture.cpp:111-124`).
- The append-only `$AM` frame and `StationConfig` were not changed. Drive control remains the crown I2C `ConfigBlock`: `quads_per_s` (`0` pauses normal bursts) and `burst_cycles` (`4..16`) at `shared/include/crown_protocol.hpp:107-115`; raw capture selects channel and PGA gain explicitly.
- `tools/us_raw_snr.py` converts a capture CSV into baseline-corrected signal/noise RMS and SNR, defaulting to signal `115–280 µs` and noise `300–400 µs`; `hardware/tests/test_us_raw_snr.py` covers it with synthetic data.

## Crown oscilloscope probe points (no PCB change)

The crown has no dedicated analog test pads. These are the exact released-board pads verified against `hardware/releases/v1/crown/crown.kicad_pcb` with `/tmp/gate/tools/pads.py` plus a pad-size parser on 2026-12-26 (`PASS`, evidence transcript `/tmp/gate/crown-probe-pads.txt`). Use a fine-tipped spring ground on `J12.5`; do not probe adjacent LQFP pins with a standard scope tip.

| Signal | Probe at | Pad size / layer | Expected level |
| --- | --- | --- | --- |
| `GND` | `J12.5` (Tag-Connect SWD footprint) | `Ø 0.7874 mm`, B.Cu | `0 V` |
| `+3V3` | `J12.1` | `Ø 0.7874 mm`, B.Cu | `3.3 V DC` |
| `US_VREF` | `U8.5` (TLV9062) | `0.5684 × 1.9502 mm`, B.Cu | `≈1.65 V DC` (R18/R19 divider), low AC noise |
| `US_AMP_OUT` | `U8.1` | `0.5684 × 1.9502 mm`, B.Cu | idles at `US_VREF`; amplified 40 kHz echo/ring around 1.65 V, clipped only at the `0..3.3 V` rails |
| `US_RX_MUX` | `U8.3` / `U7.13` | `0.5684 × 1.9502` / `0.602 × 1.971 mm`, B.Cu | idles at `US_VREF`; selected transducer AC-coupled echo before the fixed gain stage |
| `TX_P` | `U2.2` (same net on U3/U4/U5 pin 2) | `1.95 × 0.6 mm`, F.Cu | idle `0 V`; 40 kHz `0..3.3 V` logic burst with `TX_N` complementary |
| `TX_N` | `U2.4` (same net on U3/U4/U5 pin 4) | `1.95 × 0.6 mm`, F.Cu | idle `0 V`; complementary 40 kHz burst, nominal `353 ns` dead time |
| `XD_N_RX` | `U7.12` | `0.602 × 1.971 mm`, B.Cu | biased at `≈1.65 V`; transducer echo/ring coupled through 47k/10n, clamped at mux input rails during large drive leakage |
| `XD_E_RX` | `U7.14` | `0.602 × 1.971 mm`, B.Cu | same as `XD_N_RX` |
| `XD_S_RX` | `U7.15` | `0.602 × 1.971 mm`, B.Cu | same as `XD_N_RX` |
| `XD_W_RX` | `U7.11` | `0.602 × 1.971 mm`, B.Cu | same as `XD_N_RX` |
| `PIEZO_OUT` | `U8.7` | `0.5684 × 1.9502 mm`, B.Cu | rain charge-amplifier output, DC around its bias point; impact transients inside `0..3.3 V` |

`TX_P/TX_N` above are the driver-input logic lines. For transducer H-bridge amplitude use the transducer connector pins on `J2..J5`; the design target is about `21.8 Vpp` from `+12V_HEAT` (`docs/hardware.md`), not the 3.3 V logic level.

## Per-test readiness

| Bench test | Required board/firmware access | Exists now | Still physical/open |
| --- | --- | --- | --- |
| Waterproofing hose/spray, O-ring squeeze, moisture-indicator inspections (T-series waterproofing items) | assembled enclosure, calipers, moisture indicators; no electronics access required | mechanical release drawings/STEP/STL and the Stage-0 procedure in `bench/bringup-v1.md` | physical prints/hardware; no measured waterproofing evidence exists |
| `D = 55 mm` acoustic direct-path SNR / still-air zero | raw echo waveform per path with sample rate, channel/path, gain, burst count; controlled burst enable; export to CSV | raw `2 MSPS × 800` capture, channel/gain command, CRC-checked I2C transfer, USB/Web CSV, `tools/us_raw_snr.py`; normal burst rate/cycles configurable | board-level acoustic measurement |
| Ring-down / transmit-receive leakage | time-aligned raw capture including the `100 µs` drive burst and post-burst decay | capture starts at the drive edge and includes the burst (`crown/src/main.cpp:438-449`); raw CSV export exists | board-level measurement; optional scope cross-check at the probe points above |
| Echo amplitude at `US_AMP_OUT` | oscilloscope probe point for `US_AMP_OUT` + nearby `GND` | exact fine-pitch probe locations documented above; raw ADC capture gives the same waveform without a scope | no dedicated large pads by design decision (crown PCB unchanged) |
| TX burst amplitude/dead-time | probe `TX_P`, `TX_N`, driver output or transducer pins + `GND` | logic probe points documented above; transducer connectors remain accessible | scope measurement on hardware |
| Rain impact/ring-down | raw or event-level amplitude/width plus piezo channel access | 50 kSPS circular rain capture exists internally (`crown/src/main.cpp:420-425`); event peak/width export exists (`crown_protocol.hpp:79-85`); piezo TP1-TP4 exist on `rain_ring`; `PIEZO_OUT` probe point documented | raw rain waveform export is not implemented; physical rain measurement open |
| RS-485 interface test | polling master, `PING`/`STATE?` telemetry | implemented (`station/src/rs485/Rs485Protocol.cpp:184-195`) | physical bus test |
| Power-rail, EMI and cold-soak tests | rail probe access, processed sensor telemetry, burst/heater controls | rails measurable on connectors/power nodes; processed telemetry exists; `quads_per_s=0` pauses normal bursts; raw diagnostic does not alter configuration | physical bench data absent |
