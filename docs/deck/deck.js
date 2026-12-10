/* LUMINAi interactive deck: navigation, presenter view and data-driven charts.
 * Every number on screen comes from window.DECK_DATA, written by
 * src/extended_analysis.py. No network access is needed.
 */
(() => {
  "use strict";

  const D = window.DECK_DATA;
  const NS = "http://www.w3.org/2000/svg";
  const css = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
  const PALETTE = ["#22d3ee", "#f59e0b", "#a78bfa", "#34d399", "#f472b6", "#60a5fa", "#fb923c",
    "#4ade80", "#e879f9", "#facc15", "#2dd4bf", "#f87171", "#818cf8", "#a3e635", "#fda4af",
    "#38bdf8", "#c084fc", "#fbbf24"];
  const PRESENTERS = {
    1: { name: "Presenter 1 · Introduction", color: "var(--p1)" },
    2: { name: "Presenter 2 · Theory & data", color: "var(--p2)" },
    3: { name: "Presenter 3 · Models", color: "var(--p3)" },
    4: { name: "Presenter 4 · Results & critique", color: "var(--p4)" },
  };

  // ------------------------------------------------------------- helpers
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const get = (path) => path.split(".").reduce((o, k) => (o == null ? o : o[k]), D);
  const fmt = (v, f) => {
    if (v == null || Number.isNaN(v)) return "–";
    if (f === "int") return Math.round(v).toLocaleString("en-US");
    if (f === "pct") return (v * 100).toFixed(1) + " %";
    if (f === "pct0") return Math.round(v * 100) + " %";
    if (f === "signed") return (v >= 0 ? "+" : "") + v.toFixed(3);
    const digits = f == null ? 3 : Number(f);
    return Number(v).toFixed(digits);
  };
  const tip = $("#tip");
  const showTip = (evt, html) => {
    tip.innerHTML = html;
    tip.style.opacity = 1;
    const x = Math.min(evt.clientX + 14, window.innerWidth - tip.offsetWidth - 8);
    tip.style.left = x + "px";
    tip.style.top = evt.clientY + 14 + "px";
  };
  const hideTip = () => { tip.style.opacity = 0; };

  function el(tag, attrs = {}, parent) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "text") node.textContent = v;
      else node.setAttribute(k, v);
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function frame(container, m = { t: 14, r: 14, b: 34, l: 46 }) {
    container.innerHTML = "";
    const w = Math.max(container.clientWidth, 200);
    const h = Math.max(container.clientHeight, 120);
    const svg = el("svg", { viewBox: `0 0 ${w} ${h}` }, container);
    const g = el("g", { transform: `translate(${m.l},${m.t})` }, svg);
    return { svg, g, w: w - m.l - m.r, h: h - m.t - m.b, W: w, H: h };
  }

  const lin = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
  const logS = (d0, d1, r0, r1) => (v) => r0 + ((Math.log10(Math.max(v, d0)) - Math.log10(d0)) /
    (Math.log10(d1) - Math.log10(d0))) * (r1 - r0);

  function yAxis(g, y, ticks, w, f = 2, label) {
    for (const t of ticks) {
      el("line", { x1: 0, x2: w, y1: y(t), y2: y(t), stroke: css("--line"), "stroke-width": 1, opacity: .6 }, g);
      el("text", { x: -6, y: y(t) + 4, "text-anchor": "end", fill: css("--muted"), "font-size": 11,
        text: typeof f === "function" ? f(t) : fmt(t, f) }, g);
    }
    if (label) {
      el("text", { x: -38, y: -4, fill: css("--muted"), "font-size": 11, text: label }, g);
    }
  }

  function xLabels(g, labels, x, h, opts = {}) {
    labels.forEach((lab, i) => {
      if (opts.every && i % opts.every) return;
      const t = el("text", { x: x(i), y: h + 14, fill: css("--muted"), "font-size": opts.size || 10,
        "text-anchor": opts.rotate ? "end" : "middle", text: lab,
        transform: opts.rotate ? `rotate(-50 ${x(i)} ${h + 14})` : "" }, g);
      if (opts.mono) t.setAttribute("font-family", "Consolas, monospace");
    });
  }

  const nice = (max) => {
    const step = Math.pow(10, Math.floor(Math.log10(max)));
    const m = max / step;
    return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * step;
  };
  const ticksTo = (max, n = 4) => Array.from({ length: n + 1 }, (_, i) => (max * i) / n);

  function chips(container, options, initial, onChange) {
    container.innerHTML = "";
    const buttons = options.map(([value, label]) => {
      const b = document.createElement("button");
      b.className = "chip";
      b.textContent = label;
      b.setAttribute("aria-pressed", value === initial);
      b.addEventListener("click", (e) => {
        e.stopPropagation();
        buttons.forEach((x) => x.setAttribute("aria-pressed", "false"));
        b.setAttribute("aria-pressed", "true");
        onChange(value);
      });
      container.appendChild(b);
      return b;
    });
  }

  const aircraftColor = (() => {
    const order = D.labels;
    return (icao) => PALETTE[order.indexOf(icao) % PALETTE.length] || css("--dim");
  })();

  // ------------------------------------------------------------- bindings
  function bindAll() {
    for (const node of $$("[data-bind]")) {
      node.textContent = fmt(get(node.dataset.bind), node.dataset.fmt);
    }
  }

  // ============================================================== charts
  const VIZ = {};

  // ---- ADS-B message structure (static schematic from the standard)
  VIZ.adsb = (root) => {
    const fields = [
      ["DF", 5, "Downlink format = 17 (extended squitter)", "#64748b"],
      ["CA", 3, "Transponder capability", "#475569"],
      ["ICAO", 24, "24-bit aircraft address: our label", "#ef4444"],
      ["ME", 56, "Message: position, velocity or identification", "#3b82f6"],
      ["PI", 24, "Parity (CRC)", "#64748b"],
    ];
    const host = $(".chart", root);
    const info = $(".field-info", root);
    const f = frame(host, { t: 10, r: 10, b: 30, l: 10 });
    const x = lin(0, 112, 0, f.w);
    let acc = 0;
    for (const [name, bits, text, color] of fields) {
      const x0 = x(acc), x1 = x(acc + bits);
      const r = el("rect", { x: x0, y: 10, width: x1 - x0 - 2, height: f.h - 20, rx: 6, fill: color,
        opacity: .85, style: "cursor:pointer" }, f.g);
      el("text", { x: (x0 + x1) / 2, y: f.h / 2 + 4, "text-anchor": "middle", fill: "#fff",
        "font-size": 13, "font-weight": 700, text: name, "pointer-events": "none" }, f.g);
      if (x1 - x0 > 60) {
        el("text", { x: (x0 + x1) / 2, y: f.h + 14, "text-anchor": "middle", fill: css("--muted"),
          "font-size": 11, text: `${bits} bits` }, f.g);
      }
      const pick = () => {
        info.innerHTML = `<b>${name}</b> · ${bits} bits — ${text}`;
        $$("rect", f.g).forEach((n) => n.setAttribute("opacity", .35));
        r.setAttribute("opacity", 1);
      };
      r.addEventListener("mouseenter", pick);
      r.addEventListener("click", pick);
      acc += bits;
    }
  };

  // ---- Spoofing: ghost aircraft injection on a schematic radar
  VIZ.spoof = (root) => {
    const host = $(".chart", root);
    const ctrl = $(".controls", root);
    let ghosts = false;
    const draw = () => {
      const f = frame(host, { t: 6, r: 6, b: 6, l: 6 });
      const cx = f.w / 2, cy = f.h / 2, R = Math.min(f.w, f.h) / 2 - 6;
      for (const k of [1, .66, .33]) el("circle", { cx, cy, r: R * k, fill: "none", stroke: css("--line") }, f.g);
      el("line", { x1: cx - R, x2: cx + R, y1: cy, y2: cy, stroke: css("--line") }, f.g);
      el("line", { y1: cy - R, y2: cy + R, x1: cx, x2: cx, stroke: css("--line") }, f.g);
      const real = [[.3, -.4], [-.5, .2], [.55, .35], [-.15, -.65]];
      const fake = [[.1, .15], [-.35, -.3], [.4, -.1], [-.6, .55], [.2, .6]];
      for (const [a, b] of real) {
        el("path", { d: `M${cx + a * R},${cy + b * R - 7} l6,12 l-12,0 z`, fill: css("--cyan") }, f.g);
      }
      if (ghosts) {
        for (const [a, b] of fake) {
          el("path", { d: `M${cx + a * R},${cy + b * R - 7} l6,12 l-12,0 z`, fill: css("--red"),
            opacity: .9 }, f.g);
        }
      }
      el("text", { x: 4, y: f.h - 4, fill: css("--muted"), "font-size": 11,
        text: ghosts ? "cyan = real · red = injected: same format, no signature" : "cyan = real aircraft" }, f.g);
    };
    chips(ctrl, [[false, "Receiver view"], [true, "Inject ghost aircraft"]], false, (v) => { ghosts = v; draw(); });
    draw();
  };

  // ---- RF fingerprint: ideal preamble vs measured mean profiles of two aircraft
  VIZ.rff = (root) => {
    const host = $(".chart", root);
    const f = frame(host, { t: 12, r: 12, b: 34, l: 40 });
    const keys = Object.keys(D.comparison.by_aircraft).slice(0, 2);
    const x = lin(0, 32, 0, f.w), y = lin(0, 1.1, f.h, 0);
    yAxis(f.g, y, [0, .5, 1], f.w, 1);
    const line = (arr) => arr.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join("");
    // ideal pulses from the standard: 0.5 us (2 samples) starting at 0, 1, 3.5 and 4.5 us
    for (const n0 of [0, 4, 14, 18]) {
      el("rect", { x: x(n0), y: y(1), width: x(n0 + 2) - x(n0), height: f.h - y(1), fill: css("--dim"), opacity: .28 }, f.g);
    }
    keys.forEach((k, i) => {
      const p = D.comparison.by_aircraft[k];
      el("path", { d: line(p.mag_mean), fill: "none", stroke: i ? css("--amber") : css("--cyan"), "stroke-width": 2.5 }, f.g);
    });
    xLabels(f.g, Array.from({ length: 9 }, (_, i) => `${i} µs`), (i) => x(i * 4), f.h);
    const legend = $(".legend", root);
    legend.innerHTML = `<span class="dim">▮ ideal pulses (spec, 0.5 µs)</span> &nbsp; <span class="cyan">— ${keys[0]} mean</span>
      &nbsp; <span class="amber">— ${keys[1]} mean</span>`;
  };

  // ---- Burst anatomy with a draggable "features see samples 0..N" window
  VIZ.burst = (root) => {
    const host = $(".chart", root);
    const slider = $("input", root);
    const out = $(".window-out", root);
    const mag = D.feature_example.full_burst_mag;
    const draw = () => {
      const N = Number(slider.value);
      const f = frame(host, { t: 22, r: 12, b: 30, l: 40 });
      const x = lin(0, 479, 0, f.w), y = lin(0, 1.05, f.h, 0);
      el("rect", { x: x(64), y: 0, width: x(160) - x(64), height: f.h, fill: css("--red"), opacity: .14 }, f.g);
      el("text", { x: x(112), y: -6, "text-anchor": "middle", fill: css("--red"), "font-size": 11,
        text: "samples 64–160 · ICAO address bits" }, f.g);
      el("rect", { x: 0, y: 0, width: x(31), height: f.h, fill: css("--cyan"), opacity: .16 }, f.g);
      el("text", { x: 2, y: -6, fill: css("--cyan"), "font-size": 11, text: "preamble" }, f.g);
      const d = mag.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join("");
      el("path", { d, fill: "none", stroke: css("--muted"), "stroke-width": 1.2 }, f.g);
      el("rect", { x: 0, y: 0, width: x(N), height: f.h, fill: "none", stroke: N > 64 ? css("--red") : css("--green"),
        "stroke-width": 2.5, rx: 4 }, f.g);
      xLabels(f.g, ["0", "32", "64", "160", "480"], (i) => x([0, 32, 64, 160, 479][i]), f.h);
      out.innerHTML = N > 64
        ? `<span class="pill red">LEAKS</span> features see samples 0–${N}: the address can enter the model`
        : `<span class="pill green">SAFE</span> features see samples 0–${N}: no address bits`;
    };
    slider.oninput = draw;
    draw();
  };

  // ---- Dataset: bursts / groups per aircraft
  VIZ.dataset = (root) => {
    const host = $(".chart", root);
    const ctrl = $(".controls", root);
    const rows = D.dataset.per_aircraft;
    let metric = "bursts", log = true;
    const draw = () => {
      const f = frame(host, { t: 12, r: 10, b: 62, l: 46 });
      const values = rows.map((r) => r[metric]);
      const max = Math.max(...values);
      const useLog = metric === "bursts" && log;
      const y = useLog ? logS(0.5, nice(max) * 1.2, f.h, 0) : lin(0, nice(max), f.h, 0);
      const ticks = useLog ? [1, 10, 100, 1000].filter((t) => t <= max * 1.5) : ticksTo(nice(max));
      yAxis(f.g, y, ticks, f.w, "int");
      const bw = f.w / rows.length;
      rows.forEach((r, i) => {
        const v = r[metric];
        const b = el("rect", { x: i * bw + 1, y: y(v), width: bw - 2, height: f.h - y(v), rx: 2,
          fill: r.usable ? css("--cyan") : css("--dim") }, f.g);
        b.addEventListener("mousemove", (e) => showTip(e, `<b class="mono">${r.icao}</b><br>${r.bursts} bursts · ${r.groups} groups<br>${r.usable ? "usable (2+ groups)" : "single group: cannot be tested"}`));
        b.addEventListener("mouseleave", hideTip);
      });
      if (metric === "groups") {
        el("line", { x1: 0, x2: f.w, y1: y(1.5), y2: y(1.5), stroke: css("--red"), "stroke-dasharray": "4 4" }, f.g);
      }
      xLabels(f.g, rows.map((r) => r.icao), (i) => i * bw + bw / 2, f.h, { rotate: true, size: 9, mono: true });
    };
    chips(ctrl, [["bursts", "Bursts per aircraft"], ["groups", "Capture groups per aircraft"]], metric, (v) => { metric = v; draw(); });
    const logBtn = document.createElement("button");
    logBtn.className = "chip"; logBtn.textContent = "log scale"; logBtn.setAttribute("aria-pressed", "true");
    logBtn.onclick = (e) => { e.stopPropagation(); log = !log; logBtn.setAttribute("aria-pressed", log); draw(); };
    ctrl.appendChild(logBtn);
    draw();
  };

  // ---- Group split: train/test per address
  VIZ.split = (root) => {
    const host = $(".chart", root);
    const entries = Object.entries(D.split.per_address).sort((a, b) => b[1].train_bursts - a[1].train_bursts);
    const f = frame(host, { t: 12, r: 10, b: 60, l: 46 });
    const max = Math.max(...entries.map(([, v]) => v.train_bursts));
    const y = logS(0.5, nice(max) * 1.2, f.h, 0);
    yAxis(f.g, y, [1, 10, 100], f.w, "int");
    const bw = f.w / entries.length;
    entries.forEach(([icao, v], i) => {
      for (const [key, off, color] of [["train_bursts", 0, css("--cyan")], ["test_bursts", .5, css("--violet")]]) {
        const val = Math.max(v[key], 1);
        const r = el("rect", { x: i * bw + off * (bw - 2) + 1, y: y(val), width: (bw - 2) / 2, height: f.h - y(val), fill: color }, f.g);
        r.addEventListener("mousemove", (e) => showTip(e, `<b class="mono">${icao}</b><br>train ${v.train_bursts} bursts / ${v.train_groups} groups<br>test ${v.test_bursts} bursts / ${v.test_groups} groups`));
        r.addEventListener("mouseleave", hideTip);
      }
    });
    xLabels(f.g, entries.map(([k]) => k), (i) => i * bw + bw / 2, f.h, { rotate: true, size: 9, mono: true });
  };

  // ---- Feature engineering: live equations for one real burst
  VIZ.fe = (root) => {
    const E = D.feature_example;
    const slider = $("input", root);
    const [cIQ, cMag, cPh] = $$(".chart", root);
    const peak = Math.max(...E.mag);
    const draw = () => {
      const n = Number(slider.value);
      // constellation
      let f = frame(cIQ, { t: 10, r: 10, b: 26, l: 34 });
      const lim = Math.max(...E.i.map(Math.abs), ...E.q.map(Math.abs)) * 1.1;
      const sx = lin(-lim, lim, 0, f.w), sy = lin(-lim, lim, f.h, 0);
      el("line", { x1: sx(-lim), x2: sx(lim), y1: sy(0), y2: sy(0), stroke: css("--line") }, f.g);
      el("line", { y1: sy(-lim), y2: sy(lim), x1: sx(0), x2: sx(0), stroke: css("--line") }, f.g);
      E.i.forEach((iv, k) => el("circle", { cx: sx(iv), cy: sy(E.q[k]), r: k === n ? 6 : 3,
        fill: k === n ? css("--amber") : css("--dim") }, f.g));
      el("line", { x1: sx(0), y1: sy(0), x2: sx(E.i[n]), y2: sy(E.q[n]), stroke: css("--amber"), "stroke-width": 2 }, f.g);
      el("text", { x: f.w - 2, y: f.h + 18, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: "I (in-phase)" }, f.g);
      el("text", { x: 2, y: -1, fill: css("--muted"), "font-size": 11, text: "Q" }, f.g);
      // magnitude
      f = frame(cMag, { t: 10, r: 8, b: 26, l: 30 });
      let x = lin(0, 32, 0, f.w), y = lin(0, 1.05, f.h, 0);
      yAxis(f.g, y, [0, .5, 1], f.w, 1);
      E.mag_norm.forEach((v, k) => el("rect", { x: x(k) + 1, y: y(v), width: f.w / 32 - 2, height: f.h - y(v),
        fill: k === n ? css("--amber") : css("--cyan") }, f.g));
      el("text", { x: f.w, y: f.h + 18, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: "m[n], n = 0…31" }, f.g);
      // phase
      f = frame(cPh, { t: 10, r: 8, b: 26, l: 30 });
      x = lin(0, 31, 0, f.w); y = lin(-Math.PI, Math.PI, f.h, 0);
      yAxis(f.g, y, [-Math.PI, 0, Math.PI], f.w, (t) => (t ? (t > 0 ? "+π" : "−π") : "0"));
      E.dphase.forEach((v, k) => {
        const top = Math.min(y(v), y(0));
        el("rect", { x: x(k) + 1, y: top, width: f.w / 31 - 2, height: Math.abs(y(v) - y(0)),
          fill: k === Math.min(n, 30) ? css("--amber") : css("--violet") }, f.g);
      });
      el("text", { x: f.w, y: f.h + 18, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: "Δφ[n], n = 0…30" }, f.g);
      // equations
      $(".eq-m", root).innerHTML = `<i>m</i>[${n}] = |<i>x</i>[${n}]| / max<sub>k</sub>|<i>x</i>[k]| = ${E.mag[n].toFixed(4)} / ${peak.toFixed(4)} = <b class="amber">${E.mag_norm[n].toFixed(3)}</b>`;
      const k = Math.min(n, 30);
      $(".eq-p", root).innerHTML = `Δ<i>φ</i>[${k}] = <i>φ</i>[${k + 1}] − <i>φ</i>[${k}] = ${E.phase_unwrapped[k + 1].toFixed(3)} − ${E.phase_unwrapped[k].toFixed(3)} = <b class="amber">${E.dphase[k].toFixed(3)} rad</b>`;
      $(".n-out", root).textContent = `n = ${n} · t = ${(n / 4).toFixed(2)} µs`;
    };
    slider.oninput = draw;
    draw();
  };

  // ---- EDA: same aircraft vs different aircraft
  VIZ.eda = (root) => {
    const host = $(".chart.profiles", root);
    const hist = $(".chart.dist", root);
    const ctrl = $(".controls", root);
    let mode = "aircraft", feat = "mag";
    const draw = () => {
      const src = mode === "aircraft" ? D.comparison.by_aircraft : D.comparison.by_group_same_aircraft;
      const keys = Object.keys(src);
      const f = frame(host, { t: 12, r: 12, b: 30, l: 42 });
      const len = feat === "mag" ? 32 : 31;
      const lo = feat === "mag" ? 0 : -Math.PI, hi = feat === "mag" ? 1.1 : Math.PI;
      const x = lin(0, len - 1, 0, f.w), y = lin(lo, hi, f.h, 0);
      yAxis(f.g, y, feat === "mag" ? [0, .5, 1] : [-Math.PI, 0, Math.PI], f.w,
        feat === "mag" ? 1 : (t) => (t ? (t > 0 ? "+π" : "−π") : "0"));
      const legend = [];
      keys.forEach((k, i) => {
        const p = src[k];
        const mean = p[feat + "_mean"], sd = p[feat + "_std"];
        const color = PALETTE[i];
        const band = mean.map((v, j) => `${j ? "L" : "M"}${x(j)},${y(Math.min(hi, v + sd[j]))}`).join("") +
          mean.slice().reverse().map((v, j) => `L${x(len - 1 - j)},${y(Math.max(lo, v - sd[len - 1 - j]))}`).join("") + "Z";
        el("path", { d: band, fill: color, opacity: .12 }, f.g);
        el("path", { d: mean.map((v, j) => `${j ? "L" : "M"}${x(j)},${y(v)}`).join(""), fill: "none", stroke: color, "stroke-width": 2.2 }, f.g);
        legend.push(`<span style="color:${color}">■ ${mode === "aircraft" ? k : "group " + k} (n=${p.n})</span>`);
      });
      xLabels(f.g, Array.from({ length: 9 }, (_, i) => `${i} µs`), (i) => x(Math.min(i * 4, len - 1)), f.h);
      $(".legend", root).innerHTML = (mode === "aircraft" ? "Different aircraft: " : `Same aircraft ${D.comparison.focus_aircraft}, different capture groups: `) + legend.join(" &nbsp; ");
    };
    const drawHist = () => {
      const H = D.distances;
      const f = frame(hist, { t: 10, r: 10, b: 44, l: 40 });
      const kinds = [["same_aircraft_same_group", "same aircraft, same group", css("--green")],
        ["same_aircraft_other_group", "same aircraft, other group", css("--amber")],
        ["other_aircraft", "different aircraft", css("--red")]];
      const dens = kinds.map(([k]) => { const c = H.hist[k].counts; const s = c.reduce((a, b) => a + b, 0) || 1; return c.map((v) => v / s); });
      const max = Math.max(...dens.flat());
      const x = lin(H.edges[0], H.edges[H.edges.length - 1], 0, f.w), y = lin(0, max * 1.1, f.h, 0);
      kinds.forEach(([k, label, color], i) => {
        const d = dens[i].map((v, j) => `${j ? "L" : "M"}${x((H.edges[j] + H.edges[j + 1]) / 2)},${y(v)}`).join("");
        el("path", { d, fill: "none", stroke: color, "stroke-width": 2.2 }, f.g);
        const med = H.hist[k].median;
        el("line", { x1: x(med), x2: x(med), y1: 0, y2: f.h, stroke: color, "stroke-dasharray": "3 3", opacity: .8 }, f.g);
        el("text", { x: f.w, y: 12 + i * 14, "text-anchor": "end", fill: color, "font-size": 11, text: `${label} · median ${med.toFixed(2)}` }, f.g);
      });
      el("text", { x: f.w, y: f.h + 34, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: "standardised distance between two bursts (63 features)" }, f.g);
      xLabels(f.g, [0, 5, 10, 15, 20].filter((t) => t <= H.edges[H.edges.length - 1]).map(String), (i) => x(i * 5), f.h);
    };
    chips(ctrl, [["aircraft", "Different aircraft"], ["group", "Same aircraft, other captures"]], mode, (v) => { mode = v; draw(); });
    const sep = document.createElement("span"); sep.className = "dim"; sep.textContent = "·"; ctrl.appendChild(sep);
    const sub = document.createElement("span"); ctrl.appendChild(sub);
    chips(sub, [["mag", "magnitude"], ["phase", "phase increments"]], feat, (v) => { feat = v; draw(); });
    draw(); drawHist();
  };

  // ---- PCA
  VIZ.pca = (root) => {
    const host = $(".chart.scatter", root);
    const ctrl = $(".controls", root);
    const P = D.pca;
    let colorBy = "aircraft", isolate = null;
    const groups = Array.from(new Set(P.group)).sort((a, b) => a - b);
    const draw = () => {
      const f = frame(host, { t: 10, r: 10, b: 30, l: 40 });
      const xs = P.points.map((p) => p[0]), ys = P.points.map((p) => p[1]);
      const q = (arr, k) => arr.slice().sort((a, b) => a - b)[Math.floor(arr.length * k)];
      const x = lin(q(xs, .005), q(xs, .995), 0, f.w), y = lin(q(ys, .005), q(ys, .995), f.h, 0);
      const colorOf = (i) => colorBy === "aircraft" ? aircraftColor(P.aircraft[i])
        : colorBy === "group" ? PALETTE[groups.indexOf(P.group[i]) % PALETTE.length]
          : (P.split[i] === "train" ? css("--cyan") : css("--violet"));
      P.points.forEach((p, i) => {
        const key = colorBy === "aircraft" ? P.aircraft[i] : colorBy === "group" ? P.group[i] : P.split[i];
        const dim = isolate != null && key !== isolate;
        const px = x(p[0]), py = y(p[1]);
        if (px < -5 || px > f.w + 5 || py < -5 || py > f.h + 5) return;
        const c = el("circle", { cx: px, cy: py, r: dim ? 2 : 3.2, fill: colorOf(i), opacity: dim ? .08 : .75 }, f.g);
        c.addEventListener("mousemove", (e) => showTip(e, `<b class="mono">${P.aircraft[i]}</b> · group ${P.group[i]} · ${P.split[i]}`));
        c.addEventListener("mouseleave", hideTip);
      });
      el("text", { x: f.w, y: f.h + 22, "text-anchor": "end", fill: css("--muted"), "font-size": 11,
        text: `PC1 (${(P.explained[0] * 100).toFixed(1)} % variance)` }, f.g);
      el("text", { x: 2, y: -1, fill: css("--muted"), "font-size": 11, text: `PC2 (${(P.explained[1] * 100).toFixed(1)} %)` }, f.g);
      const legend = $(".legend", root);
      legend.innerHTML = "";
      const keys = colorBy === "aircraft" ? D.labels : colorBy === "group" ? groups : ["train", "test"];
      keys.forEach((k, i) => {
        const s = document.createElement("button");
        s.className = "chip";
        s.style.borderColor = colorBy === "aircraft" ? aircraftColor(k) : colorBy === "group" ? PALETTE[i % PALETTE.length] : (k === "train" ? css("--cyan") : css("--violet"));
        s.textContent = colorBy === "group" ? `g${k}` : k;
        s.setAttribute("aria-pressed", isolate === k);
        s.onclick = (e) => { e.stopPropagation(); isolate = isolate === k ? null : k; draw(); };
        legend.appendChild(s);
      });
    };
    chips(ctrl, [["aircraft", "Colour by aircraft"], ["group", "Colour by capture group"], ["split", "Colour by split"]], colorBy,
      (v) => { colorBy = v; isolate = null; draw(); });
    draw();
    // nearest-neighbour audit
    const A = D.neighbour_audit;
    const bar = $(".chart.nn", root);
    const f = frame(bar, { t: 6, r: 8, b: 22, l: 8 });
    const parts = [["same_aircraft_same_group", "same aircraft, same capture", css("--green")],
      ["other_aircraft_same_group", "other aircraft, same capture", css("--amber")],
      ["same_aircraft_other_group", "same aircraft, other capture", css("--cyan")],
      ["other_aircraft_other_group", "other aircraft, other capture", css("--dim")]];
    let acc = 0;
    for (const [k, label, color] of parts) {
      const w = A[k] * f.w;
      const r = el("rect", { x: acc, y: 0, width: Math.max(w - 1, 0), height: f.h, fill: color, rx: 3 }, f.g);
      if (w > 34) el("text", { x: acc + w / 2, y: f.h / 2 + 4, "text-anchor": "middle", fill: "#0b1120", "font-size": 11, "font-weight": 700, text: fmt(A[k], "pct0") }, f.g);
      r.addEventListener("mousemove", (e) => showTip(e, `${label}: <b>${fmt(A[k], "pct")}</b>`));
      r.addEventListener("mouseleave", hideTip);
      acc += w;
    }
    el("text", { x: 0, y: f.h + 16, fill: css("--muted"), "font-size": 11,
      text: `nearest neighbour in the same capture group: ${fmt(A.same_group, "pct")} (random pair: ${fmt(A.chance_same_group, "pct")})` }, f.g);
  };

  // ---- Pipeline: clickable steps
  VIZ.pipeline = (root) => {
    const steps = $$(".step", root);
    const out = $(".step-out", root);
    const pick = (s) => { steps.forEach((x) => x.classList.remove("on")); s.classList.add("on"); out.innerHTML = s.dataset.detail; };
    steps.forEach((s) => { s.onclick = (e) => { e.stopPropagation(); pick(s); }; s.onmouseenter = () => pick(s); });
    pick(steps[0]);
  };

  // ---- Model selection
  VIZ.selection = (root) => {
    const S = D.selection;
    const c1 = $(".chart.k", root), c2 = $(".chart.svm", root);
    let f = frame(c1, { t: 12, r: 12, b: 30, l: 46 });
    const max = Math.max(...S.knn_curve) * 1.25;
    const x = lin(1, 25, 0, f.w), y = lin(0, max, f.h, 0);
    yAxis(f.g, y, ticksTo(max, 4), f.w, 3);
    el("path", { d: S.knn_curve.map((v, i) => `${i ? "L" : "M"}${x(i + 1)},${y(v)}`).join(""), fill: "none", stroke: css("--cyan"), "stroke-width": 2.4 }, f.g);
    S.knn_curve.forEach((v, i) => {
      const c = el("circle", { cx: x(i + 1), cy: y(v), r: i + 1 === S.best_k ? 7 : 3.5, fill: i + 1 === S.best_k ? css("--amber") : css("--cyan") }, f.g);
      c.addEventListener("mousemove", (e) => showTip(e, `k = ${i + 1}<br>grouped-CV macro F1 = <b>${v.toFixed(3)}</b>`));
      c.addEventListener("mouseleave", hideTip);
    });
    xLabels(f.g, ["1", "5", "10", "15", "20", "25"], (i) => x([1, 5, 10, 15, 20, 25][i]), f.h);
    el("text", { x: f.w, y: f.h + 26, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: "k (neighbours)" }, f.g);

    f = frame(c2, { t: 12, r: 12, b: 34, l: 58 });
    const Cs = [0.1, 1, 10, 100], gammas = ["scale", "0.01", "0.1"];
    const cells = S.svm_grid;
    const vmax = Math.max(...cells.map((c) => c.f1));
    const cw = f.w / Cs.length, ch = f.h / gammas.length;
    for (const c of cells) {
      const i = Cs.indexOf(Number(c.C)), j = gammas.indexOf(String(c.gamma));
      const best = Number(c.C) === Number(S.svm_best.C) && String(c.gamma) === String(S.svm_best.gamma);
      const t = c.f1 / vmax;
      const r = el("rect", { x: i * cw + 2, y: j * ch + 2, width: cw - 4, height: ch - 4, rx: 6,
        fill: `rgba(139,92,246,${.12 + .85 * t})`, stroke: best ? css("--amber") : "none", "stroke-width": 3 }, f.g);
      el("text", { x: i * cw + cw / 2, y: j * ch + ch / 2 + 5, "text-anchor": "middle", fill: "#fff", "font-size": 14, "font-weight": best ? 800 : 500, text: c.f1.toFixed(3) }, f.g);
      r.addEventListener("mousemove", (e) => showTip(e, `C = ${c.C}, gamma = ${c.gamma}<br>grouped-CV macro F1 = <b>${c.f1.toFixed(3)}</b>`));
      r.addEventListener("mouseleave", hideTip);
    }
    Cs.forEach((c, i) => el("text", { x: i * cw + cw / 2, y: f.h + 16, "text-anchor": "middle", fill: css("--muted"), "font-size": 11, text: `C=${c}` }, f.g));
    gammas.forEach((g, j) => el("text", { x: -6, y: j * ch + ch / 2 + 4, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: `γ=${g}` }, f.g));
  };

  // ---- Evaluation: confusion matrix + per-class metrics
  VIZ.evaluation = (root) => {
    const host = $(".chart.cm", root);
    const ctrl = $(".controls", root);
    const table = $("table", root);
    const labels = D.labels;
    let model = "svm", norm = false, sortKey = "support";
    const perClass = (cm) => labels.map((lab, i) => {
      const tp = cm[i][i];
      const row = cm[i].reduce((a, b) => a + b, 0);
      const col = cm.reduce((a, r) => a + r[i], 0);
      const p = col ? tp / col : 0, r = row ? tp / row : 0;
      return { label: lab, precision: p, recall: r, f1: p + r ? (2 * p * r) / (p + r) : 0, support: row };
    });
    const draw = () => {
      const cm = D.confusion[model];
      const f = frame(host, { t: 8, r: 8, b: 58, l: 60 });
      const n = labels.length, s = Math.min(f.w, f.h) / n;
      cm.forEach((row, i) => {
        const tot = row.reduce((a, b) => a + b, 0) || 1;
        const rmax = Math.max(...cm.flat());
        row.forEach((v, j) => {
          const t = norm ? v / tot : v / rmax;
          const r = el("rect", { x: j * s, y: i * s, width: s - 1, height: s - 1,
            fill: i === j ? `rgba(16,185,129,${.08 + .9 * t})` : `rgba(239,68,68,${v ? .1 + .85 * t : .03})` }, f.g);
          if (v && s > 14) el("text", { x: j * s + s / 2, y: i * s + s / 2 + 3, "text-anchor": "middle", "font-size": 9, fill: "#fff", "pointer-events": "none", text: norm ? Math.round(v / tot * 100) : v }, f.g);
          r.addEventListener("mousemove", (e) => showTip(e, `recorded <b class="mono">${labels[i]}</b><br>predicted <b class="mono">${labels[j]}</b><br>${v} bursts (${(v / tot * 100).toFixed(0)} % of row)`));
          r.addEventListener("mouseleave", hideTip);
        });
      });
      labels.forEach((lab, i) => {
        el("text", { x: -4, y: i * s + s / 2 + 3, "text-anchor": "end", "font-size": 8, fill: css("--muted"), "font-family": "Consolas, monospace", text: lab }, f.g);
        el("text", { x: i * s + s / 2, y: n * s + 6, "text-anchor": "end", "font-size": 8, fill: css("--muted"), "font-family": "Consolas, monospace", transform: `rotate(-60 ${i * s + s / 2} ${n * s + 6})`, text: lab }, f.g);
      });
      const T = D.test[model];
      $(".m-acc", root).textContent = fmt(T.accuracy);
      $(".m-bal", root).textContent = fmt(T.balanced_accuracy);
      $(".m-f1", root).textContent = fmt(T.macro_f1);
      const rows = perClass(cm).sort((a, b) => (sortKey === "label" ? a.label.localeCompare(b.label) : b[sortKey] - a[sortKey]));
      table.innerHTML = `<thead><tr>${["label", "precision", "recall", "f1", "support"].map((k) => `<th data-k="${k}">${k}${k === sortKey ? " ▾" : ""}</th>`).join("")}</tr></thead>` +
        "<tbody>" + rows.map((r) => `<tr><td class="mono">${r.label}</td><td>${r.precision.toFixed(2)}</td><td>${r.recall.toFixed(2)}</td><td>${r.f1.toFixed(2)}</td><td>${r.support}</td></tr>`).join("") + "</tbody>";
      $$("th", table).forEach((th) => { th.onclick = (e) => { e.stopPropagation(); sortKey = th.dataset.k; draw(); }; });
    };
    chips(ctrl, [["baseline", "Majority baseline"], ["knn", `k-NN k=${D.selection.best_k}`], ["svm", `SVM C=${D.selection.svm_best.C}`]], model, (v) => { model = v; draw(); });
    const nb = document.createElement("button");
    nb.className = "chip"; nb.textContent = "row %"; nb.setAttribute("aria-pressed", "false");
    nb.onclick = (e) => { e.stopPropagation(); norm = !norm; nb.setAttribute("aria-pressed", norm); draw(); };
    ctrl.appendChild(nb);
    draw();
  };

  // ---- Permutation importance
  VIZ.importance = (root) => {
    const host = $(".chart", root);
    const ctrl = $(".controls", root);
    const I = D.importance.features;
    let order = "position";
    const draw = () => {
      const rows = order === "position" ? I : I.slice().sort((a, b) => b.mean - a.mean);
      const f = frame(host, { t: 12, r: 10, b: 44, l: 52 });
      const hi = Math.max(...I.map((r) => r.mean + r.std)), lo = Math.min(0, ...I.map((r) => r.mean - r.std));
      const y = lin(lo, hi * 1.1, f.h, 0);
      yAxis(f.g, y, [lo, 0, hi / 2, hi].filter((v, i, a) => a.indexOf(v) === i), f.w, 3);
      const bw = f.w / rows.length;
      rows.forEach((r, i) => {
        const isMag = r.feature.startsWith("m");
        const color = isMag ? css("--cyan") : css("--violet");
        const top = Math.min(y(r.mean), y(0));
        const b = el("rect", { x: i * bw + 1, y: top, width: bw - 2, height: Math.max(Math.abs(y(r.mean) - y(0)), 1), fill: color, opacity: r.mean - 2 * r.std > 0 ? 1 : .45 }, f.g);
        el("line", { x1: i * bw + bw / 2, x2: i * bw + bw / 2, y1: y(r.mean - r.std), y2: y(r.mean + r.std), stroke: css("--muted"), "stroke-width": 1 }, f.g);
        const idx = Number(r.feature.replace(/\D/g, ""));
        b.addEventListener("mousemove", (e) => showTip(e, `<b>${isMag ? `m[${idx}]` : `Δφ[${idx}]`}</b> · t = ${(idx / 4).toFixed(2)} µs<br>drop in balanced accuracy: <b>${r.mean.toFixed(4)}</b> ± ${r.std.toFixed(4)}`));
        b.addEventListener("mouseleave", hideTip);
      });
      el("line", { x1: 0, x2: f.w, y1: y(0), y2: y(0), stroke: css("--text"), opacity: .5 }, f.g);
      if (order === "position") {
        el("text", { x: bw * 16, y: f.h + 18, "text-anchor": "middle", fill: css("--cyan"), "font-size": 12, text: "32 magnitudes m[n]" }, f.g);
        el("text", { x: bw * 47.5, y: f.h + 18, "text-anchor": "middle", fill: css("--violet"), "font-size": 12, text: "31 phase increments Δφ[n]" }, f.g);
      } else {
        el("text", { x: f.w / 2, y: f.h + 18, "text-anchor": "middle", fill: css("--muted"), "font-size": 12, text: "features sorted by importance" }, f.g);
      }
    };
    chips(ctrl, [["position", "Order by position"], ["rank", "Order by importance"]], order, (v) => { order = v; draw(); });
    draw();
  };

  // ---- Ablation
  VIZ.ablation = (root) => {
    const host = $(".chart", root);
    const ctrl = $(".controls", root);
    let metric = "macro_f1", leaky = false;
    const draw = () => {
      const rows = D.ablation.filter((r) => leaky || !r.leaky);
      const base = D.test.baseline[metric];
      const f = frame(host, { t: 8, r: 60, b: 26, l: 210 });
      const max = Math.max(base, ...rows.map((r) => r[metric]));
      const x = lin(0, Math.min(1, nice(max * 1.05)), 0, f.w);
      const bh = f.h / rows.length;
      rows.forEach((r, i) => {
        const color = r.leaky ? css("--red") : r.features === "preamble_mag,preamble_phase" ? css("--amber") : css("--cyan");
        const b = el("rect", { x: 0, y: i * bh + 3, width: Math.max(x(r[metric]), 1), height: bh - 6, rx: 4, fill: color }, f.g);
        el("text", { x: -8, y: i * bh + bh / 2 + 4, "text-anchor": "end", fill: r.leaky ? css("--red") : css("--text"), "font-size": 12, text: `${r.label} (${r.dims})` }, f.g);
        el("text", { x: x(r[metric]) + 6, y: i * bh + bh / 2 + 4, fill: css("--text"), "font-size": 12, "font-weight": 700, text: r[metric].toFixed(3) }, f.g);
        b.addEventListener("mousemove", (e) => showTip(e, `<b>${r.label}</b> · ${r.dims} features<br>SVM C=${r.C}, γ=${r.gamma} (grouped-CV F1 ${r.cv_f1.toFixed(3)})<br>accuracy ${r.accuracy.toFixed(3)} · balanced ${r.balanced_accuracy.toFixed(3)} · macro F1 ${r.macro_f1.toFixed(3)}`));
        b.addEventListener("mouseleave", hideTip);
      });
      el("line", { x1: x(base), x2: x(base), y1: -4, y2: f.h, stroke: css("--text"), "stroke-dasharray": "5 4" }, f.g);
      el("text", { x: x(base) + 4, y: f.h + 18, fill: css("--muted"), "font-size": 11, text: `majority baseline ${base.toFixed(3)}` }, f.g);
    };
    chips(ctrl, [["macro_f1", "Macro F1"], ["balanced_accuracy", "Balanced accuracy"], ["accuracy", "Accuracy"]], metric, (v) => { metric = v; draw(); });
    const lb = document.createElement("button");
    lb.className = "chip"; lb.textContent = "show leaky full-burst sets"; lb.setAttribute("aria-pressed", "false");
    lb.onclick = (e) => { e.stopPropagation(); leaky = !leaky; lb.setAttribute("aria-pressed", leaky); draw(); };
    ctrl.appendChild(lb);
    draw();
  };

  // ---- Leakage: honest vs leaky on the same split
  VIZ.leakage = (root) => {
    const host = $(".chart", root);
    const ctrl = $(".controls", root);
    const honest = D.ablation.find((r) => r.features === "preamble_mag,preamble_phase");
    const leak = D.ablation.find((r) => r.features === "magnitude");
    const app = D.app_vs_notebook.raw_C10_app;
    let view = "notebook";
    const draw = () => {
      const f = frame(host, { t: 24, r: 10, b: 30, l: 46 });
      const rows = view === "notebook"
        ? [["baseline", D.test.baseline.accuracy, D.test.baseline.macro_f1, css("--dim")],
          ["preamble only", honest.accuracy, honest.macro_f1, css("--green")],
          ["full burst", leak.accuracy, leak.macro_f1, css("--red")]]
        : [["preamble only", app.accuracy, app.macro_f1, css("--green")],
          ["full burst", D.app_vs_notebook.raw_C10_full_burst_leaky.accuracy,
            D.app_vs_notebook.raw_C10_full_burst_leaky.macro_f1, css("--red")]];
      const y = lin(0, 1, f.h, 0);
      yAxis(f.g, y, [0, .25, .5, .75, 1], f.w, 2);
      const gw = f.w / rows.length;
      rows.forEach(([name, acc, f1, color], i) => {
        for (const [v, off, label] of [[acc, .12, "accuracy"], [f1, .52, "macro F1"]]) {
          el("rect", { x: i * gw + off * gw, y: y(v), width: gw * .36, height: f.h - y(v), rx: 4, fill: color, opacity: label === "accuracy" ? 1 : .55 }, f.g);
          el("text", { x: i * gw + off * gw + gw * .18, y: y(v) - 6, "text-anchor": "middle", fill: css("--text"), "font-size": 14, "font-weight": 700, text: v.toFixed(3) }, f.g);
          el("text", { x: i * gw + off * gw + gw * .18, y: f.h + 14, "text-anchor": "middle", fill: css("--muted"), "font-size": 10, text: label }, f.g);
        }
        el("text", { x: i * gw + gw / 2, y: -8, "text-anchor": "middle", fill: color, "font-size": 13, "font-weight": 700, text: name }, f.g);
      });
    };
    chips(ctrl, [["notebook", "Notebook split (cleaned, CV-tuned SVM)"], ["app", "Streamlit split (C = 10)"]], view, (v) => { view = v; draw(); });
    draw();
  };

  // ---- Statistics: paired bootstrap forest + permutation
  VIZ.stats = (root) => {
    const host = $(".chart", root);
    const S = D.statistics.paired_bootstrap;
    const rows = [];
    for (const m of ["knn", "svm"]) for (const k of ["accuracy", "balanced_accuracy", "macro_f1"]) rows.push([m, k, S[m][k]]);
    const f = frame(host, { t: 10, r: 70, b: 30, l: 200 });
    const lo = Math.min(...rows.map((r) => r[2].ci_low)), hi = Math.max(...rows.map((r) => r[2].ci_high));
    const pad = (hi - lo) * .08;
    const x = lin(lo - pad, hi + pad, 0, f.w);
    const bh = f.h / rows.length;
    el("line", { x1: x(0), x2: x(0), y1: -4, y2: f.h, stroke: css("--text"), "stroke-dasharray": "5 4" }, f.g);
    el("text", { x: x(0), y: f.h + 18, "text-anchor": "middle", fill: css("--muted"), "font-size": 11, text: "0 = no better than baseline" }, f.g);
    rows.forEach(([m, k, s], i) => {
      const yc = i * bh + bh / 2;
      const sig = s.ci_low > 0;
      const color = sig ? css("--green") : m === "svm" ? css("--violet") : css("--cyan");
      el("line", { x1: x(s.ci_low), x2: x(s.ci_high), y1: yc, y2: yc, stroke: color, "stroke-width": 3 }, f.g);
      const c = el("circle", { cx: x(s.mean_diff), cy: yc, r: 6, fill: color }, f.g);
      el("text", { x: -8, y: yc + 4, "text-anchor": "end", fill: css("--text"), "font-size": 12, text: `${m === "svm" ? "SVM" : "k-NN"} − baseline · ${k.replace("_", " ")}` }, f.g);
      el("text", { x: f.w + 6, y: yc + 4, fill: css("--muted"), "font-size": 11, text: `p = ${s.p_one_sided.toFixed(2)}` }, f.g);
      c.addEventListener("mousemove", (e) => showTip(e, `mean difference ${fmt(s.mean_diff, "signed")}<br>95 % CI [${fmt(s.ci_low, "signed")}, ${fmt(s.ci_high, "signed")}]<br>share of resamples where model ≤ baseline: ${s.p_one_sided.toFixed(3)}`));
      c.addEventListener("mouseleave", hideTip);
    });
  };

  // ---- Notebook vs Streamlit 2 x 2
  VIZ.appnb = (root) => {
    $$(".cell", root).forEach((c) => {
      const v = D.app_vs_notebook[c.dataset.key];
      $(".acc", c).textContent = v.accuracy.toFixed(3);
      $(".f1", c).textContent = v.macro_f1.toFixed(3);
      $(".n", c).textContent = `${v.train} train / ${v.test} test · ${v.classes} classes`;
    });
  };

  // ---- SNR terciles
  VIZ.snr = (root) => {
    const host = $(".chart", root);
    const T = D.snr_terciles;
    const f = frame(host, { t: 16, r: 10, b: 36, l: 44 });
    const y = lin(0, 1, f.h, 0);
    yAxis(f.g, y, [0, .25, .5, .75, 1], f.w, 2);
    const gw = f.w / T.length;
    T.forEach((t, i) => {
      for (const [v, off, color] of [[t.baseline_accuracy, .14, css("--dim")], [t.svm_accuracy, .5, css("--violet")]]) {
        el("rect", { x: i * gw + off * gw, y: y(v), width: gw * .34, height: f.h - y(v), rx: 4, fill: color }, f.g);
        el("text", { x: i * gw + off * gw + gw * .17, y: y(v) - 5, "text-anchor": "middle", fill: css("--text"), "font-size": 12, "font-weight": 700, text: v.toFixed(2) }, f.g);
      }
      el("text", { x: i * gw + gw / 2, y: f.h + 16, "text-anchor": "middle", fill: css("--muted"), "font-size": 11, text: `${t.range_db[0]}–${t.range_db[1]} dB (n=${t.n})` }, f.g);
    });
    el("text", { x: f.w, y: -4, "text-anchor": "end", fill: css("--muted"), "font-size": 11, text: "grey = baseline · violet = SVM accuracy" }, f.g);
  };

  // ---- Audience vote (stored locally, recalled at the conclusion)
  VIZ.vote = (root) => {
    const key = "luminai-vote";
    const state = JSON.parse(localStorage.getItem(key) || '{"above":0,"at":0,"below":0}');
    const out = $(".vote-out", root);
    const paint = () => {
      const total = state.above + state.at + state.below;
      out.textContent = total ? `audience: ${state.above} above · ${state.at} at · ${state.below} below the baseline` : "tap a button for each hand raised";
    };
    $$(".vote button", root).forEach((b) => {
      b.onclick = (e) => { e.stopPropagation(); state[b.dataset.v] += 1; localStorage.setItem(key, JSON.stringify(state)); paint(); };
    });
    const reset = $(".vote-reset", root);
    if (reset) reset.onclick = (e) => { e.stopPropagation(); for (const k in state) state[k] = 0; localStorage.setItem(key, JSON.stringify(state)); paint(); };
    paint();
  };

  VIZ.recall = (root) => {
    const state = JSON.parse(localStorage.getItem("luminai-vote") || '{"above":0,"at":0,"below":0}');
    const total = state.above + state.at + state.below;
    $(".recall-out", root).innerHTML = total
      ? `You predicted: <b>${state.above}</b> above · <b>${state.at}</b> at · <b>${state.below}</b> below the baseline. The data say: <b class="green">at the baseline</b>.`
      : `The data say: <b class="green">at the baseline</b>.`;
  };

  // ====================================================== navigation
  const slides = $$(".slide");
  let current = 0;
  const channel = "BroadcastChannel" in window ? new BroadcastChannel("luminai-deck") : null;
  const isPresenter = new URLSearchParams(location.search).has("presenter");
  const start = { t: null };
  const budget = slides.map((s) => Number(s.dataset.time || 45));
  const totalBudget = budget.reduce((a, b) => a + b, 0);

  function decorate() {
    slides.forEach((s, i) => {
      const p = PRESENTERS[s.dataset.presenter];
      s.style.setProperty("--accent", p.color);
      const k = $(".kicker", s);
      if (k && !$(".who", k)) {
        const who = document.createElement("span");
        who.className = "who";
        who.textContent = p.name.split(" · ")[1];
        k.appendChild(who);
      }
      const bar = document.createElement("div");
      bar.style.background = p.color;
      bar.title = `${i + 1}. ${$("h1,h2", s)?.textContent || ""}`;
      bar.onclick = () => go(i);
      $("#chapters").appendChild(bar);
      const th = document.createElement("div");
      th.className = "thumb";
      th.style.setProperty("--c", p.color);
      th.innerHTML = `<span class="tiny dim">${i + 1} · ${p.name}</span><b>${$("h1,h2", s)?.textContent || ""}</b>`;
      th.onclick = () => { go(i); $("#overview").classList.remove("on"); };
      $("#overview").appendChild(th);
    });
  }

  const rendered = new Set();
  function render(i) {
    const s = slides[i];
    const viz = s.dataset.viz;
    if (viz && VIZ[viz]) {
      try { VIZ[viz](s); } catch (err) { console.error(viz, err); }
    }
    $$(".fragment", s).forEach((fr) => fr.classList.remove("shown"));
    rendered.add(i);
  }

  function go(i, fromRemote = false) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    if (start.t == null && i > 0 && !fromRemote) start.t = Date.now();
    slides[current].classList.remove("active");
    current = i;
    slides[i].classList.add("active");
    requestAnimationFrame(() => render(i));
    $$("#chapters div").forEach((b, j) => { b.classList.toggle("done", j < i); b.classList.toggle("now", j === i); });
    const p = PRESENTERS[slides[i].dataset.presenter];
    $("#who-now").textContent = p.name;
    $("#who-now").style.color = p.color;
    $("#slide-no").textContent = `${i + 1} / ${slides.length}`;
    history.replaceState(null, "", `#${i + 1}`);
    if (channel && !fromRemote) channel.postMessage({ type: "go", i, t: start.t });
    if (isPresenter) paintPresenter();
  }

  function step(dir) {
    const frags = $$(".fragment", slides[current]);
    if (dir > 0) {
      const next = frags.find((f) => !f.classList.contains("shown"));
      if (next) { next.classList.add("shown"); return; }
      go(current + 1);
    } else {
      const shown = frags.filter((f) => f.classList.contains("shown"));
      if (shown.length) { shown[shown.length - 1].classList.remove("shown"); return; }
      go(current - 1);
    }
  }

  const mmss = (s) => `${s < 0 ? "−" : ""}${Math.floor(Math.abs(s) / 60)}:${String(Math.floor(Math.abs(s) % 60)).padStart(2, "0")}`;
  function tick() {
    const elapsed = start.t ? (Date.now() - start.t) / 1000 : 0;
    const planned = budget.slice(0, current).reduce((a, b) => a + b, 0);
    const delta = elapsed - planned;
    const clock = $("#clock");
    clock.textContent = `${mmss(elapsed)} / ${mmss(totalBudget)}  (${delta > 0 ? "+" : ""}${mmss(delta)})`;
    clock.className = Math.abs(delta) < 20 ? "" : delta > 0 ? "late" : "early";
    if (isPresenter) {
      $("#p-timer").textContent = mmss(elapsed);
      $("#p-delta").textContent = `${delta > 0 ? "behind" : "ahead"} by ${mmss(Math.abs(delta))} · slide budget ${budget[current]} s`;
      $("#p-delta").className = delta > 20 ? "red" : delta < -20 ? "green" : "muted";
    }
  }

  function paintPresenter() {
    const s = slides[current];
    const n = slides[current + 1];
    const p = PRESENTERS[s.dataset.presenter];
    $("#p-who").textContent = p.name;
    $("#p-who").style.color = p.color;
    $("#p-title").textContent = `${current + 1}. ${$("h1,h2", s)?.textContent || ""}`;
    $("#p-notes").textContent = ($("aside.notes", s)?.textContent || "").trim().replace(/\n\s+/g, "\n");
    $("#p-next").textContent = n ? `Next: ${$("h1,h2", n)?.textContent} (${PRESENTERS[n.dataset.presenter].name})` : "Last slide";
  }

  if (channel) {
    channel.onmessage = (e) => {
      if (e.data.type === "go") { start.t = e.data.t ?? start.t; go(e.data.i, true); }
    };
  }

  // laser pointer
  const laser = document.createElement("div");
  Object.assign(laser.style, { position: "fixed", width: "16px", height: "16px", borderRadius: "50%", background: "rgba(239,68,68,.85)",
    boxShadow: "0 0 18px 6px rgba(239,68,68,.55)", pointerEvents: "none", zIndex: 60, display: "none", transform: "translate(-50%,-50%)" });
  document.body.appendChild(laser);
  document.addEventListener("mousemove", (e) => { laser.style.left = e.clientX + "px"; laser.style.top = e.clientY + "px"; });

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
    const k = e.key;
    if (["ArrowRight", "PageDown", " ", "Enter"].includes(k)) { e.preventDefault(); step(1); }
    else if (["ArrowLeft", "PageUp", "Backspace"].includes(k)) { e.preventDefault(); step(-1); }
    else if (k === "Home") go(0);
    else if (k === "End") go(slides.length - 1);
    else if (k === "o" || k === "O" || k === "Escape") $("#overview").classList.toggle("on");
    else if (k === "p" || k === "P") window.open(location.pathname + "?presenter#" + (current + 1), "luminai-presenter", "width=1200,height=760");
    else if (k === "f" || k === "F") (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
    else if (k === "t" || k === "T") { document.body.classList.toggle("light"); render(current); }
    else if (k === "l" || k === "L") laser.style.display = laser.style.display === "none" ? "block" : "none";
    else if (k === "+" || k === "=") { setScale(0.08); }
    else if (k === "-") { setScale(-0.08); }
    else if (k === "?" || k === "h" || k === "H") $("#help").classList.toggle("on");
    else if (k === "r" || k === "R") { start.t = Date.now(); if (channel) channel.postMessage({ type: "go", i: current, t: start.t }); }
    else if (/^[1-4]$/.test(k)) {
      const idx = slides.findIndex((s) => s.dataset.presenter === k);
      if (idx >= 0) go(idx);
    }
  });

  function setScale(d) {
    const s = Math.max(.7, Math.min(1.5, Number(css("--scale")) + d));
    document.documentElement.style.setProperty("--scale", s);
    render(current);
  }

  // swipe
  let touchX = null;
  document.addEventListener("touchstart", (e) => { touchX = e.touches[0].clientX; }, { passive: true });
  document.addEventListener("touchend", (e) => {
    if (touchX == null) return;
    const dx = e.changedTouches[0].clientX - touchX;
    if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
    touchX = null;
  });

  window.addEventListener("resize", () => render(current));

  // ---------------------------------------------------------------- boot
  bindAll();
  decorate();
  if (isPresenter) document.body.classList.add("presenter");
  const initial = Number(location.hash.slice(1)) - 1;
  slides[0].classList.add("active");
  go(Number.isFinite(initial) && initial >= 0 ? initial : 0, true);
  setInterval(tick, 500);
})();
