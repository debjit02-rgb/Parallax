const token = $("input[name=token]")?.value,
  app = $("#app"),
  dialog = $("#modal");
const label = {
  offline:"QR preset", wasi:"WASI sandbox",
  local: "GitHub + Qwen",
  fly: "Fly Sprites",
};
let historyRows = [],
  poll,
  active = "",
  generation = 0;
const current = () => location.hash.slice(1);
const actions = (to, text, k) =>
  `<a href="#${to}" class="btn">${icon(k)}${text}</a>`;
function frame() {
  app.innerHTML = `<div class="studioNav between"><a href="#top" class="logo">${icon("brand")}Parallax</a>
 <div class="actions"><a href="#studio">${icon("home")} Home</a><a href="#history">${icon("history")} History</a></div><div class="actions"><span id="connection">${token ? "Studio" : "Demo mode"}</span>${actions("new", "New investigation", "plus")}</div></div><div id="body"></div>`;
}
function home(history) {
  $("#body").innerHTML =
    `<div class="home"><small>Parallax Studio</small><h1>${history ? "Investigation history" : "Investigations"}</h1>
 <p>${token ? "Recent repository runs are saved in Studio. QR demos are separate." : "Preview the recorded run. Launch Studio locally to run your own checks."}</p>
 <div class="filters"><input type="search" aria-label="Search investigations" placeholder="Search by incident or ID"><select aria-label="Repository"><option value="">All sources</option><option>debjit02-rgb/Parallax</option><option>Local fixture</option></select>
 <select aria-label="Status"><option value="">All statuses</option><option>Running</option><option>Completed</option><option>Failed</option><option>Cancelled</option></select>
 <input type="date" aria-label="Run date in UTC" title="Run date in UTC"><button data-clear>Reset</button></div>
 <div id="runs" class="skeleton"></div>
 ${!history && document.body.dataset.qr==="1" ? '<button data-qr>Run QR demo locally</button>' : ""}
 ${history ? "" : `<a class="sample between" href="#run/demo"><div><small>Recorded demo · Fly.io Sprites</small><h3>${title}</h3><p>3 experiments · 8 checks each · 31c20f0</p></div>${icon("arrow")}</a>`}</div>`;
  if ($("button[data-qr]")) $("button[data-qr]").onclick = () => openNew({mode:"offline"});
  $(".filters").oninput = drawRows;
  $("[data-clear]").onclick = () => {
    document
      .querySelectorAll(".filters input,.filters select")
      .forEach((el) => (el.value = ""));
    drawRows();
  };
}
function drawRows() {
  const filter=$('.filters select');
  for(const name of new Set(historyRows.map(r=>r.repo)))if(![...filter.options].some(o=>o.value===name))filter.add(new Option(name,name));
  const [search, source, state, date] = Array.from(
    document.querySelectorAll(".filters input,.filters select"),
    (e) => e.value,
  );
  const rows = historyRows.filter(
    (r) =>
      ((r.title||title) + " " + r.id + " " + r.run + " " + r.repo)
        .toLowerCase()
        .includes(search.trim().toLowerCase()) &&
      (!source || r.repo === source) &&
      (!state || state === r.status) &&
      (!date || r.date.startsWith(date)),
  );
  const list = $("#runs");
  list.className = "";
  const markup =
    rows
      .map(
        (r) =>
          `<a class="run" href="#run/${r.id}"><div><h3>${esc(r.title||title)}</h3><p>${r.id} · ${esc(r.repo)} · ${label[r.mode]}</p></div><small>${r.date.replace("T", " ")} UTC</small><span class="${r.status === "Failed" ? "red" : r.status === "Completed" ? "green" : "status"}">${r.status}</span>${icon("arrow")}</a>`,
      )
      .join("") ||
    `<div class="empty">${icon("history")}<h3>${historyRows.length ? "No matching investigations" : "No investigations yet"}</h3><p>${historyRows.length ? "Adjust the search or filters." : token ? "Start an example investigation to test this workspace." : "Session history is available in local Studio."}</p>${actions("new", "New investigation", "plus")}</div>`;
  if (list.innerHTML !== markup && !list.contains(document.activeElement))
    list.innerHTML = markup;
}
function openNew(old) {
  if(token&&!old)return openProject();
  dialog.innerHTML = `<div class="between"><h2 id="modalTitle">New investigation</h2><button aria-label="Close" data-close>${icon("close")}</button></div>
 ${
   !token
     ? `<p>This site displays recorded evidence. Run Studio on your Mac to launch a fresh investigation.</p><pre>python3 studio.py</pre><a class="btn white" href="${repoURL}#start-the-private-dashboard">Setup instructions ${icon("out")}</a> <a class="btn" href="#run/demo">Open demo</a>`
     : `
 <form id="newRun"><label>Source<select name="source"><option value="fixture">Local fixture</option><option value="repo">debjit02-rgb/Parallax</option></select></label>
 <div class="scope"><b>${title}</b><p>attendance.py · Reject expired QR passes</p><code>assert not valid(60, 60)</code></div>
 <label id="runLabel">GitHub Actions run ID<input required inputmode="numeric" name="run" pattern="[1-9][0-9]{0,17}" value="${old?.run || recording.meta.run}"><small>The selected run pins the commit. Only the reviewed QR incident is supported.</small></label>
 <label>Execution mode<select name="mode"></select></label><p id="note"></p>
 <label id="consent"><input type="checkbox"> I understand this run uses Fly.io credits.</label>
 <p role="alert"></p><button class="white" type="submit">Start investigation ${icon("arrow")}</button></form>`
 }`;
  $("[data-close]").onclick = () => dialog.close();
  dialog.showModal();
  if (!token) return;
  const form = $("#newRun"),
    { source, mode, run } = form.elements;
  const update = () => {
    const fly = mode.value === "fly";
    $("#consent").hidden = !fly;
    $("#consent input").required = fly;
    $("#consent input").checked = false;
    $("#note").textContent = fly
      ? "Qwen on this Mac, one controller and three Fly workers."
      : mode.value === "local"
        ? "Reads GitHub with gh and runs Qwen via Ollama. Tests run locally."
        : "Three preset patches run locally. No network access or charges.";
  };
  source.onchange = () => {
    const offline = source.value === "fixture";
    $("#runLabel").hidden = offline;
    run.disabled = offline;
    mode.innerHTML = (offline ? ["offline"] : ["local", "fly"])
      .map((k) => `<option value="${k}">${label[k]}</option>`)
      .join("");
    update();
  };
  source.value = old && old.mode !== "offline" ? "repo" : "fixture";
  source.onchange();
  if (old) mode.value = old.mode;
  mode.onchange = update;
  update();
  form.onsubmit = async (e) => {
    e.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const res = await fetch("/start", {
        method: "POST",
        headers: { Accept: "application/json" },
        body: new URLSearchParams({
          token,
          confirmed: $("#consent input").checked ? "yes" : "no",
          mode: mode.value,
          run: run.disabled ? "1" : run.value,
        }),
      });
      if (!res.ok)
        throw Error(
          res.status === 409
            ? "An investigation is already running."
            : res.status === 403
              ? "Studio session expired. Reload the page."
              : "Could not start this run. Check the ID.",
        );
      const { id } = await res.json();
      location.hash = "run/" + id;
      dialog.close();
    } catch (err) {
      form.querySelector("[role=alert]").textContent =
        err instanceof TypeError
          ? "Studio disconnected. Restart Studio and retry."
          : err.message;
      button.disabled = false;
    }
  };
}
dialog.onclose = () => {
  if (current() === "new") location.hash = "studio";
};
async function refresh(g) {
  const body = $("#body"),
    id = current().split("/")[1];
  try {
    if (token) {
      const res = await fetch("/state", {
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      });
      if (!res.ok) throw Error();
      const rows = await res.json();
      if (g !== generation) return;
      historyRows = rows;
      $("#connection").textContent = "Studio";
    }
    if (!id) drawRows();
    else {
      let row = historyRows.find((r) => r.id === id);
      if (token && /^[a-f0-9]{16}$/.test(id)) {
        const response = await fetch("/api/jobs/" + id);
        row = response.ok ? await response.json() : null;
        if (g !== generation) return;
      }
      if (!row) {
        body.innerHTML =
          '<div class="empty">This run is unavailable in the current session. <a href="#history">View history</a></div>';
        return;
      }
      if(row.request)return watchJob(row);
      if (row.data) {
        body.innerHTML = '<div class="workspace"></div>';
        mountReport($(".workspace"), row.data, {
          full: true,
          id: row.id,
          events: row.events,
        });
        return;
      }
      if (body.dataset.progress !== String(row.events.length) + row.status) {
        body.dataset.progress = String(row.events.length) + row.status;
        const results = row.events.filter((e) => e.endsWith(" passed"));
        const active = row.status === "Running";
        body.innerHTML = `<div class="workspace live"><div class="surface">
 <div class="barline">${icon("branch")} ${esc(row.repo)} / ${row.id}<span class="${active ? "status" : "red"}">${row.status}</span></div>
 <div class="layout"><aside class="incident"><div class="chip">${icon("qr")}</div><h2>${title}</h2>
 <p>attendance.py · Reject expired QR passes</p><small>${label[row.mode]} · ${row.date.replace("T", " ")} UTC</small></aside>
 <section class="center"><h3>Execution log</h3><div class="events" role="log">${row.events.map((l) => `<div class="log">${icon("terminal")}${esc(l)}</div>`).join("")}</div>
 ${active ? '<div class="skeleton"></div>' : "<button data-retry>Review and retry</button>"}</section>
 <aside class="finding"><h3>Candidate checks</h3>
 <p>${results.length} of 3 reported</p>
 ${results.map((l) => `<div class="log">${esc(l)}</div>`).join("")}
 <p>${active ? "Waiting for the comparison." : "No patch was issued. The previous report is unchanged."}</p></aside></div></div></div>`;
      }
      if ($("[data-retry]")) {
        $("[data-retry]").onclick = () => openNew(row);
        return;
      }
    }
    if (token)
      poll = setTimeout(
        () => refresh(g),
        historyRows.some((r) => r.status === "Running") ? 600 : 5000,
      );
  } catch {
    if (g !== generation) return;
    $("#connection").textContent = "Disconnected";
    body.innerHTML =
      '<div class="empty"><h3>Studio is unavailable</h3><p>Check the local server, then reconnect.</p><button data-reconnect>Reconnect</button></div>';
    $("[data-reconnect]").onclick = () => location.reload();
  }
}
function route() {
  closeLive();clearTimeout(poll);
  const g = ++generation,
    key = current(),
    show = ["studio", "history", "new"].includes(key) || key.startsWith("run/");
  if (dialog.open && key !== "new") dialog.close();
  $("#landing").hidden = show;
  app.hidden = !show;
  if (!show) {
    if (active) window.scrollTo(0, 0);
    active = "";
    if (key) document.getElementById(key)?.scrollIntoView();
    return;
  }
  replay.stop();
  active = key;
  window.scrollTo(0, 0);
  frame();
  if (key === "run/demo") {
    $("#body").innerHTML = '<div class="workspace"></div>';
    mountReport($(".workspace"), recording, {
      full: true,
      id: "Recorded demo",
    });
    return;
  }
  if (!key.startsWith("run/")) home(key === "history");
  if (key === "new") openNew();
  refresh(g);
}
addEventListener("hashchange", route);
route();
