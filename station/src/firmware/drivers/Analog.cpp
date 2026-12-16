#include "Analog.hpp"

#include <esp_adc/adc_cali_scheme.h>

namespace station {
namespace firmware {

bool AnalogFrontEnd::begin() {
    adc_continuous_handle_cfg_t hcfg{};
    hcfg.max_store_buf_size = 4096;
    hcfg.conv_frame_size = sizeof(frame_);
    if (adc_continuous_new_handle(&hcfg, &handle_) != ESP_OK) {
        return false;
    }
    // Board: ADC1_CH0 = VIN_ADC, ADC1_CH1 = SVC_SENSE (SW1 service button; rain is digitised on the crown STM32)
    static const std::uint8_t kOrder[2] = {0, 1};
    adc_digi_pattern_config_t pattern[2]{};
    for (int i = 0; i < 2; ++i) {
        pattern[i].atten = ADC_ATTEN_DB_12;
        pattern[i].channel = kOrder[i];
        pattern[i].unit = ADC_UNIT_1;
        pattern[i].bit_width = SOC_ADC_DIGI_MAX_BITWIDTH;
    }
    adc_continuous_config_t cfg{};
    cfg.pattern_num = 2;
    cfg.adc_pattern = pattern;
    cfg.sample_freq_hz = kTotalRateHz;
    cfg.conv_mode = ADC_CONV_SINGLE_UNIT_1;
    cfg.format = ADC_DIGI_OUTPUT_FORMAT_TYPE2;
    if (adc_continuous_config(handle_, &cfg) != ESP_OK) {
        return false;
    }
    for (int ch = 0; ch < 2; ++ch) {
        adc_cali_curve_fitting_config_t cc{};
        cc.unit_id = ADC_UNIT_1;
        cc.chan = static_cast<adc_channel_t>(ch);
        cc.atten = ADC_ATTEN_DB_12;
        cc.bitwidth = ADC_BITWIDTH_DEFAULT;
        adc_cali_create_scheme_curve_fitting(&cc, &cali_[ch]);
    }
    running_ = adc_continuous_start(handle_) == ESP_OK;
    return running_;
}

int AnalogFrontEnd::to_mv(int channel, int raw) const {
    int mv = 0;
    if (channel >= 0 && channel < 2 && cali_[channel] != nullptr && adc_cali_raw_to_voltage(cali_[channel], raw, &mv) == ESP_OK) {
        return mv;
    }
    return raw * 3300 / 4095;
}

bool AnalogFrontEnd::take_means(float& vin_mv, float& svc_mv) {
    if (vin_n_ == 0 || svc_n_ == 0) {
        return false;
    }
    vin_mv = static_cast<float>(vin_sum_ / vin_n_);
    svc_mv = static_cast<float>(svc_sum_ / svc_n_);
    vin_sum_ = svc_sum_ = 0.0;
    vin_n_ = svc_n_ = 0;
    return true;
}

}  // namespace firmware
}  // namespace station
