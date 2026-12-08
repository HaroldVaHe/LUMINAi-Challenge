"""Split by capture group, extract features and evaluate a classifier.

Run from the repository root, for example:

    .\\.venv\\Scripts\\python.exe src\\train.py --features preamble_mag --model knn
    .\\.venv\\Scripts\\python.exe src\\train.py --features spectrum --model svm
    .\\.venv\\Scripts\\python.exe src\\train.py --list-features
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from luminai import (  # noqa: E402
    FEATURE_SETS,
    Detection,
    dataset_summary,
    evaluate_split,
    format_confusion,
    limit_per_class,
    load_dataset,
    split_by_group,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="iq_recordings", help="folder with the IQ data")
    parser.add_argument(
        "--features",
        default="magnitude",
        help="comma-separated feature sets (see --list-features)",
    )
    parser.add_argument("--model", choices=("knn", "svm"), default="knn")
    parser.add_argument("--k", type=int, default=3, help="neighbours for k-NN")
    parser.add_argument("--c", type=float, default=10.0, help="C for the SVM")
    parser.add_argument("--test-fraction", type=float, default=0.3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=0,
        help="cap bursts per aircraft on each side (0 = all)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=0,
        help="keep only the N most frequent aircraft (0 = all)",
    )
    parser.add_argument("--list-features", action="store_true")
    return parser.parse_args()


def top_addresses(detections: list[Detection], n: int) -> list[Detection]:
    """Keep bursts from the ``n`` most frequent aircraft."""
    counts = Counter(detection.icao for detection in detections)
    keep = {icao for icao, _ in counts.most_common(n)}
    return [detection for detection in detections if detection.icao in keep]


def main() -> None:
    args = parse_args()
    if args.list_features:
        for name, (_, description) in FEATURE_SETS.items():
            print(f"{name:20s} {description}")
        return

    recordings, detections = load_dataset(args.root)
    summary = dataset_summary(recordings, detections)
    print(
        "dataset: {detections} DF17 bursts, {addresses} addresses, "
        "{groups} capture groups".format(**summary)
    )

    if args.top > 0:
        detections = top_addresses(detections, args.top)
        print(f"using the {args.top} most frequent addresses")

    train, test, info = split_by_group(
        detections, test_fraction=args.test_fraction, seed=args.seed
    )
    if args.max_per_class > 0:
        train = limit_per_class(train, args.max_per_class, seed=args.seed)
        test = limit_per_class(test, args.max_per_class, seed=args.seed)

    print(
        f"split: {len(train)} train bursts / {len(test)} test bursts; "
        f"test groups {list(info.test_group_ids)}"
    )
    if info.dropped_addresses:
        print("dropped (not on both sides):", " ".join(info.dropped_addresses))

    print(f"\n{'icao':>6}  {'train':>7}  {'groups':>6}  {'test':>5}  {'groups':>6}")
    for icao in sorted(info.per_address):
        row = info.per_address[icao]
        print(
            f"{icao:>6}  {row['train_bursts']:>7}  {row['train_groups']:>6}  "
            f"{row['test_bursts']:>5}  {row['test_groups']:>6}"
        )

    try:
        evaluation = evaluate_split(
            train,
            test,
            feature=args.features,
            model=args.model,
            root=args.root,
            k=args.k,
            c=args.c,
        )
    except ValueError as error:
        print(f"\ncannot evaluate: {error}")
        return

    print(
        f"\nfeatures={evaluation.feature} model={evaluation.model} "
        f"train={evaluation.train_size} test={evaluation.test_size}"
    )
    print(f"accuracy       {evaluation.accuracy:.3f}")
    print(f"baseline       {evaluation.baseline_accuracy:.3f} (majority class)")
    print(f"macro F1       {evaluation.macro_f1:.3f}")
    print("\nconfusion matrix (rows: recorded, columns: predicted)")
    print(format_confusion(evaluation))


if __name__ == "__main__":
    main()
