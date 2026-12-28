"use strict";

// Only the browser computes freshness. The same journal exports identical bytes.
function showPools(pools) {
  const section = $("workers");
  const studies = pools.map(p => p.scale ? "E7" : p.sustained ? "E6" : null).filter(Boolean);
  const label = [...new Set(studies)].join(" + ");
  const headingText = label ? label+" · Experiment monitor" : "Experiment monitor";
  document.querySelector("#overview h1").textContent = headingText;
  document.title = headingText+" · AndarDB";
  const open = new Set([...section.querySelectorAll("details[open]")].map(d => d.id));
  section.hidden = !pools.length;
  section.replaceChildren();
  pools.forEach((pool, i) => {
    const {workers, tasks, leases, log, remaining} = pool;
    const queued = tasks.filter(t => t.state === "queued").length;
    const paused = tasks.filter(t => t.state === "paused").length;
    const held = tasks.filter(t => t.state === "held").length;
    const active = leases.filter(l => l.state === "active");
    const losses = leases.filter(l => !["accepted","active"].includes(l.state));
    const charged = leases.filter(l => l.state !== "active").reduce((n,l) => n+l.seconds,0);
    const study = pool.scale ? "E7 · Physical scaling" : pool.sustained ? "E6 · Sustained run" : "";
    const heading = box("heading",make("h2",(study ? study+" · " : "")+"Worker pool " + (i+1) + (pool.loopback ? " · Loopback test" : "")),
      text(queued+" queued · "+held+" held · "+(paused ? paused+" paused · " : "")+active.length+" active · "+losses.length+" excluded","badge"));
    const cards = box("worker-list");
    for (const w of workers) {
      const current = active.find(l => l.machine === w.machine);
      const total = tasks.find(t => t.name === current?.name)?.total;
      const state = text("", "badge");
      const update = () => {
        const online = w.seen && Date.now() - Date.parse(w.seen) < Math.max(12,pool.ttl)*1000;
        if (w.activity === "stop" || w.activity === "enrolled") {
          state.textContent = w.activity === "stop" ? "Stopped" : "Enrolled · waiting for worker";
          state.className = "badge";
          return;
        }
        const blocked = ["revoked","invited"].includes(w.activity);
        state.textContent = blocked ? title(w.activity) : !online ? "Offline" :
          current ? "Busy" : ["idle","accepted","active"].includes(w.activity) ? "Idle" : title(w.activity);
        state.className = "badge " + (blocked || !online ? "bad" : "good");
      };
      update();
      state.onTick = update;
      const cap = w.capacity;
      cards.append(box("worker", box("line",make("strong",w.machine),state),
        small("Resource group " + w.group + " · " + (w.seen ? stamp(w.seen)+" UTC" : "No heartbeat")),
        ...(cap ? [small(cap.cpus+" logical CPUs · "+fmt(cap.ram/1024,1)+" GiB RAM · "+
          cap.lanes+" lanes · "+cap.memory_mib+" MiB RSS limit · "+cap.layers.map(title).join(", "))] : []),
        ...(w.compiler ? [small(w.compiler+" · pinned E7 release")] : []),
        current ? text(current.name+" · attempt "+current.generation+" · "+current.progress+" / "+total) :
          small("No active lease")));
    }
    const balance = small(fmt(charged/3600,3)+" worker-hours charged including losses · Remaining after reservations " +
      duration(remaining.seconds)+" · "+fmt(remaining.cpu_seconds,1)+" lane seconds · "+remaining.trials+
      " trials · "+remaining.disk_mib+" MiB");
    const entries = fold("pool-log-"+i,"Queue and delivery history · "+log.length+" events",
      box("detail",table(["Campaign","Jobs","State"], tasks.map(t => [t.name,String(t.total),title(t.state)])),
        table(["UTC","Worker","Campaign","Attempt","Event","Scored"],
          log.slice().reverse().map(r => [stamp(r.time),r.machine || "—",r.name || "—",String(r.generation || "—"),
            title(r.state),r.state === "accepted" ? "Yes" : "No"]))));
    entries.open = open.has(entries.id);
    section.append(heading,cards);
    if (pool.pace) section.append(text(pool.pace.completed+" verified jobs across "+
      pool.pace.campaigns+" campaigns · "+fmt(pool.pace.per_hour,1)+
      " jobs per wall hour through last acceptance, including idle time and retries"));
    section.append(balance,entries);
    if (pool.scale) section.append(scalePanel(pool,i,open));
    if (pool.sustained) section.append(sustainedPanel(pool,i,open));
    if (pool.replication?.length) {
      const review = agreementTable(pool.replication,i);
      review.open = open.has(review.id);
      section.append(review);
    }
  });
}

function agreementTable(rows, index) {
  const count = key => rows.filter(r => r.status.file_bytes === key).length;
  const card = (key, label) => box("worker",make("strong",String(count(key))),small(label));
  const effect = (row, metric) => {
    const verdict = row.status[metric];
    const tone = ["below target","improved"].includes(verdict) ? "good" :
      verdict === "regressed" ? "bad" : "";
    return box("",text(title(verdict),tone),...row.cells.map(c =>
      small(signed(c.effects[metric].delta)+" · "+title(c.effects[metric].outcome))));
  };
  return fold("agreement-"+index,"Physical replication · Second 4096/8 · "+rows.length+" cells",
    box("detail",
      make("p","Common four-epoch pairs. Each line uses its own control. Positive means better. A gain below target is resolved on both hosts but misses 20% on at least one. Depth 4 is diagnostic."),
      box("worker-list",card("improved","Byte gains within target or control"),
        card("below target","Mixed gains below 20%"),card("regressed","Byte regressions"),
        card("divergent","Different outcomes"),card("inconclusive","Unresolved"),card("pending","Awaiting replication"),
        card("incomplete","Incomplete after task loss")),
      table(["Cell","Worker and control","File bytes","A rate","A p99"], rows.map(r => [
        box("",title(r.workload)+" · D"+r.depth,small(title(r.panel))),
        box("",...r.cells.map(c => small(c.machine+" / "+title(c.reference)))),
        effect(r,"file_bytes"),effect(r,"A_requests_per_second"),effect(r,"A_p99_ns")
      ]))));
}

function bar(value) {
  const node = text(signed(value),tone(value));
  if (value == null) return node;
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 100 8");
  svg.setAttribute("aria-hidden","true");
  const line = (x, y, end, bottom) => {
    const item = document.createElementNS(svg.namespaceURI,"line");
    for (const [k,v] of Object.entries({x1:x,y1:y,x2:end,y2:bottom}))
      item.setAttribute(k,v);
    svg.append(item);
  };
  line(50,0,50,8);
  line(50,4,50+Math.max(-50,Math.min(50,value)),4);
  node.append(svg);
  return node;
}

function matrix(trials) {
  const rows = new Map();
  for (const {c,a} of trials) {
    if (a.stage !== "comparison" || a.state !== "accepted") continue;
    const key = [c.machine,c.alias,a.panel,a.epochs,a.reference,a.depth,a.candidate].join("/");
    const values = rows.get(key) || {c,series:[]};
    values.series.push(a);
    rows.set(key,values);
  }
  const lines = [], plots = new Map();
  for (const {c,series} of rows.values()) {
    const a = series.at(-1);
    const find = k => a.scores.find(s => s.metric === k);
    const bytes = find("file_bytes");
    if (!bytes) continue;
    const samples = series.map(t => t.scores.find(s => s.metric === "peak_rss_bytes")?.value)
      .filter(n => n != null).sort((x,y) => x-y);
    const i = Math.floor(samples.length/2);
    const peak = samples.length ? (samples[i]+samples[samples.length-1-i])/2097152 : null;
    const speed = find("A_requests_per_second")?.median;
    if (peak != null && speed != null && samples.length === bytes.count) {
      const label = [c.machine,c.alias,seriesLabel(a),title(bytes.workload),"Depth "+a.depth,"vs "+title(a.reference)].join(" / ");
      if (!plots.has(label)) plots.set(label,[]);
      plots.get(label).push({peak,speed,policy:a.candidate});
    }
    lines.push([box("",make("strong",title(bytes.workload)+" · D"+a.depth),
      small(c.machine+" / "+c.alias+" / "+seriesLabel(a)+"v"+(c.generator || 1))),
      box("",title(a.candidate),small("vs "+title(a.reference)+" · n="+bytes.count)),
      bar(bytes.median),bar(find("A_p99_ns")?.median),bar(find("A_requests_per_second")?.median),
      fmt(peak),box("",title(bytes.outcome),small(a.decision || "Awaiting pairs"))]);
  }
  const previous = $("tradeoff")?.value;
  const section = $("matrix");
  section.replaceChildren();
  section.hidden = !lines.length;
  if (!lines.length) return;
  const node = fold("comparisons","Policy sensitivity · "+lines.length+" comparisons",
    box("detail",make("p","Paired median changes. Bars stop at ±50%. RSS is the median candidate peak for visible pairs. Each row uses its local control."),
      table(["Workload","Policy","Bytes","A p99","A rate","RSS MiB","Byte evidence"],lines)));
  if (plots.size) node.querySelector(".detail").prepend(tradeoff(plots,previous));
  section.append(node);
}

function tradeoff(plots,previous) {
  const selector = make("select");
  selector.id = "tradeoff";
  for (const label of plots.keys()) selector.add(new Option(label,label));
  if (plots.has(previous)) selector.value = previous;
  const field = make("label","Memory and A throughput · local series");
  field.append(selector);
  const chart = box("trade");
  const renderPlot = () => {
    const points = plots.get(selector.value);
    const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 360 202");
    svg.setAttribute("role","img");
    svg.setAttribute("aria-label","Median peak RSS and paired A throughput change. Values listed alongside.");
    const mark = (tag,attrs,content) => {
      const item = document.createElementNS(svg.namespaceURI,tag);
      for (const [k,v] of Object.entries(attrs)) item.setAttribute(k,v);
      if (content) item.textContent = content;
      svg.append(item);
      return item;
    };
    const rss = Math.ceil(Math.max(1,...points.map(p => p.peak))/5)*5;
    const top = Math.ceil(Math.max(5,...points.map(p => p.speed))/5)*5;
    const bottom = Math.floor(Math.min(-5,...points.map(p => p.speed))/5)*5;
    const y = v => 20 + 146*(top-v)/(top-bottom);
    for (const tick of [top,0,bottom]) {
      mark("line",{x1:53,x2:342,y1:y(tick),y2:y(tick),class:tick?"axis":"zero"});
      mark("text",{x:47,y:y(tick)+4,"text-anchor":"end"},signed(tick));
    }
    mark("text",{x:53,y:190},"0 MiB");
    mark("text",{x:342,y:190,"text-anchor":"end"},rss+" MiB");
    const labels = box("");
    for (const {policy,speed,peak} of points) {
      const cls = "f"+colors[policy];
      const label = title(policy)+" · "+fmt(peak)+" MiB · "+signed(speed);
      mark("circle",{cx:53+289*peak/rss,cy:y(speed),r:5,class:"point "+cls,"aria-label":label});
      labels.append(box("trade-key",text("","swatch "+cls),label));
    }
    chart.replaceChildren(svg,labels);
  };
  selector.onchange = event => {event.stopPropagation();renderPlot();};
  renderPlot();
  return box("trade-wrap",field,chart);
}
