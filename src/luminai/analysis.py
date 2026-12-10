"""Extended analysis shared by the notebook, the deck and the video slides.

Every function here works on arrays that were already split by capture group,
so nothing in this module can move a burst across the train/test boundary.
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GridSearchCV, GroupKFold, cross_validate
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

SVM_GRID = {"clf__C": [0.1, 1.0, 10.0, 100.0], "clf__gamma": ["scale", 0.01, 0.1]}
K_RANGE = list(range(1, 26))


def estimate_snr_db(bursts: np.ndarray) -> np.ndarray:
    """Peak over the median of samples 6-12 (the gap between preamble pulses)."""
    magnitude = np.abs(bursts)
    peaks = magnitude.max(axis=1)
    noise = np.median(magnitude[:, 6:13], axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 20 * np.log10(peaks / noise)


def scores(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
    }


def select_knn(X: np.ndarray, y: np.ndarray, groups: np.ndarray, n_splits: int = 5):
    """Grouped-CV elbow over ``K_RANGE``; returns best k and the CV curve."""
    cv = GroupKFold(n_splits=n_splits)
    curve = []
    for k in K_RANGE:
        pipe = Pipeline([("scaler", StandardScaler()), ("knn", KNeighborsClassifier(n_neighbors=k))])
        result = cross_validate(pipe, X, y, groups=groups, cv=cv, scoring="f1_macro")
        curve.append(float(result["test_score"].mean()))
    best = K_RANGE[int(np.argmax(curve))]
    return best, curve


def select_svm(X: np.ndarray, y: np.ndarray, groups: np.ndarray, n_splits: int = 5) -> GridSearchCV:
    """Grouped-CV grid search over ``SVM_GRID`` scored by macro F1."""
    pipe = Pipeline([("scaler", StandardScaler()), ("clf", SVC(kernel="rbf"))])
    search = GridSearchCV(pipe, SVM_GRID, scoring="f1_macro", cv=GroupKFold(n_splits=n_splits))
    search.fit(X, y, groups=groups)
    return search


def per_class_report(y_true: np.ndarray, y_pred: np.ndarray, labels: list[str]) -> list[dict]:
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0
    )
    return [
        {"label": label, "precision": float(p), "recall": float(r), "f1": float(f), "support": int(s)}
        for label, p, r, f, s in zip(labels, precision, recall, f1, support)
    ]


def _group_indices(groups: np.ndarray) -> dict:
    return {g: np.flatnonzero(groups == g) for g in np.unique(groups)}


def paired_group_bootstrap(
    y_true: np.ndarray,
    pred_model: np.ndarray,
    pred_baseline: np.ndarray,
    groups: np.ndarray,
    n_boot: int = 5000,
    seed: int = 0,
) -> dict[str, dict[str, float]]:
    """Resample whole test groups and score model minus baseline on each draw.

    Both predictions are scored on the same resampled bursts, so the
    difference is paired. ``p_one_sided`` is the share of draws where the
    model is not better than the baseline.
    """
    rng = np.random.default_rng(seed)
    index = _group_indices(groups)
    keys = list(index)
    diffs = {"accuracy": [], "macro_f1": [], "balanced_accuracy": []}
    for _ in range(n_boot):
        sampled = rng.choice(len(keys), size=len(keys), replace=True)
        idx = np.concatenate([index[keys[i]] for i in sampled])
        yt = y_true[idx]
        labels = np.unique(yt)
        a, b = pred_model[idx], pred_baseline[idx]
        diffs["accuracy"].append(accuracy_score(yt, a) - accuracy_score(yt, b))
        diffs["macro_f1"].append(
            f1_score(yt, a, labels=labels, average="macro", zero_division=0)
            - f1_score(yt, b, labels=labels, average="macro", zero_division=0)
        )
        diffs["balanced_accuracy"].append(
            balanced_accuracy_score(yt, a) - balanced_accuracy_score(yt, b)
        )
    out = {}
    for metric, values in diffs.items():
        values = np.asarray(values)
        lo, hi = np.percentile(values, [2.5, 97.5])
        out[metric] = {
            "mean_diff": float(values.mean()),
            "ci_low": float(lo),
            "ci_high": float(hi),
            "p_one_sided": float((values <= 0).mean()),
        }
    return out


def label_permutation_test(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    n_perm: int = 5000,
    seed: int = 0,
) -> dict[str, float]:
    """How often does shuffling the true test labels give a macro F1 this high?

    Shuffling breaks any link between prediction and truth while keeping the
    class counts of both, so it is a chance reference for macro F1.
    """
    rng = np.random.default_rng(seed)
    observed = f1_score(y_true, y_pred, average="macro", zero_division=0)
    null = np.array([
        f1_score(rng.permutation(y_true), y_pred, average="macro", zero_division=0)
        for _ in range(n_perm)
    ])
    return {
        "observed": float(observed),
        "null_mean": float(null.mean()),
        "null_p95": float(np.percentile(null, 95)),
        "p_value": float((np.sum(null >= observed) + 1) / (n_perm + 1)),
    }


def neighbour_audit(X: np.ndarray, aircraft: np.ndarray, groups: np.ndarray) -> dict[str, float]:
    """Where does each burst's nearest neighbour come from?

    Standardised Euclidean distance, excluding the burst itself. If preambles
    fingerprinted the transmitter, the nearest neighbour would often be the
    same aircraft in a *different* capture group. If they mostly reflect the
    recording session, it will be the same group.
    """
    Z = StandardScaler().fit_transform(X)
    nn = KNeighborsClassifier(n_neighbors=2).fit(Z, aircraft)
    _, idx = nn.kneighbors(Z)
    neighbour = idx[:, 1]
    same_group = groups[neighbour] == groups
    same_aircraft = aircraft[neighbour] == aircraft
    n = len(aircraft)

    # Chance reference: pick a random other burst.
    _, group_counts = np.unique(groups, return_counts=True)
    _, aircraft_counts = np.unique(aircraft, return_counts=True)
    chance_group = float(((group_counts * (group_counts - 1)).sum()) / (n * (n - 1)))
    chance_aircraft = float(((aircraft_counts * (aircraft_counts - 1)).sum()) / (n * (n - 1)))
    return {
        "same_group": float(same_group.mean()),
        "same_aircraft_same_group": float((same_group & same_aircraft).mean()),
        "same_aircraft_other_group": float((~same_group & same_aircraft).mean()),
        "other_aircraft_same_group": float((same_group & ~same_aircraft).mean()),
        "other_aircraft_other_group": float((~same_group & ~same_aircraft).mean()),
        "chance_same_group": chance_group,
        "chance_same_aircraft": chance_aircraft,
    }


def distance_distributions(
    X: np.ndarray,
    aircraft: np.ndarray,
    groups: np.ndarray,
    max_pairs: int = 20000,
    seed: int = 0,
) -> dict[str, np.ndarray]:
    """Standardised distances for three kinds of burst pairs."""
    rng = np.random.default_rng(seed)
    Z = StandardScaler().fit_transform(X)
    n = len(Z)
    i = rng.integers(0, n, size=max_pairs * 20)
    j = rng.integers(0, n, size=max_pairs * 20)
    keep = i != j
    i, j = i[keep], j[keep]
    same_a = aircraft[i] == aircraft[j]
    same_g = groups[i] == groups[j]
    kinds = {
        "same_aircraft_same_group": same_a & same_g,
        "same_aircraft_other_group": same_a & ~same_g,
        "other_aircraft": ~same_a,
    }
    out = {}
    for name, mask in kinds.items():
        a, b = i[mask][:max_pairs], j[mask][:max_pairs]
        out[name] = np.linalg.norm(Z[a] - Z[b], axis=1)
    return out


def pca_projection(X: np.ndarray, n_components: int = 2):
    """Standardise, then project; returns coordinates and explained variance."""
    Z = StandardScaler().fit_transform(X)
    pca = PCA(n_components=n_components, random_state=0)
    coords = pca.fit_transform(Z)
    return coords, pca.explained_variance_ratio_


def grouped_permutation_importance(
    model,
    X: np.ndarray,
    y: np.ndarray,
    n_repeats: int = 30,
    seed: int = 0,
    scoring: str = "balanced_accuracy",
):
    """Permutation importance on held-out data (model already fitted)."""
    result = permutation_importance(
        model, X, y, n_repeats=n_repeats, random_state=seed, scoring=scoring
    )
    return result.importances_mean, result.importances_std
