#pragma once
// Host-testable CAPTURE_RAW client state machine. The ESP-IDF I2C implementation adapts firmware/drivers/CrownLink
// to RawCaptureIo; native tests use a mock transport.

#include <cstddef>
#include <cstdint>
#include <string>

#include "crown_protocol.hpp"

namespace station {
namespace crown_link {

class RawCaptureIo {
public:
    virtual ~RawCaptureIo() = default;
    virtual bool write_capture(std::uint8_t channel, std::uint8_t gain) = 0;
    virtual bool read_info(crown::RawInfo& info) = 0;
    virtual bool read_chunk(std::uint8_t index, std::uint8_t out[crown::kRawChunkWireSize]) = 0;
    virtual void delay_ms(std::uint32_t ms) = 0;
    virtual std::uint32_t now_ms() const = 0;
};

enum class RawCaptureStatus : std::uint8_t {
    Ok,
    BadArgument,
    IoError,
    Timeout,
    CaptureError,
    CrcError,
    ChunkMissing,
};

struct RawCaptureResult {
    RawCaptureStatus status{RawCaptureStatus::IoError};
    std::uint8_t channel{0};
    std::uint8_t gain{0};
    std::uint8_t device_error{0};
    std::uint16_t sequence{0};
    std::uint32_t retries{0};
    std::uint32_t elapsed_ms{0};
};

RawCaptureResult capture_raw(RawCaptureIo& io, std::uint8_t channel, std::uint8_t gain, std::uint16_t* samples,
                             std::size_t capacity, std::uint32_t timeout_ms = 2000);
std::string raw_capture_csv(std::uint8_t channel, std::uint8_t gain, const std::uint16_t* samples, std::size_t n,
                            float fs_hz = 2000000.0F);
const char* raw_capture_status_text(RawCaptureStatus status);

}  // namespace crown_link
}  // namespace station
