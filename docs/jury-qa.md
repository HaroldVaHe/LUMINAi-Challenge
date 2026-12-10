# LUMINAi Challenge — Jury question bank / Batería de preguntas del jurado

**EN.** A preparation sheet for the Friday presentation. Every answer is written to be spoken in 30–60 seconds; the numbers in bold are the ones to say out loud. `Evidence` points to the file where the claim can be checked.

**ES.** Hoja de preparación para la presentación del viernes. Cada respuesta está pensada para decirse en 30–60 segundos; los números en negrita son los que conviene decir en voz alta. `Evidence` indica el archivo donde se puede comprobar la afirmación.

## Numbers to have on the tip of your tongue / Números para tener a mano

| Fact / Dato | Value / Valor |
|---|---|
| Recordings / detections / DF17 | **140 / 3,005 / 2,265** |
| DF17 addresses / usable in a group test | **40 / 18** |
| Capture groups / test groups | **75 / 13** |
| Recorded IQ (sum of files) | **4,184 s ≈ 70 min** |
| Burst / preamble | **480 samples (120 µs) / 32 samples (8 µs)** |
| Sampling | **4 MS/s**, centre **1090 MHz** |
| Features | **63** = 32 preamble magnitudes + 31 phase increments |
| Cleaning | **3** bursts below 10 dB estimated SNR (of 2,265) |
| Notebook split | **1,300 train / 307 test**, **34 / 13** groups |
| Models | k-NN **k=21**; RBF SVM **C=1**, gamma=scale |
| Majority baseline | **0.368** accuracy / **0.030** macro F1 |
| k-NN held-out test | **0.326** / **0.051** |
| SVM held-out test | **0.381** / **0.050** |
| Leakage demo (full burst) | **0.912** / **0.724** |
| Leakage audit | **0** shared groups, **0** repeated `(icao, timestamp)`, **0** identical waveforms |

**The 30-second answer / La respuesta de 30 segundos**

**EN.** We asked whether the preamble of an ADS-B burst can identify the aircraft. With a group-disjoint test, 63 preamble features and two standard classifiers, the chosen SVM gets **0.381 accuracy and 0.050 macro F1**, against a **0.368 / 0.030** majority baseline. The famous **0.912** appears only when the data block is visible: samples **64–160** carry the address. Our result is negative and honest, and we can show exactly why.

**ES.** Nos preguntamos si el preámbulo de un burst ADS-B permite identificar la aeronave. Con un test disjunto por grupo, 63 features de preámbulo y dos clasificadores estándar, la SVM elegida obtiene **0,381 de accuracy y 0,050 de F1 macro**, frente a una baseline mayoritaria de **0,368 / 0,030**. El famoso **0,912** aparece solo cuando el bloque de datos está visible: las muestras **64–160** llevan la dirección. Nuestro resultado es negativo y honesto, y podemos demostrar exactamente por qué.

## English

**How to use.** Each answer is a spoken paragraph, not a slide. If a question opens a chain, follow it with the linked questions at the end. Never invent a number; if a number is not in this sheet, say what you measured and what you would test next.

### A. Data and labels

**Q1. What exactly is in the dataset?**
140 IQ recordings and 3,005 detections in a SQLite index. **2,265** detections are DF17 extended squitters, from **40** distinct ICAO addresses, grouped into **75** capture groups. The files add up to **4,184 s** — about 70 minutes of recorded IQ, not 70 minutes of signal: each burst lasts **120 µs**. The IQ is headerless complex64 at **4 MS/s** around **1090 MHz**.
*Evidence:* `src/README.md` §Verified numbers; notebook EDA.

**Q2. What is the label, and why only DF17?**
The label is the **24-bit ICAO address** decoded from the DF17 message (hex digits 3–8). We keep bursts whose first five bits are **17** and checked the decoded address against the recording label: **0 mismatches**. The index contains other downlink formats, but they are not the lab's target and are left out of the model.
*Evidence:* `src/luminai/dataset.py` (`is_df17`, `message_address`); notebook integrity check.

**Q3. How do you locate a burst inside a file?**
With `(timestamp − recording.start_time) × sample_rate`, not with the index's `sample_offset`. `sample_offset` counts from the start of the receiver stream; the difference from a file-relative index is a per-recording constant of up to **2·10¹⁰ samples**. The check found **0 bursts outside their file**, and detection 10 lands at the worksheet's **51,604,714**.
*Evidence:* `src/README.md` decision 1.

**Q4. What is a capture group, and why does it matter?**
A group is a set of recordings whose time intervals overlap, merged transitively: **75 groups over 140 files**. Overlapping files may contain the same physical transmission and share receiver conditions, so bursts in one group are **not independent samples**. Splitting individual bursts would leak the same transmission into both sides.
*Evidence:* `src/luminai/dataset.py` (`capture_groups`).

**Q5. Why do only 18 of the 40 addresses appear in the evaluation?**
Only an address seen in **at least two groups** can be on both sides of a group-disjoint split. **18 of 40** qualify; the other **22** are excluded from the evaluation, not deleted from the dataset. That is the price of testing on separate captures, and we report it instead of hiding it.
*Evidence:* `src/luminai/split.py`; notebook §6.

### B. Method and leakage

**Q6. Which features do you use, and why those?**
**63 numbers per burst:** 32 magnitudes of the 8 µs preamble, normalised by the **preamble peak**, plus 31 sample-to-sample phase increments. Normalisation removes global amplitude; differencing removes the unknown absolute phase. No sample after index 31 enters the feature vector.
*Evidence:* `src/luminai/features.py`; notebook §5.

**Q7. Why is the preamble the honest route to fingerprinting?**
The pulse sequence is fixed by the standard — four 0.5 µs pulses — so any residual variation comes from the transmitter chain, antenna, channel and noise, not from the message. That is exactly the fingerprinting question. The data block, by contrast, contains the message and therefore the address.
*Evidence:* notebook beginner's guide.

**Q8. How do you prove the model cannot read the address?**
We compute the features twice: on the real burst and with samples **32–479 zeroed**. The 63 values are **identical**, so no data-block information can reach the model. We also normalise by the preamble peak, not the whole-burst peak, so the data block cannot even change the scale.
*Evidence:* notebook §5b (ablation prints `True`).

**Q9. So what is leakage in this problem?**
Using the full-burst magnitude reaches **0.912 accuracy / 0.724 macro F1**, because samples **64–160** carry the 24-bit address: the classifier can read the label instead of fingerprinting the transmitter. We show that number only as a warning, next to the honest preamble result, and we never present it as our success.
*Evidence:* `src/README.md` decision 6; `app/README.md` example 1.

**Q10. How did you split train and test?**
Whole capture groups go to one side: **1,300 train bursts from 34 groups, 307 test bursts from 13 groups** (notebook, after cleaning). Groups are shared by aircraft, so a candidate test group is rejected if it would leave any aircraft without a training group; aircraft that cannot be on both sides are dropped and reported.
*Evidence:* `src/luminai/split.py`; notebook §6.

**Q11. What else did you audit before looking at scores?**
**0 groups** on both sides, **0 repeated `(address, timestamp)` pairs** and **0 identical waveforms** across the boundary. The dataset contains **60 repeated messages**; we keep them as legitimate retransmissions at different times, and the features are preamble-only, so message content never enters.
*Evidence:* notebook §6b.

**Q12. Why k-NN and SVM, and not a neural network or a random forest?**
k-NN tests whether similar preambles cluster locally; the RBF SVM handles a non-linear boundary in 63 dimensions with few samples. Both are in scikit-learn, already in `requirements.txt`. A deep network is data-hungry at **1,300** training bursts, and a forest would overfit and need more tuning; neither would make the leakage story easier to explain.
*Evidence:* `src/README.md` decision 8.

**Q13. How were the hyperparameters chosen?**
With `GroupKFold(5)` on the **34 training groups only**, optimising macro F1. k-NN over `k=1…25` selected **k=21** (CV 0.052); SVM over `C × gamma` selected **C=1, gamma=scale** (CV 0.069). The test was not used for selection: both fixed models were scored once at the end.
*Evidence:* notebook §7–8.

**Q14. Are you overfitting?**
Yes, visibly. Train-to-validation accuracy falls from **0.391 to 0.165** for k-NN and from **0.581 to 0.234** for the SVM. Both memorise part of the training set and fail to transfer. We show the gap instead of hiding it; it is the expected signature of 63 weak features.
*Evidence:* notebook §7b output.

### C. Results and statistics

**Q15. What is the headline result?**
On unseen groups, the chosen SVM gets **0.381 accuracy / 0.050 macro F1**; k-NN gets **0.326 / 0.051**; the majority baseline gets **0.368 / 0.030**. The SVM is above shuffled labels (p < 0.001) but not significantly above the baseline (paired p = 0.36): weak signal, concentrated in the two largest aircraft. The honest answer is that the preamble alone does not identify the transmitter on this dataset.
*Evidence:* notebook §8; `src/README.md` final table.

**Q16. Why is accuracy 0.381 if macro F1 is only 0.05?**
The training majority is **3EB7B5**, 437 of 1,300 bursts; 113 of the 307 test bursts are that aircraft. Predicting it always gives **0.368** accuracy but almost no macro F1. Macro F1 averages the 18 per-class F1 scores, so it exposes that the model only recognises the majority classes.
*Evidence:* notebook §8b; exact baseline note.

**Q17. Are the differences statistically significant?**
No. We resample **test groups**, not bursts, because bursts in a group are correlated. With 13 groups the 95% CIs are wide and overlap: accuracy baseline **[0.000, 0.743]**, k-NN **[0.000, 0.548]**, SVM **[0.000, 0.678]**; macro F1 **[0.000, 0.092]**, **[0.000, 0.116]**, **[0.000, 0.118]**. We cannot claim a real improvement.
*Evidence:* notebook §8b output.

**Q18. But 0.912 is a great score. Is that your result?**
No. It is the leakage demonstration: full-burst magnitude plus SVM C=10, **0.912 / 0.724**, in the demo. It shows how easy it is to fool yourself when the data block is visible. The honest comparison is **0.332 / 0.059** in the app and **0.381 / 0.050** in the cleaned notebook.
*Evidence:* `app/README.md` examples; `src/README.md` decision 6.

**Q19. Why does the app report lower preamble numbers than the notebook?**
We tested all four combinations, and **C alone** explains it. With C=1 the app's uncleaned data give exactly **0.381 / 0.050**, the notebook result; with C=10 they give **0.332 / 0.059**, and the cleaned data give **0.336 / 0.059**. Removing **3** low-SNR bursts barely matters. The app's C=10 is an interactive default; the notebook uses the CV-selected **C=1**. All four are near the 0.368 baseline; the story does not change.
*Evidence:* `docs/results/extended_metrics.json` (`app_vs_notebook`).
*Evidence:* `app/README.md` note; notebook §4.

### D. Limits and next steps

**Q20. Could you be fingerprinting the receiver or the recording session, not the aircraft?**
The group split removes the strongest session leakage: the same overlapping capture cannot be on both sides. It cannot prove that every group uses a different receiver or antenna, so our claim is "unseen **capture groups**", not "unseen hardware". Holding out a receiver is the next experiment.
*Evidence:* notebook §10 limitations.

**Q21. What would change the result?**
More groups per aircraft across days and receivers; features that isolate the transmitter — per-pulse energy, relative phase between pulses, preamble spectrum, CFO estimate; probability calibration; CRC validation; and a held-out receiver. The negative result defines the baseline those features must beat.
*Evidence:* notebook §10 next iteration.

**Q22. What is out of scope?**
Aircraft model (it is not in the data), other downlink formats, deep learning, deployment, and transmitting. The deliverable is the address prediction with a group-disjoint test, the leakage audit, the demo and the explainer.
*Evidence:* `src/README.md` out of scope.

**Q23. Why present a negative result?**
Because it is the true result on this dataset, and a false 0.9 would be easy to show and wrong. The negative result stops the next team from chasing a leakage artefact and tells them exactly which part of the problem to attack.
*Evidence:* notebook §10–11.

### E. Engineering, safety and AI

**Q24. Is the work reproducible?**
Yes: Python 3.12 virtual environment, pinned `requirements.txt` (NumPy, SciPy, matplotlib, scikit-learn), a deterministic seed, and committed scripts for loading, splitting, features and evaluation. The notebook was executed end-to-end; the app passes `AppTest`; the video scripts and external SRT are in `docs/video/`. Raw IQ and generated arrays stay out of git.
*Evidence:* `src/README.md`; `docs/video/README.md`.

**Q25. Did you transmit anything on 1090 MHz?**
No. The project is receive-only; nothing was transmitted. The supplied recordings are used as-is, and any new recording would use RX2 only. Transmitting on the ADS-B channel is illegal and unsafe.
*Evidence:* root `README.md`; worksheet.

**Q26. What did AI do in this project?**
It was a tool, not an author: it drafted most of the code, the notebook, the app, the slides and the narration; the team set the constraints, checked every number and rejected the leaky result. The three areas and the corrections after review are listed in `docs/ai-declaration.md`.
*Evidence:* `docs/ai-declaration.md`.

**Q27. Why an eleven-minute video?**
It is the explanation for a non-specialist jury, extended so the requested depth is visible instead of only spoken: the equations that build the 63 features, same-vs-different-aircraft EDA, the PCA, the ablation, the statistical tests and the leakage contrast, on 29 purpose-built slides. Every number on screen was recomputed from the dataset; the MP4 has **no burned-in subtitles** and no subtitle stream, and the SRT is a separate file.
*Evidence:* `docs/video/README.md`.

### F. Extended analysis

**Q28. Do the bursts cluster by aircraft in a PCA?**
No. PC1 and PC2 explain only **19 %** of the variance, and neither aircraft nor capture group forms clear clusters. The nearest neighbour of a burst is the same aircraft **24 %** of the time, against **18 %** for a random pair; **75 %** of nearest neighbours are another aircraft from another capture.
*Evidence:* `docs/results/extended_metrics.json` (`pca`, `neighbour_audit`); deck slide 11.

**Q29. Which of the 63 features matter most?**
Permutation importance on the final SVM, 30 repeats, drop in balanced accuracy: only **1 of 63** is clearly above zero (a phase increment, about 0.5 percentage points). Phase adds slightly more than magnitude in total (0.029 vs 0.017). We read it as "no stable signal", not as a ranking to optimise.
*Evidence:* `importance` in the metrics file; deck slide 15.

**Q30. Did you try spectral features and combinations?**
Yes, with the same split and a fresh grouped-CV grid for each set. The preamble spectrum is the best preamble set (**0.436 / 0.062** accuracy / macro F1), but the gap is within the noise, and choosing it after seeing the test would be selection on the test. Pulse energy had the best CV (0.097) and the worst test (0.173 / 0.020), which shows how unstable these numbers are. It is the first candidate for a new held-out experiment.
*Evidence:* `ablation`; deck slide 16.

**Q31. Is your model better than chance or not?**
Both statements hold. Against **shuffled labels**, SVM macro F1 0.050 vs 0.036 (p < 0.001): there is weak signal, mostly from 3EB7B5 and 3CCE71. Against the **majority baseline**, paired group bootstrap: +0.021 macro F1, 95 % CI [−0.005, +0.052], p = 0.36: not significant. The burst-level shuffle also ignores group correlation, so its p-value is optimistic.
*Evidence:* `statistics`; deck slide 19.

**Q32. Is the 91 % vs 38 % comparison fair?**
Only within one split. On the notebook split: full burst **0.909 / 0.716** vs preamble **0.381 / 0.050**. On the Streamlit split: **0.912 / 0.724** vs **0.332 / 0.059**. Same data, same model; only the window changes.
*Evidence:* `ablation`, `app_vs_notebook`; deck slide 18.

**Q33. Could you be learning the recording session instead of the aircraft?**
They cannot be separated here: **37 of 47** capture groups contain a single aircraft (90 % of bursts belong to their group's dominant aircraft). The nearest-neighbour audit shows no strong session clustering either, so neither explanation is supported by a clear signal.
*Evidence:* `neighbour_audit`; deck slide 20.

### Chains to rehearse / Cadenas para ensayar

- **"0.912 looks great"** → Q18 → Q9 → Q10 → Q17.
- **"Your model is worse than the baseline"** → Q15 → Q16 → Q17 → Q23.
- **"Is this just memorising?"** → Q14 → Q8 → Q10 → Q11.
- **"Why only 18 aircraft?"** → Q5 → Q4 → Q10.
- **"Did AI do the science?"** → Q26 → declaration, parts 1–3.

**If you do not know.** Say what you measured, what you did not measure, and what you would test next. Do not improvise a number: the sheet has enough numbers to answer the questions that matter.

## Español

**Cómo usarla.** Cada respuesta es un párrafo para decir en voz alta, no una diapositiva. Si una pregunta abre una cadena, continúa con las preguntas enlazadas del final. Nunca inventes un número; si no está en esta hoja, di qué mediste y qué probarías después.

### A. Datos y etiquetas

**P1. ¿Qué contiene exactamente el dataset?**
140 grabaciones IQ y 3.005 detecciones en un índice SQLite. **2.265** son extended squitters DF17, de **40** direcciones ICAO distintas, agrupadas en **75** grupos de captura. Los archivos suman **4.184 s** — unos 70 minutos de IQ grabado, no 70 minutos de señal: cada burst dura **120 µs**. El IQ es complex64 sin cabecera, a **4 MS/s** alrededor de **1090 MHz**.
*Evidencia:* `src/README.md` §Cifras verificadas; EDA del notebook.

**P2. ¿Cuál es la etiqueta y por qué solo DF17?**
La etiqueta es la **dirección ICAO de 24 bits** decodificada del mensaje DF17 (dígitos hex 3–8). Nos quedamos con los bursts cuyos primeros cinco bits son **17** y comprobamos la dirección decodificada contra la etiqueta de la grabación: **0 discrepancias**. El índice tiene otros formatos, pero no son el objetivo del laboratorio y quedan fuera del modelo.
*Evidencia:* `src/luminai/dataset.py` (`is_df17`, `message_address`); control de integridad del notebook.

**P3. ¿Cómo localizáis el burst dentro del archivo?**
Con `(timestamp − start_time de la grabación) × sample_rate`, no con el `sample_offset` del índice. `sample_offset` cuenta desde el inicio del flujo del receptor; la diferencia con un índice relativo al archivo es una constante por grabación de hasta **2·10¹⁰ muestras**. La comprobación dio **0 bursts fuera de su archivo**, y la detección 10 cae en **51.604.714**, como indica la guía.
*Evidencia:* `src/README.md` decisión 1.

**P4. ¿Qué es un grupo de captura y por qué importa?**
Un grupo es un conjunto de grabaciones cuyos intervalos de tiempo se solapan, fusionados de forma transitiva: **75 grupos sobre 140 archivos**. Los archivos solapados pueden contener la misma transmisión física y compartir condiciones del receptor, así que los bursts de un grupo **no son muestras independientes**. Partir bursts sueltos colaría la misma transmisión en los dos lados.
*Evidencia:* `src/luminai/dataset.py` (`capture_groups`).

**P5. ¿Por qué solo 18 de las 40 direcciones aparecen en la evaluación?**
Solo una dirección vista en **al menos dos grupos** puede estar a ambos lados de un split disjunto por grupo. **18 de 40** lo cumplen; las otras **22** se excluyen de la evaluación, no se borran del dataset. Ese es el precio de evaluar en capturas separadas, y lo reportamos en vez de esconderlo.
*Evidencia:* `src/luminai/split.py`; notebook §6.

### B. Método y fuga de datos

**P6. ¿Qué features usáis y por qué esas?**
**63 números por burst:** 32 magnitudes del preámbulo de 8 µs, normalizadas por el **pico del preámbulo**, más 31 incrementos de fase entre muestras. La normalización elimina la amplitud global; el diferenciado elimina la fase absoluta desconocida. Ninguna muestra posterior al índice 31 entra en el vector.
*Evidencia:* `src/luminai/features.py`; notebook §5.

**P7. ¿Por qué el preámbulo es la vía honesta al fingerprinting?**
La secuencia de pulsos está fijada por el estándar — cuatro pulsos de 0,5 µs —, así que cualquier variación residual viene de la cadena transmisora, la antena, el canal y el ruido, no del mensaje. Eso es exactamente la pregunta de fingerprinting. El bloque de datos, en cambio, contiene el mensaje y por tanto la dirección.
*Evidencia:* guía para principiantes del notebook.

**P8. ¿Cómo demostráis que el modelo no puede leer la dirección?**
Calculamos las features dos veces: sobre el burst real y con las muestras **32–479 puestas a cero**. Los 63 valores son **idénticos**, así que ninguna información del bloque de datos puede llegar al modelo. Además normalizamos por el pico del preámbulo, no por el del burst completo, para que el bloque de datos ni siquiera pueda cambiar la escala.
*Evidencia:* notebook §5b (la ablación imprime `True`).

**P9. Entonces, ¿qué es la fuga en este problema?**
Usar la magnitud del burst completo llega a **0,912 de accuracy / 0,724 de F1 macro**, porque las muestras **64–160** llevan la dirección de 24 bits: el clasificador puede leer la etiqueta en vez de identificar al transmisor. Ese número lo mostramos solo como aviso, junto al resultado honesto del preámbulo, y nunca como nuestro éxito.
*Evidencia:* `src/README.md` decisión 6; `app/README.md` ejemplo 1.

**P10. ¿Cómo habéis partido train y test?**
Grupos de captura completos van a un lado: **1.300 bursts de train de 34 grupos y 307 de test de 13 grupos** (notebook, tras la limpieza). Los grupos se comparten entre aeronaves, así que un grupo candidato se rechaza si dejaría a alguna aeronave sin grupo de entrenamiento; las aeronaves que no pueden estar en ambos lados se descartan y se reportan.
*Evidencia:* `src/luminai/split.py`; notebook §6.

**P11. ¿Qué más auditasteis antes de mirar los resultados?**
**0 grupos** a ambos lados, **0 pares `(dirección, timestamp)` repetidos** y **0 formas de onda idénticas** entre train y test. El dataset contiene **60 mensajes repetidos**; los mantenemos como retransmisiones legítimas en instantes distintos, y las features son solo de preámbulo, así que el contenido del mensaje nunca entra.
*Evidencia:* notebook §6b.

**P12. ¿Por qué k-NN y SVM, y no una red neuronal o un random forest?**
k-NN comprueba si preámbulos parecidos se agrupan localmente; la SVM RBF maneja una frontera no lineal en 63 dimensiones con pocas muestras. Las dos están en scikit-learn, ya en `requirements.txt`. Una red profunda necesita muchos más datos con **1.300** bursts de train, y un bosque se sobreajustaría y pediría más ajuste; ninguno haría más fácil de explicar la historia de la fuga.
*Evidencia:* `src/README.md` decisión 8.

**P13. ¿Cómo se eligieron los hiperparámetros?**
Con `GroupKFold(5)` solo sobre los **34 grupos de entrenamiento**, optimizando F1 macro. k-NN sobre `k=1…25` eligió **k=21** (CV 0,052); SVM sobre `C × gamma` eligió **C=1, gamma=scale** (CV 0,069). El test no se usó para elegir: los dos modelos fijados se puntuaron una vez al final.
*Evidencia:* notebook §7–8.

**P14. ¿Hay sobreajuste?**
Sí, visible. La accuracy de train a validación cae de **0,391 a 0,165** en k-NN y de **0,581 a 0,234** en la SVM. Los dos memorizan parte del train y no transfieren. Mostramos el hueco en vez de esconderlo; es la firma esperable de 63 features débiles.
*Evidencia:* salida del notebook §7b.

### C. Resultados y estadística

**P15. ¿Cuál es el resultado principal?**
En grupos no vistos, la SVM elegida obtiene **0,381 de accuracy / 0,050 de F1 macro**; k-NN obtiene **0,326 / 0,051**; la baseline mayoritaria obtiene **0,368 / 0,030**. La SVM supera a las etiquetas barajadas (p < 0,001), pero no supera significativamente a la baseline (p pareado = 0,36): señal débil, concentrada en los dos aviones más frecuentes. La respuesta honesta es que el preámbulo solo no identifica al transmisor en este dataset.
*Evidencia:* notebook §8; tabla final de `src/README.md`.

**P16. ¿Por qué la accuracy es 0,381 si el F1 macro es solo 0,05?**
La clase mayoritaria de train es **3EB7B5**, 437 de 1.300 bursts; 113 de los 307 bursts de test son de esa aeronave. Predecirla siempre da **0,368** de accuracy pero casi nada de F1 macro. El F1 macro promedia los 18 F1 por clase, así que deja al descubierto que el modelo solo reconoce las clases mayoritarias.
*Evidencia:* notebook §8b; nota de la baseline exacta.

**P17. ¿Las diferencias son estadísticamente significativas?**
No. Remuestreamos **grupos de test**, no bursts, porque los bursts de un grupo están correlacionados. Con 13 grupos los intervalos al 95 % son anchos y se solapan: accuracy baseline **[0,000, 0,743]**, k-NN **[0,000, 0,548]**, SVM **[0,000, 0,678]**; F1 macro **[0,000, 0,092]**, **[0,000, 0,116]**, **[0,000, 0,118]**. No podemos afirmar una mejora real.
*Evidencia:* salida del notebook §8b.

**P18. Pero 0,912 es un resultado buenísimo. ¿Es vuestro resultado?**
No. Es la demostración de fuga: magnitud del burst completo más SVM C=10, **0,912 / 0,724**, en la demo. Enseña lo fácil que es engañarse cuando el bloque de datos está visible. La comparación honesta es **0,332 / 0,059** en la app y **0,381 / 0,050** en el notebook limpio.
*Evidencia:* `app/README.md` ejemplos; `src/README.md` decisión 6.

**P19. ¿Por qué la app da números de preámbulo más bajos que el notebook?**
Probamos las cuatro combinaciones y **solo C** lo explica. Con C=1, los datos sin limpiar de la app dan exactamente **0,381 / 0,050**, el resultado del notebook; con C=10 dan **0,332 / 0,059**, y los datos limpios dan **0,336 / 0,059**. Quitar **3** bursts de SNR bajo apenas influye. El C=10 de la app es un valor interactivo; el notebook usa el **C=1** elegido por CV. Los cuatro están cerca de la baseline de 0,368; la historia no cambia.
*Evidencia:* `docs/results/extended_metrics.json` (`app_vs_notebook`).
*Evidencia:* nota de `app/README.md`; notebook §4.

### D. Límites y siguientes pasos

**P20. ¿No estaréis identificando el receptor o la sesión de grabación en vez de la aeronave?**
El split por grupo elimina la fuga más fuerte de sesión: la misma captura solapada no puede estar en ambos lados. No puede demostrar que todos los grupos usen receptores o antenas distintos, así que nuestra afirmación es "**grupos de captura** no vistos", no "hardware no visto". Reservar un receptor entero es el siguiente experimento.
*Evidencia:* limitaciones del notebook §10.

**P21. ¿Qué cambiaría el resultado?**
Más grupos por aeronave en días y receptores distintos; features que aíslen el transmisor — energía por pulso, fase relativa entre pulsos, espectro del preámbulo, estimación de CFO —; calibración de probabilidades; validación CRC; y un receptor reservado. El resultado negativo define la baseline que esas features deben superar.
*Evidencia:* siguiente iteración del notebook §10.

**P22. ¿Qué queda fuera de alcance?**
El modelo de avión (no está en los datos), otros formatos de downlink, deep learning, despliegue y transmitir. La entrega es la predicción de la dirección con test disjunto por grupo, la auditoría de fuga, la demo y el vídeo explicativo.
*Evidencia:* `src/README.md` fuera de alcance.

**P23. ¿Por qué presentar un resultado negativo?**
Porque es el resultado verdadero en este dataset, y un 0,9 falso sería fácil de enseñar y estaría mal. El resultado negativo evita que el siguiente equipo persiga un artefacto de fuga y le dice exactamente qué parte del problema atacar.
*Evidencia:* notebook §10–11.

### E. Ingeniería, seguridad e IA

**P24. ¿El trabajo es reproducible?**
Sí: entorno virtual de Python 3.12, `requirements.txt` fijado (NumPy, SciPy, matplotlib, scikit-learn) y semilla determinista, con scripts versionados de carga, split, features y evaluación. El notebook se ejecutó de principio a fin; la app pasa `AppTest`; los scripts del vídeo y el SRT externo están en `docs/video/`. El IQ crudo y los arrays generados no se suben a git.
*Evidencia:* `src/README.md`; `docs/video/README.md`.

**P25. ¿Habéis transmitido algo en 1090 MHz?**
No. El proyecto es solo de recepción; no se transmitió nada. Las grabaciones proporcionadas se usan tal cual, y cualquier grabación nueva usaría solo RX2. Transmitir en el canal ADS-B es ilegal e inseguro.
*Evidencia:* `README.md` raíz; guía del laboratorio.

**P26. ¿Qué hizo la IA en este proyecto?**
Fue una herramienta, no un autor: redactó la mayor parte del código, el notebook, la app, las diapositivas y la narración; el equipo fijó las restricciones, comprobó cada número y rechazó el resultado con fuga. Las tres áreas y las correcciones tras la revisión están en `docs/ai-declaration.md`.
*Evidencia:* `docs/ai-declaration.md`.

**P27. ¿Por qué un vídeo de once minutos?**
Es la explicación para un jurado no especialista, ampliada para que la profundidad pedida se vea y no solo se cuente: las ecuaciones que construyen las 63 features, el EDA de mismo avión frente a distinto, la PCA, la ablación, los tests estadísticos y el contraste de fuga, sobre 29 diapositivas hechas a medida. Cada número en pantalla se recalculó desde el dataset; el MP4 **no lleva subtítulos incrustados** ni pista de subtítulos, y el SRT es un archivo aparte.
*Evidencia:* `docs/video/README.md`.

### F. Análisis ampliado

**P28. ¿Los bursts se agrupan por avión en una PCA?**
No. PC1 y PC2 explican solo el **19 %** de la varianza, y ni los aviones ni los grupos de captura forman grupos claros. El vecino más cercano de un burst es el mismo avión el **24 %** de las veces, frente al **18 %** de un par al azar; el **75 %** de los vecinos más cercanos son otro avión de otra captura.
*Evidencia:* `docs/results/extended_metrics.json` (`pca`, `neighbour_audit`); diapositiva 11 del deck.

**P29. ¿Qué features de las 63 importan más?**
Importancia por permutación sobre la SVM final, 30 repeticiones, caída de la accuracy balanceada: solo **1 de 63** está claramente por encima de cero (un incremento de fase, unos 0,5 puntos porcentuales). En total, la fase aporta algo más que la magnitud (0,029 frente a 0,017). Lo leemos como "no hay señal estable", no como un ranking para optimizar.
*Evidencia:* `importance` en el archivo de métricas; diapositiva 15.

**P30. ¿Probasteis features espectrales y combinaciones?**
Sí, con el mismo split y una búsqueda nueva por CV agrupada para cada conjunto. El espectro del preámbulo es el mejor conjunto (**0,436 / 0,062** de accuracy / F1 macro), pero la diferencia está dentro del ruido, y elegirlo después de ver el test sería seleccionar con el test. La energía de pulsos tuvo la mejor CV (0,097) y el peor test (0,173 / 0,020), lo que muestra lo inestables que son estos números. Es el primer candidato para un nuevo experimento con datos reservados.
*Evidencia:* `ablation`; diapositiva 16.

**P31. ¿Vuestro modelo es mejor que el azar o no?**
Las dos cosas son ciertas. Frente a **etiquetas barajadas**, F1 macro de la SVM 0,050 frente a 0,036 (p < 0,001): hay señal débil, sobre todo de 3EB7B5 y 3CCE71. Frente a la **baseline mayoritaria**, bootstrap pareado por grupos: +0,021 de F1 macro, IC 95 % [−0,005, +0,052], p = 0,36: no significativo. Además, barajar por burst ignora la correlación dentro de los grupos, así que ese p-valor es optimista.
*Evidencia:* `statistics`; diapositiva 19.

**P32. ¿Es justa la comparación 91 % frente a 38 %?**
Solo dentro de un mismo split. En el split del notebook: burst completo **0,909 / 0,716** frente a preámbulo **0,381 / 0,050**. En el split de Streamlit: **0,912 / 0,724** frente a **0,332 / 0,059**. Mismos datos y mismo modelo; solo cambia la ventana.
*Evidencia:* `ablation`, `app_vs_notebook`; diapositiva 18.

**P33. ¿No estaréis aprendiendo la sesión de grabación en vez del avión?**
Aquí no se pueden separar: **37 de 47** grupos de captura contienen un solo avión (el 90 % de los bursts pertenece al avión dominante de su grupo). La auditoría de vecinos tampoco muestra un agrupamiento fuerte por sesión, así que ninguna de las dos explicaciones tiene una señal clara a favor.
*Evidencia:* `neighbour_audit`; diapositiva 20.

### Cadenas para ensayar

- **"0,912 es buenísimo"** → P18 → P9 → P10 → P17.
- **"Vuestro modelo es peor que la baseline"** → P15 → P16 → P17 → P23.
- **"¿Esto no es solo memorizar?"** → P14 → P8 → P10 → P11.
- **"¿Por qué solo 18 aeronaves?"** → P5 → P4 → P10.
- **"¿La IA hizo la ciencia?"** → P26 → declaración, partes 1–3.

**Si no lo sabes.** Di qué mediste, qué no mediste y qué probarías después. No improvises un número: la hoja tiene suficientes números para las preguntas que importan.
