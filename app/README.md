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

All three use **Test fraction 0.3** and **Seed 0**. The burst ids are real test
bursts from that split.

Los tres usan **Test fraction 0.3** y **Seed 0**. Los ids son bursts de test reales
de ese split.

### 🟢 Example 1 — "Ideal" (looks great, but it leaks) / "Ideal" (luce bien, pero hay fuga)

| Setting | Value |
|---|---|
| Features | `Burst completo · magnitude` |
| Model | `SVM RBF`, `C = 10` |
| Burst | `#1412 · 3F54D2 · grupo 45` |

What you should see / qué deberías ver:

- Metrics: **accuracy 0.912**, baseline 0.368, **macro F1 0.724**.
- Prediction: `3F54D2`, recorded `3F54D2`, **✅ correct**, normalised score ≈ **0.70**.
- A warning is visible: samples 64-160 can carry the ICAO address bits.

Message for the presentation / mensaje para la presentación: this is the number
that "looks like success", but it is not fingerprinting. The model can be reading
the address from the data block. The honest comparison is the next example.

*Este es el número que "parece un éxito", pero no es fingerprinting: el modelo
puede estar leyendo la dirección del bloque de datos. La comparación honesta es
el siguiente ejemplo.*

### 🟡 Example 2 — "Average" (honest preamble, at baseline) / "Promedio" (preámbulo honesto, en la baseline)

| Setting | Value |
|---|---|
| Features | `Solo preámbulo · magnitud + fase` |
| Model | `SVM RBF`, `C = 10` |
| Hit | `#1854 · 3EB7B5 · grupo 58` |
| Miss | `#2313 · 3C6674 · grupo 65` |

What you should see / qué deberías ver:

- Metrics: **accuracy 0.332**, baseline 0.368, **macro F1 0.059**.
- Hit: `#1854` predicts `3EB7B5`, **✅ correct**, score ≈ **0.64**.
- Miss: `#2313` predicts `3EB7B5` (recorded `3C6674`), **❌ wrong**, score ≈ **0.78**.

Message / mensaje: the honest preamble route is **at or slightly below the
majority baseline**. The model can be confident and still wrong, so the score is
not a calibrated probability. Beating this level would be the real result.

*La vía honesta del preámbulo está en la baseline o por debajo. El modelo puede
estar seguro y equivocarse: el score no es una probabilidad calibrada. Superar
este nivel sería el resultado real.*

### 🔴 Example 3 — "Bad" (clearly below baseline) / "Malo" (claramente por debajo de la baseline)

| Setting | Value |
|---|---|
| Features | `Solo preámbulo · fase` |
| Model | `k-NN`, `k = 1` |
| Burst | `#371 · 3D1FBB · grupo 14` |

What you should see / qué deberías ver:

- Metrics: **accuracy 0.182**, baseline 0.368, **macro F1 0.076**.
- Prediction: `4D03C0`, recorded `3D1FBB`, **❌ wrong**, confidence **100%**
  (vote share 1/1).

Message / mensaje: `k = 1` gives "100% confidence" because it copies the single
nearest neighbour. A high confidence with `k = 1` means nothing. Phase alone is
not enough to identify the transmitter in this dataset.

*Con `k = 1` la "confianza" es 100% porque copia el vecino más cercano. Una
confianza alta con `k = 1` no significa nada. La fase sola no basta para
identificar el transmisor en estos datos.*

| Example | Features | Model | Accuracy | Baseline | Macro F1 | Burst | Result |
|---|---|---|---|---|---|---|---|
| 🟢 Ideal (leaky) | `magnitude` | SVM C=10 | 0.912 | 0.368 | 0.724 | `#1412` | ✅ 0.70 |
| 🟡 Average | `preamble_mag,preamble_phase` | SVM C=10 | 0.332 | 0.368 | 0.059 | `#1854` / `#2313` | ✅ 0.64 / ❌ 0.78 |
| 🔴 Bad | `preamble_phase` | k-NN k=1 | 0.182 | 0.368 | 0.076 | `#371` | ❌ 1.00 |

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
