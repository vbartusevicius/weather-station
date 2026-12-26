#include "RegisterBank.hpp"

#include <algorithm>
#include <cstring>

namespace crown {

namespace {
template <typename T>
std::size_t copy_out(const T& v, std::uint8_t* out, std::size_t max) {
    const std::size_t n = std::min(sizeof(T), max);
    std::memcpy(out, &v, n);
    return n;
}
}  // namespace

void RegisterBank::defaults() {
    config_ = ConfigBlock{};
    config_.quads_per_s = 4;
    config_.burst_cycles = 4;
    config_.as3935_outdoor = 1;
    config_.as3935_min_strikes = 1;
    config_.rain_trigger_mv = 40;
    seal(config_);
    seal(wind_);
    seal(diag_);
}

void RegisterBank::publish_wind(const WindBlock& w) {
    wind_ = w;
    seal(wind_);
    status_ |= kStWindNew;
}

void RegisterBank::push_rain(const RainImpact& r) {
    rain_.push({r, now_ms_});
    status_ |= kStRainPending;
}

void RegisterBank::push_strike(std::uint8_t kind, std::uint8_t distance_km, std::uint32_t energy, bool during_burst,
                               std::uint32_t t_ms) {
    StampedStrike s{};
    s.e.kind = kind;
    s.e.distance_km = distance_km;
    s.e.energy = energy;
    s.e.during_burst = during_burst ? 1 : 0;
    s.t_ms = t_ms;
    strikes_.push(s);
    status_ |= kStStrikePending;
}

void RegisterBank::publish_diag(const DiagBlock& d) {
    diag_ = d;
    seal(diag_);
}


bool RegisterBank::take_raw_request(std::uint8_t& channel, std::uint8_t& gain) {
    if (!raw_pending_) {
        return false;
    }
    raw_pending_ = false;
    channel = raw_channel_;
    gain = raw_gain_;
    return true;
}

void RegisterBank::publish_raw(std::uint8_t channel, std::uint8_t gain, const std::uint16_t* samples, std::size_t n) {
    raw_channel_ = channel;
    raw_gain_ = gain;
    raw_error_ = kRawErrNone;
    const std::size_t count = std::min(n, kRawSampleCount);
    for (std::size_t i = 0; i < count; ++i) {
        raw_samples_[i] = samples[i] & 0x0FFFU;
    }
    for (std::size_t i = count; i < kRawSampleCount; ++i) {
        raw_samples_[i] = 0;
    }
    ++raw_sequence_;
    raw_state_ = kRawReady;
}

void RegisterBank::fail_raw(std::uint8_t channel, std::uint8_t gain, RawCaptureError error) {
    raw_channel_ = channel;
    raw_gain_ = gain;
    raw_error_ = error;
    raw_state_ = kRawError;
}

void RegisterBank::set_status_bit(StatusBits bit, bool on) {
    status_ = static_cast<std::uint16_t>(on ? (status_ | bit) : (status_ & ~bit));
}

std::size_t RegisterBank::read(std::uint8_t reg, std::uint8_t* out, std::size_t max) {
    switch (reg) {
        case kWhoAmI:
            return copy_out(kWhoAmIValue, out, max);
        case kVersion: {
            const std::uint8_t v[4] = {kProtocolVersion, version_.major, version_.minor, version_.patch};
            const std::size_t n = std::min<std::size_t>(4, max);
            std::memcpy(out, v, n);
            return n;
        }
        case kStatus: {
            // read together with burst-time crosstalk on the cable, so it is CRC-protected like the blocks
            const std::uint8_t s[3] = {static_cast<std::uint8_t>(status_), static_cast<std::uint8_t>(status_ >> 8),
                                       crc8(reinterpret_cast<const std::uint8_t*>(&status_), 2)};
            const std::size_t n = std::min<std::size_t>(3, max);
            std::memcpy(out, s, n);
            return n;
        }
        case kWind:
            status_ &= static_cast<std::uint16_t>(~kStWindNew);
            return copy_out(wind_, out, max);
        case kRainCount:
            return copy_out(static_cast<std::uint8_t>(rain_.size()), out, max);
        case kRainPop: {
            StampedRain s{};
            RainEvent e{};
            if (rain_.pop(s)) {
                e.age_ms = now_ms_ - s.t_ms;
                e.peak_mv = s.r.peak_mv;
                e.width_us = s.r.width_us;
                e.flags = s.r.clipped ? 1 : 0;
            }
            if (rain_.size() == 0) {
                status_ &= static_cast<std::uint16_t>(~kStRainPending);
            }
            seal(e);
            return copy_out(e, out, max);
        }
        case kStrikeCount:
            return copy_out(static_cast<std::uint8_t>(strikes_.size()), out, max);
        case kStrikePop: {
            StampedStrike s{};
            StrikeEvent e{};
            if (strikes_.pop(s)) {
                e = s.e;
                e.age_ms = now_ms_ - s.t_ms;
            }
            if (strikes_.size() == 0) {
                status_ &= static_cast<std::uint16_t>(~kStStrikePending);
            }
            seal(e);
            return copy_out(e, out, max);
        }
        case kDiag:
            return copy_out(diag_, out, max);
        case kConfig:
            return copy_out(config_, out, max);
        case kRawInfo: {
            RawInfo info{};
            info.state = static_cast<std::uint8_t>(raw_state_);
            info.channel = raw_channel_;
            info.gain = raw_gain_;
            info.error = raw_error_;
            info.sequence = raw_sequence_;
            info.sample_count = raw_state_ == kRawReady ? kRawSampleCount : 0;
            seal(info);
            return copy_out(info, out, max);
        }
        case kRawChunk: {
            if (max < kRawChunkWireSize) {
                return 0;
            }
            std::memset(out, 0, kRawChunkWireSize);
            const std::size_t index = raw_chunk_index_;
            const std::size_t byte_count = kRawSampleCount * 2;
            const std::size_t offset = index * kRawChunkPayload;
            const std::size_t valid = (raw_state_ == kRawReady && index < kRawChunkCount && offset < byte_count)
                                          ? std::min(kRawChunkPayload, byte_count - offset)
                                          : 0;
            out[0] = static_cast<std::uint8_t>(index);
            out[1] = static_cast<std::uint8_t>(valid);
            for (std::size_t i = 0; i < valid; ++i) {
                const std::size_t byte_index = offset + i;
                const std::uint16_t sample = raw_samples_[byte_index / 2];
                out[2 + i] = static_cast<std::uint8_t>((byte_index & 1U) ? (sample >> 8) : sample);
            }
            const std::uint16_t crc = crc16_ccitt(out, 2 + kRawChunkPayload);
            out[30] = static_cast<std::uint8_t>(crc);
            out[31] = static_cast<std::uint8_t>(crc >> 8);
            return kRawChunkWireSize;
        }
        default:
            return 0;
    }
}

void RegisterBank::write(const std::uint8_t* data, std::size_t len) {
    if (len < 2) {
        return;
    }
    const std::uint8_t reg = data[0];
    if (reg == kCommand) {
        command_ = static_cast<Command>(data[1]);
        if (command_ == kCmdClearFifos) {
            rain_.clear();
            strikes_.clear();
            status_ &= static_cast<std::uint16_t>(~(kStRainPending | kStStrikePending));
        }
    } else if (reg == kRawCommand && len == 3) {
        raw_channel_ = data[1];
        raw_gain_ = data[2];
        raw_error_ = kRawErrNone;
        if (raw_channel_ > 3) {
            fail_raw(raw_channel_, raw_gain_, kRawErrBadChannel);
        } else if (raw_gain_ > 4) {
            fail_raw(raw_channel_, raw_gain_, kRawErrBadGain);
        } else {
            raw_pending_ = true;
            raw_state_ = kRawRequested;
        }
    } else if (reg == kRawChunk && len == 2) {
        raw_chunk_index_ = data[1];
    } else if (reg == kConfig && len - 1 == sizeof(ConfigBlock)) {
        ConfigBlock c{};
        std::memcpy(&c, data + 1, sizeof(c));
        if (valid(c) && c.quads_per_s <= 10 && c.burst_cycles >= 4 && c.burst_cycles <= 16) {
            config_ = c;
        }
    }
}

Command RegisterBank::take_command() {
    const Command c = command_;
    command_ = kCmdNone;
    return c;
}

bool RegisterBank::irq_level() const {
    return (status_ & (kStWindNew | kStRainPending | kStStrikePending)) != 0;
}

}  // namespace crown
