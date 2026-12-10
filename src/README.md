# LUMINAi challenge scaffold / Andamiaje del reto LUMINAi

This folder holds the shared code for the ADS-B transmitter-identification lab.
`README.md` at the repository root (the worksheet and its setup) was not
changed: everything here is additive.

Esta carpeta contiene el código compartido del laboratorio de identificación de
transmisores ADS-B. El `README.md` de la raíz (el enunciado y su instalación) no
se ha modificado: todo lo de aquí es aditivo.

- [English](#english)
  - [Quick start](#quick-start)
  - [Layout](#layout)
  - [Design decisions and their reasons](#design-decisions-and-their-reasons)
  - [Verified numbers](#verified-numbers)
  - [What is intentionally out of scope](#what-is-intentionally-out-of-scope)
- [Español](#español)
  - [Inicio rápido](#inicio-rápido)
  - [Estructura](#estructura)
  - [Decisiones de diseño y su motivo](#decisiones-de-diseño-y-su-motivo)
  - [Cifras verificadas](#cifras-verificadas)
  - [Qué queda fuera de alcance a propósito](#qué-queda-fuera-de-alcance-a-propósito)

## English

### Quick start

Run from the repository root, with the virtual environment created as the root
`README.md` describes.

```powershell
.\.venv\Scripts\Activate.ps1
python src\train.py                                   # magnitude + k-NN
python src\train.py --model svm                       # magnitude + RBF SVM
python src\train.py --features preamble_mag --k 1     # preamble-only baseline
python src\train.py --list-features
```

To open the notebooks with the project environment in VS Code, install the
kernel once (tooling only, not an analysis dependency) and pick
**Python (LUMINAi)** as the notebook kernel:

```powershell
pip install -r requirements-dev.txt
python -m ipykernel install --user --name luminai --display-name "Python (LUMINAi)"
```

#### Interactive demo (Streamlit)

The optional demo app reuses the same group split and model code:

```powershell
pip install -r requirements-app.txt
.\.venv\Scripts\streamlit.exe run app\streamlit_app.py
```

It lets you pick a held-out burst, plot it, predict the address and reveal the
recorded one, with live accuracy, macro F1 and a confusion matrix. The sidebar
switches between full-burst `magnitude` (high score, possible address-bit
leakage, shown with a warning) and preamble-only features (the honest
fingerprinting route, near chance). Streamlit is kept out of `requirements.txt`
because the analysis pipeline does not need it.

See [`app/README.md`](../app/README.md) for what the demo does, how to use it and
three reproducible worked examples (ideal/leaky, average, bad) with real burst
ids and expected numbers. A ready-to-use video script prompt with the full
challenge context is in [`docs/video-prompt.md`](../docs/video-prompt.md); the
finished explainer, its scripts and its external subtitles are documented in
[`docs/video/README.md`](../docs/video/README.md).

### Layout

| Path | Purpose | Why it exists |
|---|---|---|
| `luminai/dataset.py` | SQLite loading, DF17 filter, capture groups, per-address counts | Everything downstream needs one consistent, group-aware view of the index |
| `luminai/bursts.py` | Reads 480-sample bursts from `.c64` files | Centralises the sample layout and the file-offset rule |
| `luminai/features.py` | Named feature extractors and `extract_features` | Keeps feature choice swappable so the presentation can compare options |
| `luminai/split.py` | Group-aware train/test split, per-class capping | Prevents leakage from overlapping recordings and reports the classes lost |
| `luminai/evaluate.py` | Standardise, fit k-NN or SVM, score, confusion matrix | One reproducible evaluation path for every feature set |
| `train.py` | Command-line entry point with a text report | Runs the whole pipeline without a notebook |
| `luminai/analysis.py` | SNR, grouped selection, paired bootstrap, permutation tests, PCA, neighbour audit | Shared by the extended analysis so every presentation number has one implementation |
| `extended_analysis.py` | Reproduces the notebook split and writes `docs/results/extended_metrics.json` and `docs/deck/deck_data.js` | Feeds the Friday deck and the extended video from one audited run |
| `../app/streamlit_app.py` | Interactive demo: pick a burst, predict, compare modes | Makes the prediction tangible for Friday without changing the analysis code |
| `../notebooks/explore.ipynb` | Data overview, one burst plot, feature comparison | The exploration surface the worksheet asks for |
| `../results/` | Figures and tables for Friday | Kept in git, unlike generated `*.npy`/`*.npz` |

### Design decisions and their reasons

1. **Burst offset uses `timestamp`, not `sample_offset`.**
   `sample_offset` counts from the start of the receiver stream. Checked on all
   2,265 DF17 rows: the difference from the file-relative index is a
   per-recording constant, up to ~2·10¹⁰ samples. The file-relative index must
   therefore come from `(timestamp - start_time) * sample_rate`, as the
   worksheet's §7.1 example does.

2. **Only DF17 bursts are loaded by default.**
   The labels in the lab are the addresses of extended squitters. The index has
   3,005 detections, of which 2,265 are DF17; `load_dataset(df17_only=False)`
   keeps the rest for experiments.

3. **Capture groups are merged transitively.**
   Two files whose time intervals intersect may contain the same physical
   burst. Grouping by interval overlap, not by address, is what stops a burst
   from appearing on both sides of the split. Result: 75 groups over 140 files.

4. **The split moves whole groups and keeps a training group per aircraft.**
   For each address with at least two groups, the candidate test group is the
   one closest to 30% of that address's bursts. A candidate is rejected if it
   would leave any aircraft without a training group, because groups are shared
   between aircraft. Addresses left with only one side are dropped and printed;
   that is why 18 of the 40 addresses survive.

5. **`magnitude` is the default feature; the preamble sets stay available.**
   The worksheet's §7.3 baseline is the peak-normalised magnitude trace, and it
   gives a meaningful reference on this data. Preamble-only features are the
   actual fingerprinting route and are kept for comparison. The default is not
   a claim that the magnitude trace is the right answer: it also contains the
   PPM bit pattern.

6. **The whole-burst magnitude can read the address, so check it.**
   Bits 8-31 of the data block (samples 64-160) carry the 24-bit address. A
   classifier on the full trace can decode it instead of fingerprinting the
   transmitter. The worksheet's shuffle test is the intended check; the
   notebook ends with a note saying so. Do not present the high score as a
   fingerprinting result without that ablation.

7. **`StandardScaler` before k-NN/SVM.**
   Feature blocks use different units (normalised magnitudes, decibels, radians
   per sample). Scaling avoids one block dominating the distance or the kernel.

8. **k-NN and RBF SVM are the right references for this dataset; here is why.**
   Both are suggested by the worksheet, both live in scikit-learn (already in
   `requirements.txt`), and they cover two different inductive biases:
   - **k-NN** is non-parametric and local: it assumes that similar preambles
     belong to the same transmitter, so it tests whether the raw feature space
     contains usable clusters. One hyperparameter (`k`) makes it hard to overfit
     by tuning, and the nearest neighbours are easy to show in a presentation.
   - **RBF SVM** is a margin method: it handles non-linear boundaries in a
     63-dimensional, small-sample problem, and its `C`/`gamma` regularisation
     controls overfitting. It is a strong baseline when the number of samples is
     small relative to the feature dimension.
   Both are scaled first (item 7) and evaluated with the same grouped split.
   **Why not other models.**
   - **Linear/logistic regression:** the preamble differences are weak and
     likely non-linear, so a linear boundary is too rigid; it would need manual
     feature engineering to be competitive.
   - **Random forest / gradient boosting:** powerful, but with about 1,300
     training bursts and 18 classes they overfit quickly and need much more
     tuning; they also make the "which samples are similar" story harder to
     explain.
   - **Neural networks:** data-hungry and high-variance at this sample size; no
     evidence that they would beat a kernel method here.
   - **Naive Bayes:** assumes independent features, but neighbouring IQ samples
     are strongly correlated.
   - **Clustering (k-means, etc.):** unsupervised, so it does not answer the
     label-prediction question.
   A future iteration can add a linear SVM or a small random forest as a
   comparison, but only with the same grouped CV and the same leakage audit.
   `ipykernel` was installed only as notebook tooling (a kernel for
   VS Code/Jupyter); it does not change the pipeline or the results.

9. **`results/` is tracked but generated arrays are not.**
   `.gitignore` already excludes `*.npy`, `*.npz`, `*.c64` and `*.sqlite3`; the
   results folder only keeps figures and tables that the team wants to commit.

10. **Nothing existing was edited.**
    `.gitignore`, the root `README.md`, the worksheet, the PDF and the raw data
    were left untouched because they already matched the lab's instructions.
    `git status` shows only new untracked folders (`src/`, `notebooks/`,
    `results/`, `app/`, `.vscode/`) and the new requirements files.

11. **The Streamlit app is a thin demo layer, not a second pipeline.**
    It imports `load_dataset`, `split_by_group`, `extract_features` and the same
    k-NN/SVM setup, so its numbers match `train.py` exactly. Streamlit lives in
    `requirements-app.txt` because it is presentation tooling. The app shows a
    warning whenever a full-burst feature (`magnitude`, `spectrum`) is selected,
    because samples 64-160 can leak the ICAO address.

### Verified numbers

Data check (matches the worksheet's §6 overview):

| Check | Value |
|---|---|
| Recordings / DF17 detections | 140 / 2,265 (of 3,005 total) |
| Addresses | 40 DF17 (43 in `recordings`) |
| Capture groups | 75 |
| Addresses in more than one group | 18 |
| Detection 10 file index | 51,604,714 (as expected) |
| Bursts outside their file | 0 |
| Address/record label mismatches | 0 |

Group-disjoint split and evaluation on all 18 usable addresses:

| Features | Model | Accuracy | Majority baseline | Macro F1 |
|---|---|---|---|---|
| `magnitude` (480 samples) | k-NN, k=3 | 0.857 | 0.368 | 0.562 |
| `magnitude` (480 samples) | RBF SVM | 0.912 | 0.368 | 0.724 |
| `spectrum` (512 bins) | k-NN, k=1 | 0.811 | 0.368 | 0.507 |
| `preamble_mag` (32 samples) | k-NN, k=1 | 0.205 | 0.368 | 0.051 |
| `preamble_phase` (31 values) | k-NN, k=1 | 0.182 | 0.368 | 0.076 |

Split: 1,303 train bursts / 307 test bursts, 13 test groups. The preamble-only
accuracy sits below the majority baseline, which is consistent with the preamble
having the same pulse pattern for every aircraft. The full-burst rows are high
because samples 64-160 can carry the ICAO address (leakage); do not read them as
fingerprinting. `preamble_mag` is peak-normalised by the **preamble** peak, not
the whole-burst peak, so the data block cannot scale the feature.

#### Preamble-only notebook (`notebooks/preamble_fingerprint.ipynb`)

Full EDA, justified cleaning, group split, grouped-CV model selection and one
final test run:

- Cleaning: 3 of 2,265 bursts removed (estimated SNR < 10 dB); 2,262 kept, of
  which 1,607 belong to the 18 usable addresses. No non-finite IQ, zero-energy
  bursts, duplicate `(address, timestamp)` pairs or label mismatches were found;
  repeated messages were kept as legitimate retransmissions.
- Split: 1,300 train / 307 test bursts, 34 training groups / 13 test groups.
- Model selection with `GroupKFold(5)` on training groups, scoring macro F1:
  k-NN `k=1..25` -> best `k=21` (CV 0.052); SVM over `C x gamma` -> best
  `C=1`, `gamma=scale` (CV 0.069).
- Held-out test (untouched during selection): k-NN 0.326 accuracy / 0.051 macro
  F1; SVM 0.381 / 0.050; majority baseline 0.368. Preamble-only is at chance in
  macro F1: the pulse pattern is identical by specification, so the honest
  fingerprinting problem needs better features, not just a better classifier.

Final held-out test (notebook, cleaned split, **one** evaluation):

| Model | Accuracy | Balanced accuracy | Macro F1 | Selection |
|---|---|---|---|---|
| Majority baseline (`3EB7B5`) | 0.368 | 0.056 | 0.030 | trivial rule, not selected |
| k-NN, `k=21` | 0.326 | 0.067 | 0.051 | best k-NN by grouped CV (0.052) |
| RBF SVM, `C=1`, `gamma=scale` | 0.381 | 0.068 | 0.050 | best SVM by grouped CV (0.069); final choice |

**Exact baseline.** The majority class in the **training** set is `3EB7B5`
(437 of 1,300 training bursts). The baseline predicts `3EB7B5` for every test
burst without looking at the signal; it scores 0.368 because 113 of the 307 test
bursts are `3EB7B5`. This rule is fitted on train only, like every other model.

### Extended analysis

`python src/extended_analysis.py` (about 25 minutes, most of it the leaky
480/512-dimensional grid searches) reproduces the cleaned notebook split
exactly (1,300 / 307 bursts, k=21, C=1, 0.381 / 0.050) and adds the analyses
the jury asked for. Every number goes to `docs/results/extended_metrics.json`.

| Question | Method | Result |
|---|---|---|
| Better than the baseline? | Paired group bootstrap, 5,000 resamples of test groups | SVM − baseline macro F1 +0.021, 95 % CI [−0.005, +0.052], p = 0.36: **no** |
| Better than random labels? | Label permutation, 5,000 shuffles | SVM macro F1 0.050 vs 0.036, p < 0.001: weak signal, mostly from the two largest classes |
| Clusters by aircraft or capture? | PCA (2 components) and nearest neighbour in 63-D | PC1+PC2 = 19 % of variance; nearest neighbour is the same aircraft 24 % (random 18 %), same capture 11 % (random 6 %) |
| Which features matter? | Permutation importance, SVM, test set, 30 repeats | 1 of 63 clearly above zero (a phase increment, ~0.005) |
| Magnitude vs phase vs spectrum? | SVM re-tuned by grouped CV per set, one test each | Best preamble set: spectrum 0.436 / 0.062; full burst (leaky) 0.909 / 0.716 |
| Why 0.332 in the app? | 2 × 2: cleaning × C | C alone: C=1 → 0.381 on both data sets, C=10 → 0.332 / 0.336 |
| Confound | Dominant aircraft per capture group | 37 of 47 groups hold one aircraft (90 % of bursts) |

The test set was used for importance and for the ablation **after** the model
was fixed; those results are descriptive and are not used to choose a model.

### What is intentionally out of scope

- `dataset.txt` was not supplied; the file list comes from
  `SELECT filename FROM recordings`, so nothing is missing for the pipeline.
- No model artefacts are committed; the metrics JSON is small and kept in git
  so the deck and video can be rebuilt without the IQ files.

## Español

### Inicio rápido

Ejecuta desde la raíz del repositorio, con el entorno virtual creado como
describe el `README.md` de la raíz.

```powershell
.\.venv\Scripts\Activate.ps1
python src\train.py                                   # magnitud + k-NN
python src\train.py --model svm                       # magnitud + SVM RBF
python src\train.py --features preamble_mag --k 1     # referencia solo preámbulo
python src\train.py --list-features
```

Para abrir los notebooks con el entorno del proyecto en VS Code, instala el
kernel una vez (solo herramienta, no dependencia de análisis) y elige
**Python (LUMINAi)** como kernel del notebook:

```powershell
pip install -r requirements-dev.txt
python -m ipykernel install --user --name luminai --display-name "Python (LUMINAi)"
```

#### Demo interactiva (Streamlit)

La app de demo reutiliza el mismo split por grupo y el mismo código de modelo:

```powershell
pip install -r requirements-app.txt
.\.venv\Scripts\streamlit.exe run app\streamlit_app.py
```

Permite elegir un burst de test, dibujarlo, predecir la dirección y revelar la
grabada, con accuracy, F1 macro y matriz de confusión en vivo. La barra lateral
alterna entre `magnitude` del burst completo (resultado alto, posible fuga de
los bits de dirección, con aviso) y features solo de preámbulo (la vía honesta
de fingerprinting, cercana al azar). Streamlit queda fuera de `requirements.txt`
porque el pipeline de análisis no lo necesita.

Ver [`app/README.md`](../app/README.md) para qué hace la demo, cómo usarla y tres
ejemplos reproducibles (ideal/con fuga, promedio, malo) con ids de burst reales y
números esperados. El prompt listo para crear el vídeo explicativo con todo el
contexto del reto está en [`docs/video-prompt.md`](../docs/video-prompt.md); el
vídeo final, sus scripts y sus subtítulos externos están documentados en
[`docs/video/README.md`](../docs/video/README.md).

### Estructura

| Ruta | Función | Por qué existe |
|---|---|---|
| `luminai/dataset.py` | Carga SQLite, filtro DF17, grupos de captura, conteos por dirección | Todo lo demás necesita una vista única y consciente de los grupos |
| `luminai/bursts.py` | Lee bursts de 480 muestras de los `.c64` | Centraliza el formato de muestra y la regla de offset |
| `luminai/features.py` | Extractores con nombre y `extract_features` | Permite cambiar de features para comparar en la presentación |
| `luminai/split.py` | Split por grupo y límite por clase | Evita fuga de datos entre grabaciones solapadas y reporta las clases perdidas |
| `luminai/evaluate.py` | Estandariza, ajusta k-NN o SVM, evalúa y hace la matriz de confusión | Una ruta de evaluación reproducible para cada conjunto de features |
| `train.py` | Entrada de línea de comandos con informe de texto | Ejecuta todo el pipeline sin notebook |
| `luminai/analysis.py` | SNR, selección agrupada, bootstrap pareado, tests de permutación, PCA, auditoría de vecinos | Lo comparte el análisis ampliado para que cada cifra de la presentación tenga una sola implementación |
| `extended_analysis.py` | Reproduce el split del notebook y escribe `docs/results/extended_metrics.json` y `docs/deck/deck_data.js` | Alimenta el deck del viernes y el vídeo ampliado desde una única ejecución auditada |
| `../app/streamlit_app.py` | Demo interactiva: elegir burst, predecir, comparar modos | Hace tangible la predicción para el viernes sin tocar el código de análisis |
| `../notebooks/explore.ipynb` | Resumen de datos, dibujo de un burst, comparación de features | La superficie de exploración que pide el enunciado |
| `../results/` | Figuras y tablas para el viernes | Se versiona, a diferencia de los `*.npy`/`*.npz` generados |

### Decisiones de diseño y su motivo

1. **El offset del burst usa `timestamp`, no `sample_offset`.**
   `sample_offset` cuenta desde el inicio del flujo del receptor. Comprobado en
   las 2.265 filas DF17: la diferencia con el índice relativo al fichero es una
   constante por grabación, de hasta ~2·10¹⁰ muestras. Por tanto el índice debe
   calcularse como `(timestamp - start_time) * sample_rate`, igual que el
   ejemplo de §7.1 del enunciado.

2. **Por defecto solo se cargan bursts DF17.**
   Las etiquetas del laboratorio son las direcciones de los extended squitters.
   El índice tiene 3.005 detecciones, de las que 2.265 son DF17;
   `load_dataset(df17_only=False)` conserva el resto para experimentos.

3. **Los grupos de captura se fusionan de forma transitiva.**
   Dos ficheros con intervalos de tiempo que se cruzan pueden contener el mismo
   burst físico. Agrupar por solape temporal, no por dirección, es lo que evita
   que un burst caiga en train y en test. Resultado: 75 grupos en 140 ficheros.

4. **El split mueve grupos completos y conserva un grupo de entrenamiento por
   aeronave.**
   Para cada dirección con al menos dos grupos, el grupo candidato a test es el
   más cercano al 30% de sus bursts. Un candidato se descarta si dejaría a
   cualquier aeronave sin grupo de entrenamiento, porque los grupos se comparten
   entre aeronaves. Las direcciones que quedan con un solo lado se descartan y
   se imprimen; por eso sobreviven 18 de las 40.

5. **La feature por defecto es `magnitude`; los conjuntos de preámbulo siguen
   disponibles.**
   La referencia de §7.3 del enunciado es la traza de magnitud normalizada por
   su pico, y da un resultado útil en estos datos. Las features de preámbulo son
   la vía real de fingerprinting y se mantienen para comparar. Que sea la opción
   por defecto no significa que sea la respuesta correcta: la traza también
   contiene el patrón de bits PPM.

6. **La magnitud del burst completo puede leer la dirección; hay que
   comprobarlo.**
   Los bits 8-31 del bloque de datos (muestras 64-160) llevan la dirección de 24
   bits. Un clasificador sobre la traza completa puede decodificarla en lugar de
   identificar el transmisor. La prueba de barajado del enunciado es la
   comprobación prevista; el notebook termina con una nota que lo explica. No
   presentes la accuracy alta como fingerprinting sin ese análisis.

7. **`StandardScaler` antes de k-NN/SVM.**
   Los bloques de features usan unidades distintas (magnitudes normalizadas,
   decibelios, radianes por muestra). Escalar evita que un bloque domine la
   distancia o el kernel.

8. **k-NN y SVM RBF son las referencias adecuadas para este dataset; por qué.**
   El enunciado sugiere ambos, los dos están en scikit-learn (ya en
   `requirements.txt`) y cubren dos sesgos inductivos distintos:
   - **k-NN** no es paramétrico y es local: asume que preámbulos parecidos
     pertenecen al mismo transmisor, así que comprueba si el espacio de features
     contiene grupos utilizables. Un solo hiperparámetro (`k`) hace difícil
     sobreajustar por tuning, y los vecinos más cercanos son fáciles de enseñar
     en una presentación.
   - **SVM RBF** es un método de margen: maneja fronteras no lineales en un
     problema de 63 dimensiones con pocas muestras, y su regularización
     `C`/`gamma` controla el sobreajuste. Es una baseline fuerte cuando el número
     de muestras es pequeño frente a la dimensión.
   Ambos se escalan antes (punto 7) y se evalúan con el mismo split por grupo.
   **Por qué no otros modelos.**
   - **Regresión lineal/logística:** las diferencias de preámbulo son débiles y
     probablemente no lineales, así que una frontera lineal es demasiado rígida;
     necesitaría ingeniería manual de features para ser competitiva.
   - **Random forest / gradient boosting:** potentes, pero con ~1.300 bursts de
     train y 18 clases sobreajustan rápido y piden mucho más tuning; además
     hacen más difícil explicar "qué muestras son parecidas".
   - **Redes neuronales:** necesitan muchos datos y tienen alta varianza con este
     tamaño; no hay evidencia de que superen a un método de kernel aquí.
   - **Naive Bayes:** asume features independientes, pero muestras IQ vecinas
     están fuertemente correlacionadas.
   - **Clustering (k-means, etc.):** no supervisado, así que no responde a la
     pregunta de predecir la etiqueta.
   Una iteración futura puede añadir una SVM lineal o un random forest pequeño
   como comparación, pero solo con la misma CV agrupada y la misma auditoría de
   fuga.
   `ipykernel` se instaló solo como herramienta de notebook (kernel para
   VS Code/Jupyter); no cambia el pipeline ni los resultados.

9. **`results/` se versiona, pero los arrays generados no.**
   `.gitignore` ya excluye `*.npy`, `*.npz`, `*.c64` y `*.sqlite3`; la carpeta
   de resultados solo guarda figuras y tablas que el equipo quiera commitear.

10. **No se editó nada existente.**
    `.gitignore`, el `README.md` de la raíz, el worksheet, el PDF y los datos
    crudos quedaron intactos porque ya cumplían lo indicado. `git status` solo
    muestra carpetas nuevas sin seguimiento (`src/`, `notebooks/`, `results/`,
    `app/`, `.vscode/`) y los nuevos ficheros de requirements.

11. **La app Streamlit es una capa de demo, no un segundo pipeline.**
    Importa `load_dataset`, `split_by_group`, `extract_features` y la misma
    configuración de k-NN/SVM, así que sus números coinciden exactamente con
    `train.py`. Streamlit vive en `requirements-app.txt` porque es herramienta
    de presentación. La app muestra un aviso siempre que se elige una feature de
    burst completo (`magnitude`, `spectrum`), porque las muestras 64-160 pueden
    filtrar la dirección ICAO.

### Cifras verificadas

Comprobación de datos (coincide con el resumen de §6 del enunciado):

| Comprobación | Valor |
|---|---|
| Grabaciones / detecciones DF17 | 140 / 2.265 (de 3.005 totales) |
| Direcciones | 40 DF17 (43 en `recordings`) |
| Grupos de captura | 75 |
| Direcciones en más de un grupo | 18 |
| Índice de fichero de la detección 10 | 51.604.714 (el esperado) |
| Bursts fuera de su fichero | 0 |
| Direcciones que no coinciden con la etiqueta | 0 |

Split disjunto por grupo y evaluación con las 18 direcciones utilizables:

| Features | Modelo | Accuracy | Baseline mayoritaria | F1 macro |
|---|---|---|---|---|
| `magnitude` (480 muestras) | k-NN, k=3 | 0,857 | 0,368 | 0,562 |
| `magnitude` (480 muestras) | SVM RBF | 0,912 | 0,368 | 0,724 |
| `spectrum` (512 bins) | k-NN, k=1 | 0,811 | 0,368 | 0,507 |
| `preamble_mag` (32 muestras) | k-NN, k=1 | 0,205 | 0,368 | 0,051 |
| `preamble_phase` (31 valores) | k-NN, k=1 | 0,182 | 0,368 | 0,076 |

Split: 1.303 bursts de train / 307 de test, 13 grupos de test. La accuracy solo
con preámbulo queda por debajo de la baseline mayoritaria, coherente con que el
preámbulo tiene el mismo patrón de pulsos en todas las aeronaves. Las filas de
burst completo son altas porque las muestras 64-160 pueden contener la dirección
ICAO (fuga); no deben leerse como fingerprinting. `preamble_mag` se normaliza
con el pico del **preámbulo**, no con el del burst completo, para que el bloque
de datos no pueda escalar la feature.

#### Notebook solo con preámbulo (`notebooks/preamble_fingerprint.ipynb`)

EDA completo, limpieza justificada, split por grupo, selección de modelo con
validación agrupada y una única evaluación final en test:

- Limpieza: 3 de 2.265 bursts eliminados (SNR estimado < 10 dB); 2.262
  conservados, de los que 1.607 pertenecen a las 18 direcciones utilizables. No
  se encontraron IQ no finitos, bursts sin energía, pares duplicados
  `(dirección, timestamp)` ni etiquetas incoherentes; los mensajes repetidos se
  conservaron como retransmisiones legítimas.
- Split: 1.300 bursts de train / 307 de test, 34 grupos de train / 13 de test.
- Selección con `GroupKFold(5)` sobre los grupos de entrenamiento y F1 macro:
  k-NN `k=1..25` -> mejor `k=21` (CV 0,052); SVM sobre `C x gamma` -> mejor
  `C=1`, `gamma=scale` (CV 0,069).
- Test reservado (intacto durante la selección): k-NN 0,326 de accuracy / 0,051
  de F1 macro; SVM 0,381 / 0,050; baseline mayoritaria 0,368. Solo con preámbulo
  el F1 macro está en el nivel del azar: el patrón es idéntico por
  especificación, así que el fingerprinting honesto necesita mejores features,
  no solo un mejor clasificador.

Test final reservado (notebook, split limpio, **una** evaluación):

| Modelo | Accuracy | Balanced accuracy | F1 macro | Selección |
|---|---|---|---|---|
| Baseline mayoritaria (`3EB7B5`) | 0,368 | 0,056 | 0,030 | regla trivial, no se selecciona |
| k-NN, `k=21` | 0,326 | 0,067 | 0,051 | mejor k-NN por CV agrupada (0,052) |
| SVM RBF, `C=1`, `gamma=scale` | 0,381 | 0,068 | 0,050 | mejor SVM por CV agrupada (0,069); elección final |

**Baseline exacta.** La clase mayoritaria del conjunto de **entrenamiento** es
`3EB7B5` (437 de 1.300 bursts de train). La baseline predice `3EB7B5` para todos
los bursts de test sin mirar la señal; acierta 0,368 porque 113 de los 307 bursts
de test son `3EB7B5`. Esta regla se ajusta solo con train, igual que el resto de
modelos.

### Análisis ampliado

`python src/extended_analysis.py` (unos 25 minutos, casi todo por las búsquedas
de hiperparámetros con fuga de 480/512 dimensiones) reproduce exactamente el
split limpio del notebook (1.300 / 307 bursts, k=21, C=1, 0,381 / 0,050) y añade
los análisis que pidió el jurado. Todas las cifras van a
`docs/results/extended_metrics.json`.

| Pregunta | Método | Resultado |
|---|---|---|
| ¿Mejor que la baseline? | Bootstrap pareado por grupos, 5.000 remuestreos de grupos de test | SVM − baseline en F1 macro +0,021, IC 95 % [−0,005, +0,052], p = 0,36: **no** |
| ¿Mejor que etiquetas al azar? | Permutación de etiquetas, 5.000 barajados | F1 macro de la SVM 0,050 frente a 0,036, p < 0,001: señal débil, sobre todo de las dos clases mayores |
| ¿Grupos por avión o por captura? | PCA (2 componentes) y vecino más cercano en 63-D | PC1+PC2 = 19 % de la varianza; el vecino más cercano es el mismo avión el 24 % (azar 18 %) y la misma captura el 11 % (azar 6 %) |
| ¿Qué features importan? | Importancia por permutación, SVM, test, 30 repeticiones | 1 de 63 claramente por encima de cero (un incremento de fase, ~0,005) |
| ¿Magnitud, fase o espectro? | SVM reajustada por CV agrupada en cada conjunto, un test cada uno | Mejor conjunto de preámbulo: espectro 0,436 / 0,062; burst completo (con fuga) 0,909 / 0,716 |
| ¿Por qué 0,332 en la app? | 2 × 2: limpieza × C | Solo C: C=1 → 0,381 con ambos conjuntos, C=10 → 0,332 / 0,336 |
| Confusión de factores | Avión dominante por grupo de captura | 37 de 47 grupos tienen un solo avión (90 % de los bursts) |

El test se usó para la importancia y la ablación **después** de fijar el modelo;
esos resultados son descriptivos y no sirven para elegir modelo.

### Qué queda fuera de alcance a propósito

- No se recibió `dataset.txt`; la lista de ficheros sale de
  `SELECT filename FROM recordings`, así que no falta nada para el pipeline.
- No se commitean artefactos de modelo; el JSON de métricas es pequeño y se
  guarda en git para reconstruir el deck y el vídeo sin los ficheros IQ.
