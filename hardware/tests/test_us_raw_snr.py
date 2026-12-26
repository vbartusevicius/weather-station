import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import us_raw_snr


def test_us_raw_snr_synthetic_signal_and_noise(tmp_path):
    fs = 2_000_000.0
    samples = []
    for i in range(800):
        t = i / fs
        noise = 10.0 * math.sin(2.0 * math.pi * 10_000.0 * t)
        signal = 1000.0 * math.sin(2.0 * math.pi * 40_000.0 * t) if 115e-6 <= t < 280e-6 else 0.0
        samples.append(round(2048 + signal + noise))

    got = us_raw_snr.snr(samples, fs)
    assert got["noise_rms_counts"] == pytest.approx(10.0 / math.sqrt(2.0), abs=0.25)
    assert got["snr_db"] == pytest.approx(40.0, abs=0.25)

    csv_path = tmp_path / "capture.csv"
    lines = ["fs_hz,channel,gain,sample_count", "2000000,2,3,800", "index,adc_count"]
    lines += [f"{i},{v}" for i, v in enumerate(samples)]
    csv_path.write_text("\n".join(lines) + "\n")
    fs2, ch, gain, parsed = us_raw_snr.read_capture(csv_path)
    assert (fs2, ch, gain, parsed) == (fs, 2, 3, samples)

