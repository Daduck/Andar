"use strict";

const $ = id => document.getElementById(id);
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const box = (cls, ...nodes) => {
  const div = make("div", undefined, cls);
  div.append(...nodes);
  return div;
};
const small = text => make("small", text);
const text = (value, cls) => make("span", value, cls);
const fmt = (n, digits = 2) => n == null ? "Unavailable" :
  n.toLocaleString("en-US", {maximumFractionDigits: digits});
const signed = n => {
  if (n == null) return "Unavailable";
  // A near miss must not be displayed as a pass at a decision threshold.
  const close = [0,5,10,20].some(t => Math.abs(Math.abs(n)-t)<.005);
  return (n > 0 ? "+" : n < 0 ? "−" : "") + fmt(Math.abs(n),close ? 6 : 2) + "%";
};
const tone = n => n > 0 ? "good" : n < 0 ? "bad" : "";
const stamp = date => date.slice(0, 19).replace("T", " ");
const duration = s => s == null ? "Running" : s < 60 ? fmt(s, 1) + " s" :
  Math.floor(s / 60) + "m " + Math.floor(s % 60) + "s";
const names = {q2:"Q2", "second-4096-8":"Second 4096/8", "window-32":"Window 32", "resident-2q":"Resident 2Q", lru:"LRU", clock:"CLOCK", direct:"Uncached", "scan-resistant":"Scan-resistant",
  noise:"A/A", calibration:"Calibration", overhead:"Observer cost", comparison:"Comparison",
  simulation:"Simulation", buffered:"Buffered file", alone:"A alone", mixed:"Mixed",
  uniform:"Uniform", shift:"Hot shift", scan:"Scan alone", created:"Ready", resume:"Resumed",
  cancel:"Cancelled", pause:"Paused"};
const title = key => names[key] || key[0].toUpperCase() + key.slice(1);
const measures = {
  bytes:"Read bytes", source_bytes:"Simulated bytes", file_bytes:"Buffered file bytes",
  A_p99_ns:"A · p99 (ns)", A_requests_per_second:"A · requests/s", B_p99_ns:"B · p99 (ns)",
  B_requests_per_second:"B · requests/s", B_requests:"B · completions",
  p99_ns:"Overall p99 (ns)", requests_per_second:"Total requests/s", scan_seconds:"B · scan (s)",
  cpu_seconds:"CPU (s)", peak_rss_bytes:"Peak RSS (bytes)", device_bytes:"Device bytes",
  A_p50_ns:"A · p50 (ns)", A_p95_ns:"A · p95 (ns)", A_file_reads:"A · file reads",
  B_file_reads:"B · file reads", A_cache_hits:"A · cache hits", B_cache_hits:"B · cache hits",
  slots:"Cache slots", shared:"Shared reads", metadata_and_flights_bytes:"Cache overhead (bytes)"
};
const target = key => ["source_bytes","file_bytes"].includes(key) ? 20 :
  ["A_p99_ns","A_requests_per_second"].includes(key) ? -5 : null;
const colors = {"scan-resistant":0, clock:1, direct:2, lru:3, "window-32":4, "resident-2q":5, q2:6, "second-4096-8":7};
const seriesLabel = a => a.panel ? title(a.panel)+" · "+a.epochs+" epochs · " : "";
const match = (key, value) => !$(key).value || $(key).value === String(value);
let data = [], limit = 30, last = "", refreshed = 0, failures = 0;

function options(id, pairs, all) {
  const node = $(id), previous = node.value;
  node.replaceChildren();
  if (all) node.add(new Option(all, ""));
  for (const [value, label] of pairs) node.add(new Option(label, value));
  if (previous && [...node.options].some(o => o.value === previous)) node.value = previous;
}

function filters() {
  const list = (id, values, all) =>
    options(id, [...new Set(values)].map(v => [String(v), title(String(v))]), all);
  list("campaign", data.map(c => c.alias), "All campaigns");
  list("workload", ["mixed","alone","shift","uniform","scan",...data.map(c => c.workload || "mixed")], "All workloads");
  list("candidate", ["scan-resistant","window-32","resident-2q","clock","lru","direct","q2","second-4096-8","shield-4","pace-8","weigh-3"], "All candidates");
  list("machine", data.map(c => c.machine), "All machines");
  list("layer", ["simulation","buffered"], "All layers");
  list("profile", ["small","tiny"], "All datasets");
  list("depth", [1,4,16], "All depths");
  list("stage", ["simulation","comparison","noise","overhead","calibration","precision"], "All trials");
  list("outcome", ["accepted","running","failed","interrupted","expired","cancelled","invalid","superseded"], "All outcomes");
  options("metric", Object.entries(measures));
}

function activity(c) {
  const accepted = c.attempts.filter(a => a.state === "accepted").length;
  const excluded = c.attempts.filter(a => !["accepted","running"].includes(a.state)).length;
  const active = c.attempts.find(a => a.state === "running");
  const bar = make("progress");
  bar.max = c.total;
  bar.value = accepted;
  bar.setAttribute("aria-label", "Verified jobs in " + c.alias);
  const state = title(c.state) + (c.reason ? " · " + c.reason : "");
  return box("activity",
    box("", make("strong", c.alias), small(c.machine + " · " + title(c.layer) + " · " + c.profile)),
    box("", text(state, "badge " + (c.state === "exhausted" ? "bad" : "good")),
        small(active ? "Job " + (active.job+1) + " · seed " + active.seed : c.queued + " queued")),
    box("", text("Verified jobs", "cap"), make("strong", accepted + " / " + c.total), bar),
    box("", text("Attempts", "cap"), make("strong", c.attempts.length), small(excluded + " excluded")),
    box("", text("Worker time", "cap"), make("strong", duration(c.seconds)),
        small(duration(c.remaining.seconds) + " left · " + c.remaining.trials + " trials")));
}

function table(labels, rows) {
  const el = make("table"), head = el.createTHead().insertRow(), body = el.createTBody();
  for (const label of labels) head.append(make("th", label));
  for (const values of rows) {
    const row = body.insertRow();
    values.forEach((v, i) => {
      const td = row.insertCell();
      td.dataset.label = labels[i];
      td.append(v);
    });
  }
  return el;
}

function fold(id, label, content) {
  const node = make("details");
  node.id = id;
  const summary = make("summary");
  summary.append(label);
  node.append(summary, content);
  return node;
}

function draw(svg, rows, goal) {
  svg.replaceChildren();
  const width = Math.max(258, svg.clientWidth), height = 254;
  svg.setAttribute("viewBox", [0,0,width,height].join(" "));
  const shape = (kind, attrs, content) => {
    const n = document.createElementNS(svg.namespaceURI, kind);
    for (const [k,v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (content !== undefined) n.textContent = content;
    svg.append(n);
    return n;
  };
  const time = $("axis").value === "time";
  const point = r => time ? Date.parse(r.a.time) : r.a.hours;
  const times = rows.map(point), start = Math.min(...times), end = Math.max(...times);
  const x = r => 58 + (width-78) * (end === start ? .5 : (point(r)-start)/(end-start));
  const values = rows.map(r => r.s.delta);
  const top = Math.ceil(Math.max(5,goal,...values)/5)*5;
  const bottom = Math.floor(Math.min(-5,goal,...values)/5)*5;
  const y = v => 26 + 184 * (top-v)/(top-bottom);
  for (const tick of [top, 0, bottom]) {
    shape("line",{x1:55,x2:width-12,y1:y(tick),y2:y(tick),class:tick?"axis":"zero"});
    shape("text",{x:48,y:y(tick)+4,"text-anchor":"end"}, signed(tick));
  }
  if (goal != null) {
    shape("line",{x1:55,x2:width-12,y1:y(goal),y2:y(goal),class:"target"});
    shape("text",{x:width-12,y:y(goal)-7,"text-anchor":"end"},(goal>0?"Target ":"Limit ") + signed(goal));
  }
  for (const candidate of new Set(rows.map(r => r.s.candidate))) {
    const set = rows.filter(r => r.s.candidate === candidate).sort((a,b) => point(a)-point(b));
    const col = colors[candidate];
    shape("polyline",{points:set.map(r => x(r)+","+y(r.s.delta)).join(" "),class:"trace s"+col});
    for (const r of set) {
      const label = title(candidate) + " · " + stamp(r.a.time) + " · " + signed(r.s.delta);
      const n = shape("circle",{cx:x(r),cy:y(r.s.delta),r:5,class:"point f"+col,"aria-label":label});
      const t = document.createElementNS(svg.namespaceURI, "title");
      t.textContent = label;
      n.append(t);
    }
  }
  const formatX = v => time ? new Date(v).toISOString().slice(width < 360 ? 11 : 5,19).replace("T"," ") : fmt(v,5)+" h";
  shape("text",{x:55,y:242},formatX(start));
  if (end !== start) shape("text",{x:width-10,y:242,"text-anchor":"end"},formatX(end));
}

function panel(rows, id) {
  const {c,a,s} = rows[0], metric = s.metric;
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("role","img");
  svg.setAttribute("aria-label",measures[metric] + " improvement over time. Data table below.");
  const aside = make("aside");
  aside.append(text("Latest vs " + title(a.reference),"cap"));
  for (const candidate of new Set(rows.map(r => r.s.candidate))) {
    const series = rows.filter(r => r.s.candidate === candidate);
    const current = series.at(-1).s;
    const label = text();
    label.append(text("","swatch f"+colors[candidate]),title(candidate));
    const best = series.filter(r => r.s.confirmed === true && r.s.median != null)
      .sort((a,b) => b.s.median-a.s.median)[0];
    const verdict = series.at(-1).a.decision;
    const spread = "Median " + signed(current.median) + " · n=" + current.count +
      " · IQR " + signed(current.low) + " to " + signed(current.high);
    aside.append(box("legend",
      box("line",label,make("strong",signed(current.delta),tone(current.delta))),
      small(fmt(current.reference,5) + " → " + fmt(current.value,5)),
      small(spread),small(title(current.outcome) + " · Best confirmed " +
        (best ? signed(best.s.median) : "pending")),
      ...(c.checked_against ? [small("Checked against " + c.checked_against)] : []),
      ...(verdict ? [text(title(verdict),"badge " + (verdict.includes("missed") ? "bad" : ""))] : [])));
  }
  const values = rows.filter(r => r.s.delta != null);
  const titleLine = box("",make("h3",title(s.workload) + " · " + measures[metric]),
    small([c.alias,c.machine,c.profile,"Depth "+a.depth,seriesLabel(a)+title(a.stage)].join(" / ")));
  const section = box("panel",box("line",titleLine,text("vs "+title(a.reference),"badge")),
    box("plot",values.length ? svg : text("No comparable measurements","empty"),aside));
  if (values.length) {
    svg.redraw = () => draw(svg, values, target(metric));
    observer.observe(svg);
  }
  section.append(fold("data-"+id,"View data · "+rows.length+" observations",
    table(["Time UTC","Candidate","Reference","Measured","Change","Seed"],
      rows.map(({a,s}) => [stamp(a.time),title(s.candidate),fmt(s.reference,5),fmt(s.value,5),
        text(signed(s.delta),tone(s.delta)),String(a.seed)]))));
  return section;
}

function detail(c, a, key) {
  const who = a.candidate ? title(a.candidate) : "Two candidates";
  const stage = title(a.stage), counted = a.state === "accepted";
  const desc = box("detail",make("p",[
    c.alias, c.machine, title(c.layer), c.profile, stage, "Depth " + a.depth,
    "Generator v" + (c.generator || 1), c.generator === 3 ? seriesLabel(a) + a.seed : "Seed " + a.seed, "Reference " + title(a.reference)
  ].join(" · ")));
  desc.append(make("p",counted ? "Verified · Included in " + stage + " results." :
    a.state === "running" ? "Awaiting verification." : "Excluded · " + (a.reason || a.state)));
  const question = a.stage === "overhead" ? "How much does collecting the order trace cost?" :
    a.stage === "calibration" ? "Which control uses fewer file bytes?" :
    a.stage === "noise" ? "How much do identical trials vary?" :
    "Can admission or replacement reduce scan interference for A?";
  desc.append(make("p",question));
  if (c.generator === 2) {
    const policy = {"window-32":"Eight distinct blocks in a trailing 32-block window.",
      "resident-2q":"FIFO probation with a protected LRU and a quarter-capacity split.",
      "scan-resistant":"Exact consecutive scan detector."};
    desc.append(make("p",policy[a.candidate] || "Control policy."));
    if (c.profile === "small") desc.append(small("Standard study definition · python -m lab.study definition " +
      c.workload + " --seed " + a.seed + " · Compare with the recorded limits before rerunning."));
  }
  if (a.scores.length) {
    desc.append(table(["Metric","Workload","Candidate","Reference","Measured","Change","Series"],
      a.scores.map(s => [measures[s.metric],title(s.workload),title(s.candidate),fmt(s.reference,6),
        fmt(s.value,6),text(signed(s.delta),tone(s.delta)),title(s.outcome)])));
  }
  if (a.diagnosis) {
    const d = a.diagnosis;
    desc.append(make("p", "Observed lock wait " + fmt(d.wait_ns/1e6) + " ms · Held " +
      fmt(d.held_ns/1e6) + " ms · Condition wait " + fmt(d.sleep_ns/1e6) + " ms · " +
      fmt(d.wakes) + " wakeups · " + fmt(d.page_copies) + " page copies"));
    if (d.actual) desc.append(table(["Order","A misses","B resets","B admissions","Followers","File bytes"],
      ["original","dispatch","lookup","actual"].map(k => [title(k),fmt(d[k].a_misses),
        fmt(d[k].scan_resets),fmt(d[k].scan_admissions),fmt(d[k].followers),fmt(d[k].file_bytes)])));
  }
  desc.append(small("Reproduce with the recorded campaign definition and original release build. " +
    "Run python -m lab init <definition> then python -m lab run <fresh-alias>. " +
    (c.layer === "simulation" ? "One deterministic replay per seed." :
      (a.first ? "Candidate first." : "Reference first.") + " Scan limit " + c.scan_limit + " s.")));
  const node = fold(key, "", desc);
  node.querySelector("summary").replaceChildren(
    text(stamp(a.time)),text(c.alias),text("Job "+(a.job+1)+" / try "+a.attempt),
    text(who),text(title(a.state),"badge "+(counted ? "good" : a.state === "running" ? "" : "bad")),
    text(duration(a.seconds)));
  return node;
}

const observer = new ResizeObserver(entries => entries.forEach(e => e.target.redraw()));
function render() {
  const opened = new Set([...document.querySelectorAll("details[open]")].map(d => d.id));
  const focus = document.activeElement?.closest("details")?.id;
  const applied = [...$("filters").elements].filter(el => el.value).length;
  $("toggle").textContent = applied ? "Filters · "+applied : "Filters";
  observer.disconnect();
  const groups = new Map(), trials = [];
  const selected = data.filter(c => match("campaign",c.alias) && match("machine",c.machine)
    && match("layer",c.layer) && match("profile",c.profile));
  const active = selected.filter(c => c.attempts.some(a => a.state === "running"));
  const past = selected.filter(c => !active.includes(c));
  $("activity").replaceChildren(...active.map(activity));
  if (past.length === 1) $("activity").append(activity(past[0]));
  if (past.length > 1) {
    const attempts = past.flatMap(c => c.attempts);
    const count = attempts.filter(a => a.state === "accepted").length;
    const label = box("line",make("strong",past.length+" campaigns"),
      text(count+" verified jobs","good"), text((attempts.length-count)+" excluded"),
      text(duration(past.reduce((s,c) => s+c.seconds,0))+" worker time"), small("Campaign details"));
    $("activity").append(fold("campaigns",label,box("",...past.map(activity))));
  }
  if (!selected.length) $("activity").append(box("empty",data.length ? "No matching campaigns." : "Waiting for a campaign."));
  for (const c of selected) {
    for (const a of c.attempts) {
      const day = a.time.slice(0,10);
      if (!match("depth",a.depth) || !match("stage",a.stage) ||
          ($("from").value && day < $("from").value) || ($("to").value && day > $("to").value)) continue;
      const eligible = s => match("candidate",s.candidate) && match("workload",s.workload);
      if (a.scores.length ? !a.scores.some(eligible) :
          (a.candidate && !match("candidate",a.candidate)) ||
          (c.layer === "buffered" && !match("workload",c.workload || "mixed"))) continue;
      if (match("outcome",a.state)) trials.push({c,a});
      if (a.state !== "accepted" || (!$("stage").value && !["simulation","comparison"].includes(a.stage))) continue;
      for (const s of a.scores.filter(eligible)) {
        const metric = $("metric").value;
        if (metric === "bytes" ? !["source_bytes","file_bytes"].includes(s.metric) : s.metric !== metric) continue;
        const key = [c.machine,c.alias,a.stage,a.panel,a.epochs,a.reference,a.depth,s.workload,s.metric].join("/");
        if (!groups.has(key)) groups.set(key,[]);
        groups.get(key).push({c,a,s});
      }
    }
  }
  matrix(trials);
  const charts = [...groups.values()].sort((one,two) =>
    Number(two[0].s.workload === "mixed") - Number(one[0].s.workload === "mixed"));
  $("charts").replaceChildren(...charts.map(panel));
  if (!charts.length) $("charts").append(box("empty","No verified comparisons match these filters."));
  trials.sort((a,b) => b.a.time.localeCompare(a.a.time) || b.a.seq-a.a.seq);
  $("count").textContent = trials.length + " attempts · Includes retries and exclusions. Select a row to inspect the evidence.";
  $("trials").replaceChildren(...trials.slice(0,limit).map(({c,a}) =>
    detail(c,a,"trial-"+data.indexOf(c)+"-"+a.job+"-"+a.attempt)));
  $("more").hidden = trials.length <= limit;
  for (const id of opened) if ($(id)) $(id).open = true;
  if (focus) $(focus)?.querySelector("summary").focus({preventScroll:true});
}

const dashboardRoot = new URL(".", document.currentScript.src).pathname;
const archived = ["e6/", "e7/", "4g/", "5a/"].includes(location.pathname.slice(dashboardRoot.length));
function health() {
  if (archived) {
    $("health").textContent = failures ? "Unavailable" : refreshed ? "Saved study" : "Loading";
    return;
  }
  document.querySelectorAll("#searches .status").forEach(s => s.onTick?.());
  document.querySelectorAll("#workers .badge, #workers .comparison-age").forEach(s => s.onTick?.());
  const stale = failures >= 2 || (refreshed && Date.now()-refreshed > 10500);
  $("health").textContent = stale ? "Stale data" : refreshed ? "Connected" : "Connecting";
  $("health").classList.toggle("stale", Boolean(stale));
}
async function refresh() {
  try {
    const response = await fetch("./progress.json", {cache:"no-store",signal:AbortSignal.timeout(archived ? 30000 : 4500)});
    if (!response.ok) throw Error();
    const raw = await response.text();
    if (last !== raw) {
      const snapshot = JSON.parse(raw);
      if (snapshot.version !== 1) throw Error();
      showPools(snapshot.pools || []);
      if (snapshot.pressure) showPressure(snapshot.pressure);
      const native = snapshot.native || [];
      if (native.length) {
        $("workers").hidden = false;
        $("workers").prepend(...native.map(n => languagePanel(n,native)));
      }
      data = snapshot.campaigns;
      const searches = snapshot.searches || [];
      showSearches(searches);
      const compact = !data.length && (snapshot.pressure || native.length > 0 || (snapshot.pools || []).some(p => p.sustained || p.scale));
      for (const id of ["activity","progress","log"]) $(id).hidden = Boolean(compact || (searches.length && !data.length));
      const links = document.querySelectorAll("nav a");
      if (archived) {
        links[0].href = dashboardRoot;
        links[0].textContent = "Dashboard";
        links[0].className = "homeLink";
        if (native.length && !snapshot.pools?.length) {
          document.querySelector("#overview h1").textContent = "4g · Rust and Blood";
          document.title = "4g · AndarDB";
        }
      }
      links[1].href = compact ? "#workers" : "#progress";
      links[2].hidden = compact;
      filters();
      render();
      const latest = data.map(c => c.updated).concat(native.flatMap(n => n.completed.map(c => new Date(c.at*1000).toISOString())),searches.map(c => new Date(c.utc*1000).toISOString()), (snapshot.pools || []).flatMap(p => p.log.map(r => r.time))).sort().at(-1);
      const event = snapshot.pressure?.latest || latest;
      $("recorded").textContent = event ? "Last event " + stamp(event) + " UTC" : "No events";
      last = raw;
    }
    if (response.headers.get("X-Fresh") !== "1") throw Error();
    failures = 0;
    refreshed = Date.now();
    $("refreshed").textContent = archived ? "Archived · Worker states are historical" :
      "Last refresh " + new Date().toISOString().slice(11,19) + " UTC";
  } catch {
    failures++;
  }
  health();
}
$("toggle").onclick = () => {
  $("filters").hidden = !$("filters").hidden;
  $("toggle").setAttribute("aria-expanded", String(!$("filters").hidden));
};
$("filters").onsubmit = event => event.preventDefault();
document.addEventListener("change", () => {limit=30;render();});
$("more").onclick = () => {limit+=30;render();};
$("reset").onclick = () => {
  $("filters").reset();
  for (const id of ["metric","axis","outcome"]) $(id).selectedIndex=0;
  limit=30;
  render();
};
refresh();
if (!archived) {
  setInterval(refresh,5000);
  setInterval(health,500);
}
