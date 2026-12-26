"use strict";

// Only the browser computes freshness. The same journal exports identical bytes.
function showPools(pools) {
  const section = $("workers");
  const open = new Set([...section.querySelectorAll("details[open]")].map(d => d.id));
  section.hidden = !pools.length;
  section.replaceChildren();
  pools.forEach((pool, i) => {
    const {workers, tasks, leases, log, remaining} = pool;
    const queued = tasks.filter(t => t.state === "queued").length;
    const active = leases.filter(l => l.state === "active");
    const losses = leases.filter(l => !["accepted","active"].includes(l.state));
    const charged = leases.filter(l => l.state !== "active").reduce((n,l) => n+l.seconds,0);
    const heading = box("heading",make("h2","Worker pool " + (i+1)),
      text(queued+" queued · "+active.length+" active · "+losses.length+" excluded","badge"));
    const cards = box("worker-list");
    for (const w of workers) {
      const current = active.find(l => l.machine === w.machine);
      const total = tasks.find(t => t.name === current?.name)?.total;
      const state = text("", "badge");
      const update = () => {
        const online = w.seen && Date.now() - Date.parse(w.seen) < Math.max(12,pool.ttl)*1000;
        const blocked = ["revoked","invited"].includes(w.activity);
        state.textContent = blocked ? title(w.activity) : !online ? "Offline" :
          current ? "Busy" : ["idle","accepted","active"].includes(w.activity) ? "Idle" : title(w.activity);
        state.className = "badge " + (blocked || !online ? "bad" : "good");
      };
      update();
      state.onTick = update;
      cards.append(box("worker", box("line",make("strong",w.machine),state),
        small("Resource group " + w.group + " · " + (w.seen ? stamp(w.seen)+" UTC" : "No heartbeat")),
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
    section.append(heading,cards,balance,entries);
  });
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
    const key = [c.machine,c.alias,a.reference,a.depth,a.candidate].join("/");
    const values = rows.get(key) || {c,series:[]};
    values.series.push(a);
    rows.set(key,values);
  }
  const lines = [];
  for (const {c,series} of rows.values()) {
    const a = series.at(-1);
    const find = k => a.scores.find(s => s.metric === k);
    const bytes = find("file_bytes");
    if (!bytes) continue;
    const samples = series.map(t => t.scores.find(s => s.metric === "peak_rss_bytes")?.value)
      .filter(n => n != null).sort((x,y) => x-y);
    const i = Math.floor(samples.length/2);
    const peak = samples.length ? (samples[i]+samples[samples.length-1-i])/2097152 : null;
    lines.push([box("",make("strong",title(bytes.workload)+" · D"+a.depth),
      small(c.machine+" / "+c.alias+" / v"+(c.generator || 1))),
      box("",title(a.candidate),small("vs "+title(a.reference)+" · n="+bytes.count)),
      bar(bytes.median),bar(find("A_p99_ns")?.median),bar(find("A_requests_per_second")?.median),
      fmt(peak),box("",title(bytes.outcome),small(a.decision || "Awaiting pairs"))]);
  }
  const section = $("matrix");
  section.replaceChildren();
  section.hidden = !lines.length;
  if (!lines.length) return;
  const node = fold("comparisons","Policy sensitivity · "+lines.length+" comparisons",
    box("detail",make("p","Paired median changes. Bars stop at ±50%. RSS is the median candidate peak for visible pairs. Each row uses its local control."),
      table(["Workload","Policy","Bytes","A p99","A rate","RSS MiB","Byte evidence"],lines)));
  section.append(node);
}
