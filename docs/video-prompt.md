# Prompt para crear el vídeo explicativo del reto LUMINAi / Video production prompt

> Copia y pega el bloque **PROMPT** en tu generador de vídeo, guionista o agente.
> Está pensado para un vídeo de **6–7 minutos**, en **español**, con subtítulos
> bilingües opcionales. Incluye todo el contexto técnico y los números verificados.

---

## PROMPT

**Rol.** Actúa como guionista y director de un vídeo técnico-divulgativo para una
presentación de viernes. El vídeo debe explicar, de principio a fin, el reto
LUMINAi de identificación de transmisores ADS-B: qué se pide, qué son los datos,
cómo se resuelve, qué resultados se obtienen y qué conclusión honesta se extrae.

**Objetivo.** Producir un vídeo de 6–7 minutos que cualquier compañero de clase
entienda sin haber leído el notebook, pero que no engañe a un evaluador técnico.
Debe quedar claro **qué es un resultado honesto** y **qué es una fuga de datos**.

**Público.** Estudiantes y profesor de un laboratorio de radiofrecuencia y
machine learning. Saben Python básico; no se asume que conozcan ADS-B.

**Tono.** Claro, didáctico, sin hype. Rigor con las cifras. Nada de “hemos
resuelto el problema” si los números no lo demuestran.

**Idioma.** Narración en español. Texto en pantalla puede ser bilingüe
español/inglés. Siglas siempre explicadas la primera vez.

**Duración y formato.** 6–7 minutos, 16:9, 1080p o superior. Ritmo medio. Voz en
off clara. Música suave y discreta. Subtítulos opcionales.

**Entregable.** Devuelve, en este orden:
1. Guion literario con marcas de tiempo por escena.
2. Lista de planos/visuales por escena (qué se ve en pantalla).
3. Texto en pantalla (títulos, cifras, pies de figura).
4. Narración palabra por palabra, en español.
5. Lista de figuras del repositorio que se deben insertar en cada escena.
6. Una versión de 45 segundos para redes (gancho + resultado + conclusión).

---

## Contexto técnico que DEBES usar (no inventes cifras)

### El reto
- Hay grabaciones IQ de recepción ADS-B. Cada detección es un **burst** de
  **480 muestras** (120 µs a 4 muestras/µs).
- El burst tiene dos partes:
  - **Preámbulo:** primeras **32 muestras** (8 µs), 4 pulsos de 0,5 µs.
  - **Bloque de datos:** las **448 muestras** restantes; contienen el mensaje de
    **112 bits**.
- La etiqueta a predecir es la **dirección ICAO de 24 bits** (6 dígitos hex) de la
  aeronave. **No** es el modelo de avión (Boeing/Airbus): esa información no está
  en los datos.
- Restricción de seguridad: **nunca transmitir en 1090 MHz**. Todo es recepción.

### El dataset
- 140 grabaciones, 3.005 detecciones totales, **2.265 tramas DF17**, **40
  direcciones DF17**, **75 grupos de captura**, duración ≈ **4.184 s**.
- Un **grupo de captura** son grabaciones que se solapan en el tiempo (misma
  sesión de receptor). Bursts del mismo grupo no son independientes.
- Solo **18 direcciones** aparecen en **2 o más grupos** y pueden evaluarse con
  separación por captura. Las demás se descartan y se reportan.
- Hay desbalance fuerte: `3EB7B5` domina con cientos de bursts; varias clases
  tienen un solo grupo.

### La solución (pipeline)
1. **EDA:** calidad de señal (peak, ruido, SNR estimado, energía), integridad
   (longitudes, direcciones, duplicados) y reparto por aeronave/grupo.
2. **Limpieza justificada:** se eliminan **3 de 2.265** bursts con SNR estimado
   < 10 dB. No hay IQ no finito, bursts sin energía, duplicados
   `(dirección, timestamp)` ni etiquetas incoherentes. Los mensajes repetidos se
   conservan como **retransmisiones legítimas**.
3. **Features honestas:** solo preámbulo. **32 magnitudes normalizadas por el pico
   del preámbulo + 31 incrementos de fase = 63 features**. No se usa el bloque de
   datos. La normalización usa el pico del **preámbulo**, no el del burst completo,
   para que la amplitud del bloque de datos no entre en la feature.
4. **Split disjunto por grupo:** grupos completos van a train o a test, nunca a
   ambos. Resultado: **1.300 train / 307 test** tras limpieza, **34 grupos de
   train / 13 de test**. Cada dirección aparece en ambos lados.
5. **Selección de modelo solo con train:** `GroupKFold(5)`, métrica **F1 macro**.
   - k-NN: barrido `k = 1..25` (gráfico del codo). Mejor `k = 21`, CV F1 ≈ 0.052.
   - SVM RBF: rejilla `C × gamma`. Mejor `C = 1`, `gamma = scale`, CV F1 ≈ 0.069.
   - Se elige SVM por CV **antes** de tocar el test.
6. **Una única evaluación final en test**, con accuracy, balanced accuracy, F1
   macro, baseline mayoritaria, intervalos por grupo, F1 por clase y matrices de
   confusión.

### Por qué k-NN y SVM RBF (y no otro modelo)
- **k-NN:** no paramétrico y local; comprueba si preámbulos parecidos están cerca
  en el espacio de 63 features. Un solo hiperparámetro `k`, difícil de
  sobreajustar por tuning, y los vecinos son fáciles de enseñar.
- **SVM RBF:** método de margen; maneja fronteras no lineales con pocas muestras
  y regulariza con `C`/`gamma`. Es una baseline fuerte cuando hay pocas muestras
  frente a la dimensión.
- **Por qué no otros:** regresión lineal/logística es demasiado rígida para
  diferencias débiles y no lineales; random forest/boosting sobreajusta con ~1.300
  muestras y 18 clases y pide más tuning; redes neuronales necesitan más datos;
  Naive Bayes asume features independientes (las muestras IQ están
  correlacionadas); clustering no es supervisado y no predice la etiqueta.
- Se comparan **dos familias** con la misma CV agrupada, pero el test se evalúa
  **una sola vez**.

### Resultados verificados (úsalos tal cual)
- Baseline mayoritaria en test: **accuracy 0.368**, **F1 macro 0.030**.
- k-NN `k=21`: **accuracy 0.326**, **F1 macro 0.051** (CV 0.052).
- SVM `C=1`, `gamma=scale`: **accuracy 0.381**, **F1 macro 0.050** (CV 0.069).
- Hueco train→validación (sobreajuste):
  - k-NN: train acc 0.391 → val acc 0.165; train F1 0.079 → val F1 0.052.
  - SVM: train acc 0.581 → val acc 0.234; train F1 0.250 → val F1 0.069.
- Intervalos group-bootstrap al 95 % (test): baseline acc [0.000, 0.743]; k-NN
  [0.000, 0.548]; SVM [0.000, 0.678]. Los intervalos se solapan; con 13 grupos no
  hay diferencia concluyente.

### La fuga que hay que explicar (leakage)
- Las muestras **64–160** del bloque de datos pueden contener los **bits de la
  dirección ICAO**. Un modelo entrenado con el burst completo puede **leer la
  etiqueta** en lugar de identificar el transmisor.
- Demostración: si se ponen a cero las 448 muestras de datos, las features
  preamble-only **no cambian** (`True`, diferencia 0.0). Esa es la prueba directa
  de que el modelo no puede leer la dirección desde el preámbulo.
- Con `magnitude` (burst completo) + SVM la accuracy sube a **0.912** y el F1
  macro a **0.724**. Esa cifra **no** es fingerprinting: es el caso “ideal” que
  parece un éxito pero está contaminado. En la app aparece un aviso rojo.
- Auditoría del split: **0 grupos solapados**, **0 `(icao, timestamp)` repetidos**,
  **0 formas de onda idénticas** entre train y test. Hay **60 mensajes repetidos**,
  pero son retransmisiones legítimas en instantes distintos; como las features son
  solo preámbulo, el mensaje no entra al modelo.

### Los tres ejemplos de la demo Streamlit (para la escena práctica)
Test fraction 0.3, seed 0:
1. **🟢 “Ideal” (con fuga):** `magnitude` + SVM `C=10` → accuracy **0.912**, F1
   **0.724**; burst `#1412` (`3F54D2`, grupo 45) → acierto con score ≈ 0.70.
   Mensaje: parece perfecto, pero usa el bloque de datos.
2. **🟡 “Promedio” (honesto, en baseline):** `preamble_mag,preamble_phase` + SVM
   `C=10` → accuracy **0.332**, F1 **0.059**; `#1854` (`3EB7B5`) acierta con ≈ 0.64;
   `#2313` (`3C6674`) falla con ≈ 0.78. Mensaje: seguro y equivocado; el score no
   es probabilidad calibrada.
3. **🔴 “Malo” (por debajo de baseline):** `preamble_phase` + k-NN `k=1` →
   accuracy **0.182**, F1 **0.076**; `#371` (`3D1FBB`) predice `4D03C0` con
   “confianza” 100 % (voto 1/1). Mensaje: un 100 % con k=1 no significa nada.

### Conclusión honesta
- Solo con el preámbulo, el rendimiento está **en el nivel del azar / baseline**.
  No hay evidencia suficiente para afirmar que el preámbulo identifica al
  transmisor en estos datos.
- No es un bug: el preámbulo es **idéntico por especificación** en todos los
  aviones; las diferencias de transmisor son pequeñas frente al ruido y al canal.
- La CV agrupada es **pesimista** porque algunas clases tienen un solo grupo y
  desaparecen de folds de entrenamiento.
- El sobreajuste se ve en el hueco train→validación; el test confirma el
  diagnóstico.
- Limitaciones: 13 grupos de test, clases con 1 burst, split diseñado para que
  cada dirección tenga train y test (no es muestra aleatoria de despliegue), la
  etiqueta es la dirección ICAO y la confianza del SVM no está calibrada.
- Siguiente iteración: features espectrales del preámbulo, energía por pulso,
  fase relativa entre pulsos, correlación con el preámbulo ideal, y modelos
  lineales/SVM con búsqueda más fina. Antes de presentar una accuracy alta,
  repetir la auditoría de fuga y la ablación que quita el bloque de datos.

---

## Estructura narrativa obligatoria

### Escena 1 — Introducción (0:00–0:40)
- Gancho: “¿Puede una radio decir qué avión envió un mensaje, sin leer el
  mensaje?”
- Presenta el reto y la restricción de seguridad (nunca transmitir en 1090 MHz).
- Anticipa la pregunta central: ¿basta el preámbulo para identificar al
  transmisor?
- Visual: espectro/forma de un burst, logo del reto.

### Escena 2 — Definición del problema (0:40–1:50)
- Qué es ADS-B y qué es un burst: 480 muestras, 120 µs, preámbulo de 8 µs +
  448 muestras de datos, mensaje de 112 bits.
- La etiqueta es la **dirección ICAO**, no el modelo de avión.
- Qué es un grupo de captura y por qué el split debe separar grupos completos.
- Visual: diagrama animado del burst, etiquetas “preámbulo” y “datos”; ejemplo de
  dirección ICAO de 6 dígitos hex.

### Escena 3 — Datos y EDA (1:50–2:40)
- 140 grabaciones, 2.265 DF17, 40 direcciones, 75 grupos, 18 utilizables.
- Desbalance: `3EB7B5` domina; clases con un solo grupo.
- Calidad: SNR, energía, integridad; limpieza de 3 bursts.
- Visual: gráfico de distribución de clases, bursts/grupos por dirección, SNR.

### Escena 4 — Solución (2:40–4:10)
- Features solo de preámbulo: 32 magnitudes + 31 fases = 63.
- Por qué normalizar por el pico del preámbulo.
- Split disjunto por grupo + auditoría de fuga.
- Selección con `GroupKFold(5)`: codo de k-NN y rejilla de SVM.
- Mensaje clave: **se ajustan dos familias, pero el test se evalúa una sola vez**;
  elegir mirando el test sería hacer trampa.
- Visual: pipeline animado; gráfico del codo; tabla de selección; esquema
  train/validación/test.

### Escena 5 — Resultados (4:10–5:40)
- Baseline vs k-NN vs SVM con accuracy y F1 macro.
- Intervalos por grupo: se solapan, no hay diferencia concluyente.
- Sobreajuste: train→validación.
- **La fuga:** burst completo 0.912 vs preámbulo ≈ 0.38; muestra las muestras
  64–160 en rojo; explica la prueba de poner a cero el bloque de datos.
- Demo Streamlit: los tres ejemplos (ideal con fuga, promedio honesto, malo).
- Visual: barras con intervalos, hueco train/val/test, matriz de confusión,
  captura de la app.

### Escena 6 — Conclusión (5:40–6:40)
- Respuesta honesta: con estas features, el preámbulo solo **no** identifica al
  transmisor; está en el nivel de la baseline.
- Por qué no es un bug y qué haría falta después.
- Cierre: “Un resultado honesto y reproducible vale más que una accuracy alta
  contaminada.”
- Visual: resumen en 3 bullets, checklist de honestidad, logo y QR al repo.

### Escena 7 — Outro (6:40–7:00)
- Repo, notebook, app y cómo reproducirlo.
- Recordatorio: recepción solamente, nunca transmitir en 1090 MHz.

---

## Reglas de honestidad (obligatorias)

- **No** digas que el modelo identifica el modelo de avión. Es la dirección ICAO.
- **No** presentes la accuracy del burst completo (0.912) como fingerprinting.
  Etiquétala siempre como **posible fuga**.
- **No** ocultes la baseline. Toda comparación debe incluirla.
- **No** llames “probabilidad” al score del SVM; es un margen normalizado.
- **No** digas “hemos resuelto el reto”. Di “no hay evidencia suficiente con
  estas features”.
- **Sí** explica por qué el resultado bajo es informativo y qué haría falta para
  mejorarlo.
- **Sí** menciona la restricción de seguridad (recepción, 1090 MHz).

---

## Recursos visuales disponibles en el repositorio

- `notebooks/preamble_fingerprint.ipynb` (ejecutado): 14 figuras de EDA,
  distribución de clases, preámbulo, split, codo de k-NN, comparación CV, hueco
  train/validación/test, baseline con intervalos, F1 por clase y matrices de
  confusión.
- `app/streamlit_app.py` + `app/README.md`: demo con los tres ejemplos y capturas
  de pantalla.
- `src/README.md`: justificación bilingüe de cada decisión.
- `docs/images/`: figuras originales del enunciado.

---

## Formato de salida esperado

```markdown
# Guion — [título]
Duración total: 6:45

## Escena 1 — Introducción (0:00–0:40)
- Visual: ...
- Texto en pantalla: ...
- Narración: "..."

## Escena 2 — ...
...

## Versión corta (45 s)
...
```

Incluye duración acumulada por escena y asegúrate de que la suma sea 6–7 minutos.
No inventes cifras: si falta un dato, escribe `[dato pendiente]` en lugar de
inventarlo.
