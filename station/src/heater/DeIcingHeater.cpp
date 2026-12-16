#include "DeIcingHeater.hpp"

namespace station {
namespace heater {

float decode_supply_voltage_v(std::uint16_t vin_adc_mv) {
    // 100k / 10k voltage divider: V_in = V_adc * (100 + 10) / 10 = 11.0 * V_adc
    return (static_cast<float>(vin_adc_mv) * 11.0F) / 1000.0F;
}

}  // namespace heater
}  // namespace station
