"""Fit a classifier on features and score it on held-out bursts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .bursts import read_bursts
from .dataset import DEFAULT_ROOT, Detection
from .features import extract_features


@dataclass(frozen=True)
class Evaluation:
    """Accuracy and confusion matrix for one feature set and model."""

    feature: str
    model: str
    train_size: int
    test_size: int
    labels: tuple[str, ...]
    accuracy: float
    baseline_accuracy: float
    macro_f1: float
    confusion: np.ndarray


def build_model(model: str = "knn", **kwargs: float) -> Pipeline:
    """Standardise features, then fit k-NN or an RBF SVM."""
    steps: list[tuple[str, object]] = [("scaler", StandardScaler())]
    if model == "knn":
        steps.append(("clf", KNeighborsClassifier(n_neighbors=int(kwargs.get("k", 3)))))
    elif model == "svm":
        steps.append(("clf", SVC(C=float(kwargs.get("c", 10.0)), gamma="scale")))
    else:
        raise ValueError(f"unknown model: {model!r} (use 'knn' or 'svm')")
    return Pipeline(steps)


def evaluate_split(
    train_detections: list[Detection],
    test_detections: list[Detection],
    feature: str = "magnitude",
    model: str = "knn",
    root: str | Path = DEFAULT_ROOT,
    **kwargs: float,
) -> Evaluation:
    """Read bursts, extract features, fit on train and score on test."""
    if not train_detections or not test_detections:
        raise ValueError("both train and test detections are required")

    x_train = extract_features(read_bursts(train_detections, root), feature)
    x_test = extract_features(read_bursts(test_detections, root), feature)
    y_train = np.array([detection.icao for detection in train_detections])
    y_test = np.array([detection.icao for detection in test_detections])

    classifier = build_model(model, **kwargs)
    classifier.fit(x_train, y_train)
    predictions = classifier.predict(x_test)

    labels = tuple(sorted(set(y_train) | set(y_test)))
    values, counts = np.unique(y_train, return_counts=True)
    majority = values[counts.argmax()]

    return Evaluation(
        feature=feature,
        model=model,
        train_size=len(train_detections),
        test_size=len(test_detections),
        labels=labels,
        accuracy=float(accuracy_score(y_test, predictions)),
        baseline_accuracy=float(np.mean(y_test == majority)),
        macro_f1=float(
            f1_score(y_test, predictions, labels=labels, average="macro", zero_division=0)
        ),
        confusion=confusion_matrix(y_test, predictions, labels=labels),
    )


def format_confusion(evaluation: Evaluation) -> str:
    """Render the confusion matrix as a fixed-width text table."""
    width = max(6, max(len(label) for label in evaluation.labels) + 2)
    header = "true \\ pred".rjust(width) + "".join(
        label.rjust(width) for label in evaluation.labels
    )
    lines = [header]
    for label, row in zip(evaluation.labels, evaluation.confusion):
        lines.append(label.rjust(width) + "".join(str(value).rjust(width) for value in row))
    return "\n".join(lines)
