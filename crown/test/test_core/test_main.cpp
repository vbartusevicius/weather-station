// Host tests of the crown DSP / protocol core with a simulated 40 kHz transducer link.
#include <unity.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

#include "EchoDsp.hpp"
#include "RainDetector.hpp"
#include "RegisterBank.hpp"
#include "crown_protocol.hpp"

using namespace crown;

namespace {
constexpr float kPi = 3.14159265358979F;
constexpr float kFs = 2.0e6F;
constexpr std::size_t kN = 800;    // 0.40 ms window, same as the production capture (kEchoN)
constexpr float kT0 = 0.0F;        // sample 0 = drive edge: the 100 us transmit burst is inside the capture

struct Rng {
    std::uint32_t s;
    float uniform() {
        s = s * 1664525U + 1013904223U;
        return static_cast<float>(s >> 8) / 16777216.0F;
    }
    float gauss() {  // Irwin-Hall approximation, unit variance
        float a = 0.0F;
        for (int i = 0; i < 12; ++i) a += uniform();
        return a - 6.0F;
    }
};

// Closed-face transducer on the 55 mm direct path receiving a 4-cycle (100 us) burst: the envelope rises with tau
// while driven, then rings down. tau = 50 us models the well-damped receive resonator; the 50 % envelope point lands
// ~28 us after the acoustic arrival (the us_delay the still-air calibration measures).
std::vector<std::int16_t> echo(float t_arr, float amp, float noise_rms, std::uint32_t seed, float dc = 37.0F,
                               float phase = 0.0F, float burst_leak = 0.0F) {
    std::vector<std::int16_t> x(kN);
    Rng rng{seed};
    const float tau = 50e-6F, td = 4.0F / 40e3F;
    for (std::size_t k = 0; k < kN; ++k) {
        const float t = kT0 + static_cast<float>(k) / kFs;
        const float u = t - t_arr;
        float env = 0.0F;
        if (u > 0.0F) {
            env = (u < td) ? 1.0F - std::exp(-u / tau) : (1.0F - std::exp(-td / tau)) * std::exp(-(u - td) / tau);
        }
        // transmit-burst crosstalk into the receiver: a decaying 40 kHz ring over the first ~120 us of the capture
        const float leak = burst_leak * std::exp(-t / 40e-6F) * (t < 120e-6F ? 1.0F : 0.0F);
        float v = amp * env * std::sin(2.0F * kPi * 40e3F * u + phase) + leak * std::sin(2.0F * kPi * 40e3F * t) + dc +
                  noise_rms * rng.gauss();
        v = std::fmax(-2047.0F, std::fmin(2047.0F, std::round(v)));
        x[k] = static_cast<std::int16_t>(v);
    }
    return x;
}

dsp::EchoParams params() {
    dsp::EchoParams p{};
    p.fs_hz = kFs;
    p.t0_s = kT0;
    p.min_tof_s = 115e-6F;   // production window for the 55 mm direct path (crown/src/main.cpp)
    p.max_tof_s = 280e-6F;
    return p;
}

std::vector<float> scratch(2 * kN);
}  // namespace

void test_crc8_matches_sensirion_vector(void) {
    const std::uint8_t data[2] = {0xBE, 0xEF};
    TEST_ASSERT_EQUAL_HEX8(0x92, crc8(data, 2));
}

void test_arrival_is_gain_invariant(void) {
    const auto p = params();
    float first = 0.0F;
    // AGC keeps the envelope peak at 25..75 % of full scale; inside that range the 50 % point does not move
    for (float amp : {500.0F, 1000.0F, 1500.0F}) {
        const auto x = echo(160e-6F, amp, 0.0F, 1);   // 55 mm at ~343 m/s
        const auto e = dsp::analyze(x.data(), kN, p, scratch.data());
        TEST_ASSERT_TRUE(e.ok);
        TEST_ASSERT_FALSE(e.clipped);
        const float off = e.arrival_s - 160e-6F;
        if (amp == 500.0F) first = off;
        TEST_ASSERT_FLOAT_WITHIN(0.15e-6F, first, off);   // same envelope shape -> same 50 % point
    }
    // with 30 dB SNR noise the absolute arrival jitters ~1 us (envelope noise / envelope slope). It only sets the mean
    // time of flight (speed of sound, ~0.3 % per quad, averaged over 16 quads/s); the wind uses the reciprocal delay.
    for (std::uint32_t seed = 2; seed < 8; ++seed) {
        const auto x = echo(160e-6F, 600.0F, 600.0F / 31.6F / 1.414F, seed);
        const auto e = dsp::analyze(x.data(), kN, p, scratch.data());
        TEST_ASSERT_TRUE(e.ok);
        TEST_ASSERT_FLOAT_WITHIN(1.5e-6F, first, e.arrival_s - 160e-6F);
    }
}

void test_noise_floor_ignores_transmit_burst(void) {
    const auto p = params();
    // The 0..100 us capture window carries the 4-cycle transmit burst itself plus its ring-down. The noise floor must
    // come from the post-echo tail, otherwise a strong burst masquerades as "noise" and every real echo fails the
    // 12 dB SNR gate.
    const auto x = echo(160e-6F, 800.0F, 5.0F, 30, 37.0F, 0.0F, 1500.0F);   // 1.5 k-count burst leakage
    const auto e = dsp::analyze(x.data(), kN, p, scratch.data());
    TEST_ASSERT_TRUE(e.ok);
    TEST_ASSERT_TRUE(e.snr_db > 10.0F);
    TEST_ASSERT_TRUE(e.noise_rms < 150.0F);   // a pre-window estimate would read ~700 counts of burst leakage
    TEST_ASSERT_FLOAT_WITHIN(1.5e-6F, 160e-6F, e.arrival_s - 28.4e-6F);   // 50 % point = arrival + ~28 us
}

void test_reciprocal_delay_is_subsample_and_slip_free(void) {
    const auto p = params();
    for (float dt : {0.0F, 0.37e-6F, 7.9e-6F, 31.2e-6F, -45.0e-6F}) {
        const auto ab = echo(160e-6F, 900.0F, 0.0F, 3);
        const auto ba = echo(160e-6F + dt, 880.0F, 0.0F, 4);
        const auto r = dsp::pair_times(ab.data(), ba.data(), kN, p, 0.0F, scratch.data());
        TEST_ASSERT_TRUE(r.ok);
        TEST_ASSERT_FLOAT_WITHIN(40e-9F, dt, r.t_ba_s - r.t_ab_s);   // > 1 carrier period without cycle slips
        TEST_ASSERT_TRUE(r.coeff > 0.95F);
    }
    // 30 dB SNR: still within 80 ns (~0.05 m/s on this geometry)
    for (std::uint32_t seed = 10; seed < 16; ++seed) {
        const float dt = 2.5e-6F;
        const float noise = 900.0F / 31.6F / 1.414F;
        const auto ab = echo(160e-6F, 900.0F, noise, seed);
        const auto ba = echo(160e-6F + dt, 900.0F, noise, seed + 100);
        const auto r = dsp::pair_times(ab.data(), ba.data(), kN, p, 0.0F, scratch.data());
        TEST_ASSERT_TRUE(r.ok);
        TEST_ASSERT_FLOAT_WITHIN(80e-9F, dt, r.t_ba_s - r.t_ab_s);
    }
}

void test_wind_end_to_end_on_a_direct_path(void) {
    // 55 mm face-to-face path, wind along the path axis; c = 343 m/s
    const float path = 0.055F, c = 343.0F;
    const auto p = params();
    const float delay = 22e-6F;   // electronic + transducer delay
    // still-air calibration: the constant offset between the true arrival and the envelope 50 % point
    const auto ref = echo(160e-6F, 700.0F, 0.0F, 20);
    const float cal = dsp::analyze(ref.data(), kN, p, scratch.data()).arrival_s - 160e-6F;
    for (float v : {0.3F, 5.0F, 18.0F, 42.0F}) {
        const float t_ab = path / (c + v), t_ba = path / (c - v);
        const auto ab = echo(t_ab + delay, 700.0F, 8.0F, 21);
        const auto ba = echo(t_ba + delay, 700.0F, 8.0F, 22);
        const auto r = dsp::pair_times(ab.data(), ba.data(), kN, p, delay + cal, scratch.data());
        TEST_ASSERT_TRUE(r.ok);
        const float v_est = 0.5F * path * (1.0F / r.t_ab_s - 1.0F / r.t_ba_s);
        TEST_ASSERT_FLOAT_WITHIN(0.1F + 0.01F * v, v, v_est);
    }
}

void test_no_echo_clipping_and_gain_control(void) {
    const auto p = params();
    const auto silent = echo(160e-6F, 0.0F, 20.0F, 5);
    const auto e0 = dsp::analyze(silent.data(), kN, p, scratch.data());
    TEST_ASSERT_FALSE(e0.ok);
    TEST_ASSERT_EQUAL_UINT8(3, dsp::next_gain(2, e0));   // weak -> more gain

    const auto loud = echo(160e-6F, 3000.0F, 0.0F, 6);
    const auto e1 = dsp::analyze(loud.data(), kN, p, scratch.data());
    TEST_ASSERT_TRUE(e1.clipped);
    TEST_ASSERT_EQUAL_UINT8(1, dsp::next_gain(2, e1));   // clipped -> less gain
    TEST_ASSERT_EQUAL_UINT8(0, dsp::next_gain(0, e1));

    const auto ok = echo(160e-6F, 1000.0F, 0.0F, 7);
    TEST_ASSERT_EQUAL_UINT8(2, dsp::next_gain(2, dsp::analyze(ok.data(), kN, p, scratch.data())));

    // ring-down / direct-path leakage still ringing at the window start (k_min = 115 us) is rejected, not mistimed:
    // an echo arriving at 60 us is well into its envelope by the time the search window opens
    const auto early = echo(60e-6F, 1000.0F, 0.0F, 8);
    TEST_ASSERT_FALSE(dsp::analyze(early.data(), kN, p, scratch.data()).ok);
}

void test_rain_detector_impacts(void) {
    RainDetector rd(50000.0F, 40.0F);
    RainImpact imp{};
    std::uint32_t t = 0;
    int events = 0;
    auto feed = [&](float mv) {
        const auto raw = static_cast<std::uint16_t>(std::fmax(0.0F, std::fmin(4095.0F, std::round(mv / RainDetector::kMvPerCount))));
        if (rd.add(raw, t, imp)) ++events;
        t += 20;
    };
    for (int i = 0; i < 5000; ++i) feed(1650.0F);                   // 0.1 s idle
    for (int i = 0; i < 200; ++i) {                                  // 4 ms decaying ring, 400 mV peak
        const float u = static_cast<float>(i) * 20e-6F;
        feed(1650.0F + 400.0F * std::exp(-u / 0.6e-3F) * std::cos(2.0F * kPi * 3000.0F * u));
    }
    for (int i = 0; i < 100; ++i) feed(1650.0F);
    TEST_ASSERT_EQUAL_INT(1, events);
    TEST_ASSERT_UINT16_WITHIN(15, 400, imp.peak_mv);
    TEST_ASSERT_TRUE(imp.width_us > 500 && imp.width_us < 4000);
    TEST_ASSERT_FALSE(imp.clipped);
    for (int i = 0; i < 50; ++i) feed(3400.0F);                      // hail: rail-to-rail
    for (int i = 0; i < 100; ++i) feed(1650.0F);
    TEST_ASSERT_EQUAL_INT(2, events);
    TEST_ASSERT_TRUE(imp.clipped);
}

void test_rain_detector_ignores_burst_window(void) {
    RainDetector rd(50000.0F, 40.0F);
    RainImpact imp{};
    std::uint32_t t = 0;
    int events = 0;
    auto feed = [&](float mv, bool blank) {
        const auto raw = static_cast<std::uint16_t>(std::round(mv / RainDetector::kMvPerCount));
        if (rd.add(raw, t, imp, blank)) ++events;
        t += 20;
    };
    for (int i = 0; i < 5000; ++i) feed(1650.0F, false);
    // 40 kHz burst pickup aliased to 10 kHz, 200 mV, during a 0.4 ms capture + 1 ms ring-down window
    for (int i = 0; i < 85; ++i) {
        feed(1650.0F + 200.0F * std::sin(2.0F * kPi * 10000.0F * static_cast<float>(i) * 20e-6F), true);
    }
    for (int i = 0; i < 100; ++i) feed(1650.0F, false);
    TEST_ASSERT_EQUAL_INT(0, events);
    TEST_ASSERT_FLOAT_WITHIN(2.0F, 1650.0F, rd.baseline_mv());
    // an impact that is still ringing when a burst starts is dropped, the next clean one is counted
    for (int i = 0; i < 10; ++i) feed(2050.0F, false);
    for (int i = 0; i < 85; ++i) feed(1650.0F, true);
    for (int i = 0; i < 100; ++i) feed(1650.0F, false);
    TEST_ASSERT_EQUAL_INT(0, events);
    for (int i = 0; i < 10; ++i) feed(2050.0F, false);
    for (int i = 0; i < 100; ++i) feed(1650.0F, false);
    TEST_ASSERT_EQUAL_INT(1, events);
}

void test_register_bank_protocol(void) {
    RegisterBank bank({1, 2, 3});
    std::uint8_t buf[64];
    TEST_ASSERT_EQUAL(1, bank.read(kWhoAmI, buf, sizeof buf));
    TEST_ASSERT_EQUAL_HEX8(kWhoAmIValue, buf[0]);
    TEST_ASSERT_FALSE(bank.irq_level());

    WindBlock w{};
    w.seq = 7;
    w.tof_ps[kSN] = 291500000U;
    w.flags[kEW] = kPathLowCorr;
    bank.publish_wind(w);
    TEST_ASSERT_TRUE(bank.irq_level());
    TEST_ASSERT_EQUAL(3, bank.read(kStatus, buf, sizeof buf));   // status LE + CRC-8
    TEST_ASSERT_EQUAL_HEX8(kStWindNew, buf[0] & kStWindNew);
    TEST_ASSERT_EQUAL_HEX8(crc8(buf, 2), buf[2]);
    const std::size_t n = bank.read(kWind, buf, sizeof buf);
    WindBlock got{};
    TEST_ASSERT_TRUE(decode(buf, n, got));
    TEST_ASSERT_EQUAL_UINT32(291500000U, got.tof_ps[kSN]);
    TEST_ASSERT_EQUAL_UINT8(kPathLowCorr, got.flags[kEW]);
    TEST_ASSERT_FALSE(bank.irq_level());
    buf[5] ^= 0x01;                                    // a flipped bit on the cable is caught by the CRC
    TEST_ASSERT_FALSE(decode(buf, n, got));

    bank.set_now_ms(1000);
    bank.push_rain({0, 412, 1500, false});
    bank.push_strike(1, 12, 77000, false, 1000);
    bank.push_strike(2, 0, 0, true, 1100);
    bank.set_now_ms(1250);
    TEST_ASSERT_TRUE(bank.irq_level());
    TEST_ASSERT_EQUAL(1, bank.read(kRainCount, buf, sizeof buf));
    TEST_ASSERT_EQUAL_UINT8(1, buf[0]);
    RainEvent re{};
    TEST_ASSERT_TRUE(decode(buf, bank.read(kRainPop, buf, sizeof buf), re));
    TEST_ASSERT_EQUAL_UINT16(412, re.peak_mv);
    TEST_ASSERT_EQUAL_UINT32(250, re.age_ms);
    StrikeEvent se{};
    TEST_ASSERT_TRUE(decode(buf, bank.read(kStrikePop, buf, sizeof buf), se));
    TEST_ASSERT_EQUAL_UINT8(1, se.kind);
    TEST_ASSERT_EQUAL_UINT8(12, se.distance_km);
    TEST_ASSERT_EQUAL_UINT32(250, se.age_ms);
    TEST_ASSERT_TRUE(decode(buf, bank.read(kStrikePop, buf, sizeof buf), se));
    TEST_ASSERT_EQUAL_UINT8(1, se.during_burst);
    TEST_ASSERT_FALSE(bank.irq_level());

    // config: only valid, CRC-sealed, in-range blocks are accepted
    ConfigBlock c = bank.config();
    c.quads_per_s = 8;
    seal(c);
    std::uint8_t wr[1 + sizeof(ConfigBlock)] = {kConfig};
    std::memcpy(wr + 1, &c, sizeof c);
    bank.write(wr, sizeof wr);
    TEST_ASSERT_EQUAL_UINT8(8, bank.config().quads_per_s);
    c.quads_per_s = 0;   // bursts paused is a valid setting
    seal(c);
    std::memcpy(wr + 1, &c, sizeof c);
    bank.write(wr, sizeof wr);
    TEST_ASSERT_EQUAL_UINT8(0, bank.config().quads_per_s);
    c.quads_per_s = 50;
    seal(c);
    std::memcpy(wr + 1, &c, sizeof c);
    bank.write(wr, sizeof wr);
    TEST_ASSERT_EQUAL_UINT8(0, bank.config().quads_per_s);

    const std::uint8_t cmd[2] = {kCommand, kCmdEnterBootloader};
    bank.write(cmd, 2);
    TEST_ASSERT_EQUAL(kCmdEnterBootloader, bank.take_command());
    TEST_ASSERT_EQUAL(kCmdNone, bank.take_command());
}

void test_register_bank_raw_capture_protocol(void) {
    RegisterBank bank({0, 5, 0});
    std::uint8_t buf[64];
    const std::uint8_t req[3] = {kRawCommand, 2, 3};
    bank.write(req, sizeof req);
    RawInfo info{};
    TEST_ASSERT_TRUE(decode(buf, bank.read(kRawInfo, buf, sizeof buf), info));
    TEST_ASSERT_EQUAL_UINT8(kRawRequested, info.state);
    TEST_ASSERT_EQUAL_UINT8(2, info.channel);
    TEST_ASSERT_EQUAL_UINT8(3, info.gain);

    std::uint8_t channel = 0, gain = 0;
    TEST_ASSERT_TRUE(bank.take_raw_request(channel, gain));
    TEST_ASSERT_EQUAL_UINT8(2, channel);
    TEST_ASSERT_EQUAL_UINT8(3, gain);
    TEST_ASSERT_FALSE(bank.take_raw_request(channel, gain));

    std::uint16_t samples[kRawSampleCount];
    for (std::size_t i = 0; i < kRawSampleCount; ++i) samples[i] = static_cast<std::uint16_t>((i * 7U + 13U) & 0x0FFFU);
    bank.publish_raw(channel, gain, samples, kRawSampleCount);
    TEST_ASSERT_TRUE(decode(buf, bank.read(kRawInfo, buf, sizeof buf), info));
    TEST_ASSERT_EQUAL_UINT8(kRawReady, info.state);
    TEST_ASSERT_EQUAL_UINT16(1, info.sequence);
    TEST_ASSERT_EQUAL_UINT16(kRawSampleCount, info.sample_count);

    for (std::size_t index : {std::size_t(0), std::size_t(1), kRawChunkCount - 1}) {
        const std::uint8_t sel[2] = {kRawChunk, static_cast<std::uint8_t>(index)};
        bank.write(sel, sizeof sel);
        TEST_ASSERT_EQUAL(kRawChunkWireSize, bank.read(kRawChunk, buf, sizeof buf));
        TEST_ASSERT_EQUAL_UINT8(index, buf[0]);
        const std::size_t offset = index * kRawChunkPayload;
        const std::size_t expect_len = std::min(kRawChunkPayload, kRawSampleCount * 2 - offset);
        TEST_ASSERT_EQUAL_UINT8(expect_len, buf[1]);
        TEST_ASSERT_EQUAL_UINT16(crc16_ccitt(buf, 2 + kRawChunkPayload),
                                 static_cast<std::uint16_t>(buf[30] | (buf[31] << 8)));
        for (std::size_t i = 0; i + 1 < expect_len; i += 2) {
            const std::size_t si = (offset + i) / 2;
            TEST_ASSERT_EQUAL_UINT16(samples[si], static_cast<std::uint16_t>(buf[2 + i] | (buf[2 + i + 1] << 8)));
        }
    }

    // A normal wind publish/read still works after the diagnostic capture: acquisition is not left stopped.
    WindBlock w{};
    w.seq = 99;
    bank.publish_wind(w);
    WindBlock got{};
    TEST_ASSERT_TRUE(decode(buf, bank.read(kWind, buf, sizeof buf), got));
    TEST_ASSERT_EQUAL_UINT32(99, got.seq);

    const std::uint8_t bad[3] = {kRawCommand, 4, 3};
    bank.write(bad, sizeof bad);
    TEST_ASSERT_TRUE(decode(buf, bank.read(kRawInfo, buf, sizeof buf), info));
    TEST_ASSERT_EQUAL_UINT8(kRawError, info.state);
    TEST_ASSERT_EQUAL_UINT8(kRawErrBadChannel, info.error);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_crc8_matches_sensirion_vector);
    RUN_TEST(test_arrival_is_gain_invariant);
    RUN_TEST(test_reciprocal_delay_is_subsample_and_slip_free);
    RUN_TEST(test_wind_end_to_end_on_a_direct_path);
    RUN_TEST(test_noise_floor_ignores_transmit_burst);
    RUN_TEST(test_no_echo_clipping_and_gain_control);
    RUN_TEST(test_rain_detector_impacts);
    RUN_TEST(test_rain_detector_ignores_burst_window);
    RUN_TEST(test_register_bank_protocol);
    RUN_TEST(test_register_bank_raw_capture_protocol);
    return UNITY_END();
}
