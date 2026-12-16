#pragma once

#include <cstdint>

#include <esp_adc/adc_cali.h>
#include <esp_adc/adc_continuous.h>

namespace station {
namespace firmware {

// ADC1 continuous (DMA) scan of VIN_ADC and SVC_SENSE (SW1 service button node), averaged per second. Calibrated
// to millivolts with the chip's curve-fitting scheme.
class AnalogFrontEnd {
public:
    static constexpr std::uint32_t kTotalRateHz = 2000;   // 1 kHz per channel (ESP32-C6 minimum ~611 Hz)

    bool begin();
    // Blocks up to `timeout_ms` for a DMA frame and accumulates VIN / SVC means retrieved with take_means().
    bool pump(std::uint32_t timeout_ms);
    bool take_means(float& vin_mv, float& svc_mv);
    bool running() const { return running_; }

private:
    int to_mv(int channel, int raw) const;
    adc_continuous_handle_t handle_{nullptr};
    adc_cali_handle_t cali_[2]{nullptr, nullptr};
    bool running_{false};
    double vin_sum_{0.0};
    double svc_sum_{0.0};
    std::uint32_t vin_n_{0};
    std::uint32_t svc_n_{0};
    std::uint8_t frame_[256]{};
};

}  // namespace firmware
}  // namespace station

#include "Analog.inl"
