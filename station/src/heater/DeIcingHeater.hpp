#pragma once

#include <cstdint>

namespace station {
namespace heater {

// RIBBON-BLADE v5: the reflector de-icing heater (GPIO21 PWM + NTC) was removed. What remains on the analog
// front end is the VIN measurement and the SW1 service button, which shares the NTC_SENSE node on GPIO1.

// SW1 pulls the NTC_SENSE node (GPIO1, 10k pull-up to 3.3 V) near 0 V.
constexpr std::uint16_t kServiceBtnThresholdMv = 150;

// VIN through the 100k / 10k divider on ADC1_CH0.
float decode_supply_voltage_v(std::uint16_t vin_adc_mv);

}  // namespace heater
}  // namespace station
