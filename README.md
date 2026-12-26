<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme-banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme-banner-light.svg">
    <img alt="AeroMet V1 — Solid-state rooftop weather and air-quality station with zero moving parts" src="docs/assets/readme-banner-light.svg" width="840">
  </picture>
</p>

<h1 align="center">AeroMet V1</h1>

<p align="center">
  <strong>A solid-state rooftop weather &amp; air-quality station with zero moving parts — wind, rain, hail, UV, lightning, PM2.5, VOC &amp; CO₂.</strong>
</p>

<p align="center">
  <a href="https://github.com/vbartusevicius/weather-station/actions/workflows/ci.yml"><img src="https://github.com/vbartusevicius/weather-station/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Stage-P2%20Pre--EVT%20(0%20Built)-d97706" alt="Stage: Pre-EVT">
  <a href="LICENSE.md"><img src="https://img.shields.io/badge/Hardware-CERN--OHL--P--2.0-0969da" alt="CERN-OHL-P-2.0 hardware license"></a>
  <a href="LICENSE.md"><img src="https://img.shields.io/badge/Firmware-MIT-2ea043" alt="MIT firmware license"></a>
</p>

<p align="center">
  <a href="#try-it-in-60-seconds">Try the Web UI</a> ·
  <a href="#what-it-measures">What It Measures</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#hardware">Hardware</a> ·
  <a href="#build-one">Build One</a> ·
  <a href="#development">Development</a>
</p>

<table>
  <tr>
    <td width="34%"><img src="hardware/releases/v1/enclosure/renders/iso.png" alt="AeroMet V1 solid-state weather station 3D render (96 x 235 mm)"></td>
    <td width="66%"><img src="docs/images/webui_now.png" alt="AeroMet V1 offline Web UI Now dashboard"></td>
  </tr>
</table>

---

## Try It in 60 Seconds

Run the real embedded Web UI locally on simulated weather &amp; air-quality data — no hardware needed:

```bash
python3 station/scripts/mock_webui_server.py
# Open http://127.0.0.1:8765
```

Flash a new board over USB-C using `usb-flash-firmware.bin` from [Releases](https://github.com/vbartusevicius/weather-station/releases):

```bash
esptool.py --chip esp32c6 write_flash 0x0 usb-flash-firmware.bin
```

---

## What It Measures

| Measurement | Sensor | Design Target Range |
| :--- | :--- | :--- |
| Wind speed &amp; direction | `4×` 40 kHz ultrasonic transducers, time-of-flight (`STM32G431` crown) | `0–60 m/s`, `0.1°` |
| Rain &amp; hail | `4×` piezo discs under crown lid, acoustic impacts | `0–200 mm/h`, hail size |
| UV index, UV-A/B, sunlight &amp; night sky | `GUVB-C21SD` + `GUVA-C22SD` + `TSL25911` under PTFE dome | UVI `0–16+`, `0.0002–88 000 lx` |
| Temperature &amp; humidity | `Sensirion SHT40` in 5-plate radiation shield | `±0.2 °C`, `±1.8 % RH` |
| Pressure &amp; thunder | `Bosch BMP585` | `±0.06 hPa` |
| Particulates | `Plantower PMSA003I` | `PM1 / PM2.5 / PM10` |
| VOC &amp; NOx | `Sensirion SGP41` + Gas Index Algorithm | Index `1–500` |
| CO₂ | `Sensirion SCD41` (thermostat-heated below `−8 °C`) | `400–5000 ppm` |
| Lightning | `AS3935` + 500 kHz ferrite antenna | `1–40 km` |
| Compass, tilt &amp; vibration | `MMC5983MA` + `LSM6DS3TR-C` | Heading, mast tilt, vibration |

Full sensor, enclosure, and board reference: **[docs/hardware.md](docs/hardware.md)**.

---

## How It Works

```mermaid
flowchart LR
  subgraph Crown["Crown · STM32G431"]
    W["4× 40 kHz Ultrasonic Wind"] --> DSP["Real-Time ToF / Piezo /<br/>AS3935 Crown DSP"]
    R["4× Piezo Rain &amp; Hail"] --> DSP
    L["AS3935 Lightning"] --> DSP
  end
  Crown -- "Internal I²C / Bus" --> Base["Base · XIAO ESP32-C6<br/>12–32 V DC"]
  S["SHT40 · BMP585 · SCD41<br/>SGP41 · PMSA003I · UV/Lux"] --> Base
  Base --> UI["Offline Web UI<br/>Now · Trends · Calibration"]
  Base --> HA["MQTT → Home Assistant<br/>Auto-Discovery"]
  Base --> RS["RS-485 Poll / Response<br/>CRC-16 $AM Frames"]
```

- **Hard real-time crown:** The `STM32G431` handles microsecond ultrasonic time-of-flight bursts, piezo rain/hail impacts, and lightning interrupts cleanly away from Wi-Fi jitter.
- **Sensor fusion &amp; telemetry:** The `ESP32-C6` reads the 10+ base/probe/dome I²C sensors, computes every metric in firmware, and updates the crown automatically on OTA.
- **No cloud, no app:** Serves a responsive local Web UI (`Now`, `Trends`, `Calibration`, `Setup`), publishes Home Assistant MQTT discovery, and answers CRC-16 RS-485 polls for wired loggers.

---

## Hardware

| Cutaway | Exploded (`13` Printed Parts) | All Boards on One Breakaway Panel |
| :---: | :---: | :---: |
| <img src="hardware/releases/v1/enclosure/renders/section.png" alt="AeroMet V1 cutaway showing radiation shield, probe cartridge and base bay"> | <img src="hardware/releases/v1/enclosure/renders/exploded.png" alt="AeroMet V1 exploded view of 13 printed parts with bayonet and threaded joints"> | <img src="docs/images/pcb_panel.png" alt="KiCad 3D render of the 124.0 x 97.5 mm 4-layer closed-frame breakaway panel"> |
| Radiation shield, probe cartridge, base bay | `Ø 96 × 235 mm` ASA/PA12, bayonet & M14 seals | `crown`, `main`, `probe`, `power`, `dome` (`124.0 × 97.5 mm`) + `rain_ring` |

<details>
<summary><strong>Web UI gallery</strong>: Trends, Calibration &amp; Setup tabs</summary>

<br>

| Trends (1 h – 6 mo, Wind Rose, CSV) | Calibration &amp; Station Health |
| :---: | :---: |
| [<img src="docs/images/webui_trends.png" alt="Trends tab with multi-metric charts and wind rose">](docs/images/webui_trends.png) | [<img src="docs/images/webui_calibration.png" alt="Calibration tab with home calibration routines">](docs/images/webui_calibration.png) |
| **Setup (Units, Wi-Fi, MQTT, RS-485, OTA)** | |
| [<img src="docs/images/webui_setup.png" alt="Setup tab for display units, Wi-Fi, MQTT, RS-485 and OTA">](docs/images/webui_setup.png) | |

</details>

<details>
<summary><strong>More hardware renders &amp; SVG board plots</strong></summary>

<br>

| Inside | Base | Pagoda | Wind tunnel |
| :---: | :---: | :---: | :---: |
| ![Inside view](hardware/releases/v1/enclosure/renders/inside.png) | ![Base part](hardware/releases/v1/enclosure/renders/base.png) | ![Pagoda radiation shield](hardware/releases/v1/enclosure/renders/pagoda.png) | ![Wind tunnel](hardware/releases/v1/enclosure/renders/wind_tunnel.png) |
| **Crown base** | **Crown lid** | **Struts** | **Probe sleeve** |
| ![Crown base](hardware/releases/v1/enclosure/renders/crown_base.png) | ![Crown lid](hardware/releases/v1/enclosure/renders/crown.png) | ![Struts](hardware/releases/v1/enclosure/renders/struts.png) | ![Probe sleeve](hardware/releases/v1/enclosure/renders/probe_sleeve_front.png) |

Board plots: [crown](hardware/releases/v1/crown/renders/top.svg) · [main](hardware/releases/v1/main/renders/top.svg) · [probe](hardware/releases/v1/probe/renders/top.svg) · [power](hardware/releases/v1/power/renders/top.svg) · [dome](hardware/releases/v1/dome/renders/top.svg) · [rain_ring](hardware/releases/v1/rain_ring/renders/top.svg) · [panel](hardware/releases/v1/panel/renders/top.svg)

</details>

---

## Build One

1. **Order the breakaway PCB panel:** Upload ODB++, Gerbers + generic BOM/CPL, or JLCPCB files from [`hardware/releases/v1/`](hardware/releases/v1/) ([ordering guide](docs/building.md#3-ordering-the-pcbs-and-assembly)).
2. **Print the enclosure:** `8` print plates in [`enclosure/print/`](hardware/releases/v1/enclosure/print/) (UV-stabilized ASA or MJF PA12), plus standard O-rings and a turned PTFE dome.
3. **Assemble &amp; seal:** Harnesses, conformal coating, and sealing steps live in **[docs/building.md](docs/building.md)**.
4. **Flash &amp; calibrate at home:** Follow **[CALIBRATION.md](CALIBRATION.md)** (open checks: [REVIEW_CHECKLIST.md](REVIEW_CHECKLIST.md)).

<details>
<summary><strong>Release files &amp; firmware updates</strong> (<a href="https://github.com/vbartusevicius/weather-station/releases">Releases</a>)</summary>

<br>

| File | Use |
| :--- | :--- |
| `usb-flash-firmware.bin` | First flash of a new board over USB (`esptool.py --chip esp32c6 write_flash 0x0 usb-flash-firmware.bin`) |
| `firmware.bin` | Web UI OTA updates (`Setup → System &amp; OTA`; embeds crown firmware automatically) |
| `aeromet-hardware.zip` | Complete manufacturing bundle (`boards/`, `enclosure/`, `optics/`, `docs/`, BOMs) |
| `SHA256SUMS.txt` | SHA-256 checksums for every release file above |

Local build: `python3 station/scripts/release_firmware.py` -> `station/build/firmware/`.

</details>

---

## Development

| Folder | Contents |
| :--- | :--- |
| [`hardware/`](hardware/) | Spec (`product/spec.yaml`), SKiDL circuits, KiCad layouts, SPICE tests, release `v1` |
| [`mechanical/`](mechanical/) | Parametric CadQuery enclosure generator, print rules, and 3D renders |
| [`station/`](station/) | ESP32-C6 firmware (ESP-IDF), embedded Web UI, simulator, unit &amp; Web UI tests |
| [`crown/`](crown/) | STM32G431 crown firmware (ultrasonic wind, acoustic rain, lightning) |

```bash
python3 hardware/scripts/build.py                                                  # full hardware, CAD, release, firmware & tests
docker compose --profile lint run --rm -T cpp-lint "pio test -d station -e native" # station native unit tests
docker compose --profile lint run --rm lint check .                                # Python & C++ lint
python3 docs/render_readme_images.py                                               # refresh README screenshots & PCB render
```

Architecture &amp; pipeline internals: [docs/development.md](docs/development.md) · Agent rules: [AGENTS.md](AGENTS.md) · Licenses: [LICENSE.md](LICENSE.md).
