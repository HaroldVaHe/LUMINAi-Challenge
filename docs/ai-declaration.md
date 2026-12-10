# AI declaration — where AI had the most impact / Declaración de IA — dónde tuvo más impacto

**EN.** This document answers a direct question: *what did AI actually do in this project?* It is organised in the three areas where AI had the largest effect. For each area it states what AI produced, what the human team decided, what was verified, and what could still go wrong. The short version: AI was a tool, not an author. Every scientific decision, every reported number and every published artefact was set, checked or approved by the team.

**ES.** Este documento responde a una pregunta directa: *¿qué hizo realmente la IA en este proyecto?* Se organiza en las tres áreas donde la IA tuvo mayor efecto. Para cada una se indica qué produjo la IA, qué decidió el equipo humano, qué se verificó y qué podría fallar todavía. La versión corta: la IA fue una herramienta, no un autor. Cada decisión científica, cada número publicado y cada artefacto entregado fue fijado, comprobado o aprobado por el equipo.

---

## English

### At a glance

| Part | AI's main output | What the team owned | Impact |
|---|---|---|---|
| **1. Analysis and code** | Dataset loader, burst extraction, 63 preamble features, group split, evaluation, two classifiers, executed notebook, Streamlit app | Research question, DF17-only label, group-disjoint protocol, library limit, cleaning rule, selection rule, rejection of the leaky headline | **Decisive** — without this part there is no result |
| **2. Video, slides and subtitles** | 1,494-word script, 116 TTS clips, 29 data-driven slides, 191 SRT cues, Remotion/ffmpeg pipeline | Voice approval, ten review corrections, no burn-in, receive-only stated only on slide 1, pacing and final review | **High** — it is the public face of the project |
| **3. Documentation and QA** | Bilingual READMEs, reproduce steps, this Q&A bank and declaration, consistency passes | Bilingual requirement, a reason for every choice, number-by-number verification, publish approval | **Sustained** — it makes the work auditable |

### Tools declared

| Tool | Role | Human control |
|---|---|---|
| LLM coding assistant (agentic IDE, OpenCode) | Code, notebook, app, documentation, narration text | Every output executed and number-checked; all scientific decisions taken by the team |
| `edge-tts` (Edge neural TTS, `en-US-AndrewNeural`) | Narration audio | Voice auditioned and approved by ear; text reviewed |
| Remotion + ffmpeg (`libx264`) | Video assembly and encode | Specs, pacing and final cut fixed by the team |
| matplotlib | 29 slides drawn from the dataset and the audited metrics | Layout checked for overflow and overlap |
| scikit-learn, NumPy, SciPy | Classical classifier pipeline | Models chosen by grouped CV; not generative AI |

The classifiers are classical machine learning, not generative AI; they are declared because the method uses them, not because they wrote anything. The narration uses a standard Edge neural voice, not a cloned voice. No synthetic samples were generated: every result comes from the supplied recordings, and every scientific figure is drawn from them by code.

### Part 1 — Analysis and code

**What AI produced.**

- `src/luminai/dataset.py`: SQLite index loading, DF17 filter (`int(message[:2], 16) >> 3 == 17`), ICAO extraction (`message[2:8]`), capture-group merging, file-relative burst offset.
- `src/luminai/bursts.py`, `features.py`, `split.py`, `evaluate.py`: burst extraction, 63 preamble features (32 magnitudes + 31 phase increments), group-disjoint split, majority baseline, accuracy, macro F1, confusion matrix and group bootstrap.
- `src/train.py`: command-line reproduction of the pipeline.
- `notebooks/preamble_fingerprint.ipynb`: 46 cells and 14 figures covering EDA, justified cleaning, the leakage ablation, `GroupKFold(5)` model selection and one held-out test.
- `app/streamlit_app.py`: three-mode demo that reuses the same split and model code.
- `src/luminai/analysis.py` and `src/extended_analysis.py`: paired group bootstrap, label-permutation test, PCA, nearest-neighbour audit, permutation importance, feature-set ablation and the notebook-vs-app 2 × 2, all on the notebook's split.

**What the team defined.**

- The label comes only from DF17; other downlink formats are out of scope.
- Evaluation is on separate **capture groups**, never on individual bursts.
- The honest route is **preamble only**; the full burst is shown only as a leakage warning.
- Analysis libraries are limited to `requirements.txt`.
- Bursts below 10 dB estimated SNR are dropped (3 of 2,265).
- Hyperparameters are chosen only by grouped CV; the test set is touched once.
- The team reports the negative result instead of the attractive 0.912.

**What was verified.**

- The notebook was executed end to end: 0 errors, 46 cells, 14 figures.
- Headline counts were recomputed from the index: **140 / 3,005 / 2,265 / 40 / 75 / 18** and **4,184 s**.
- Leakage audit: **0** shared groups, **0** duplicate `(icao, timestamp)`, **0** identical waveforms; 60 repeated messages kept as retransmissions.
- Ablation: zeroing samples 32–479 leaves all 63 features identical.
- Offset check: **0** bursts outside their file; detection 10 at sample **51,604,714**, as in the worksheet.
- Normalisation uses the **preamble peak**, so the data block cannot even change the scale.
- The app passes `AppTest`.

**What the team caught.**

- The **0.912 / 0.724** full-burst result was recognised as label leakage (samples 64–160 can carry the ICAO address) and demoted to a warning.
- An early index-based offset was replaced by the file-relative `(timestamp − start_time) × sample_rate`; the difference can reach **2·10¹⁰ samples**.
- Normalising by the whole-burst peak was rejected for the same leakage reason.
- The train-to-validation gaps (**0.391→0.165** and **0.581→0.234**) were reported, not hidden.
- Two AI draft claims were disproved by the extended analysis and corrected before publishing: "bursts cluster by capture session" (the nearest neighbour shares the capture only 11 % of the time) and "cleaning explains the app's 0.332" (C alone explains it). "Chance-level" was also replaced by the measured statement: above shuffled labels, not above the baseline.

**Residual risk.** AI can write code that runs and is still wrong. That is why no AI output was accepted without execution, a numeric check and a leakage check. The scientific claim — *the preamble alone does not identify the transmitter on this dataset* — is the team's, and it is deliberately negative.

### Part 2 — Video, slides and subtitles

**What AI produced.**

- `docs/video/script_en.json`: 30 sections, 116 narration beats, 1,494 words, one claim per beat.
- `docs/video/build_audio.py`: one TTS clip per beat (`en-US-AndrewNeural`, rate +6%), pauses (1.2 s lead-in, 0.35 s between beats, 0.8 s between sections, 1.4 s tail), `narration.wav`, `subtitles_en.srt`, `timing.json` and `composition_data.json`.
- `docs/video/make_slides.py`: 15 slides at 1920×1080 drawn from the dataset, with automatic overflow and overlap assertions.
- `docs/video/make_slides_extended.py`: 14 more slides at 1920×1080, every number read from `docs/results/extended_metrics.json`, with the same assertions.
- `docs/video/stage_render.py` plus the Remotion composition: staged props/public directory and the final `libx264` CRF 18 render.
- `subtitles_en.srt`: 191 cues, 44-character wrap, maximum two lines, timing derived from the audio.

**What the team defined.**

- About eleven minutes, English narration, **separate SRT only** — never burned in.
- Receive-only is stated **once**, on the first slide, and nowhere else.
- The voice had to be approved by ear (it was).
- Ten corrections requested in the review, all applied and re-checked on the rendered frames.
- Pacing fixed by the team and the final render validated against the spec before publishing.

**What was verified.**

- Container **682.624 s**; video track **682.567 s / 20,477 frames**; 1920×1080, 30 fps; AAC 48 kHz stereo; **−16.2 LUFS**, true peak **−4.45 dBFS**.
- **0 subtitle streams** in the MP4; the SRT travels beside it.
- SRT: first cue at **1.200 s**, last ends **681.164 s**, shortest cue **1.29 s**, largest gap **0.80 s**.
- All 29 slides pass the frame/overlap check; **0** edge overflow.
- Cut check: best pixel shift **(0,0)** for all **30** cuts, SSIM **0.954–0.960**. The raw PSNR of 28.3–31.0 dB matches the previously accepted cut, so the warning is a Remotion JPEG-capture artefact, not a slide defect.
- The **0.06 s** container/composition difference is AAC padding; the video track has exactly 20,477 frames.

**What the team caught.**

- Burned-in subtitles were removed; the deliverable is an external SRT.
- Receive-only was reduced to a single mention on the first slide.
- The ten review corrections were applied and re-checked on the rendered frames.
- Overflow and hidden-label false positives were fixed in the checker, not hidden.
- The first extended render aborted on Remotion's default 30 s per-frame `delayRender` timeout; it was rerun with **120 s** and concurrency **4**, and the whole cut was re-validated.

**Residual risk.** TTS can mispronounce a term, and a script can drift from the data. Mitigation: every on-screen number is regenerated from the dataset by `make_slides.py` (and from the audited JSON by `make_slides_extended.py`), and the narration text is the same text used for the SRT.

### Part 3 — Documentation and quality assurance

**What AI produced.**

- Bilingual `src/README.md`, `app/README.md`, `docs/video/README.md` and `docs/jury-qa.md`.
- The reproduce procedure: environment, commands and expected outputs.
- Consistency passes across documents: same numbers, same vocabulary, same caveats.
- This declaration.

**What the team defined.**

- Documentation in **English and Spanish**.
- A stated reason for every design choice.
- No invented or silently changed data.
- Repository hygiene: no raw data, virtual environments or generated renders in git.
- Commit and push only after review.

**What was verified.**

- Every number in the READMEs was traced back to a notebook cell or a script output.
- The notebook, app, SRT and MP4 checks above are the evidence base.
- Links between documents resolve; the Q&A points to this declaration and this declaration points back.
- Repository state was checked before publishing: no raw IQ, no `.c64`/`.sqlite3`/`*.npy`/`*.npz`/`.venv`, and no renders in git.

**What the team caught.**

- Any number that disagreed with the executed notebook was corrected before publishing.
- Claims that went beyond the measured evidence were removed during review.
- Slide overflow and overlap.
- The temptation to present the leakage number as a success.

**Residual risk.** Documentation can age faster than code. The single sources of truth are the executed notebook for results and `src/README.md` for design; if a summary disagrees with them, the notebook wins.

### What the human team owned

- The question and the honest framing.
- The evaluation protocol: group-disjoint split, one final test.
- The library and safety constraints: receive-only, no transmission.
- The decision to publish a negative result.
- Every number that appears in the deliverables.
- The voice, the ten corrections and the final review.
- The approval to commit and publish.

### Declaration of responsibility

We, the authors, declare that generative AI was used as an assistant in the three areas described above. It accelerated drafting, refactoring, narration and documentation. It did not define the research question, choose the evaluation protocol, validate its own output or decide what to publish. All results were recomputed and reviewed by the team, and the team takes full responsibility for the content, the claims and any remaining error.

### 30-second answer for the jury

AI had its largest impact in three places: it wrote most of the analysis code and notebook, it produced the narration, slides and subtitle pipeline for the video, and it drafted the bilingual documentation. The team set the question, the group-disjoint protocol and the safety limits, verified every number, rejected the leaky 0.912 result and approved the final cut. AI was a tool; the scientific responsibility is ours.

### Evidence index

| File | Proves |
|---|---|
| `src/luminai/*.py` | Implementation of the pipeline described in Part 1 |
| `notebooks/preamble_fingerprint.ipynb` | Executed evidence: cleaning, ablation, CV, test, confidence intervals |
| `src/README.md` | Design rationale and verified numbers |
| `app/README.md` | Demo examples and confidence handling |
| `docs/video/script_en.json` | Authoritative narration claims |
| `docs/video/build_audio.py` | Narration, SRT and timing generation |
| `docs/video/make_slides.py` | 15 data-driven slides and overflow checks |
| `docs/video/README.md` | Final video specs, validation and reproduce steps |
| `docs/jury-qa.md` | Question bank that points to this declaration |
| `docs/ai-declaration.md` | This document |

---

## Español

### De un vistazo

| Parte | Producto principal de la IA | Lo que asumió el equipo | Impacto |
|---|---|---|---|
| **1. Análisis y código** | Carga del dataset, extracción de bursts, 63 features de preámbulo, split por grupo, evaluación, dos clasificadores, notebook ejecutado, app de Streamlit | Pregunta de investigación, etiqueta solo DF17, protocolo disjunto por grupo, límite de librerías, regla de limpieza, regla de selección, rechazo del titular con fuga | **Decisivo** — sin esta parte no hay resultado |
| **2. Vídeo, diapositivas y subtítulos** | Guion de 1.494 palabras, 116 clips TTS, 29 diapositivas generadas desde los datos, 191 entradas de subtítulo SRT, pipeline Remotion/ffmpeg | Aprobación de la voz, diez correcciones de revisión, sin subtítulos incrustados, mención de solo recepción únicamente en la diapositiva 1, ritmo y revisión final | **Alto** — es la cara pública del proyecto |
| **3. Documentación y QA** | READMEs bilingües, pasos de reproducción, esta batería de preguntas y esta declaración, pasadas de consistencia | Requisito bilingüe, una razón para cada elección, verificación número a número, aprobación de publicación | **Sostenido** — hace que el trabajo sea auditable |

### Herramientas declaradas

| Herramienta | Función | Control humano |
|---|---|---|
| Asistente de código LLM (IDE agéntico, OpenCode) | Código, notebook, app, documentación, texto de narración | Cada salida se ejecutó y se comprobó numéricamente; todas las decisiones científicas las tomó el equipo |
| `edge-tts` (Edge neural TTS, `en-US-AndrewNeural`) | Audio de narración | Voz escuchada y aprobada de oído; texto revisado |
| Remotion + ffmpeg (`libx264`) | Montaje y codificación del vídeo | Especificaciones, ritmo y corte final fijados por el equipo |
| matplotlib | 29 diapositivas dibujadas desde el dataset y las métricas auditadas | Diseño comprobado contra desbordamiento y solapamiento |
| scikit-learn, NumPy, SciPy | Pipeline de clasificadores clásicos | Modelos elegidos por CV agrupada; no es IA generativa |

Los clasificadores son aprendizaje automático clásico, no IA generativa; se declaran porque el método los usa, no porque hayan escrito nada. La narración usa una voz neuronal estándar de Edge, no una voz clonada. No se generaron muestras sintéticas: cada resultado sale de las grabaciones proporcionadas, y cada figura científica se dibuja desde ellas con código.

### Parte 1 — Análisis y código

**Qué produjo la IA.**

- `src/luminai/dataset.py`: carga del índice SQLite, filtro DF17 (`int(message[:2], 16) >> 3 == 17`), extracción de la ICAO (`message[2:8]`), fusión de grupos de captura y offset del burst relativo al archivo.
- `src/luminai/bursts.py`, `features.py`, `split.py`, `evaluate.py`: extracción de bursts, 63 features de preámbulo (32 magnitudes + 31 incrementos de fase), split disjunto por grupo, baseline mayoritaria, accuracy, F1 macro, matriz de confusión y bootstrap por grupos.
- `src/train.py`: reproducción del pipeline por línea de comandos.
- `notebooks/preamble_fingerprint.ipynb`: 46 celdas y 14 figuras con EDA, limpieza justificada, la ablación de fuga, selección de modelo con `GroupKFold(5)` y una única evaluación final en test.
- `app/streamlit_app.py`: demo de tres modos que reutiliza el mismo split y el mismo código de modelo.
- `src/luminai/analysis.py` y `src/extended_analysis.py`: bootstrap pareado por grupos, test de permutación de etiquetas, PCA, auditoría de vecinos, importancia por permutación, ablación de conjuntos de features y el 2 × 2 notebook frente a app, todo sobre el split del notebook.

**Qué definió el equipo.**

- La etiqueta sale solo de DF17; otros formatos de downlink quedan fuera de alcance.
- La evaluación es sobre **grupos de captura** separados, nunca sobre bursts sueltos.
- La vía honesta es **solo el preámbulo**; el burst completo se muestra únicamente como aviso de fuga.
- Las librerías de análisis se limitan a `requirements.txt`.
- Se descartan los bursts por debajo de 10 dB de SNR estimada (3 de 2.265).
- Los hiperparámetros se eligen solo por CV agrupada; el test se toca una vez.
- El equipo reporta el resultado negativo en vez del atractivo 0,912.

**Qué se verificó.**

- El notebook se ejecutó de principio a fin: 0 errores, 46 celdas, 14 figuras.
- Los conteos principales se recalcularon desde el índice: **140 / 3.005 / 2.265 / 40 / 75 / 18** y **4.184 s**.
- Auditoría de fuga: **0** grupos compartidos, **0** pares `(icao, timestamp)` duplicados, **0** formas de onda idénticas; 60 mensajes repetidos se mantienen como retransmisiones.
- Ablación: poner a cero las muestras 32–479 deja las 63 features idénticas.
- Comprobación del offset: **0** bursts fuera de su archivo; la detección 10 cae en la muestra **51.604.714**, como indica la guía.
- La normalización usa el **pico del preámbulo**, así que el bloque de datos ni siquiera puede cambiar la escala.
- La app pasa `AppTest`.

**Qué detectó el equipo.**

- El resultado de burst completo **0,912 / 0,724** se identificó como fuga de etiqueta (las muestras 64–160 pueden llevar la dirección ICAO) y se rebajó a aviso.
- Un offset inicial basado en el índice se sustituyó por el relativo al archivo `(timestamp − start_time) × sample_rate`; la diferencia puede llegar a **2·10¹⁰ muestras**.
- La normalización por el pico del burst completo se rechazó por la misma razón de fuga.
- Los huecos de train a validación (**0,391→0,165** y **0,581→0,234**) se reportaron, no se escondieron.
- Dos afirmaciones de borrador de la IA quedaron refutadas por el análisis ampliado y se corrigieron antes de publicar: "los bursts se agrupan por sesión de captura" (el vecino más cercano comparte captura solo el 11 % de las veces) y "la limpieza explica el 0,332 de la app" (lo explica solo C). También se sustituyó "a nivel de azar" por lo medido: por encima de etiquetas barajadas, no por encima de la baseline.

**Riesgo residual.** La IA puede escribir código que se ejecuta y aun así está mal. Por eso ninguna salida se aceptó sin ejecución, comprobación numérica y comprobación de fuga. La afirmación científica — *el preámbulo solo no identifica al transmisor en este dataset* — es del equipo, y es deliberadamente negativa.

### Parte 2 — Vídeo, diapositivas y subtítulos

**Qué produjo la IA.**

- `docs/video/script_en.json`: 30 secciones, 116 golpes de narración, 1.494 palabras, una afirmación por golpe.
- `docs/video/build_audio.py`: un clip TTS por golpe (`en-US-AndrewNeural`, velocidad +6%), pausas (1,2 s de entrada, 0,35 s entre golpes, 0,8 s entre secciones, 1,4 s de cierre), `narration.wav`, `subtitles_en.srt`, `timing.json` y `composition_data.json`.
- `docs/video/make_slides.py`: 15 diapositivas a 1920×1080 dibujadas desde el dataset, con aserciones automáticas de desbordamiento y solapamiento.
- `docs/video/make_slides_extended.py`: 14 diapositivas más a 1920×1080, con cada cifra leída de `docs/results/extended_metrics.json` y las mismas aserciones.
- `docs/video/stage_render.py` más la composición de Remotion: preparación de props/public y render final `libx264` CRF 18.
- `subtitles_en.srt`: 191 entradas, ajuste a 44 caracteres, máximo dos líneas, tiempos derivados del audio.

**Qué definió el equipo.**

- Unos once minutos, narración en inglés y **solo SRT aparte** — nunca incrustado.
- La condición de solo recepción se menciona **una vez**, en la primera diapositiva, y en ningún otro sitio.
- La voz debía aprobarse de oído (se aprobó).
- Diez correcciones pedidas en la revisión, todas aplicadas y recomprobadas sobre los fotogramas renderizados.
- Ritmo fijado por el equipo y render final validado contra la especificación antes de publicar.

**Qué se verificó.**

- Contenedor **682,624 s**; pista de vídeo **682,567 s / 20.477 fotogramas**; 1920×1080, 30 fps; AAC 48 kHz estéreo; **−16,2 LUFS**, pico real **−4,45 dBFS**.
- **0 pistas de subtítulos** en el MP4; el SRT viaja al lado.
- SRT: la primera entrada empieza en **1,200 s**, la última termina en **681,164 s**, la más corta dura **1,29 s**, hueco máximo **0,80 s**.
- Las 29 diapositivas pasan la comprobación de marco y solapamiento; **0** desbordamientos de borde.
- Comprobación de cortes: mejor desplazamiento de píxel **(0,0)** en los **30** cortes, SSIM **0,954–0,960**. El PSNR bruto de 28,3–31,0 dB coincide con el corte aceptado anteriormente, así que el aviso es un artefacto de captura JPEG de Remotion, no un defecto de diapositiva.
- La diferencia de **0,06 s** entre contenedor y composición es relleno AAC; la pista de vídeo tiene exactamente 20.477 fotogramas.

**Qué detectó el equipo.**

- Se eliminaron los subtítulos incrustados; la entrega es un SRT externo.
- La condición de solo recepción se redujo a una única mención en la primera diapositiva.
- Las diez correcciones de revisión se aplicaron y se recomprobaron sobre los fotogramas renderizados.
- Los falsos positivos de desbordamiento y de etiquetas ocultas se corrigieron en el comprobador, no se escondieron.
- El primer render ampliado abortó por el `delayRender` de 30 s por fotograma de Remotion; se relanzó con **120 s** y concurrencia **4**, y se revalidó el corte completo.

**Riesgo residual.** El TTS puede pronunciar mal un término y un guion puede separarse de los datos. Mitigación: cada número en pantalla se regenera desde el dataset con `make_slides.py` (y desde el JSON auditado con `make_slides_extended.py`), y el texto de la narración es el mismo que se usa para el SRT.

### Parte 3 — Documentación y control de calidad

**Qué produjo la IA.**

- `src/README.md`, `app/README.md`, `docs/video/README.md` y `docs/jury-qa.md` bilingües.
- El procedimiento de reproducción: entorno, comandos y salidas esperadas.
- Pasadas de consistencia entre documentos: mismos números, mismo vocabulario, mismas advertencias.
- Esta declaración.

**Qué definió el equipo.**

- Documentación en **inglés y español**.
- Una razón declarada para cada elección de diseño.
- Ningún dato inventado ni cambiado en silencio.
- Higiene del repositorio: sin datos crudos, entornos virtuales ni renders generados en git.
- Commit y push solo después de la revisión.

**Qué se verificó.**

- Cada número de los READMEs se rastreó hasta una celda del notebook o una salida de script.
- Las comprobaciones del notebook, la app, el SRT y el MP4 anteriores son la base de evidencia.
- Los enlaces entre documentos resuelven; la batería de preguntas apunta a esta declaración y esta declaración apunta de vuelta.
- Se comprobó el estado del repositorio antes de publicar: sin IQ crudo, sin `.c64`/`.sqlite3`/`*.npy`/`*.npz`/`.venv` y sin renders en git.

**Qué detectó el equipo.**

- Cualquier número que no coincidía con el notebook ejecutado se corrigió antes de publicar.
- Las afirmaciones que iban más allá de la evidencia medida se retiraron en la revisión.
- Desbordamiento y solapamiento de diapositivas.
- La tentación de presentar el número con fuga como un éxito.

**Riesgo residual.** La documentación puede envejecer más rápido que el código. Las fuentes de verdad son el notebook ejecutado para los resultados y `src/README.md` para el diseño; si un resumen discrepa, gana el notebook.

### Lo que asumió el equipo humano

- La pregunta y el enfoque honesto.
- El protocolo de evaluación: split disjunto por grupo, un único test final.
- Las restricciones de librerías y de seguridad: solo recepción, sin transmitir.
- La decisión de publicar un resultado negativo.
- Cada número que aparece en las entregas.
- La voz, las diez correcciones y la revisión final.
- La aprobación para hacer commit y publicar.

### Declaración de responsabilidad

Nosotros, los autores, declaramos que se usó IA generativa como asistente en las tres áreas descritas. Aceleró la redacción, la refactorización, la narración y la documentación. No definió la pregunta de investigación, no eligió el protocolo de evaluación, no validó su propia salida ni decidió qué publicar. Todos los resultados fueron recalculados y revisados por el equipo, y el equipo asume la responsabilidad completa del contenido, de las afirmaciones y de cualquier error que quede.

### Respuesta de 30 segundos para el jurado

La IA tuvo su mayor impacto en tres áreas: escribió la mayor parte del código de análisis y del notebook, produjo la narración, las diapositivas y el pipeline de subtítulos del vídeo, y redactó la documentación bilingüe. El equipo fijó la pregunta, el protocolo disjunto por grupo y los límites de seguridad, comprobó cada número, rechazó el resultado con fuga de 0,912 y aprobó el corte final. La IA fue una herramienta; la responsabilidad científica es nuestra.

### Índice de evidencia

| Archivo | Demuestra |
|---|---|
| `src/luminai/*.py` | Implementación del pipeline descrito en la Parte 1 |
| `notebooks/preamble_fingerprint.ipynb` | Evidencia ejecutada: limpieza, ablación, CV, test, intervalos de confianza |
| `src/README.md` | Razonamiento de diseño y números verificados |
| `app/README.md` | Ejemplos de la demo y tratamiento de la confianza |
| `docs/video/script_en.json` | Afirmaciones autorizadas de la narración |
| `docs/video/build_audio.py` | Generación de narración, SRT y tiempos |
| `docs/video/make_slides.py` | 15 diapositivas desde los datos y comprobaciones de desbordamiento |
| `docs/video/README.md` | Especificaciones finales del vídeo, validación y pasos de reproducción |
| `docs/jury-qa.md` | Batería de preguntas que apunta a esta declaración |
| `docs/ai-declaration.md` | Este documento |
