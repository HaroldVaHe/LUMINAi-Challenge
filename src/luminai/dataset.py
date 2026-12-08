"""Read the recording index and build the labelled burst list.

The SQLite file joins one row per IQ file (``recordings``) with one row per
detected burst (``detections``). Times are Unix timestamps in seconds.
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass, replace
from math import inf
from pathlib import Path

DEFAULT_ROOT = Path("iq_recordings")


@dataclass(frozen=True)
class Recording:
    """One IQ file and its metadata from the ``recordings`` table."""

    id: str
    icao: str
    filename: str
    start_time: float
    end_time: float
    sample_rate: float
    center_frequency: float
    sample_count: int
    pre_roll_truncated: bool = False
    post_roll_truncated: bool = False
    group: int = -1

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass(frozen=True)
class Detection:
    """One indexed burst and the recording it lives in."""

    id: int
    recording: Recording
    timestamp: float
    sample_offset: int
    message: str

    @property
    def group(self) -> int:
        return self.recording.group

    @property
    def icao(self) -> str:
        return message_address(self.message)

    @property
    def file_index(self) -> int:
        """First sample of the burst relative to the start of its file.

        ``sample_offset`` counts from the start of the *receiver stream*, not
        the file, so it must not be used as a file offset.
        """
        return round(
            (self.timestamp - self.recording.start_time) * self.recording.sample_rate
        )


def is_df17(message: str) -> bool:
    """True if the first five bits of the Mode S message encode DF17."""
    return bool(message) and len(message) >= 28 and int(message[:2], 16) >> 3 == 17


def message_address(message: str) -> str:
    """24-bit aircraft address (six hex digits) claimed by the message."""
    return message[2:8].upper()


def capture_groups(recordings: list[Recording]) -> list[Recording]:
    """Assign a group number to every recording, merging overlapping files.

    Two files overlap when their [start, end] intervals intersect. Overlap is
    transitive, so a chain of overlapping files ends up in one group. Files in
    the same group may contain the very same burst, so keep groups together
    when splitting train and test data.
    """
    ordered = sorted(recordings, key=lambda recording: recording.start_time)
    grouped: list[Recording] = []
    group = -1
    reach = -inf
    for recording in ordered:
        if recording.start_time > reach:
            group += 1
            reach = recording.end_time
        else:
            reach = max(reach, recording.end_time)
        grouped.append(replace(recording, group=group))
    return grouped


def load_dataset(
    root: str | Path = DEFAULT_ROOT, df17_only: bool = True
) -> tuple[list[Recording], list[Detection]]:
    """Load recordings and detections from ``recordings.sqlite3``.

    Returns recordings sorted by start time (with capture-group numbers) and
    detections sorted by timestamp. With ``df17_only`` (the default) only
    extended squitters are kept.
    """
    root = Path(root)
    with sqlite3.connect(root / "recordings.sqlite3") as db:
        db.row_factory = sqlite3.Row

        recordings = []
        for row in db.execute("SELECT * FROM recordings ORDER BY start_time"):
            end = row["end_time"]
            if end is None:
                end = row["start_time"] + (row["sample_count"] or 0) / row["sample_rate"]
            recordings.append(
                Recording(
                    id=row["id"],
                    icao=row["icao"].upper(),
                    filename=row["filename"],
                    start_time=row["start_time"],
                    end_time=end,
                    sample_rate=row["sample_rate"],
                    center_frequency=row["center_frequency"],
                    sample_count=row["sample_count"] or 0,
                    pre_roll_truncated=bool(row["pre_roll_truncated"]),
                    post_roll_truncated=bool(row["post_roll_truncated"]),
                )
            )
        recordings = capture_groups(recordings)
        by_id = {recording.id: recording for recording in recordings}

        detections = []
        for row in db.execute("SELECT * FROM detections ORDER BY timestamp, id"):
            message = (row["message"] or "").upper()
            if df17_only and not is_df17(message):
                continue
            detections.append(
                Detection(
                    id=row["id"],
                    recording=by_id[row["recording_id"]],
                    timestamp=row["timestamp"],
                    sample_offset=row["sample_offset"],
                    message=message,
                )
            )

    return recordings, detections


def address_group_counts(detections: list[Detection]) -> dict[str, dict[int, int]]:
    """Count detections per aircraft address and capture group."""
    counts: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for detection in detections:
        counts[detection.icao][detection.group] += 1
    return {icao: dict(groups) for icao, groups in counts.items()}


def dataset_summary(
    recordings: list[Recording], detections: list[Detection]
) -> dict[str, object]:
    """Headline numbers, matching the worksheet's dataset overview."""
    counts = address_group_counts(detections)
    return {
        "recordings": len(recordings),
        "detections": len(detections),
        "addresses": len(counts),
        "groups": len({recording.group for recording in recordings}),
        "addresses_in_multiple_groups": sum(
            1 for groups in counts.values() if len(groups) > 1
        ),
        "duration_s": sum(recording.duration for recording in recordings),
    }
