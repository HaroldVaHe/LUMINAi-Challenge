"""Feature extractors turning one burst into a numeric vector.

Each function takes a complex IQ burst of ``BURST_SAMPLES`` samples and returns
a 1-D float array. Combine named sets with a comma-separated string, e.g.
``extract_features(bursts, "preamble_mag,preamble_phase")``.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .bursts import PREAMBLE_SAMPLES


def _normalize_peak(values: np.ndarray) -> np.ndarray:
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0 else values


def magnitude_trace(burst: np.ndarray) -> np.ndarray:
    """Peak-normalised magnitude of all 480 samples."""
    return _normalize_peak(np.abs(burst)).astype(np.float32)


def preamble_magnitude(burst: np.ndarray) -> np.ndarray:
    """Peak-normalised magnitude of the 8 us preamble (32 samples).

    The peak is taken from the preamble itself, not from the whole burst.
    Normalising by the whole-burst peak would let the data block (which
    carries the ICAO address bits) change the scale of a supposedly
    preamble-only feature, which is a subtle form of leakage.
    """
    preamble = np.abs(burst[:PREAMBLE_SAMPLES])
    return _normalize_peak(preamble).astype(np.float32)


def power_spectrum(burst: np.ndarray, nfft: int = 512) -> np.ndarray:
    """Log power spectrum of the whole burst in dB, centred on 0 Hz."""
    windowed = (burst * np.hanning(burst.size)).astype(np.complex128)
    power = np.abs(np.fft.fftshift(np.fft.fft(windowed, n=nfft))) ** 2
    power /= power.max() if power.max() > 0 else 1.0
    return (10.0 * np.log10(power + 1e-12)).astype(np.float32)


def preamble_spectrum(burst: np.ndarray, nfft: int = 64) -> np.ndarray:
    """Log power spectrum of the preamble, giving a coarse pulse shape."""
    windowed = (burst[:PREAMBLE_SAMPLES] * np.hanning(PREAMBLE_SAMPLES)).astype(
        np.complex128
    )
    power = np.abs(np.fft.fftshift(np.fft.fft(windowed, n=nfft))) ** 2
    power /= power.max() if power.max() > 0 else 1.0
    return (10.0 * np.log10(power + 1e-12)).astype(np.float32)


def preamble_phase_increments(burst: np.ndarray) -> np.ndarray:
    """Sample-to-sample phase change across the preamble, in radians.

    A carrier offset and transmitter-specific phase behaviour show up as
    non-zero increments; differencing removes the unknown absolute phase.
    """
    phase = np.unwrap(np.angle(burst[:PREAMBLE_SAMPLES]))
    return np.diff(phase).astype(np.float32)


def preamble_pulses_mean(burst: np.ndarray) -> np.ndarray:
    """Mean magnitude of the four preamble pulses (four features)."""
    magnitude = np.abs(burst[:PREAMBLE_SAMPLES])
    pulses = np.array_split(magnitude, 8)[::2]  # 0.5 us pulses are 2 samples
    return np.array([float(pulse.mean()) for pulse in pulses], dtype=np.float32)


FEATURE_SETS: dict[str, tuple[object, str]] = {
    "magnitude": (magnitude_trace, "480 peak-normalised magnitude samples"),
    "preamble_mag": (preamble_magnitude, "32 peak-normalised preamble samples"),
    "spectrum": (power_spectrum, "512-bin log power spectrum of the burst"),
    "preamble_spectrum": (preamble_spectrum, "64-bin log power spectrum of the preamble"),
    "preamble_phase": (preamble_phase_increments, "31 phase increments across the preamble"),
    "preamble_pulses": (preamble_pulses_mean, "mean magnitude of the four preamble pulses"),
}


def extract_features(
    bursts: np.ndarray, names: str | Sequence[str] = "preamble_mag"
) -> np.ndarray:
    """Build a feature matrix from an ``(n_bursts, 480)`` array of bursts."""
    if isinstance(names, str):
        names = [name.strip() for name in names.split(",") if name.strip()]
    unknown = set(names) - set(FEATURE_SETS)
    if unknown:
        raise KeyError(f"unknown feature set(s): {sorted(unknown)}")
    if not names:
        raise ValueError("no feature sets requested")
    if len(bursts) == 0:
        width = sum(len(FEATURE_SETS[name][0](np.zeros(480, dtype=np.complex64))) for name in names)
        return np.empty((0, width), dtype=np.float32)

    blocks = [
        np.concatenate([FEATURE_SETS[name][0](burst) for name in names])
        for burst in bursts
    ]
    return np.stack(blocks).astype(np.float32)
