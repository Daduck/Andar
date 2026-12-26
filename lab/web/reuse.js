"use strict";

// Never pool observations across builds, hosts, epochs or reference changes.
function showComparable(searches,section,previous) {
  const groups = new Map();
  for (const search of searches) {
    if (search.protocol!==3 || !search.cohort) continue;
    for (const r of search.rows) {
      if (r.stage!=="comparison" || r.workload.startsWith("reserved") || r.count!==r.planned) continue;
      const key = ["Group "+search.cohort,r.workload,"d"+r.depth,r.candidate+" vs "+r.reference,r.epochs+" epochs"].join(" · ");
      if (!groups.has(key)) groups.set(key,[]);
      groups.get(key).push({...r,alias:search.alias});
    }
  }
  const keys = [...groups.keys()].filter(k=>groups.get(k).length>1);
  if (!keys.length) return;
  const field = make("select"), label = make("label","Matched series"), plot = box("detail");
  field.id = "past-search";
  for (const k of keys) field.add(new Option(k,k));
  if (keys.includes(previous.get(field.id))) field.value = previous.get(field.id);
  label.append(field);
  function show() {
    const rows = groups.get(field.value).sort((a,b)=>a.utc-b.utc);
    const change = m => box("",bar(m.median),small(m.outcome));
    plot.replaceChildren(table(["Run","UTC","Pairs","Bytes","A rate","A p99","Decision"],rows.map(r=>[
      r.alias,stamp(new Date(r.utc*1000).toISOString()),String(r.count),change(r.metrics.file_bytes),
      change(r.metrics.A_requests_per_second),change(r.metrics.A_p99_ns),r.decision])),
      small("Chronological development comparisons with the same host, build, protocol, input, duration and reference. Each row keeps its own noise band."));
  }
  field.onchange = show;
  show();
  section.append(fold("past","Repeated comparisons over time",box("",box("heading controls",label),plot)));
}

function showPrecision(s,section,id) {
  const values = s.precision.map(r=>{
    const band = (key,target) => {
      const n = r.bands[key];
      return box("",text(n==null ? "Pending" : "±"+fmt(n)+"%", n==null ? "" : n<=target ? "good" : "bad"),
        small("Effect "+signed(r.effects[key])));
    };
    const effect = key => box("",text(r.byOrder[key].map(signed).join(" / ")),small("Drift "+signed(r.drift[key])));
    return [box("",text(title(r.stage)+" · d"+r.depth),small(r.epochs+" epochs · "+r.count+" pairs")),
      box("",text(fmt(r.seconds,3)+" s"),small("Warm "+fmt(r.warm,3)+" s")),
      band("A_requests_per_second",3),band("A_p99_ns",5),
      effect("A_requests_per_second"),effect("A_p99_ns"),
      box("",text(r.load==null ? "Unknown" : fmt(r.load)+"%"),small(fmt(r.peak/1048576,1)+" MiB"))];
  });
  const panel = fold(id("precision"),"Measurement quality · LRU against itself",
    box("detail",make("p","Precision targets are 3% for A rate and 5% for A p99. Each epoch starts with a fresh reader. Order shows reference first / second. Drift compares early and late levels. Host load includes this trial. Settling and observer probes stay separate.","hint"),
      table(["Test","Member","Rate band","p99 band","Rate order","p99 order","Busy · RSS"],values)));
  section.append(panel);
}

function showReuse(s,section,id,select) {
  const {matrices,columns,costs,selected,space} = s.research;
  if (!s.history.length) return;
  const runs = [...new Set(s.history.map(r=>String(r.run)))];
  const [runLabel,run] = select("replicate","Search",runs.map(k=>[k,"Run "+k]));
  const [stageLabel,stage] = select("fidelity","Matrix",
    s.history.some(r=>r.stage==="extend") ? [["extend","Full · 87 cells"],["quick","First pass · 8 cells"]] : [["quick","First pass · 8 cells"]]);
  const cards = box("reuse-grid"), match = box("detail"), log = box("detail");
  const block = box("heading controls",make("h3","Search efficiency"),runLabel,stageLabel);
  function show() {
    const chosen = r => r.run===Number(run.value) && r.stage===stage.value;
    const arms = s.arms.filter(chosen), history = s.history.filter(chosen);
    cards.replaceChildren();
    if (!arms.length) cards.append(small("No completed evaluations in this block."));
    for (const a of arms) {
      const group = history.filter(r=>r.arm===a.arm);
      const chart = box("sequence");
      for (const item of group) {
        const marker = make("span",undefined,"tick");
        marker.title = "Round "+item.round+" · "+item.candidate+" · "+item.losses+" losses · worst "+signed(item.worst);
        const meter = make("meter");
        meter.max = stage.value==="quick" ? 8 : 87;
        meter.value = meter.max-item.losses;
        meter.setAttribute("aria-label",marker.title);
        marker.append(meter);
        chart.append(marker);
      }
      cards.append(box("worker",box("line",make("h3",title(a.arm)),text(a.coverage+" / "+space+" settings","badge")),
        make("strong",a.candidate),small(a.losses+" byte losses · worst "+signed(a.worst)+" · mean "+signed(a.mean)),
        chart,box("line",text("Latest worst "+signed(a.latest),tone(a.latest)),small(a.stale+" since best")),
        small(fmt(a.seconds)+" s · "+fmt(a.planner*1000,1)+" ms planning · "+fmt(a.gainPerHour,1)+" fewer losses / h"),
        small("First screen meeting byte gates · "+(a.first==null?"none":duration(a.first)))));
    }
    const result = v => v ? box("",text(v.candidate),small(v.losses+" losses · "+signed(v.worst)+" worst · n="+v.count)) : "Pending";
    match.replaceChildren(table(["Arm","Equal count","Equal time","Repeat across arms","File finalist across runs"],
      arms.map(a=>[title(a.arm),result(a.byCount),result(a.byTime),
        String(history.filter(r=>r.arm===a.arm && r.repeated).length),selected[a.arm]||"Pending"])),
      small("Matched at "+(arms[0]?.matched||0)+" evaluations and "+fmt(arms[0]?.limit||0)+" s. Time includes earlier screening and retries. Shared controls "+duration(costs.controls||0)+" · file work "+duration(costs.files||0)+"."));
    log.replaceChildren(table(["Round","Arm","Candidate","Parent","Reason","Mixed · 32 MiB","Worst","Mean","Losses","Time"],
      history.map(r=>[String(r.round),title(r.arm),r.candidate,r.parent||"—",r.why,bar(r.mixed),bar(r.worst),bar(r.mean),String(r.losses),fmt(r.seconds,3)+" s"])));
  }
  run.onchange = stage.onchange = show;
  show();
  section.append(block,cards,small("Each bar shows the share of cells within the 5% byte guardrail, in trial order. Ranking minimizes loss count, then favors better worst and mean savings. The mixed target is separate. Short runs can inflate hourly rates."),
    fold(id("matched"),"Equal effort and shared costs",match),
    fold(id("lineage"),"Choices and lineage",log));

  const names = Object.keys(matrices).sort((a,b)=>a.localeCompare(b));
  const [candidateLabel,candidate] = select("setting","Run · policy",names.map(k=>[k,k.replace("/"," · ")]));
  const [workLabel,work] = select("sensitivity","Workload",[...new Set(Object.keys(matrices["1/lru"]).map(k=>k.split("/")[0]))].map(w=>[w,title(w)]));
  const detail = box("detail");
  function inspect() {
    const [rep,name] = candidate.value.split("/");
    const policy = s.history.find(r=>r.candidate===name);
    const p = policy?.parameters;
    const description = !p ? "Control" : p.step ? "Adjust probation by "+p.step+" slots on a history return" :
      p.probation16 ? "Protect returning pages · probation "+p.probation16+"/16" :
      "Admit on second touch · "+(p.period ? "fallback every "+p.period+" misses" : "no fallback");
    const rows = [];
    for (const size of [16,24,32]) {
      const k = work.value+"/"+(size*1024);
      const row = n => {
        const a = matrices[rep+"/"+n]?.[k];
        return a && Object.fromEntries(columns.map((c,i)=>[c,a[i]]));
      };
      const r = row(name);
      if (!r) continue;
      const ref = row("lru").source_bytes<=row("clock").source_bytes?"lru":"clock";
      const base = row(ref);
      const change = 100*(1-r.source_bytes/base.source_bytes);
      const pair = (a,b) => fmt(a)+" / "+fmt(b);
      rows.push([box("",text(size+" MiB"),small(fmt(r.slots)+" slots")),
        box("",text(r.range_pages ? fmt(r.range_pages)+" pages":"—"),small(r.range_pages&&r.slots?fmt(100*r.range_pages/r.slots)+"% of slots":"")),
        box("",bar(change),small(fmt(r.source_bytes/1048576)+" MiB vs "+title(ref))),
        box("",text(pair(r.a_hits,r.b_hits)),small("Ref "+pair(base.a_hits,base.b_hits))),
        box("",text(pair(r.a_admissions,r.scan_admissions)),small("Bypass "+pair(r.a_bypass,r.b_bypass))),
        box("",text(fmt(r.evictions)),small(fmt(r.history_returns)+" returns")),
        box("",text(fmt(r.cache_bytes)+" B"),small(fmt(r.history_bytes/1024)+" KiB tags"))]);
    }
    detail.replaceChildren(make("strong",description+(p?" · "+fmt(p.tags)+" tags":"")),
      rows.length ? table(["Cap","Range","Simulated bytes","Hits A / B","Admit A / B","Evictions","Charged"],rows) :
      small("This workload was outside the first pass. No observation for this setting."),
      small("Reverse-16 reorders warmup and measured requests separately. The other rows simulate serial immediate fills. No device timing is inferred."));
  }
  candidate.onchange = work.onchange = inspect;
  inspect();
  section.append(fold(id("matrix-reuse"),"Reuse and working set · simulation",
    box("",box("heading controls",candidateLabel,workLabel),detail)));
}

function fileDetail(row) {
  const items = Object.entries(row.traffic).map(([role,parts])=>{
    const line = k => ["file_reads","cache_hits","shared"].map(m=>fmt(parts[k][m])).join(" / ");
    return [row[role],line("A"),line("B")];
  });
  return box("detail",small(row.epochs+" epochs · median counts per epoch · slowest B scan "+
    (row.slowest?fmt(row.slowest,3)+" s":"unavailable")+" · "+fmt(row.cache[0])+" candidate cache bytes"),
    table(["Policy","A reads / hits / shared","B reads / hits / shared"],items));
}

function frontierPanel(s,id,select) {
  const rows = s.rows.filter(r=>r.stage==="comparison");
  const key = r => [r.workload,"d"+r.depth,r.reference].join(" · ");
  const [label,which] = select("frontier","Cell",[...new Set(rows.map(key))].map(k=>[k,k]));
  const body = box("detail");
  function show() {
    const group = rows.filter(r=>key(r)===which.value);
    const cost = (r,k,scale=1) => r.metrics[k].value==null?"—":fmt(r.metrics[k].value/scale,3);
    body.replaceChildren(table(["Candidate","File MiB","A req/s","A p99 µs","CPU s","RSS MiB","Status"],
      group.map(r=>[r.candidate,cost(r,"file_bytes",1048576),cost(r,"A_requests_per_second"),
        cost(r,"A_p99_ns",1000),cost(r,"cpu_seconds"),cost(r,"peak_rss_bytes",1048576),
        r.frontier?"On frontier":r.frontier===false && group.length>1?"Dominated":"Unranked"])),
      small("Descriptive medians from completed groups. A rate is maximized. All other costs are minimized. One candidate alone cannot establish a frontier."));
  }
  which.onchange = show;
  show();
  return fold(id("pareto"),"Pareto frontier · buffered file costs",box("",box("heading controls",label),body));
}
