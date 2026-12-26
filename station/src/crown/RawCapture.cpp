#include "RawCapture.hpp"

#include <algorithm>
#include <cstdio>
#include <cstring>

namespace station {
namespace crown_link {

namespace {
constexpr std::size_t kBytes = crown::kRawSampleCount * 2;

std::size_t expected_payload(std::size_t index) {
    const std::size_t offset = index * crown::kRawChunkPayload;
    return offset >= kBytes ? 0 : std::min(crown::kRawChunkPayload, kBytes - offset);
}

bool valid_chunk(const std::uint8_t pkt[crown::kRawChunkWireSize], std::uint8_t index) {
    if (pkt[0] != index || pkt[1] != expected_payload(index)) {
        return false;
    }
    const std::uint16_t crc = crown::crc16_ccitt(pkt, 2 + crown::kRawChunkPayload);
    return pkt[30] == static_cast<std::uint8_t>(crc) && pkt[31] == static_cast<std::uint8_t>(crc >> 8);
}

bool elapsed_over(std::uint32_t start, std::uint32_t now, std::uint32_t timeout_ms) {
    return now - start > timeout_ms;
}
}  // namespace

RawCaptureResult capture_raw(RawCaptureIo& io, std::uint8_t channel, std::uint8_t gain, std::uint16_t* samples,
                             std::size_t capacity, std::uint32_t timeout_ms) {
    RawCaptureResult r{};
    r.channel = channel;
    r.gain = gain;
    if (channel > 3 || gain > 4 || samples == nullptr || capacity < crown::kRawSampleCount) {
        r.status = RawCaptureStatus::BadArgument;
        return r;
    }
    const std::uint32_t start = io.now_ms();
    if (!io.write_capture(channel, gain)) {
        r.status = RawCaptureStatus::IoError;
        return r;
    }

    crown::RawInfo info{};
    bool ready = false;
    bool any_info = false;
    while (!elapsed_over(start, io.now_ms(), timeout_ms)) {
        if (io.read_info(info)) {
            any_info = true;
            if (info.state == crown::kRawReady && info.channel == channel && info.gain == gain &&
                info.sample_count == crown::kRawSampleCount) {
                ready = true;
                break;
            }
            if (info.state == crown::kRawError) {
                r.status = RawCaptureStatus::CaptureError;
                r.device_error = info.error;
                r.elapsed_ms = io.now_ms() - start;
                return r;
            }
        }
        io.delay_ms(5);
    }
    if (!ready) {
        r.status = any_info ? RawCaptureStatus::Timeout : RawCaptureStatus::IoError;
        r.elapsed_ms = io.now_ms() - start;
        return r;
    }
    r.sequence = info.sequence;

    for (std::size_t index = 0; index < crown::kRawChunkCount; ++index) {
        const std::size_t payload = expected_payload(index);
        bool accepted = false;
        bool saw_packet = false;
        for (int attempt = 0; attempt < 3 && !accepted; ++attempt) {
            if (elapsed_over(start, io.now_ms(), timeout_ms)) {
                r.status = RawCaptureStatus::Timeout;
                r.elapsed_ms = io.now_ms() - start;
                return r;
            }
            std::uint8_t pkt[crown::kRawChunkWireSize]{};
            if (!io.read_chunk(static_cast<std::uint8_t>(index), pkt)) {
                ++r.retries;
                continue;
            }
            saw_packet = true;
            if (!valid_chunk(pkt, static_cast<std::uint8_t>(index))) {
                ++r.retries;
                continue;
            }
            const std::size_t offset = index * crown::kRawChunkPayload;
            for (std::size_t i = 0; i < payload; i += 2) {
                const std::size_t sample_index = (offset + i) / 2;
                samples[sample_index] = static_cast<std::uint16_t>(pkt[2 + i] | (pkt[2 + i + 1] << 8));
            }
            accepted = true;
        }
        if (!accepted) {
            r.status = saw_packet ? RawCaptureStatus::CrcError : RawCaptureStatus::ChunkMissing;
            r.elapsed_ms = io.now_ms() - start;
            return r;
        }
    }
    r.status = RawCaptureStatus::Ok;
    r.elapsed_ms = io.now_ms() - start;
    return r;
}

std::string raw_capture_csv(std::uint8_t channel, std::uint8_t gain, const std::uint16_t* samples, std::size_t n,
                            float fs_hz) {
    std::string out;
    out.reserve(64 + n * 10);
    char line[80];
    std::snprintf(line, sizeof line, "fs_hz,channel,gain,sample_count\n%.0f,%u,%u,%u\nindex,adc_count\n",
                  static_cast<double>(fs_hz), channel, gain, static_cast<unsigned>(n));
    out += line;
    for (std::size_t i = 0; i < n; ++i) {
        std::snprintf(line, sizeof line, "%u,%u\n", static_cast<unsigned>(i), samples[i] & 0x0FFFU);
        out += line;
    }
    return out;
}

const char* raw_capture_status_text(RawCaptureStatus status) {
    switch (status) {
        case RawCaptureStatus::Ok: return "ok";
        case RawCaptureStatus::BadArgument: return "bad channel/gain";
        case RawCaptureStatus::IoError: return "i2c error";
        case RawCaptureStatus::Timeout: return "timeout";
        case RawCaptureStatus::CaptureError: return "crown capture error";
        case RawCaptureStatus::CrcError: return "crc error";
        case RawCaptureStatus::ChunkMissing: return "chunk missing";
    }
    return "unknown";
}

}  // namespace crown_link
}  // namespace station
