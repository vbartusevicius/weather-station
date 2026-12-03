# Licensing

Everything in this repository is open source. Each folder is licensed as
follows; the SPDX identifier links to the full licence text.

| Folder        | Licence                                                          | Contents                                                              |
| ------------- | ---------------------------------------------------------------- | --------------------------------------------------------------------- |
| `station/`    | [MIT](https://spdx.org/licenses/MIT.html)                        | ESP32-C6 weather station firmware & Web UI                            |
| `crown/`      | [MIT](https://spdx.org/licenses/MIT.html)                        | STM32G431 crown co-processor firmware (ultrasonic, rain, lightning)   |
| `shared/`     | [MIT](https://spdx.org/licenses/MIT.html)                        | Shared station/crown I²C protocol headers                             |
| `scripts/`    | [MIT](https://spdx.org/licenses/MIT.html)                        | Release packaging and build helper scripts                            |
| `docker/`     | [MIT](https://spdx.org/licenses/MIT.html)                        | Container definitions for every tool                                  |
| `hardware/`   | [CERN-OHL-P-2.0](https://spdx.org/licenses/CERN-OHL-P-2.0.html)  | Circuits, PCBs, releases and hardware tooling                         |
| `mechanical/` | [CERN-OHL-P-2.0](https://spdx.org/licenses/CERN-OHL-P-2.0.html)  | Parametric roof enclosure and fit checks                              |
| documentation | [CC-BY-4.0](https://spdx.org/licenses/CC-BY-4.0.html)            | `README.md`, `AGENTS.md`, `CALIBRATION.md`, `REVIEW_CHECKLIST.md`, `docs/`, `bench/`, `product/` |

Copyright the Roof Weather Station contributors.

## Third-party components

Linked into the `station/` and `crown/` firmware images:

| Component | Version | Licence | Source |
| --- | --- | --- | --- |
| espressif/led_strip | 3.0.3 | Apache-2.0 | <https://components.espressif.com/components/espressif/led_strip> |
| bblanchon/ArduinoJson | 7.2.1 | MIT | <https://github.com/bblanchon/ArduinoJson> |
| sensirion/Sensirion Gas Index Algorithm | 3.2.3 | BSD-3-Clause | <https://github.com/Sensirion/gas-index-algorithm> |
| ESP-IDF | 5.5.0 (PlatformIO espressif32 6.12.0) | Apache-2.0 and per-component licences | <https://github.com/espressif/esp-idf> |
| STM32CubeG4 (`framework-stm32cubeg4`) | 1.6.3 (PlatformIO ststm32 20.0.0) | BSD-3-Clause (STM32 HAL/LL & CMSIS-Device), Apache-2.0 (Arm CMSIS-Core) | <https://github.com/STMicroelectronics/STM32CubeG4> |

ESP-IDF ships components under their own licences, among them the FreeRTOS
kernel (MIT), newlib (BSD-style), lwIP (BSD-3-Clause), mbed TLS (Apache-2.0)
and Espressif driver/HAL code (Apache-2.0).

STM32CubeG4 links STMicroelectronics STM32G4xx HAL/LL drivers and CMSIS device
headers (BSD-3-Clause) together with Arm CMSIS-Core headers (Apache-2.0) into
the `crown/` STM32G431 firmware image.

The boards use KiCad's stock symbol, footprint and 3D libraries (CC-BY-SA-4.0
with an exception for designs made with them) and supplier verification data
from the JLCEDA/EasyEDA Official Library (<https://lceda.cn/>, <https://easyeda.com>).
