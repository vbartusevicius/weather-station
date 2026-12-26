#!/usr/bin/env python3
"""Compute ultrasonic echo SNR from a station `us raw` / `/api/diag/us-raw` CSV.

Default windows match the crown capture: echo search 115-280 us, noise floor 300-400 us. The noise-window mean is
used as the ADC baseline so the VREF/2 offset does not inflate the RMS values.
"""

import argparse
import csv
import json
import math
from pathlib import Path


def read_capture(path):
    rows = [r for r in csv.reader(Path(path).read_text().splitlines()) if r]
    if len(rows) < 4 or rows[0] != ["fs_hz", "channel", "gain", "sample_count"] or rows[2] != ["index", "adc_count"]:
        raise ValueError("not a us-raw CSV")
    fs_hz = float(rows[1][0])
    channel = int(rows[1][1])
    gain = int(rows[1][2])
    count = int(rows[1][3])
    samples = [0] * count
    for row in rows[3:]:
        i, value = int(row[0]), int(row[1])
        if not 0 <= i < count or not 0 <= value <= 4095:
            raise ValueError(f"bad sample row {row}")
        samples[i] = value
    return fs_hz, channel, gain, samples


def window(samples, fs_hz, start_us, end_us):
    a = max(0, round(start_us * 1e-6 * fs_hz))
    b = min(len(samples), round(end_us * 1e-6 * fs_hz))
    if b <= a:
        raise ValueError("empty analysis window")
    return samples[a:b]


def rms(values):
    return math.sqrt(sum(v * v for v in values) / len(values))


def snr(samples, fs_hz, signal_start_us=115.0, signal_end_us=280.0, noise_start_us=300.0, noise_end_us=400.0):
    sig_raw = window(samples, fs_hz, signal_start_us, signal_end_us)
    noise_raw = window(samples, fs_hz, noise_start_us, noise_end_us)
    baseline = sum(noise_raw) / len(noise_raw)
    sig = [v - baseline for v in sig_raw]
    noise = [v - baseline for v in noise_raw]
    noise_rms = rms(noise)
    signal_rms = rms(sig)
    ratio = math.inf if noise_rms == 0.0 else signal_rms / noise_rms
    return {
        "snr_db": math.inf if noise_rms == 0.0 else 20.0 * math.log10(ratio),
        "signal_rms_counts": signal_rms,
        "noise_rms_counts": noise_rms,
        "baseline_counts": baseline,
        "signal_window_us": [signal_start_us, signal_end_us],
        "noise_window_us": [noise_start_us, noise_end_us],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--signal-start-us", type=float, default=115.0)
    ap.add_argument("--signal-end-us", type=float, default=280.0)
    ap.add_argument("--noise-start-us", type=float, default=300.0)
    ap.add_argument("--noise-end-us", type=float, default=400.0)
    args = ap.parse_args()
    fs_hz, channel, gain, samples = read_capture(args.csv)
    out = snr(samples, fs_hz, args.signal_start_us, args.signal_end_us, args.noise_start_us, args.noise_end_us)
    out.update({"fs_hz": fs_hz, "channel": channel, "gain": gain, "sample_count": len(samples)})
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
