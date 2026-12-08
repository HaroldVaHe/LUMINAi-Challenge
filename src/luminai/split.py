"""Group-aware train/test splitting.

Bursts from the same capture group share a receiver session and may even be the
same physical transmission (overlapping files), so whole groups move to one
side of the split. Only aircraft present in at least two groups can therefore
appear in both training and test data.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from .dataset import Detection, address_group_counts


@dataclass(frozen=True)
class SplitInfo:
    """What the split did, for reporting in the presentation."""

    test_group_ids: tuple[int, ...]
    dropped_addresses: tuple[str, ...]
    per_address: dict[str, dict[str, int]]


def split_by_group(
    detections: list[Detection],
    test_fraction: float = 0.3,
    seed: int = 0,
    min_test: int = 1,
    min_train: int = 1,
    min_groups: int = 2,
) -> tuple[list[Detection], list[Detection], SplitInfo]:
    """Split bursts into train/test by capture group.

    For every aircraft with at least ``min_groups`` groups, one group is moved
    to the test side: the group whose burst count is closest to
    ``test_fraction`` of that aircraft's bursts. Groups are shared between
    aircraft, so a candidate is only chosen if it leaves every aircraft at
    least one training group. Aircraft that end up with only one side are
    dropped and reported.
    """
    if not detections:
        raise ValueError("no detections to split")

    counts = address_group_counts(detections)
    rng = np.random.default_rng(seed)
    test_groups: set[int] = set()

    # Fewest groups first: the hardest aircraft get to pick before the test
    # side fills up.
    eligible = {
        icao: groups for icao, groups in counts.items() if len(groups) >= min_groups
    }
    order = sorted(
        eligible,
        key=lambda icao: (len(eligible[icao]), -sum(eligible[icao].values()), icao),
    )

    for icao in order:
        per_group = eligible[icao]
        if any(group in test_groups for group in per_group):
            continue
        target = max(min_test, test_fraction * sum(per_group.values()))
        tie_break = {group: float(rng.random()) for group in per_group}
        candidates = sorted(
            per_group,
            key=lambda group: (
                abs(per_group[group] - target),
                per_group[group],
                tie_break[group],
            ),
        )
        for group in candidates:
            if per_group[group] < min_test:
                continue
            if _leaves_a_training_group(test_groups | {group}, counts, min_groups):
                test_groups.add(group)
                break

    train = [detection for detection in detections if detection.group not in test_groups]
    test = [detection for detection in detections if detection.group in test_groups]

    train_counts = _count_by_address(train)
    test_counts = _count_by_address(test)
    keep = {
        icao
        for icao in counts
        if train_counts.get(icao, 0) >= min_train and test_counts.get(icao, 0) >= min_test
    }
    train = [detection for detection in train if detection.icao in keep]
    test = [detection for detection in test if detection.icao in keep]

    per_address: dict[str, dict[str, int]] = {}
    train_groups = _groups_by_address(train)
    test_groups_per_address = _groups_by_address(test)
    for icao in sorted(keep):
        per_address[icao] = {
            "train_bursts": train_counts.get(icao, 0),
            "test_bursts": test_counts.get(icao, 0),
            "train_groups": len(train_groups.get(icao, set())),
            "test_groups": len(test_groups_per_address.get(icao, set())),
        }

    info = SplitInfo(
        test_group_ids=tuple(sorted(test_groups)),
        dropped_addresses=tuple(sorted(set(counts) - keep)),
        per_address=per_address,
    )
    return train, test, info


def limit_per_class(
    detections: list[Detection], max_per_class: int, seed: int = 0
) -> list[Detection]:
    """Keep at most ``max_per_class`` bursts per aircraft (for quick runs)."""
    if max_per_class <= 0:
        return detections
    rng = np.random.default_rng(seed)
    buckets: dict[str, list[Detection]] = defaultdict(list)
    for detection in detections:
        buckets[detection.icao].append(detection)

    kept: list[Detection] = []
    for icao in sorted(buckets):
        bucket = buckets[icao]
        index = rng.permutation(len(bucket))[:max_per_class]
        kept.extend(bucket[i] for i in sorted(index))
    return kept


def _leaves_a_training_group(
    proposal: set[int], counts: dict[str, dict[int, int]], min_groups: int
) -> bool:
    """True if every aircraft still has at least one group outside ``proposal``."""
    for per_group in counts.values():
        if len(per_group) < min_groups:
            continue
        if all(group in proposal for group in per_group):
            return False
    return True


def _count_by_address(detections: list[Detection]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for detection in detections:
        counts[detection.icao] += 1
    return dict(counts)


def _groups_by_address(detections: list[Detection]) -> dict[str, set[int]]:
    groups: dict[str, set[int]] = defaultdict(set)
    for detection in detections:
        groups[detection.icao].add(detection.group)
    return dict(groups)
