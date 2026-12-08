"""Read whole DF17 bursts from the raw ``.c64`` files.

At 4 MS/s a burst is 120 us: 32 preamble samples followed by 448 data samples
(112 bits at four samples per bit). Raw files hold headerless little-endian
complex 32-bit floats (``<c8``), so sample ``n`` starts at byte ``8 * n``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .dataset import DEFAULT_ROOT, Detection

PREAMBLE_SAMPLES = 32
DATA_SAMPLES = 448
BURST_SAMPLES = PREAMBLE_SAMPLES + DATA_SAMPLES
SAMPLE_BYTES = 8


def read_burst(
    detection: Detection,
    root: str | Path = DEFAULT_ROOT,
    length: int = BURST_SAMPLES,
) -> np.ndarray:
    """Return the IQ samples of one detected burst."""
    path = Path(root) / detection.recording.filename
    index = detection.file_index
    if index < 0:
        raise ValueError(f"detection {detection.id}: negative file index {index}")
    iq = np.fromfile(path, dtype="<c8", count=length, offset=SAMPLE_BYTES * index)
    if iq.size != length:
        raise ValueError(
            f"detection {detection.id}: read {iq.size} of {length} samples "
            f"from {path.name} at index {index}"
        )
    return iq


def read_bursts(
    detections: list[Detection],
    root: str | Path = DEFAULT_ROOT,
    length: int = BURST_SAMPLES,
) -> np.ndarray:
    """Read many bursts into an ``(n_bursts, length)`` complex array."""
    bursts = np.empty((len(detections), length), dtype=np.complex64)
    for row, detection in enumerate(detections):
        bursts[row] = read_burst(detection, root=root, length=length)
    return bursts
