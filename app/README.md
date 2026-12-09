# Streamlit demo / Demo interactiva

Interactive demo for the LUMINAi ADS-B challenge. It predicts the **ICAO address**
(24-bit aircraft identifier) from one recorded IQ burst. It does **not** predict
the aircraft model (Boeing/Airbus): that information is not in the data.

Demo interactiva del reto LUMINAi. Predice la **dirección ICAO** (identificador de
24 bits) a partir de un burst IQ grabado. **No** predice el modelo de avión
(Boeing/Airbus): esa información no está en los datos.

---

## 1) What the app should do / Qué debería hacer

| Requirement | How the app satisfies it |
|---|---|
| Predict the ICAO address from the signal, not the aircraft model. | The label is `detection.icao`; the UI says it explicitly. |
| Keep the evaluation honest. | Uses the same **capture-group split** as the pipeline, so overlapping recordings never cross train/test. |
| Make leakage visible. | Full-burst features show a red band over samples 64-160 and a warning: those samples can contain the address bits. |
| Compare the honest route against the easy route. | Sidebar switches between full-burst (`magnitude`, `spectrum`) and preamble-only features. |
| Show more than accuracy. | Accuracy, majority baseline, macro F1, confusion matrix, bursts/groups per aircraft. |
| Make one prediction tangible for the presentation. | Pick a held-out burst, predict, then reveal the recorded address and the top-3 scores. |
| Reuse the analysis code, not a fork. | Imports `load_dataset`, `split_by_group`, `extract_features` and the same k-NN/SVM setup from `src/luminai`. |

**What it does not do / Lo que no hace**

- It does not claim a calibrated probability. For the SVM the score is a
  softmax-normalised margin, not a probability.
- It does not hide leakage. Full-burst features are labelled as leakage-prone.
- It does not train on test. The model is fitted on training groups only.

---

## 2) Run it / Cómo arrancarlo

From the repository root / desde la raíz del repositorio:

```powershell
# once / una vez
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-app.txt

# start / arrancar
.\\.venv\\Scripts\\streamlit.exe run app\\streamlit_app.py
```

Then open <http://localhost:8501>. The first load reads the IQ recordings and
extracts features; later runs are cached.

Después abre <http://localhost:8501>. La primera carga lee las grabaciones y
calcula las features; las siguientes usan caché.

> The raw `.c64` files and `recordings.sqlite3` must be in `iq_recordings/`.
> Los ficheros `.c64` y `recordings.sqlite3` deben estar en `iq_recordings/`.

---

## 3) How to use it / Cómo usarlo

1. **Sidebar → Features.** Choose one preset. `magnitude`/`spectrum` use the whole
   burst (warning shown). The other presets use the preamble only.
   *Barra lateral → Features. Elige un preset. `magnitude`/`spectrum` usan el burst
   completo (aviso). El resto usa solo el preámbulo.*
2. **Sidebar → Model.** Pick `k-NN` or `SVM RBF`; tune `k` or `C`.
   *Modelo: elige k-NN o SVM RBF; ajusta `k` o `C`.*
3. **Split and reproducibility.** Leave `Test fraction = 0.3` and `Seed = 0` to
   reproduce the numbers below. *Deja 0.3 y 0 para reproducir los números.*
4. **Tab `🎯 Predicción`.** Pick a test burst (or press 🎲), look at the full burst
   and the preamble, press **🔮 Predecir**, and compare prediction, recorded
   address, correctness, confidence and top-3.
   *Pestaña Predicción: elige un burst de test, mira las señales, pulsa Predecir y
   compara predicción, dirección real, acierto, confianza y top-3.*
5. **Tab `📊 Rendimiento`.** Read accuracy, baseline, macro F1 and the confusion
   matrix. *Pestaña Rendimiento: accuracy, baseline, F1 macro y matriz de confusión.*
6. **Tab `🗂️ Datos`.** Dataset summary, active features and the split table.
   *Pestaña Datos: resumen, features activas y tabla del split.*

---

## 4) Three worked examples / Tres ejemplos guiados

All three use **Test fraction 0.3** and **Seed 0**; the controls are in the
sidebar. The burst ids are real test bursts from that split. For each one the
tables show **exactly what to set, what the model predicts and what the recorded
(real) address is**.

Los tres usan **Test fraction 0.3** y **Seed 0** (barra lateral). Los ids son
bursts de test reales de ese split. Para cada uno se indica **qué poner, qué
predice el modelo y cuál es la dirección real grabada**.

### 🟢 Example 1 — "Ideal" (looks great, but it leaks) / "Ideal" (luce bien, pero hay fuga)

**Sidebar / barra lateral**

| Control | Exact value |
|---|---|
| Features | `Burst completo · magnitude / Full burst` |
| Model | `SVM RBF` |
| C | `10.0` |
| Test fraction | `0.3` |
| Seed | `0` |

**Tab `🎯 Predicción` → `Burst de test`** (exact label / etiqueta exacta):

`#1412 · 3F54D2 · grupo 45`

Then press **🔮 Predecir este burst / Predict**.

| Field on screen | Value |
|---|---|
| Predicción / Prediction | **`3F54D2`** |
| Dirección real / Recorded | **`3F54D2`** |
| ¿Correcto? / Correct? | **✅ Sí** |
| Score (SVM) | **≈ 0.70** |
| Mensaje / Message | `8D3F54D29924080C405015D8DD3F` |
| Top 3 | `3F54D2` first; the other two classes follow with lower scores |

**Tab `📊 Rendimiento`:** accuracy **0.912**, baseline **0.368**, macro F1
**0.724**, plus the warning about samples 64–160.

What to say / qué decir: this is the "ideal" number that looks like success, but
it is not fingerprinting. The full burst includes samples 64–160, which can carry
the ICAO address; the model may be reading the label. The honest comparison is
Example 2.

*Este es el número "ideal" que parece un éxito, pero no es fingerprinting. El
burst completo incluye las muestras 64–160, que pueden contener la dirección
ICAO; el modelo puede estar leyendo la etiqueta. La comparación honesta es el
Ejemplo 2.*

### 🟡 Example 2 — "Average" (honest preamble, at baseline) / "Promedio" (preámbulo honesto, en la baseline)

**Sidebar / barra lateral**

| Control | Exact value |
|---|---|
| Features | `Solo preámbulo · magnitud + fase / Preamble mag + phase` |
| Model | `SVM RBF` |
| C | `10.0` |
| Test fraction | `0.3` |
| Seed | `0` |

**A correct burst / un burst correcto:** select `#1854 · 3EB7B5 · grupo 58` and
press **Predecir**.

| Field on screen | Value |
|---|---|
| Predicción / Prediction | **`3EB7B5`** |
| Dirección real / Recorded | **`3EB7B5`** |
| ¿Correcto? / Correct? | **✅ Sí** |
| Score (SVM) | **≈ 0.64** |
| Mensaje / Message | `8F3EB7B5E10488000000000EFDA9` |

**A wrong burst / un burst fallido:** select `#2313 · 3C6674 · grupo 65` and press
**Predecir**.

| Field on screen | Value |
|---|---|
| Predicción / Prediction | **`3EB7B5`** |
| Dirección real / Recorded | **`3C6674`** |
| ¿Correcto? / Correct? | **❌ No** |
| Score (SVM) | **≈ 0.78** |
| Mensaje / Message | `8D3C667458B1A7DC086B74CF192E` |

**Tab `📊 Rendimiento`:** accuracy **0.332**, baseline **0.368**, macro F1
**0.059**.

What to say / qué decir: the honest preamble route is at or slightly below the
majority baseline. The model can be confident (0.78) and still wrong; the SVM
score is a normalised margin, not a calibrated probability. Beating this level
would be the real result.

*La vía honesta del preámbulo está en la baseline o por debajo. El modelo puede
estar seguro (0,78) y equivocarse; el score del SVM es un margen normalizado, no
una probabilidad calibrada. Superar este nivel sería el resultado real.*

### 🔴 Example 3 — "Bad" (clearly below baseline) / "Malo" (claramente por debajo de la baseline)

**Sidebar / barra lateral**

| Control | Exact value |
|---|---|
| Features | `Solo preámbulo · fase / Preamble phase` |
| Model | `k-NN` |
| k | `1` |
| Test fraction | `0.3` |
| Seed | `0` |

**Tab `🎯 Predicción` → `Burst de test`:** `#371 · 3D1FBB · grupo 14` and press
**Predecir**.

| Field on screen | Value |
|---|---|
| Predicción / Prediction | **`4D03C0`** |
| Dirección real / Recorded | **`3D1FBB`** |
| ¿Correcto? / Correct? | **❌ No** |
| Confianza / Confidence (k-NN vote share) | **100%** (1/1) |
| Mensaje / Message | `8E3D1FBB211441C5C79820E0496B` |

**Tab `📊 Rendimiento`:** accuracy **0.182**, baseline **0.368**, macro F1
**0.076**.

What to say / qué decir: with `k=1` the "100% confidence" only means the single
nearest neighbour has that label; it says nothing about reliability. Phase alone
is not enough on this dataset.

*Con `k=1` la "confianza" del 100% solo significa que el vecino más cercano tiene
esa etiqueta; no dice nada sobre la fiabilidad. La fase sola no basta en este
dataset.*

| Example | Features | Model | Accuracy | Baseline | Macro F1 | Burst | Predicted / Real |
|---|---|---|---|---|---|---|---|
| 🟢 Ideal (leaky) | `magnitude` | SVM C=10 | 0.912 | 0.368 | 0.724 | `#1412` | `3F54D2` / `3F54D2` ✅ |
| 🟡 Average | `preamble_mag,preamble_phase` | SVM C=10 | 0.332 | 0.368 | 0.059 | `#1854` | `3EB7B5` / `3EB7B5` ✅ |
| 🟡 Average (miss) | `preamble_mag,preamble_phase` | SVM C=10 | 0.332 | 0.368 | 0.059 | `#2313` | `3EB7B5` / `3C6674` ❌ |
| 🔴 Bad | `preamble_phase` | k-NN k=1 | 0.182 | 0.368 | 0.076 | `#371` | `4D03C0` / `3D1FBB` ❌ |

> The app does not clean low-SNR bursts (the notebook removes 3 with SNR < 10 dB),
> so its preamble numbers can differ slightly from the notebook. Both tell the
> same story: preamble-only is near chance.
> *La app no limpia bursts de SNR bajo (el notebook elimina 3 con SNR < 10 dB), así
> que sus números de preámbulo pueden diferir un poco del notebook. Ambos cuentan
> lo mismo: solo con preámbulo está cerca del azar.*

---

## 5) How to read the result / Cómo leer el resultado

- **Accuracy vs baseline.** If accuracy is not above the majority baseline, the
  model has not demonstrated useful learning. *Si la accuracy no supera la
  baseline mayoritaria, el modelo no demuestra aprendizaje útil.*
- **Macro F1.** With 18 classes, accuracy can be dominated by `3EB7B5`. Macro F1
  gives every class the same weight. *Con 18 clases, la accuracy la domina
  `3EB7B5`; el F1 macro da el mismo peso a todas.*
- **Confidence.** k-NN shows the vote share; SVM shows a softmax-normalised
  margin. Neither is a calibrated probability. *k-NN muestra la fracción de
  vecinos; SVM un margen normalizado. Ninguno es una probabilidad calibrada.*
- **Full-burst vs preamble.** Full-burst scores are high because samples 64-160
  can contain the address. Preamble-only scores near chance are the honest
  fingerprinting result. *El burst completo da scores altos porque las muestras
  64-160 pueden contener la dirección. El preámbulo cerca del azar es el
  resultado honesto.*
- **Never transmit on 1090 MHz.** The demo is receive-only. *Nunca transmitas en
  1090 MHz. La demo es solo de recepción.*

---

## 6) Final evaluation table / Tabla final de evaluación

Canonical numbers from the notebook (cleaned split, **one** held-out evaluation).
The baseline is exact: the majority class in the **training** set is `3EB7B5`
(437 of 1,300 training bursts), so the rule predicts `3EB7B5` for every test
burst; it scores 0.368 because 113 of the 307 test bursts are `3EB7B5`.

| Model | Accuracy | Balanced accuracy | Macro F1 |
|---|---|---|---|
| Majority baseline (`3EB7B5`) | 0.368 | 0.056 | 0.030 |
| k-NN, `k=21` | 0.326 | 0.067 | 0.051 |
| RBF SVM, `C=1`, `gamma=scale` | 0.381 | 0.068 | 0.050 |

The CLI table with the other feature sets (full burst, spectrum, preamble) is in
[`src/README.md`](../src/README.md). Remember: full-burst accuracy (0.912) is
leakage-prone, not fingerprinting.

*La tabla de la CLI con el resto de features está en `src/README.md`. Recuerda: la
accuracy del burst completo (0,912) tiene posible fuga, no es fingerprinting.*

---

## 7) Why k-NN and RBF SVM? / ¿Por qué k-NN y SVM RBF?

Short version: they are the right references for a **small, 63-dimensional,
18-class problem with non-linear structure**, and they test two complementary
ideas. Full reasoning, including why not other models, is in
[`src/README.md`](../src/README.md) (decision 8).

- **k-NN** is non-parametric and local: it asks whether similar preambles are
  actually close in feature space. One hyperparameter `k` makes tuning hard to
  overfit, and neighbours are easy to explain in a presentation. *No
  paramétrico y local: pregunta si preámbulos parecidos están cerca en el espacio
  de features. Un solo hiperparámetro y vecinos fáciles de explicar.*
- **RBF SVM** is a margin method: it handles non-linear boundaries with few
  samples and regularises through `C`/`gamma`. It is a strong default when
  samples are scarce relative to the feature dimension. *Método de margen:
  maneja fronteras no lineales con pocas muestras y regulariza con `C`/`gamma`.*
- **Why not others:** linear/logistic regression is too rigid for weak non-linear
  patterns; random forest/boosting overfit at ~1,300 samples and need more
  tuning; neural nets are data-hungry; Naive Bayes assumes independent samples
  (they are correlated); clustering is unsupervised. *Lineal/logística es
  demasiado rígida; random forest/boosting sobreajusta con ~1.300 muestras;
  redes neuronales necesitan más datos; Naive Bayes asume independencia; el
  clustering no predice etiquetas.*
