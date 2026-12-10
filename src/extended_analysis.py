"""Extended analysis for the Friday deck and the extended video.

Reproduces the notebook's cleaned, group-disjoint protocol exactly (SNR >= 10 dB,
``split_by_group(test_fraction=0.3, seed=0)``, grouped 5-fold CV), then adds:

* per-aircraft bursts and capture groups (class imbalance);
* same-aircraft vs different-aircraft preamble comparison;
* PCA coloured by aircraft and by capture group, plus a nearest-neighbour audit;
* per-class precision / recall / F1 and confusion matrices;
* a paired group bootstrap (model minus baseline) and a label-permutation test;
* permutation feature importance for the 63 features;
* a feature-set ablation, including the leaky full-burst sets on the *same* split;
* the 2 x 2 that explains notebook 0.381 vs Streamlit 0.332;
* accuracy by SNR tercile.

Outputs:
    docs/results/extended_metrics.json   (all numbers, human-readable)
    docs/deck/deck_data.js               (same data for the HTML deck)

Usage (from the repo root, ~2-4 minutes):
    python src/extended_analysis.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from luminai import (  # noqa: E402
    address_group_counts,
    dataset_summary,
    extract_features,
    load_dataset,
    read_bursts,
    split_by_group,
)
from luminai.analysis import (  # noqa: E402
    distance_distributions,
    estimate_snr_db,
    grouped_permutation_importance,
    label_permutation_test,
    neighbour_audit,
    paired_group_bootstrap,
    pca_projection,
    per_class_report,
    scores,
    select_knn,
    select_svm,
)

DATA = REPO / "iq_recordings"
OUT_JSON = REPO / "docs" / "results" / "extended_metrics.json"
OUT_JS = REPO / "docs" / "deck" / "deck_data.js"
HONEST = ("preamble_mag", "preamble_phase")


def r(x, n=4):
    return float(round(float(x), n))


def group_bootstrap_ci(y, pred, groups, n_boot=2000, seed=0):
    """Same procedure and seed as notebook cell 36 (for cross-checking)."""
    from sklearn.metrics import accuracy_score, f1_score

    rng = np.random.default_rng(seed)
    unique = np.unique(groups)
    accs, f1s = [], []
    for _ in range(n_boot):
        sampled = rng.choice(unique, size=len(unique), replace=True)
        idx = np.concatenate([np.flatnonzero(groups == g) for g in sampled])
        yt, yp = y[idx], pred[idx]
        accs.append(accuracy_score(yt, yp))
        f1s.append(f1_score(yt, yp, labels=np.unique(yt), average="macro", zero_division=0))
    return np.percentile(accs, [2.5, 97.5]), np.percentile(f1s, [2.5, 97.5])


def group_purity(aircraft: np.ndarray, groups: np.ndarray) -> dict[str, float]:
    """How often a capture group is dominated by a single aircraft (confound check)."""
    from collections import Counter, defaultdict

    by_group: dict = defaultdict(Counter)
    for a, g in zip(aircraft, groups):
        by_group[g][a] += 1
    dominant = sum(c.most_common(1)[0][1] for c in by_group.values())
    return {
        "groups": len(by_group),
        "groups_single_aircraft": sum(len(c) == 1 for c in by_group.values()),
        "dominant_aircraft_share": dominant / len(aircraft),
    }


def main() -> None:
    t0 = time.time()
    recordings, detections = load_dataset(DATA)
    summary = dataset_summary(recordings, detections)
    bursts = read_bursts(detections, DATA)
    snr = estimate_snr_db(bursts)
    row_of = {d.id: i for i, d in enumerate(detections)}

    # ---------------------------------------------------------- dataset view
    counts = address_group_counts(detections)
    per_aircraft = sorted(
        (
            {"icao": a, "bursts": int(sum(g.values())), "groups": int(len(g)), "usable": len(g) > 1}
            for a, g in counts.items()
        ),
        key=lambda row: (-row["bursts"], row["icao"]),
    )

    # ------------------------------------------------- cleaning (notebook §4)
    finite = np.isfinite(bursts).all(axis=1)
    peaks = np.abs(bursts).max(axis=1)
    keep = finite & (peaks > 0) & (snr >= 10)
    clean = [d for d, k in zip(detections, keep) if k]
    clean_counts = address_group_counts(clean)
    usable = {a for a, g in clean_counts.items() if len(g) > 1}
    usable_dets = [d for d in clean if d.icao in usable]

    train_det, test_det, info = split_by_group(usable_dets, test_fraction=0.3, seed=0)

    def feats(dets, names=HONEST):
        return extract_features(bursts[[row_of[d.id] for d in dets]], names)

    X_train, X_test = feats(train_det), feats(test_det)
    y_train = np.array([d.icao for d in train_det])
    y_test = np.array([d.icao for d in test_det])
    g_train = np.array([d.group for d in train_det])
    g_test = np.array([d.group for d in test_det])
    labels = sorted(set(y_train) | set(y_test))
    print(f"split: {len(train_det)} train / {len(test_det)} test, "
          f"{len(set(g_train))} / {len(set(g_test))} groups, {len(labels)} classes")

    # -------------------------------------------- selection (notebook §7)
    best_k, knn_curve = select_knn(X_train, y_train, g_train)
    svm_search = select_svm(X_train, y_train, g_train)
    svm_cv = float(svm_search.best_score_)
    knn_cv = float(max(knn_curve))
    grid = svm_search.cv_results_
    svm_grid = [
        {"C": p["clf__C"], "gamma": str(p["clf__gamma"]), "f1": r(m)}
        for p, m in zip(grid["params"], grid["mean_test_score"])
    ]
    print(f"k-NN best k={best_k} CV={knn_cv:.3f} | SVM {svm_search.best_params_} CV={svm_cv:.3f}")

    knn = Pipeline([("scaler", StandardScaler()),
                    ("knn", __import__("sklearn.neighbors", fromlist=["KNeighborsClassifier"])
                     .KNeighborsClassifier(n_neighbors=best_k))]).fit(X_train, y_train)
    svm = svm_search.best_estimator_

    values, train_counts = np.unique(y_train, return_counts=True)
    majority = values[train_counts.argmax()]
    pred = {
        "baseline": np.full_like(y_test, majority),
        "knn": knn.predict(X_test),
        "svm": svm.predict(X_test),
    }
    test_scores = {}
    for name, p in pred.items():
        s = scores(y_test, p)
        acc_ci, f1_ci = group_bootstrap_ci(y_test, p, g_test)
        s["accuracy_ci"] = [r(acc_ci[0], 3), r(acc_ci[1], 3)]
        s["macro_f1_ci"] = [r(f1_ci[0], 3), r(f1_ci[1], 3)]
        test_scores[name] = {k: (r(v) if isinstance(v, float) else v) for k, v in s.items()}
        print(f"{name:9s} acc={s['accuracy']:.3f} bal={s['balanced_accuracy']:.3f} "
              f"F1={s['macro_f1']:.3f} CI={s['accuracy_ci']}")

    # ------------------------------------------- per class and confusion
    per_class = {name: per_class_report(y_test, pred[name], labels) for name in ("knn", "svm")}
    confusion = {name: confusion_matrix(y_test, pred[name], labels=labels).tolist() for name in pred}

    # ------------------------------------------- statistical validation
    paired = {
        name: paired_group_bootstrap(y_test, pred[name], pred["baseline"], g_test, n_boot=5000)
        for name in ("knn", "svm")
    }
    permutation = {name: label_permutation_test(y_test, pred[name], n_perm=5000)
                   for name in ("baseline", "knn", "svm")}
    for name in ("knn", "svm"):
        print(f"paired {name}-baseline: acc diff {paired[name]['accuracy']['mean_diff']:+.3f} "
              f"CI [{paired[name]['accuracy']['ci_low']:+.3f},{paired[name]['accuracy']['ci_high']:+.3f}] "
              f"p={paired[name]['accuracy']['p_one_sided']:.3f} | F1 diff "
              f"{paired[name]['macro_f1']['mean_diff']:+.3f} p={paired[name]['macro_f1']['p_one_sided']:.3f}")

    # ------------------------------------------- generalisation gap
    from sklearn.model_selection import GroupKFold, cross_validate

    gap = {}
    for name, model in (("knn", knn), ("svm", svm)):
        cv = cross_validate(model, X_train, y_train, groups=g_train, cv=GroupKFold(5),
                            scoring=("accuracy", "f1_macro"), return_train_score=True)
        gap[name] = {
            "train_acc": r(cv["train_accuracy"].mean(), 3), "val_acc": r(cv["test_accuracy"].mean(), 3),
            "train_f1": r(cv["train_f1_macro"].mean(), 3), "val_f1": r(cv["test_f1_macro"].mean(), 3),
            "test_acc": test_scores[name]["accuracy"], "test_f1": test_scores[name]["macro_f1"],
        }

    # ------------------------------------------- permutation importance
    imp_mean, imp_std = grouped_permutation_importance(svm, X_test, y_test, n_repeats=30)
    names = [f"m{i}" for i in range(32)] + [f"dphi{i}" for i in range(31)]
    importance = [
        {"feature": n, "mean": r(m, 5), "std": r(s, 5)} for n, m, s in zip(names, imp_mean, imp_std)
    ]
    ranked = sorted(importance, key=lambda row: -row["mean"])
    block = {
        "magnitude_sum": r(imp_mean[:32].sum(), 4),
        "phase_sum": r(imp_mean[32:].sum(), 4),
        "n_positive_beyond_2std": int(np.sum(imp_mean - 2 * imp_std > 0)),
    }
    print("top-5 importance:", [(row["feature"], row["mean"]) for row in ranked[:5]], block)

    # ------------------------------------------- PCA and neighbour audit
    X_all = np.vstack([X_train, X_test])
    a_all = np.concatenate([y_train, y_test])
    g_all = np.concatenate([g_train, g_test])
    split_all = np.array(["train"] * len(y_train) + ["test"] * len(y_test))
    coords, explained = pca_projection(X_all, 2)
    audit = neighbour_audit(X_all, a_all, g_all)
    audit.update(group_purity(a_all, g_all))
    print("neighbour audit:", {k: round(v, 3) for k, v in audit.items()})

    dists = distance_distributions(X_all, a_all, g_all)
    edges = np.linspace(0, float(np.percentile(np.concatenate(list(dists.values())), 99.5)), 41)
    dist_hist = {
        name: {
            "counts": np.histogram(v, bins=edges)[0].tolist(),
            "median": r(np.median(v), 3),
            "n": int(len(v)),
        }
        for name, v in dists.items()
    }

    # ------------------------------------------- same vs different aircraft
    def profile(dets):
        F = feats(dets)
        return {"mag_mean": [r(v, 4) for v in F[:, :32].mean(0)],
                "mag_std": [r(v, 4) for v in F[:, :32].std(0)],
                "phase_mean": [r(v, 4) for v in F[:, 32:].mean(0)],
                "phase_std": [r(v, 4) for v in F[:, 32:].std(0)],
                "n": len(dets)}

    top_aircraft = [row["icao"] for row in per_aircraft if row["icao"] in usable][:4]
    comparison = {"by_aircraft": {}, "by_group_same_aircraft": {}}
    for a in top_aircraft:
        comparison["by_aircraft"][a] = profile([d for d in usable_dets if d.icao == a])
    focus = top_aircraft[0]
    focus_groups = sorted({d.group for d in usable_dets if d.icao == focus},
                          key=lambda g: -sum(d.group == g and d.icao == focus for d in usable_dets))[:4]
    for g in focus_groups:
        comparison["by_group_same_aircraft"][str(g)] = profile(
            [d for d in usable_dets if d.icao == focus and d.group == g])
    comparison["focus_aircraft"] = focus

    # ------------------------------------------- feature engineering example
    example = next(d for d in detections if d.icao == "3F54D2")
    iq = bursts[row_of[example.id]][:32]
    mag = np.abs(iq)
    phase = np.unwrap(np.angle(iq))
    fe_example = {
        "id": example.id, "icao": example.icao,
        "i": [r(v, 5) for v in iq.real], "q": [r(v, 5) for v in iq.imag],
        "mag": [r(v, 5) for v in mag], "mag_norm": [r(v, 4) for v in mag / mag.max()],
        "phase_unwrapped": [r(v, 4) for v in phase], "dphase": [r(v, 4) for v in np.diff(phase)],
        "full_burst_mag": [r(v, 4) for v in np.abs(bursts[row_of[example.id]]) / np.abs(bursts[row_of[example.id]]).max()],
    }

    # ------------------------------------------- ablation on the same split
    ablation_sets = [
        ("preamble_mag", "magnitude", False),
        ("preamble_phase", "phase", False),
        ("preamble_spectrum", "spectrum", False),
        ("preamble_pulses", "pulse energy", False),
        ("preamble_mag,preamble_phase", "magnitude + phase", False),
        ("preamble_mag,preamble_spectrum", "magnitude + spectrum", False),
        ("preamble_phase,preamble_spectrum", "phase + spectrum", False),
        ("preamble_mag,preamble_phase,preamble_spectrum", "magnitude + phase + spectrum", False),
        ("magnitude", "full burst magnitude (leaky)", True),
        ("spectrum", "full burst spectrum (leaky)", True),
    ]
    ablation = []
    for names_str, label, leaky in ablation_sets:
        Xtr, Xte = feats(train_det, names_str), feats(test_det, names_str)
        search = select_svm(Xtr, y_train, g_train)
        p = search.best_estimator_.predict(Xte)
        s = scores(y_test, p)
        ablation.append({
            "features": names_str, "label": label, "leaky": leaky, "dims": int(Xtr.shape[1]),
            "C": search.best_params_["clf__C"], "gamma": str(search.best_params_["clf__gamma"]),
            "cv_f1": r(search.best_score_, 3),
            "accuracy": r(s["accuracy"], 3), "balanced_accuracy": r(s["balanced_accuracy"], 3),
            "macro_f1": r(s["macro_f1"], 3),
        })
        print(f"ablation {label:32s} dims={Xtr.shape[1]:3d} acc={s['accuracy']:.3f} F1={s['macro_f1']:.3f}")

    # ------------------------------------------- notebook vs Streamlit
    def app_like(dets, c, names=HONEST):
        tr, te, _ = split_by_group(dets, test_fraction=0.3, seed=0)
        Xtr = extract_features(bursts[[row_of[d.id] for d in tr]], names)
        Xte = extract_features(bursts[[row_of[d.id] for d in te]], names)
        ytr = np.array([d.icao for d in tr])
        yte = np.array([d.icao for d in te])
        model = Pipeline([("scaler", StandardScaler()),
                          ("clf", SVC(C=c, gamma="scale", random_state=0))]).fit(Xtr, ytr)
        s = scores(yte, model.predict(Xte))
        return {"train": len(tr), "test": len(te), "classes": len(set(ytr) | set(yte)),
                "accuracy": r(s["accuracy"], 3), "macro_f1": r(s["macro_f1"], 3)}

    app_vs_notebook = {
        "raw_C10_app": app_like(detections, 10.0),
        "raw_C1": app_like(detections, 1.0),
        "clean_C10": app_like(usable_dets, 10.0),
        "clean_C1_notebook": app_like(usable_dets, 1.0),
        "raw_C10_full_burst_leaky": app_like(detections, 10.0, "magnitude"),
    }
    print("app vs notebook:", app_vs_notebook)

    # ------------------------------------------- SNR terciles on test
    snr_test = snr[[row_of[d.id] for d in test_det]]
    cuts = np.percentile(snr_test, [33.333, 66.667])
    bins = np.digitize(snr_test, cuts)
    snr_bins = []
    for b in range(3):
        m = bins == b
        snr_bins.append({
            "range_db": [r(snr_test[m].min(), 1), r(snr_test[m].max(), 1)],
            "n": int(m.sum()),
            "svm_accuracy": r((pred["svm"][m] == y_test[m]).mean(), 3),
            "baseline_accuracy": r((pred["baseline"][m] == y_test[m]).mean(), 3),
        })
    print("SNR terciles:", snr_bins)

    # ------------------------------------------- assemble
    data = {
        "generated_by": "src/extended_analysis.py",
        "dataset": {
            "recordings": len(recordings), "detections_df17": len(detections),
            "summary": {k: (v if isinstance(v, (int, float, str)) else str(v)) for k, v in summary.items()},
            "per_aircraft": per_aircraft,
            "cleaning": {"removed": int((~keep).sum()), "threshold_db": 10},
            "usable_after_cleaning": len(usable), "usable_bursts": len(usable_dets),
            "snr_db_quantiles": [r(q, 2) for q in np.percentile(snr, [1, 5, 25, 50, 75, 95, 99])],
        },
        "split": {
            "train": len(train_det), "test": len(test_det),
            "train_groups": len(set(g_train)), "test_groups": len(set(g_test)),
            "classes": len(labels), "majority": str(majority),
            "majority_train": int(train_counts.max()),
            "majority_test": int((y_test == majority).sum()),
            "per_address": info.per_address,
        },
        "selection": {
            "k_range": list(range(1, 26)), "knn_curve": [r(v, 4) for v in knn_curve],
            "best_k": best_k, "knn_cv": r(knn_cv, 3),
            "svm_best": {"C": svm_search.best_params_["clf__C"],
                         "gamma": str(svm_search.best_params_["clf__gamma"])},
            "svm_cv": r(svm_cv, 3), "svm_grid": svm_grid,
            "chosen": "svm" if svm_cv > knn_cv else "knn",
        },
        "gap": gap,
        "test": test_scores,
        "labels": labels,
        "per_class": per_class,
        "confusion": confusion,
        "statistics": {"paired_bootstrap": paired, "label_permutation": permutation},
        "importance": {"features": importance, "top10": ranked[:10], "block": block,
                       "scoring": "balanced_accuracy", "n_repeats": 30},
        "pca": {
            "explained": [r(v, 4) for v in explained],
            "points": [[r(x, 3), r(y, 3)] for x, y in coords],
            "aircraft": a_all.tolist(), "group": [int(g) for g in g_all], "split": split_all.tolist(),
        },
        "neighbour_audit": {k: r(v, 4) for k, v in audit.items()},
        "distances": {"edges": [r(e, 3) for e in edges], "hist": dist_hist},
        "comparison": comparison,
        "feature_example": fe_example,
        "ablation": ablation,
        "app_vs_notebook": app_vs_notebook,
        "snr_terciles": snr_bins,
        "runtime_s": r(time.time() - t0, 1),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, indent=1), encoding="utf-8")
    OUT_JS.write_text("window.DECK_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n",
                      encoding="utf-8")
    print(f"wrote {OUT_JSON.relative_to(REPO)} and {OUT_JS.relative_to(REPO)} "
          f"in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
