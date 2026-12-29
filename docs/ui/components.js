const repoURL = "https://github.com/debjit02-rgb/Parallax";
const paths = {
  brand: "M1 17 8 3h4L5 17zm5 3L15 2h4l-9 18zm7 0 7-14h4l-7 14z",
  out: "M6 18 18 6M7 6h11v11",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  menu: "M3 8h18M3 16h18",
  play: "M6 4v16l14-8Z",
  pause: "M8 5v14M16 5v14",
  replay: "M3 10a9 9 0 1 1 1 7M3 4v6h6",
  qr: "M3 3h6v6H3zM15 3h6v6h-6zM3 15h6v6H3zM15 15h2v2h-2zM20 14v3M14 20h3M20 20h1",
  graph:
    "M4 9a3 3 0 1 0 .1 0M19 2a2 2 0 1 0 .1 0M19 10a2 2 0 1 0 .1 0M19 18a2 2 0 1 0 .1 0M7 12h10M7 12c7 0 3-8 10-8M7 12c7 0 3 8 10 8",
  branch: "M6 3v12m0 0a3 3 0 1 0 .1 0M18 3a3 3 0 1 0 .1 0M9 17q9 0 9-8",
  file: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h5",
  check: "m5 12 4 4L19 6",
  close: "m6 6 12 12M6 18 18 6",
  terminal: "m4 6 6 6-6 6m9 0h7",
  code: "m7 6-6 6 6 6M17 6l6 6-6 6M14 4l-4 16",
  box: "m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10",
  spark: "M11 3Q10 12 2 12q8 1 9 9 1-8 9-9-8-1-9-9ZM19 2v5m-2.5-2.5h5",
  list: "M3 5h18v14H3zM3 10h18M3 14h18M10 5v14",
  history: "M3 10a9 9 0 1 1 1 7M3 4v6h6m3-3v6l4 2",
  home: "M3 10l9-7 9 7v11h-7v-7h-4v7H3z",
  plus: "M4 12h16M12 4v16",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  panel: "M3 4h18v16H3zM10 4v16",
  results: "M4 4h16v16H4zm4 8 3 3 5-6",
  clock: "M12 3a9 9 0 1 0 .1 0M12 7v6l4 2",
};
const icon = (k) =>
  `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[k]}" ${k === "brand" ? 'fill="currentColor" stroke="none"' : ""}/></svg>`;
const esc = (v) =>
  String(v)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const names = {
  early: "Early cutoff",
  round: "Rounded age",
  grace: "Grace period",
  exclusive: "Exclusive expiry",
  abs: "Absolute age",
  strict: "Strict bounds",
};
const word = (b) => (b ? "Accept" : "Reject");
const modeLabel = (d) =>
  d.fly ? "Fly.io Sprites" : d.ai ? "GitHub + Qwen" : "Local Python";
const point = (b) =>
  `<span class="state ${b ? "good" : "bad"}">${icon(b ? "check" : "close")}</span>`;
const title = "Expired QR codes are still accepted";
const stamp = (d) =>
  d.meta.run
    ? `<a href="${repoURL}/actions/runs/${d.meta.run}">#${d.meta.run} ${icon("out")}</a>`
    : "Offline fixture";
function diff(d, row) {
  const line = (expr, sign) =>
    `<code class="${sign === "+" ? "plus" : "minus"}">2   ${sign}    <b>return</b> ${esc(expr).replace(/\d+/g, "<em>$&</em>")}</code>`;
  return `<div class="editor"><div>${icon("file")} attendance.py <small>+1 &nbsp; −1</small></div><pre><code>1    <b>def</b> <strong>valid</strong>(age, ttl):</code>${line(d.base.expr, "−")}${line(row.expr, "+")}</pre></div>`;
}
function patch(d, r) {
  const lines = [
    "diff --git a/attendance.py b/attendance.py",
    "--- a/attendance.py",
    "+++ b/attendance.py",
    "@@ -1,2 +1,2 @@",
    " def valid(age, ttl):",
    "-    return " + d.base.expr,
    "+    return " + r.expr,
    "",
  ];
  return `<a class="btn" download="parallax.patch" href="data:text/plain;charset=utf-8,${encodeURIComponent(lines.join("\n"))}">${icon("download")} Download patch</a>`;
}
function pathGraphic(reverse) {
  return `<svg class="wire ${reverse ? "reverse" : ""}" viewBox="0 0 100 180" preserveAspectRatio="none" aria-hidden="true">${[26, 90, 154].map((y) => `<path d="M0 90 C60 90 40 ${y} 100 ${y}"/><path class="pulse" pathLength="100" d="M0 90 C60 90 40 ${y} 100 ${y}"/>`).join("")}</svg>`;
}
function graph(d, idx, phase = 9, interactive = true) {
  const tag = interactive ? "button" : "div";
  return `<div class="graph"><div class="node error" title="Baseline failure">${icon("qr")}</div>${pathGraphic(false)}<div class="paths">
 ${d.rows
   .map(
     (
       r,
       i,
     ) => `<${tag} class="candidate ${phase < 3 ? "pending" : ""}" ${interactive ? `data-index="${i}" aria-pressed="${idx === i}"` : ""}>
 ${phase >= 6 ? point(r.score === d.cases.length) : icon(phase >= 4 ? "terminal" : "branch")}<span>${names[r.id]}<small>${esc(r.worker)}</small></span><code>${phase >= 6 ? r.score + "/" + d.cases.length : phase >= 5 ? "Testing" : "···"}</code></${tag}>`,
   )
   .join("")}</div>
 ${pathGraphic(true)}<div class="node ${phase >= 8 && d.winner ? "verified" : ""}" title="Comparison">${icon(phase >= 8 && d.winner ? "check" : "list")}</div></div>`;
}
function compare(d) {
  return `<div class="compare">${[d.base, ...d.rows].map((r, i) => `<div class="score"><span>${names[r.id] || "Baseline"}</span><div>${r.passed.map((b, j) => `<i class="${b ? "passed" : "failed"}" title="${esc(d.cases[j][0])} · ${b ? "Passed" : "Failed"}"></i>`).join("")}</div><code>${r.score}/${d.cases.length}</code></div>`).join("")}</div>`;
}
function evidence(d, r, filter) {
  return `<div class="between"><h3>Test evidence</h3><button data-filter>${filter ? "Show all" : "Failures only"}</button></div><div class="scroll"><table><thead><tr><th>Check</th><th>Age / TTL</th><th>Expected</th><th>Actual</th></tr></thead><tbody>${d.cases.map(([n, a, t, e], j) => (filter && r.passed[j] ? "" : `<tr><td>${esc(n)}</td><td>${a} / ${t}</td><td>${word(e)}</td><td class="${r.passed[j] ? "green" : "red"}">${word(r.actual[j])}</td></tr>`)).join("")}</tbody></table></div>${filter && r.score === d.cases.length ? "<p>No failed checks for this candidate.</p>" : ""}`;
}
function scan() {
  return `<div class="probe"><label>Try a scan at <output>60.0</output>s<input type="range" min="58" max="62" step=".1" value="60"></label><div class="between"><span>Original · Accept</span><span>Patch · Reject</span></div></div>`;
}
function probe(el, r) {
  const a = Number(el.value),
    valid = {
      early: a < 59,
      round: Math.round(a) < 60,
      exclusive: a < 60,
      grace: a <= 61,
      strict: a > 0 && a < 60,
      abs: a < 60,
    }[r.id];
  const parent = el.closest(".probe");
  parent.querySelector("output").textContent = a.toFixed(1);
  parent.querySelectorAll("span").forEach((s, i) => {
    const v = i ? valid : a <= 60;
    s.textContent = (i ? "Patch" : "Original") + " · " + word(v);
    s.className = v === a < 60 ? "green" : "red";
  });
}
const stages = [
  "Ready to replay",
  "Failure detected",
  "Checking the expiry contract",
  "Three hypotheses selected",
  "Independent workers started",
  "Testing each candidate",
  "Evidence collected",
  "Comparing test results",
  "Recommendation found",
  "Patch ready for review",
];
const tabs = [
  "Overview",
  "Investigations",
  "Evidence",
  "Logs",
  "Code diff",
  "Results",
];
function mountReport(
  root,
  d,
  { full = false, demo = false, events = [], id = "" } = {},
) {
  const winner = d.rows.findIndex((r) => r.id === d.winner);
  let idx = Math.max(0, winner),
    tab = 0,
    filter = false,
    phase = 9,
    timer = null;
  const q = (s) => root.querySelector(s);
  const menu = tabs
    .map((t, i) => `<button data-tab="${i}">${t}</button>`)
    .join("");
  const rail = ["graph", "branch", "list", "terminal", "code", "results"]
    .map(
      (k, i) =>
        `<button data-tab="${i}" aria-label="${tabs[i]}" title="${tabs[i]}">${icon(k)}</button>`,
    )
    .join("");
  root.innerHTML = `<div class="shell ${full ? "full" : ""}">
 <div class="rail"><span>${icon("brand")}</span>${rail}</div>
 <div class="surface"><div class="barline"><button data-collapse title="Toggle incident panel" aria-label="Toggle incident panel">${icon("panel")}</button>
 <span class="crumb">${esc(d.meta.repo)} <span>/</span></span> ${stamp(d)}
 <div class="actions">${demo ? `<small>Recorded demo</small><button data-play="toggle"></button><button data-play="reset" aria-label="Replay" title="Replay">${icon("replay")}</button>` : `<small>${esc(id || "Investigation report")}</small>`}</div></div>
 <div class="layout"><aside class="incident"><div class="chip">${icon("qr")}</div>
 <h2>${title}</h2><p>Reject the pass as soon as its age reaches the configured lifetime.</p>
 <dl><dt>Source</dt><dd>${icon("file")} attendance.py</dd><dt>Revision</dt><dd>${esc(d.meta.sha?.slice(0, 7) || "Local fixture")}</dd><dt>Runtime</dt><dd>${icon("box")} ${modeLabel(d)}</dd><dt>Planner</dt><dd>${d.ai ? "Qwen 2.5" : "Presets"}</dd><dt>Baseline</dt><dd class="red">${d.base.score}/${d.cases.length} passed</dd></dl>
 <small>${esc(d.time)}</small><div class="choices"></div></aside>
 <div class="work"><div class="tabs">${menu}</div><div class="mobilePick"></div><div class="center"></div></div>
 <aside class="finding"></aside></div></div></div>`;
  function draw() {
    const r = d.rows[idx],
      won = r.id === d.winner,
      bad = r.passed.indexOf(false),
      ready = phase === 9;
    const finding = won
      ? "Recommended for review"
      : bad < 0
        ? "No unique winner"
        : "Rejected";
    const why =
      bad < 0
        ? `All ${r.score} checks passed. A scan at 59.5s works and one at 60s is rejected.`
        : `At ${d.cases[bad][1]}s with a ${d.cases[bad][2]}s lifetime, expected ${word(d.cases[bad][3])}, got ${word(r.actual[bad])}.`;
    root
      .querySelectorAll("[data-tab]")
      .forEach((b) =>
        b.setAttribute("aria-pressed", Number(b.dataset.tab) === tab),
      );
    if (demo) {
      q("[data-play=toggle]").innerHTML = timer
        ? icon("pause") + "Pause"
        : icon("play") + (ready ? "Play demo" : "Resume");
      root.classList.toggle("playing", !!timer);
      root.classList.toggle("paused", !timer && !ready);
    }
    q(".choices").innerHTML = ready
      ? `<small>Investigations</small>` +
        d.rows
          .map(
            (row, i) =>
              `<button data-index="${i}" aria-pressed="${i === idx}">${point(row.score === d.cases.length)}${names[row.id]} <code>${row.score}/${d.cases.length}</code></button>`,
          )
          .join("")
      : "";
    q(".mobilePick").innerHTML = ready
      ? `<select aria-label="Candidate patch">${d.rows.map((row, i) => `<option value="${i}" ${idx === i ? "selected" : ""}>${names[row.id]} · ${row.score}/${d.cases.length}</option>`).join("")}</select>`
      : "";
    const summary = `<h3>${names[r.id]}</h3><div class="outcome ${won ? "green" : bad < 0 ? "" : "red"}">${point(bad < 0)} ${finding}</div><p>${why}</p>`;
    const logs = events.length
      ? [
          ...events,
          d.winner ? "Recommended " + names[d.winner] : "No unique winner",
        ]
      : [
          `Baseline · ${d.base.score}/${d.cases.length}`,
          ...d.rows.map(
            (row) =>
              `${row.worker} · ${names[row.id]} · ${row.score}/${d.cases.length} · ${row.ms} ms`,
          ),
          d.winner ? "Recommended " + names[d.winner] : "No unique winner",
        ];
    const runDetail = `<details class="metadata"><summary>Execution details</summary>
 <p>${esc(d.time)} · ${d.ai ? "Qwen 2.5" : "Preset patches"}</p>
 ${d.rows.map((row) => `<div class="between"><span>${names[row.id]}</span><code>${row.ms} ms</code></div>`).join("")}
 <p>Durations include worker startup and transport.</p></details>`;
    const progress = `<div class="between"><h3>Parallel investigations</h3><span class="status" role="status">${ready ? "Complete" : stages[phase]}</span></div>${graph(d, idx, phase)}`;
    const review = `${summary}${diff(d, r)}${won ? patch(d, r) : ""}`;
    const explanation = `<h3>Root cause</h3><p>The inclusive upper bound accepts a code at the exact expiry instant, including a zero-lifetime code at issuance.</p>`;
    const activity = `<div class="activity">${icon("terminal")} ${ready ? esc(logs.at(-1)) : stages[phase]}</div>`;
    const views = [
      progress + activity + (ready ? (full ? compare(d) : diff(d, r)) : ""),
      progress +
        `<h3>${names[r.id]}</h3><p>${esc(r.reason)}</p><small>${d.ai ? "Model hypothesis · unverified" : "Preset experiment"} · ${r.ms} ms</small>`,
      evidence(d, r, filter) + (full ? "" : scan()),
      `<h3>Execution log</h3><p>${d.fly ? (d.connector ? "Fly.io public API connector" : "GitHub CLI + Fly.io") : modeLabel(d)}</p>` +
        logs
          .map((l) => `<div class="log">${icon("terminal")}${esc(l)}</div>`)
          .join(""),
      review + (full ? "" : scan()),
      explanation +
        compare(d) +
        (full ? "" : summary) +
        `<p>${esc(r.worker)} · ${r.ms} ms including transport</p>` +
        evidence(d, r, filter),
    ];
    q(".center").innerHTML = views[tab];
    q(".finding").innerHTML =
      full && ready
        ? `${tab === 4 ? explanation : review}<small>Patch download only. No files changed.</small>${scan()}${runDetail}`
        : "";
    root.querySelectorAll(".probe input").forEach((el) => probe(el, r));
  }
  function stop() {
    clearInterval(timer);
    timer = null;
  }
  function play(reset) {
    if (timer && !reset) {
      stop();
      draw();
      return;
    }
    stop();
    if (reset || phase === 9) phase = 1;
    tab = 0;
    idx = Math.max(0, winner);
    timer = setInterval(() => {
      phase++;
      if (phase >= 9) stop();
      draw();
    }, 1350);
    draw();
  }
  root.onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.hasAttribute("data-collapse")) {
      b.setAttribute(
        "aria-expanded",
        !q(".shell").classList.toggle("collapsed"),
      );
      return;
    }
    if (b.dataset.play) {
      play(b.dataset.play === "reset");
      return;
    }
    stop();
    phase = 9;
    if (b.dataset.index !== undefined) idx = Number(b.dataset.index);
    if (b.dataset.tab !== undefined) tab = Number(b.dataset.tab);
    if (b.hasAttribute("data-filter")) filter = !filter;
    const key = b.hasAttribute("data-filter")
      ? "[data-filter]"
      : b.hasAttribute("data-index")
        ? (b.closest(".choices") ? ".choices " : ".graph ") +
          `[data-index="${idx}"]`
        : null;
    draw();
    if (key) q(key)?.focus({ preventScroll: true });
  };
  root.oninput = (e) => {
    if (e.target.type === "range") probe(e.target, d.rows[idx]);
  };
  root.onchange = (e) => {
    if (e.target.tagName === "SELECT") {
      idx = Number(e.target.value);
      draw();
      q("select").focus({ preventScroll: true });
    }
  };
  draw();
  return {
    play,
    stop() {
      stop();
      phase = 9;
      draw();
    },
  };
}
