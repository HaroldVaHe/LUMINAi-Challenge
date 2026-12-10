# Friday presentation script / Guion de la presentación del viernes

**EN.** Spoken script for the 17-minute presentation, split between four presenters. Each slide has its time window, what to click in the interactive deck, the English text and a Spanish version. Every number comes from `docs/results/extended_metrics.json`, which `src/extended_analysis.py` produces with the same split and model as the notebook.

**ES.** Guion hablado para la presentación de 17 minutos, repartido entre cuatro presentadores. Cada diapositiva tiene su franja de tiempo, qué pulsar en el deck interactivo, el texto en inglés y una versión en español. Todas las cifras salen de `docs/results/extended_metrics.json`, que genera `src/extended_analysis.py` con el mismo split y modelo que el notebook.

## Roles and timing / Roles y tiempos

| Presenter / Presentador | Block / Bloque | Slides | Time / Tiempo | Window / Franja |
|---|---|---|---|---|
| **P1** | Introduction: ADS-B, spoofing, RF fingerprinting, hypothesis / Introducción: ADS-B, suplantación, huella RF, hipótesis | 1–5 | 4:15 | 0:00–4:15 |
| **P2** | Theory and data: signal, dataset, split, features, EDA, PCA / Teoría y datos: señal, dataset, split, features, EDA, PCA | 6–11 | 5:00 | 4:15–9:15 |
| **P3** | Models: pipeline, algorithms, evaluation, importance, ablation, sensitivity to C / Modelos: pipeline, algoritmos, evaluación, importancia, ablación, sensibilidad a C | 12–17 | 5:15 | 9:15–14:30 |
| **P4** | Results and critique: leakage, statistics, limitations, conclusion / Resultados y crítica: fuga, estadística, limitaciones, conclusión | 18–22 | 2:30 | 14:30–17:00 |

**Why this split / Por qué este reparto.** P4 is limited to 2:30, so the "0.381 vs 0.332" slide moved to P3: it is about the hyperparameter C, which belongs to the models block. The 90 s freed from P4 went to the slides with the most interaction (features, EDA, PCA, confusion matrix, ablation). / P4 queda en 2:30, así que la diapositiva "0,381 frente a 0,332" pasa a P3: trata del hiperparámetro C, que pertenece al bloque de modelos. Los 90 s liberados de P4 van a las diapositivas con más interacción (features, EDA, PCA, matriz de confusión, ablación).

**Three presenters instead of four / Con tres presentadores en vez de cuatro.** P3 also presents slides 18–22 (7:45 in total), or P1 takes slides 18–22 and closes the talk (6:45 in total). Keep the handover lines; only the names change. / P3 presenta también las diapositivas 18–22 (7:45 en total), o P1 se queda con las 18–22 y cierra la charla (6:45 en total). Se mantienen las frases de relevo; solo cambian los nombres.

## Deck controls / Controles del deck

Open `docs/deck/index.html` in Chrome or Edge; it works offline. / Abrir `docs/deck/index.html` en Chrome o Edge; funciona sin conexión.

| Key / Tecla | Action / Acción |
|---|---|
| `→` / `space` | next slide / siguiente |
| `←` | previous / anterior |
| `P` | presenter window: notes, timer, ahead/behind, next slide (synchronised) / ventana de presentador: notas, cronómetro, adelanto/retraso, siguiente diapositiva (sincronizada) |
| `R` | restart the timer when the talk begins / reiniciar el cronómetro al empezar |
| `1`–`4` | jump to a presenter's first slide / saltar a la primera diapositiva de cada presentador |
| `O` | overview grid / vista general |
| `L` | laser pointer / puntero láser |
| `T` | light theme for a washed-out projector / tema claro si el proyector se ve lavado |
| `+` / `−` | text size / tamaño de texto |
| `F` | fullscreen / pantalla completa |

The bottom bar shows who is speaking (colour per presenter) and the clock turns **red** when the talk is more than 20 s behind the plan. / La barra inferior muestra quién habla (un color por presentador) y el reloj se pone **rojo** si vamos más de 20 s por detrás del plan.

---

## English script

### P1 · Introduction (0:00–4:15)

**Slide 1 · Title (0:00–0:30).** *Action: press `R` to start the timer.*
> Can a radio receiver tell which aircraft sent a message — without reading the message? That is our question. We predict the 24-bit ICAO address of an aircraft from the first 8 microseconds of its radio burst, using 2,265 real ADS-B bursts. Everything was received only; nothing was transmitted on 1090 MHz.

**Slide 2 · ADS-B (0:30–1:30).** *Action: hover the ICAO field.*
> ADS-B is how aircraft announce themselves. Each aircraft computes its position with satellite navigation and broadcasts it about twice per second on 1090 MHz. The message we use is downlink format 17: 112 bits, 120 microseconds long. This red field is the ICAO address, a 24-bit number that identifies the aircraft. That is our label. Reading it from the bits is trivial — any receiver does it. Our goal is different: recognise the transmitter without reading those bits.

**Slide 3 · Vulnerability (1:30–2:30).** *Action: click "Inject ghost aircraft".*
> The problem is that ADS-B has no authentication. The address is just a number in a clear-text message. Researchers have shown that a cheap software radio can inject ghost aircraft or impersonate a real one — Schäfer and colleagues in 2013, Costin and Francillon in 2012, surveyed by Strohmeier in 2015. On a receiver, real and fake look identical. Changing the protocol would take decades of certification. So the question becomes: can the radio signal itself reveal who sent it?

**Slide 4 · RF fingerprinting (2:30–3:30).**
> That is radio-frequency fingerprinting. Every transmitter has analog imperfections — oscillator offset, amplifier non-linearity, filter shape, rise time — that leave a hard-to-forge signature. Leonardi and colleagues used phase patterns to classify ADS-B transmitters. We focus on the preamble: four pulses fixed by the standard. Any stable difference must come from hardware or channel. On the chart, the real average preambles of our two largest aircraft lie almost on top of each other. Keep that picture in mind.

**Slide 5 · Objective and hypothesis (3:30–4:15).** *Action: ask for a show of hands, tap one button per hand.*
> Our objective: predict the ICAO address from the 32 preamble samples only, and test on capture sessions never seen in training. H zero: a classifier on our 63 preamble features is no better than predicting the most frequent aircraft. H one: it is better, in macro F1 and balanced accuracy. We reject H zero only if a paired bootstrap interval lies above zero. Before we show anything — what do you expect? Above, at, or below the baseline?
>
> *Handover:* "To answer that, [P2] will show you the signal and the data."

### P2 · Theory and data (4:15–9:15)

**Slide 6 · Burst anatomy (4:15–5:00).** *Action: drag the slider from 32 to about 200, then back.*
> One burst is 480 complex samples: 120 microseconds at 4 million samples per second. The first 32 samples, 8 microseconds, are the preamble. The rest is the data block. Watch what happens when I let the features see more of the burst: past sample 64, the window covers the bits of the ICAO address. From that point the model could read the label. That is why our honest features stop at sample 31.

**Slide 7 · Dataset (5:00–5:55).** *Action: switch to "Capture groups per aircraft", hover the tallest bar.*
> 140 recordings, 2,265 DF17 bursts, 40 aircraft, 75 capture groups. The data are heavily imbalanced: one aircraft, 3EB7B5, has 550 bursts; many have a handful. More important is this view: groups per aircraft. Only 18 aircraft appear in two or more capture groups. Those are the only ones we can test on a capture the model has never seen. The other 22 are not deleted; they simply cannot be tested fairly.

**Slide 8 · Group split (5:55–6:30).**
> Recordings that overlap in time are merged into one capture group, because they share the session and may contain the same transmission. Whole groups go to one side: 1,300 training bursts in 34 groups, 307 test bursts in 13 groups. We audited it: zero shared groups, zero shared timestamps, zero identical waveforms. Three bursts below 10 dB SNR were removed.

**Slide 9 · Feature engineering (6:30–7:35).** *Action: drag n slowly from 0 to 5.*
> Here is how 32 complex samples become 63 numbers. Left: each sample is a point in the I-Q plane. Middle: its magnitude divided by the preamble's own peak — that removes distance and receiver gain. Right: the phase change to the next sample, from the unwrapped phase — that removes the unknown carrier phase. The equations update with the real values of this burst. 32 magnitudes plus 31 phase increments: 63 features, and nothing after sample 31.

**Slide 10 · Same vs different aircraft (7:35–8:25).** *Action: switch to "Same aircraft, other captures".*
> Before training anything, we compared the signals. Different aircraft: the mean preambles overlap. The same aircraft across four captures: they overlap just as much. On the right, the distance between two bursts: same aircraft and same capture, median 10.4; same aircraft in another capture, 10.6; a different aircraft, 10.8. A usable fingerprint would separate these curves. They almost coincide.

**Slide 11 · PCA (8:25–9:15).** *Action: colour by aircraft, then by capture group; click one aircraft in the legend.*
> Principal component analysis gives the same answer. The first two components explain only 19 percent of the variance. Coloured by aircraft: no clusters. Coloured by capture group: no clusters either. The bar below: the nearest neighbour of a burst is the same aircraft 24 percent of the time, against 18 percent for a random pair. Three quarters of nearest neighbours are a different aircraft from a different capture.
>
> *Handover:* "So the signal is weak. [P3] will show what the models can do with it."

### P3 · Models (9:15–14:30)

**Slide 12 · Pipeline (9:15–9:45).** *Action: hover each step left to right.*
> Six steps. Load the IQ files and the index. Keep DF17 and clean low SNR. Build 63 preamble features. Split by capture group. Select hyperparameters with grouped cross-validation on training groups only. Test once. Steps five and six never mix.

**Slide 13 · Algorithms and hyperparameters (9:45–10:50).** *Action: hover the amber point and the amber cell.*
> We compared two model families. k-nearest neighbours tests the fingerprint idea directly: are similar preambles close? We swept k from 1 to 25 with grouped 5-fold cross-validation, scoring macro F1; the best is k equals 21, F1 0.052. The RBF support vector machine draws a non-linear boundary and controls overfitting through C and gamma; the best is C equals 1, gamma scale, F1 0.069. The SVM wins on cross-validation, so it is our final model — chosen before touching the test set. Deep networks need far more than 1,300 bursts; that is why we stayed with classical models.

**Slide 14 · Evaluation (10:50–12:05).** *Action: switch baseline → k-NN → SVM; toggle "row %"; sort by recall.*
> On the held-out test, accuracy looks similar for all three: 0.368 for the baseline, 0.326 for k-NN, 0.381 for the SVM. But accuracy is dominated by one aircraft: 113 of the 307 test bursts are 3EB7B5. Balanced accuracy — the mean recall per class — is 0.056, 0.067 and 0.068. Macro F1 is 0.030, 0.051 and 0.050. In the confusion matrix almost everything falls into one column. Sorting by recall: only 2 of 18 aircraft get any correct prediction from the SVM.

**Slide 15 · Feature importance (12:05–12:55).** *Action: hover the tallest bar, then "Order by importance".*
> Which features matter? Permutation importance shuffles one feature at a time and measures how much balanced accuracy drops, 30 repetitions each. The answer: almost none. Only 1 of 63 features is clearly above zero — a phase increment — and the drop is half a percentage point. Phase contributes a bit more than magnitude overall. This is not a ranking to optimise; it says the model has very little to hold on to.

**Slide 16 · Ablation (12:55–13:55).** *Action: switch metrics, then press "show leaky full-burst sets".*
> The ablation repeats the full protocol — new grid search, one test — for each feature set: magnitude, phase, spectrum, pulse energy and combinations. The best preamble set is the preamble spectrum, macro F1 0.062 against 0.030 for the baseline — but the gap is within the noise, and choosing it now would be selecting on the test. Pulse energy had the best cross-validation score and the worst test score: these numbers are unstable. Now the leaky sets: the full burst jumps to 0.716. That jump is the address.

**Slide 17 · Sensitivity to C: 0.381 vs 0.332 (13:55–14:30).**
> One more check on the model. The Streamlit app shows 0.332, the notebook 0.381. We tested all four combinations, and one change explains it: the regularisation constant C. With C equal to 1, the app's data give exactly 0.381; with C equal to 10, about 0.33, cleaned or not. The app uses 10 as an interactive default; the notebook uses the value chosen by cross-validation. All four are near the 0.368 baseline.
>
> *Handover:* "[P4] will close with the most important trap in this project."

### P4 · Results and critique (14:30–17:00)

**Slide 18 · Data leakage (14:30–15:10).** *Action: switch from the notebook split to the Streamlit split.*
> Same split, same model, only the window changes. Preamble: 0.381 accuracy, 0.050 macro F1. Full burst: 0.909 and 0.716 — and 0.912 in the demo. That is not fingerprinting: samples 64 to 160 carry the address, so the model reads the label. Zeroing every sample after 31 leaves our 63 features identical.

**Slide 19 · Statistical validation (15:10–15:45).** *Action: hover the SVM macro F1 dot.*
> Is the SVM better than the baseline? Resampling whole test groups 5,000 times, every interval includes zero: plus 0.021 macro F1, p 0.36. H zero is not rejected. Against shuffled labels there is weak signal, p below 0.001 — but it does not beat the baseline.

**Slide 20 · Limitations (15:45–16:20).**
> Three limits. Noise: accuracy rises with SNR, and the clearest gain appears only in the cleanest third. Confound: 37 of 47 capture groups hold one aircraft, so aircraft and session move together. Scale: 18 aircraft, 13 test groups. Next: more captures, frequency-offset and rise-time features, a held-out receiver.

**Slide 21 · Conclusion (16:20–16:50).** *Action: point at the audience vote line.*
> Your prediction was [read the vote]; the data say: at the baseline. The preamble alone does not identify the transmitter, and the 91 percent was leakage. Our contribution: a leak-proof protocol, an audit, an ablation, a statistical test — and a baseline the next features must beat.

**Slide 22 · References and questions (16:50–17:00).**
> Sources and code are in the repository. Thank you — questions?

---

## Guion en español

### P1 · Introducción (0:00–4:15)

**Diapositiva 1 · Título (0:00–0:30).** *Acción: pulsar `R` para iniciar el cronómetro.*
> ¿Puede un receptor de radio saber qué avión envió un mensaje sin leer el mensaje? Esa es nuestra pregunta. Predecimos la dirección ICAO de 24 bits de un avión a partir de los primeros 8 microsegundos de su ráfaga de radio, usando 2.265 ráfagas ADS-B reales. Todo se recibió; no se transmitió nada en 1090 MHz.

**Diapositiva 2 · ADS-B (0:30–1:30).** *Acción: pasar el ratón por el campo ICAO.*
> ADS-B es la forma en que los aviones se anuncian. Cada avión calcula su posición por satélite y la emite unas dos veces por segundo en 1090 MHz. El mensaje que usamos es el formato de enlace descendente 17: 112 bits y 120 microsegundos. Este campo rojo es la dirección ICAO, un número de 24 bits que identifica al avión. Es nuestra etiqueta. Leerla de los bits es trivial; cualquier receptor lo hace. Nuestro objetivo es otro: reconocer al transmisor sin leer esos bits.

**Diapositiva 3 · Vulnerabilidad (1:30–2:30).** *Acción: pulsar "Inject ghost aircraft".*
> El problema es que ADS-B no tiene autenticación. La dirección es solo un número en un mensaje en claro. Se ha demostrado que una radio por software barata puede inyectar aviones fantasma o suplantar uno real: Schäfer y colegas en 2013, Costin y Francillon en 2012, y el survey de Strohmeier en 2015. En el receptor, lo real y lo falso se ven idénticos. Cambiar el protocolo llevaría décadas de certificación. Así que la pregunta es: ¿puede la propia señal de radio revelar quién la envió?

**Diapositiva 4 · Huella de radiofrecuencia (2:30–3:30).**
> Eso es el fingerprinting de radiofrecuencia. Cada transmisor tiene imperfecciones analógicas — desviación del oscilador, no linealidad del amplificador, forma del filtro, tiempo de subida — que dejan una firma difícil de falsificar. Leonardi y colegas usaron patrones de fase para clasificar transmisores ADS-B. Nosotros nos centramos en el preámbulo: cuatro pulsos fijados por el estándar. Cualquier diferencia estable tiene que venir del hardware o del canal. En el gráfico, los preámbulos medios reales de nuestros dos aviones más frecuentes están casi superpuestos. Recordad esta imagen.

**Diapositiva 5 · Objetivo e hipótesis (3:30–4:15).** *Acción: pedir que levanten la mano y pulsar un botón por mano.*
> Nuestro objetivo: predecir la dirección ICAO usando solo las 32 muestras del preámbulo, y evaluar en sesiones de captura que el modelo nunca vio. H cero: un clasificador sobre nuestras 63 features no es mejor que predecir siempre el avión más frecuente. H uno: sí lo es, en F1 macro y accuracy balanceada. Solo rechazamos H cero si un intervalo bootstrap pareado queda por encima de cero. Antes de enseñar nada: ¿qué esperáis? ¿Por encima, igual o por debajo de la baseline?
>
> *Relevo:* "Para responder, [P2] os enseña la señal y los datos."

### P2 · Teoría y datos (4:15–9:15)

**Diapositiva 6 · Anatomía del burst (4:15–5:00).** *Acción: arrastrar el deslizador de 32 a unos 200 y volver.*
> Un burst son 480 muestras complejas: 120 microsegundos a 4 millones de muestras por segundo. Las primeras 32 muestras, 8 microsegundos, son el preámbulo. El resto es el bloque de datos. Mirad qué pasa si dejo que las features vean más: al pasar la muestra 64, la ventana cubre los bits de la dirección ICAO. Desde ese punto el modelo podría leer la etiqueta. Por eso nuestras features honestas se paran en la muestra 31.

**Diapositiva 7 · Dataset (5:00–5:55).** *Acción: cambiar a "Capture groups per aircraft" y pasar por la barra más alta.*
> 140 grabaciones, 2.265 bursts DF17, 40 aviones y 75 grupos de captura. Los datos están muy desequilibrados: un avión, 3EB7B5, tiene 550 bursts; muchos tienen un puñado. Más importante es esta vista: grupos por avión. Solo 18 aviones aparecen en dos o más grupos. Son los únicos que podemos evaluar en una captura que el modelo nunca vio. Los otros 22 no se borran; simplemente no se pueden evaluar de forma justa.

**Diapositiva 8 · Split por grupo (5:55–6:30).**
> Las grabaciones que se solapan en el tiempo se fusionan en un grupo de captura, porque comparten sesión y pueden contener la misma transmisión. Los grupos completos van a un lado: 1.300 bursts de entrenamiento en 34 grupos y 307 de test en 13 grupos. Lo auditamos: cero grupos compartidos, cero timestamps compartidos, cero formas de onda idénticas. Quitamos 3 bursts por debajo de 10 dB de SNR.

**Diapositiva 9 · Ingeniería de features (6:30–7:35).** *Acción: mover n despacio de 0 a 5.*
> Así se convierten 32 muestras complejas en 63 números. A la izquierda, cada muestra es un punto en el plano I-Q. En el centro, su magnitud dividida por el pico del propio preámbulo, que elimina la distancia y la ganancia del receptor. A la derecha, el cambio de fase hasta la siguiente muestra, sobre la fase desenrollada, que elimina la fase desconocida de la portadora. Las ecuaciones se actualizan con los valores reales de este burst. 32 magnitudes más 31 incrementos de fase: 63 features, y nada después de la muestra 31.

**Diapositiva 10 · Mismo avión frente a aviones distintos (7:35–8:25).** *Acción: cambiar a "Same aircraft, other captures".*
> Antes de entrenar nada, comparamos las señales. Aviones distintos: los preámbulos medios se solapan. El mismo avión en cuatro capturas: se solapan igual. A la derecha, la distancia entre dos bursts: mismo avión y misma captura, mediana 10,4; mismo avión en otra captura, 10,6; avión distinto, 10,8. Una huella útil separaría estas curvas. Casi coinciden.

**Diapositiva 11 · PCA (8:25–9:15).** *Acción: colorear por avión, luego por grupo; pulsar un avión en la leyenda.*
> El análisis de componentes principales da la misma respuesta. Las dos primeras componentes explican solo el 19 % de la varianza. Coloreado por avión: no hay grupos. Coloreado por grupo de captura: tampoco. La barra de abajo: el vecino más cercano de un burst es el mismo avión el 24 % de las veces, frente al 18 % de un par al azar. Tres cuartas partes de los vecinos más cercanos son otro avión de otra captura.
>
> *Relevo:* "La señal es débil. [P3] os enseña qué pueden hacer los modelos con ella."

### P3 · Modelos (9:15–14:30)

**Diapositiva 12 · Pipeline (9:15–9:45).** *Acción: pasar por cada paso de izquierda a derecha.*
> Seis pasos. Cargar los archivos IQ y el índice. Quedarse con DF17 y limpiar SNR bajo. Construir 63 features del preámbulo. Separar por grupo de captura. Elegir hiperparámetros con validación cruzada agrupada solo en los grupos de entrenamiento. Evaluar una vez. Los pasos cinco y seis nunca se mezclan.

**Diapositiva 13 · Algoritmos e hiperparámetros (9:45–10:50).** *Acción: pasar por el punto ámbar y la celda ámbar.*
> Comparamos dos familias. k vecinos más cercanos prueba directamente la idea de huella: ¿los preámbulos parecidos están cerca? Barrimos k de 1 a 25 con validación cruzada agrupada de 5 pliegues, puntuando F1 macro; el mejor es k igual a 21, F1 0,052. La SVM con kernel RBF traza una frontera no lineal y controla el sobreajuste con C y gamma; la mejor es C igual a 1, gamma scale, F1 0,069. La SVM gana en validación cruzada, así que es el modelo final, elegido antes de tocar el test. Las redes profundas necesitan muchos más de 1.300 bursts; por eso nos quedamos con modelos clásicos.

**Diapositiva 14 · Evaluación (10:50–12:05).** *Acción: cambiar baseline → k-NN → SVM; activar "row %"; ordenar por recall.*
> En el test reservado, la accuracy parece similar en los tres: 0,368 la baseline, 0,326 k-NN y 0,381 la SVM. Pero la accuracy la domina un avión: 113 de los 307 bursts de test son 3EB7B5. La accuracy balanceada, la media del recall por clase, es 0,056, 0,067 y 0,068. El F1 macro es 0,030, 0,051 y 0,050. En la matriz de confusión casi todo cae en una columna. Ordenando por recall: solo 2 de los 18 aviones reciben alguna predicción correcta de la SVM.

**Diapositiva 15 · Importancia de features (12:05–12:55).** *Acción: pasar por la barra más alta y luego "Order by importance".*
> ¿Qué features importan? La importancia por permutación baraja una feature cada vez y mide cuánto cae la accuracy balanceada, con 30 repeticiones. La respuesta: casi ninguna. Solo 1 de 63 está claramente por encima de cero, un incremento de fase, y la caída es de medio punto porcentual. En conjunto, la fase aporta algo más que la magnitud. No es un ranking para optimizar: dice que el modelo tiene muy poco a lo que agarrarse.

**Diapositiva 16 · Ablación (12:55–13:55).** *Acción: cambiar de métrica y pulsar "show leaky full-burst sets".*
> La ablación repite el protocolo completo, con su propia búsqueda de hiperparámetros y un único test, para cada conjunto: magnitud, fase, espectro, energía de pulsos y combinaciones. El mejor conjunto del preámbulo es el espectro, F1 macro 0,062 frente a 0,030 de la baseline, pero la diferencia está dentro del ruido y elegirlo ahora sería seleccionar con el test. La energía de pulsos tuvo la mejor validación cruzada y el peor test: estos números son inestables. Ahora los conjuntos con fuga: el burst completo salta a 0,716. Ese salto es la dirección.

**Diapositiva 17 · Sensibilidad a C: 0,381 frente a 0,332 (13:55–14:30).**
> Una comprobación más del modelo. La app de Streamlit da 0,332 y el notebook 0,381. Probamos las cuatro combinaciones y un solo cambio lo explica: la constante de regularización C. Con C igual a 1, los datos de la app dan exactamente 0,381; con C igual a 10, en torno a 0,33, limpios o no. La app usa 10 como valor interactivo; el notebook usa el elegido por validación cruzada. Los cuatro están cerca de la baseline de 0,368.
>
> *Relevo:* "[P4] cierra con la trampa más importante del proyecto."

### P4 · Resultados y crítica (14:30–17:00)

**Diapositiva 18 · Fuga de datos (14:30–15:10).** *Acción: cambiar del split del notebook al de Streamlit.*
> Mismo split, mismo modelo; solo cambia la ventana. Preámbulo: 0,381 de accuracy y 0,050 de F1 macro. Burst completo: 0,909 y 0,716, y 0,912 en la demo. Eso no es fingerprinting: las muestras 64 a 160 llevan la dirección, así que el modelo lee la etiqueta. Poner a cero todas las muestras después de la 31 deja nuestras 63 features idénticas.

**Diapositiva 19 · Validación estadística (15:10–15:45).** *Acción: pasar por el punto de F1 macro de la SVM.*
> ¿Es la SVM mejor que la baseline? Remuestreando grupos de test completos 5.000 veces, todos los intervalos incluyen el cero: más 0,021 de F1 macro, p de 0,36. No rechazamos H cero. Frente a etiquetas barajadas hay señal débil, p menor que 0,001, pero no supera la baseline.

**Diapositiva 20 · Limitaciones (15:45–16:20).**
> Tres límites. Ruido: la accuracy sube con la SNR y la ganancia más clara aparece solo en el tercio más limpio. Confusión de factores: 37 de 47 grupos tienen un solo avión, así que avión y sesión van juntos. Escala: 18 aviones y 13 grupos de test. Siguiente paso: más capturas, features de desviación de frecuencia y tiempo de subida, y un receptor reservado.

**Diapositiva 21 · Conclusión (16:20–16:50).** *Acción: señalar la línea de la votación.*
> Vuestra predicción fue [leer la votación]; los datos dicen: igual que la baseline. El preámbulo por sí solo no identifica al transmisor, y el 91 % era fuga. Nuestra aportación: un protocolo a prueba de fugas, una auditoría, una ablación, una prueba estadística y una baseline que las siguientes features deben superar.

**Diapositiva 22 · Referencias y preguntas (16:50–17:00).**
> Las fuentes y el código están en el repositorio. Gracias; ¿preguntas?

---

## Rehearsal checklist / Lista para el ensayo

- **EN.** Open the deck in fullscreen on the presentation laptop, press `P` and drag the presenter window to the laptop screen. Press `R` when P1 starts speaking. Each presenter rehearses with the clock: a red clock means cut the next example, not speed up. Interact only where the *Action* line says so. Keep `docs/jury-qa.md` open for questions.
- **ES.** Abrir el deck en pantalla completa en el portátil de la presentación, pulsar `P` y llevar la ventana de presentador a la pantalla del portátil. Pulsar `R` cuando P1 empiece a hablar. Cada presentador ensaya con el reloj: reloj rojo significa recortar el siguiente ejemplo, no hablar más rápido. Interactuar solo donde lo indica la línea *Acción*. Tener `docs/jury-qa.md` abierto para las preguntas.

## Numbers that changed in the extended analysis / Cifras que cambian con el análisis ampliado

- **EN.** The 0.381 vs 0.332 gap is explained by **C alone** (C=1 → 0.381 on both data sets; C=10 → 0.332 / 0.336); cleaning 3 bursts does not matter. Against shuffled labels the SVM is above chance (p < 0.001), but it is **not** better than the baseline (paired p = 0.36 for macro F1). PCA and nearest neighbours show **no** clustering by capture group: the earlier hypothesis that features encode the session is not supported; what holds is that 37 of 47 groups contain one aircraft, so aircraft and session cannot be separated.
- **ES.** La diferencia 0,381 frente a 0,332 la explica **solo C** (C=1 → 0,381 con ambos conjuntos; C=10 → 0,332 / 0,336); limpiar 3 bursts no influye. Frente a etiquetas barajadas la SVM supera el azar (p < 0,001), pero **no** es mejor que la baseline (p pareado = 0,36 en F1 macro). La PCA y los vecinos más cercanos **no** muestran agrupamiento por grupo de captura: no se sostiene la idea previa de que las features codifican la sesión; lo que sí se sostiene es que 37 de 47 grupos contienen un solo avión, así que avión y sesión no se pueden separar.

## References / Referencias

1. Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324
2. Costin, A., & Francillon, A. (2012). Ghost in the air(traffic): On insecurity of ADS-B protocol and practical attacks on ADS-B devices. *Black Hat USA* (white paper). https://s3.eurecom.fr/docs/bh12us_costin.pdf
3. Efron, B., & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall/CRC. https://doi.org/10.1201/9780429246593
4. Fisher, A., Rudin, C., & Dominici, F. (2019). All models are wrong, but many are useful: Learning a variable's importance by studying an entire class of prediction models simultaneously. *JMLR*, 20(177), 1–81. https://jmlr.org/papers/v20/18-760.html
5. ICAO (2014). *Annex 10 to the Convention on International Civil Aviation, Volume IV: Surveillance and Collision Avoidance Systems* (5th ed.).
6. Jagannath, A., Jagannath, J., & Kumar, P. S. P. V. (2022). A comprehensive survey on radio frequency (RF) fingerprinting: Traditional approaches, deep learning, and open challenges. *Computer Networks*, 219, 109455. https://doi.org/10.1016/j.comnet.2022.109455
7. Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*, 4(9), 100804. https://doi.org/10.1016/j.patter.2023.100804
8. Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM TKDD*, 6(4), Article 15. https://doi.org/10.1145/2382577.2382579
9. Leonardi, M., Di Gregorio, L., & Di Fausto, D. (2017). Air traffic security: Aircraft classification using ADS-B message's phase-pattern. *Aerospace*, 4(4), 51. https://doi.org/10.3390/aerospace4040051
10. Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *JMLR*, 12, 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html
11. Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929. https://doi.org/10.1111/ecog.02881
12. RTCA (2009; Corrigendum 1, 2011). *DO-260B: Minimum Operational Performance Standards for 1090 MHz Extended Squitter ADS-B and TIS-B*.
13. Schäfer, M., Lenders, V., & Martinovic, I. (2013). Experimental analysis of attacks on next generation air traffic communication. *ACNS 2013*, LNCS 7954, 253–271. https://doi.org/10.1007/978-3-642-38980-1_16
14. Soltanieh, N., Norouzi, Y., Yang, Y., & Karmakar, N. C. (2020). A review of radio frequency fingerprinting techniques. *IEEE Journal of Radio Frequency Identification*, 4(3), 222–233. https://doi.org/10.1109/JRFID.2020.2968369
15. Strohmeier, M., Lenders, V., & Martinovic, I. (2015). On the security of the automatic dependent surveillance-broadcast protocol. *IEEE Communications Surveys & Tutorials*, 17(2), 1066–1087. https://doi.org/10.1109/COMST.2014.2365951
16. Strohmeier, M., & Martinovic, I. (2015). On passive data link layer fingerprinting of aircraft transponders. *CPS-SPC '15*, 1–9. https://doi.org/10.1145/2808705.2808712
