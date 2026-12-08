"""Interactive Streamlit demo for the LUMINAi ADS-B transmitter-identification challenge.

Run from the repository root:

    .\\.venv\\Scripts\\streamlit.exe run app\\streamlit_app.py

The app trains the same group-disjoint split as ``src/train.py`` and lets you
pick held-out bursts, inspect the signal and predict the aircraft address.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # server-safe backend for st.pyplot
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "iq_recordings").exists():
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "src"))

from luminai import (  # noqa: E402
    FEATURE_SETS,
    dataset_summary,
    extract_features,
    load_dataset,
    read_burst,
    read_bursts,
    split_by_group,
)

DATA = ROOT / "iq_recordings"

# Feature sets that include the whole burst. Samples 64-160 carry the ICAO
# address bits, so these can "read the label" instead of fingerprinting.
LEAKY_FEATURES = {"magnitude", "spectrum"}

PRESETS: dict[str, str] = {
    "Burst completo · magnitude / Full burst": "magnitude",
    "Solo preámbulo · magnitud + fase / Preamble mag + phase": "preamble_mag,preamble_phase",
    "Solo preámbulo · magnitud / Preamble magnitude": "preamble_mag",
    "Solo preámbulo · fase / Preamble phase": "preamble_phase",
    "Espectro del burst / Burst spectrum": "spectrum",
    "Espectro del preámbulo / Preamble spectrum": "preamble_spectrum",
    "Pulsos del preámbulo / Preamble pulses": "preamble_pulses",
}


@dataclass
class Bundle:
    """Everything the UI needs for one feature set and one split."""

    x_train: np.ndarray
    y_train: np.ndarray
    x_test: np.ndarray
    y_test: np.ndarray
    train: list
    test: list
    info: object
    summary: dict


@st.cache_resource(show_spinner="Leyendo grabaciones y calculando features… / Loading data and features…")
def load_bundle(root: str, feature: str, test_fraction: float, seed: int) -> Bundle:
    """Load the dataset once, extract one feature matrix and split by group."""
    recordings, detections = load_dataset(root)
    bursts = read_bursts(detections, root)
    features = extract_features(bursts, feature)
    train, test, info = split_by_group(detections, test_fraction=test_fraction, seed=seed)

    train_ids = {detection.id for detection in train}
    test_ids = {detection.id for detection in test}
    train_index = np.array([i for i, d in enumerate(detections) if d.id in train_ids])
    test_index = np.array([i for i, d in enumerate(detections) if d.id in test_ids])

    return Bundle(
        x_train=features[train_index],
        y_train=np.array([detections[i].icao for i in train_index]),
        x_test=features[test_index],
        y_test=np.array([detections[i].icao for i in test_index]),
        train=train,
        test=test,
        info=info,
        summary=dataset_summary(recordings, detections),
    )


def make_model(model: str, k: int, c: float) -> Pipeline:
    """Standardise features and build k-NN or a probability-capable RBF SVM."""
    steps: list[tuple[str, object]] = [("scaler", StandardScaler())]
    if model == "knn":
        steps.append(("clf", KNeighborsClassifier(n_neighbors=k)))
    else:
        steps.append(("clf", SVC(C=c, gamma="scale", random_state=0)))
    return Pipeline(steps)


def class_scores(classifier: Pipeline, row: np.ndarray) -> np.ndarray:
    """Per-class scores for the UI.

    k-NN exposes ``predict_proba`` (vote fraction). The SVM does not, so we
    softmax its one-vs-rest ``decision_function`` and label it as a normalised
    score, not a calibrated probability.
    """
    if hasattr(classifier, "predict_proba"):
        return classifier.predict_proba(row[None, :])[0]
    scores = classifier.decision_function(row[None, :])[0]
    scores = scores - scores.max()
    weights = np.exp(scores)
    return weights / weights.sum()


@st.cache_resource(show_spinner="Entrenando el modelo… / Training the model…")
def get_model(root: str, feature: str, model: str, k: int, c: float,
              test_fraction: float, seed: int) -> Pipeline:
    bundle = load_bundle(root, feature, test_fraction, seed)
    classifier = make_model(model, k, c)
    classifier.fit(bundle.x_train, bundle.y_train)
    return classifier


def signal_figure(iq: np.ndarray, leaky: bool) -> plt.Figure:
    """Full burst magnitude, with the preamble and address region marked."""
    fig, ax = plt.subplots(figsize=(10, 2.6))
    time_us = np.arange(iq.size) / 4.0
    ax.plot(time_us, np.abs(iq), lw=0.6, color="tab:blue")
    ax.axvspan(0, 8, color="tab:orange", alpha=0.25,
               label="preámbulo / preamble (8 µs)")
    if leaky:
        ax.axvspan(16, 40, color="tab:red", alpha=0.12,
                   label="muestras 64-160 (bits de dirección / address bits)")
    ax.set(xlabel="tiempo / time (µs)", ylabel="|IQ|",
           title="Burst completo / Full burst")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    return fig


def preamble_figure(iq: np.ndarray, leaky: bool) -> plt.Figure:
    """Zoom on the 32-sample preamble that the honest models only see."""
    fig, ax = plt.subplots(figsize=(5, 2.3))
    ax.plot(np.arange(32) / 4.0, np.abs(iq[:32]), marker=".", color="tab:orange")
    for start in (0.0, 1.0, 3.5, 4.5):
        ax.axvspan(start, start + 0.5, color="tab:orange", alpha=0.12)
    ax.set(xlabel="tiempo / time (µs)", ylabel="|IQ|",
           title="Preámbulo / Preamble (32 muestras)")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    return fig


def confusion_figure(y_true: np.ndarray, y_pred: np.ndarray) -> plt.Figure:
    labels = sorted(set(y_true) | set(y_pred))
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(7, 6))
    image = ax.imshow(matrix, interpolation="nearest", cmap="Blues")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=90, fontsize=6)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=6)
    ax.set(xlabel="predicho / predicted", ylabel="real / recorded",
           title="Matriz de confusión / Confusion matrix")
    threshold = matrix.max() / 2 if matrix.max() else 0
    for i in range(len(labels)):
        for j in range(len(labels)):
            if matrix[i, j]:
                ax.text(j, i, str(matrix[i, j]), ha="center", va="center", fontsize=5,
                        color="white" if matrix[i, j] > threshold else "black")
    fig.colorbar(image, ax=ax, fraction=0.046)
    fig.tight_layout()
    return fig


st.set_page_config(page_title="LUMINAi · ADS-B", page_icon="✈️", layout="wide")
st.title("✈️ LUMINAi · ¿Qué aeronave envió este burst?")
st.caption(
    "Predice la **dirección ICAO** (24 bits) a partir de la señal IQ. "
    "No predice el modelo de avión (Boeing/Airbus): eso no está en los datos.  \n"
    "Predicts the **ICAO address** (24-bit) from the IQ signal, not the aircraft model."
)

with st.sidebar:
    st.header("Configuración / Settings")
    preset = st.selectbox("Features", list(PRESETS), index=0)
    feature = PRESETS[preset]

    model_label = st.radio("Modelo / Model", ["k-NN", "SVM RBF"], horizontal=True)
    model = "knn" if model_label == "k-NN" else "svm"

    if model == "knn":
        k = st.slider("k (vecinos / neighbours)", 1, 25, 3)
        c = 10.0
    else:
        k = 3
        c = st.select_slider("C", options=[0.1, 1.0, 10.0, 100.0], value=10.0)

    with st.expander("Split y reproducibilidad / Split and reproducibility"):
        test_fraction = st.slider("Test fraction", 0.2, 0.5, 0.3, 0.05)
        seed = st.number_input("Seed", 0, 999, 0, 1)

    st.divider()
    st.caption(
        "El split separa **grupos de captura completos** para evitar fugas entre "
        "ficheros solapados. / The split keeps **whole capture groups** apart to "
        "avoid leakage between overlapping files."
    )

leaky = any(name.strip() in LEAKY_FEATURES for name in feature.split(","))
if leaky:
    st.warning(
        "⚠️ **Features con posible fuga / leakage-prone features.** "
        "Las muestras 64-160 contienen los bits de la dirección ICAO, así que una "
        "accuracy alta aquí **no** demuestra fingerprinting: el modelo puede estar "
        "leyendo la etiqueta. Compara con las opciones *solo preámbulo*.  \n"
        "Samples 64-160 carry the ICAO address bits, so a high accuracy here is "
        "**not** fingerprinting evidence; compare with the *preamble-only* options."
    )

bundle = load_bundle(str(DATA), feature, float(test_fraction), int(seed))
classifier = get_model(str(DATA), feature, model, int(k), float(c),
                       float(test_fraction), int(seed))

predictions = classifier.predict(bundle.x_test)
accuracy = accuracy_score(bundle.y_test, predictions)
macro_f1 = f1_score(bundle.y_test, predictions, average="macro", zero_division=0)
values, counts = np.unique(bundle.y_train, return_counts=True)
majority = values[counts.argmax()]
baseline = float(np.mean(bundle.y_test == majority))

tab_predict, tab_metrics, tab_data = st.tabs(
    ["🎯 Predicción / Prediction", "📊 Rendimiento / Performance", "🗂️ Datos / Data"]
)

with tab_predict:
    st.subheader("Elige un burst de test y predice / Pick a held-out burst")
    labels = [f"#{d.id} · {d.icao} · grupo {d.group}" for d in bundle.test]

    if "example_label" not in st.session_state:
        st.session_state["example_label"] = labels[0]
        st.session_state["reveal"] = False

    left, right = st.columns([1, 3])

    with left:
        if st.button("🎲 Otro ejemplo / New example", width="stretch"):
            rng = np.random.default_rng()
            st.session_state["example_label"] = labels[int(rng.integers(len(labels)))]
            st.session_state["reveal"] = False

    with right:
        def reset_reveal() -> None:
            st.session_state["reveal"] = False

        st.selectbox("Burst de test / Test burst", labels,
                     key="example_label", on_change=reset_reveal)

    index = labels.index(st.session_state["example_label"])
    detection = bundle.test[index]
    iq = read_burst(detection, DATA)

    col_signal, col_pre = st.columns([3, 2])
    with col_signal:
        st.pyplot(signal_figure(iq, leaky))
    with col_pre:
        st.pyplot(preamble_figure(iq, leaky))

    st.caption(
        f"detección / detection **{detection.id}** · grupo **{detection.group}** · "
        f"fichero `{detection.recording.filename}` · t = {detection.timestamp:.6f} s"
    )
    st.code(detection.message, language="text")

    if st.button("🔮 Predecir este burst / Predict", type="primary"):
        st.session_state["reveal"] = True

    if st.session_state.get("reveal"):
        scores = class_scores(classifier, bundle.x_test[index])
        classes = classifier.classes_
        predicted = classes[int(np.argmax(scores))]
        correct = predicted == detection.icao

        first, second, third = st.columns(3)
        first.metric("Predicción / Prediction", predicted)
        second.metric("Dirección real / Recorded", detection.icao)
        third.metric("¿Correcto? / Correct?", "✅ Sí" if correct else "❌ No")

        if model == "knn":
            st.write(f"Confianza (fracción de vecinos) / Confidence (vote share): "
                     f"**{scores.max():.1%}**")
        else:
            st.write(f"Score normalizado (softmax del margen SVM) / Normalised score: "
                     f"**{scores.max():.1%}**")
            st.caption("No es una probabilidad calibrada / Not a calibrated probability.")
        st.write("Top 3 / Top 3:")
        top = np.argsort(scores)[::-1][:3]
        for rank, position in enumerate(top, start=1):
            st.write(f"{rank}. `{classes[position]}`")
            st.progress(float(scores[position]))

with tab_metrics:
    st.subheader("Resultados en el test reservado / Held-out results")
    first, second, third = st.columns(3)
    first.metric("Accuracy / Exactitud", f"{accuracy:.3f}")
    second.metric("Baseline mayoritaria", f"{baseline:.3f}")
    third.metric("Macro F1", f"{macro_f1:.3f}")
    st.caption(
        f"features `{feature}` · modelo {model_label} · "
        f"{len(bundle.train)} bursts de train / {len(bundle.test)} de test · "
        f"{len(bundle.info.test_group_ids)} grupos de test"
    )

    if accuracy <= baseline + 0.02:
        st.info(
            "La accuracy está en el nivel de la baseline: el modelo no demuestra "
            "aprendizaje útil con estas features. / Accuracy is at the baseline "
            "level, so these features do not show useful learning."
        )
    if not leaky:
        st.caption(
            "Recuerda: solo con preámbulo el resultado honesto es cercano al azar. "
            "/ Reminder: preamble-only performance is honestly near chance."
        )

    st.pyplot(confusion_figure(bundle.y_test, predictions))

    st.subheader("Bursts y grupos por aeronave / Bursts and groups per aircraft")
    rows = [
        {
            "icao": icao,
            "train bursts": row["train_bursts"],
            "train groups": row["train_groups"],
            "test bursts": row["test_bursts"],
            "test groups": row["test_groups"],
        }
        for icao, row in bundle.info.per_address.items()
    ]
    st.dataframe(rows, width="stretch", hide_index=True)

with tab_data:
    st.subheader("Resumen del dataset / Dataset overview")
    columns = st.columns(3)
    columns[0].metric("Grabaciones / Recordings", bundle.summary["recordings"])
    columns[1].metric("Bursts DF17", bundle.summary["detections"])
    columns[2].metric("Direcciones / Addresses", bundle.summary["addresses"])
    columns = st.columns(3)
    columns[0].metric("Grupos de captura / Groups", bundle.summary["groups"])
    columns[1].metric("En >1 grupo / In >1 group",
                      bundle.summary["addresses_in_multiple_groups"])
    columns[2].metric("Duración / Duration (s)", f"{bundle.summary['duration_s']:.0f}")

    st.markdown("### Features activas / Active features")
    for name in (part.strip() for part in feature.split(",")):
        st.write(f"- **`{name}`** — {FEATURE_SETS[name][1]}")

    if bundle.info.dropped_addresses:
        st.write("Direcciones descartadas por el split / addresses dropped by the split:",
                 ", ".join(bundle.info.dropped_addresses))

    st.markdown(
        "### Cómo leer la demo / How to read the demo\n"
        "- `magnitude` y `spectrum` usan el burst completo: pueden leer la "
        "dirección ICAO de las muestras 64-160. / Full-burst features may read "
        "the ICAO address from samples 64-160.\n"
        "- Las features de preámbulo son la vía honesta de fingerprinting; su "
        "accuracy cercana al azar es el resultado esperado. / Preamble features "
        "are the honest fingerprinting route; near-chance accuracy is expected.\n"
        "- La confianza es `predict_proba` del clasificador, no una probabilidad "
        "calibrada. / Confidence is the classifier's `predict_proba`, not a "
        "calibrated probability."
    )
