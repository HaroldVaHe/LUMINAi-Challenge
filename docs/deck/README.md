# Interactive deck / Deck interactivo

**EN.** Offline HTML deck for the 17-minute Friday presentation (22 slides, four presenters). Open `index.html` in Chrome or Edge; no server or internet connection is needed. Every number and chart is read from `deck_data.js`, which `python src/extended_analysis.py` writes together with `docs/results/extended_metrics.json`. The spoken script, timings and controls are in [`../presentation-script.md`](../presentation-script.md).

**ES.** Deck HTML sin conexión para la presentación de 17 minutos del viernes (22 diapositivas, cuatro presentadores). Abrir `index.html` en Chrome o Edge; no hace falta servidor ni internet. Todas las cifras y gráficos se leen de `deck_data.js`, que `python src/extended_analysis.py` escribe junto con `docs/results/extended_metrics.json`. El guion hablado, los tiempos y los controles están en [`../presentation-script.md`](../presentation-script.md).

| File / Archivo | Role / Función |
|---|---|
| `index.html` | Slides, speaker notes (`<aside class="notes">`), time budget per slide (`data-time`) and presenter (`data-presenter`) / Diapositivas, notas, tiempo por diapositiva y presentador |
| `deck.js` | Navigation, synced presenter view, timer, audience vote, SVG charts / Navegación, vista de presentador sincronizada, cronómetro, votación, gráficos SVG |
| `deck.css` | Layout, presenter colours, light theme for projectors / Diseño, colores por presentador, tema claro para proyectores |
| `deck_data.js` | Generated data; do not edit by hand / Datos generados; no editar a mano |

**Interaction design / Diseño de la interacción.** **EN.** Each data slide has one direct-manipulation control that answers one question: a slider that moves the feature window into the address bits, a slider that recomputes the feature equations for one real burst, colour-by toggles on the PCA, a model switch on the confusion matrix, and a leaky-set toggle on the ablation. The audience votes on the hypothesis before the results, and the vote is recalled in the conclusion. The presenter view (`P`) shows notes, the next slide and whether the talk is ahead or behind its per-slide budget. **ES.** Cada diapositiva con datos tiene un único control de manipulación directa que responde a una pregunta: un deslizador que lleva la ventana de features hasta los bits de la dirección, otro que recalcula las ecuaciones para un burst real, interruptores de color en la PCA, un selector de modelo en la matriz de confusión y un interruptor de conjuntos con fuga en la ablación. El público vota la hipótesis antes de ver los resultados y la votación se recupera en la conclusión. La vista de presentador (`P`) muestra las notas, la siguiente diapositiva y si vamos adelantados o retrasados respecto al tiempo previsto.
