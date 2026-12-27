"use strict";

// Keep the selected local comparison stable when new workers report.
const studySelection = new Map();

function languagePanel(n, all) {
  const panel = box("sustained language");
  panel.append(box("heading",make("h3","Rust versus Blood · Host "+n.host),
    text(title(n.study)+" · "+n.completed.length+" / "+n.total+" cells","badge")),
    small("Rust "+n.rust+" · Blood "+n.blood+" · Implementation "+n.pin+
      " · weigh-3 · 32 MiB · "+n.pending+" members in incomplete cell"),
    small("Positive favors Blood. Each local change uses five pairs and two independent A/A controls. CPU includes process setup. Agreement requires a different host and the same study, source and compilers."));
  const metric = (c,key) => {
    const s = c.scores[key];
    return box("",text(signed(s.median),s.outcome === "improved" ? "good" : s.outcome === "regressed" ? "bad" : ""),
      small(title(s.outcome)),small("IQR "+signed(s.low)+" to "+signed(s.high)),
      small("A/A ±"+fmt(s.tolerance,2)+(s.tolerance == null ? "" : "%")));
  };
  if (!n.completed.length) panel.append(small("Waiting for the first complete controlled comparison."));
  else panel.append(table(["Workload","Throughput","A p99","CPU","Peak RSS","File bytes","Other hosts"],
    n.completed.slice().reverse().map(c => {
      const peers = all.filter(p=>p.host!==n.host && p.study===n.study && p.pin===n.pin &&
        p.rust===n.rust && p.blood===n.blood).flatMap(p=>p.completed.filter(q=>q.workload===c.workload && q.depth===c.depth &&
          q.slots===c.slots && q.cache_bytes.every((v,i)=>v===c.cache_bytes[i])));
      const keys = ["requests_per_second","A_p99_ns","cpu_seconds","peak_rss_bytes","file_bytes"];
      const agreement = !peers.length ? "Pending" : peers.some(q=>keys.some(k=>
        [c.scores[k].outcome,q.scores[k].outcome].includes("inconclusive"))) ? "Unresolved" :
        peers.every(q=>q.scan_ok===c.scan_ok && keys.every(k=>q.scores[k].outcome===c.scores[k].outcome)) ? "Same outcomes" : "Divergent";
      return [box("",text(title(c.workload)+" · D"+c.depth),small(stamp(new Date(c.at*1000).toISOString())),
        small(c.slots+" slots · Rust / Blood bytes "+c.cache_bytes.join(" / ")),small(c.scan_ok ? "Scan limit met" : "Scan limit exceeded")),
        ...keys.map(k=>metric(c,k)),agreement];
    })));
  return panel;
}

function scalePanel(pool, index, open) {
  const panel = box("sustained");
  const {campaigns,blocks,windows,finished} = pool.scale;
  const accepted = new Map(pool.log.filter(r => r.state === "accepted").map(r => [r.name,r.time]));
  const unique = campaigns.at(-1)?.unique || 0;
  panel.append(box("heading",make("h3","Physical scaling"),text(unique+" distinct inputs · "+
    (campaigns.length-unique)+" repeats","badge")),
    small("Rust · E7. Recovery is excluded below. Replaying a matched input adds no new coverage."));
  const totals = [1,2,3].map(size => {
    const rows = blocks.filter(b => b.size === size);
    const seconds = rows.reduce((s,b) => s+b.seconds,0);
    return {size, count:rows.length, rate:seconds ? rows.length*6*3600/seconds : null};
  });
  const change = (a,b) => a && b ? signed(100*(a/b-1)) : "Pending";
  panel.append(table(["Groups","Short blocks","Inputs / h","Pairs / h","Marginal gain"],
    totals.map((r,j) => [fmt(r.size),r.count+" / 6",fmt(r.rate),r.rate ? fmt(r.rate*13) : "—",
      !j ? "Baseline" : blocks.length === 18 ? change(r.rate,totals[j-1].rate) : "Pending"])));
  if (windows.length) {
    const rows = windows.slice().sort((a,b) => a.size-b.size);
    panel.append(make("h3","Six-hour windows"),
      table(["Groups","Observed","Inputs","Pairs / h","Marginal gain","Drain"],
        rows.map((r,j) => [fmt(r.size),fmt(r.elapsed/3600,3)+" h",fmt(r.completed),
          r.rate == null ? "—" : fmt(56*r.rate),r.size === 1 ? "Baseline" :
            finished && j ? change(r.rate,rows[j-1].rate) : "Pending",fmt(r.drain)])),
      table(["Groups","Worker","Accepted","Lease occupancy","Idle","Longest contact gap"],
        rows.flatMap(r => r.workers.map(w => [fmt(r.size),w.machine,fmt(w.completed),
          r.elapsed ? fmt(100*w.busy/r.elapsed,1)+"%" : "—",fmt(w.idle,1)+" s",
          text(fmt(w.gap,1)+" s",w.gap > pool.ttl ? "bad" : "")]))),
      small("Observed through the most recent contacts. Rates count completed receipts within each window. Occupancy includes open leases and validation. Offline qualification is separate."));
  }
  const problem = pool.tasks.find(t => ["invalid","failed","expired","cancelled","revoked"].includes(t.state));
  const live = pool.leases.filter(l => l.state === "active");
  panel.append(make("p",problem ? "Stopped · "+problem.name+" "+problem.state :
    finished ? "Drained · awaiting offline review" : live.length ? "Awaiting complete receipts · "+
    live.map(l => l.name+" ("+l.progress+" pairs)").join(", ") :
    pool.tasks.some(t => t.state === "queued") ? "Waiting for a compatible worker" : "Waiting for release",
    problem ? "bad" : ""));
  if (campaigns.length) {
    const history = fold("scale-history-"+index,"Coverage by acceptance · "+campaigns.length+" receipts",
      box("detail",table(["UTC","Campaign","Worker","Input","Distinct","Pairs","Controls"],
        campaigns.map(c => [stamp(accepted.get(c.name)),c.name,c.machine,
          (c.repeat ? "Repeat " : "New ")+c.input,fmt(c.unique),fmt(c.pairs),
          fmt(Object.values(c.controls).reduce((a,b) => a+b,0),1)+" s"]).reverse())));
    history.open = open.has(history.id);
    panel.append(history,enginePanel(campaigns,accepted,index));
  }
  return panel;
}

function sustainedPanel(pool, index, open) {
  const {campaigns, curve, changes, window:w} = pool.sustained;
  const accepted = new Map(pool.log.filter(r => r.state === "accepted").map(r => [r.name, r.time]));
  const done = campaigns.filter(c => !["solo","dual"].includes(c.purpose));
  const controls = c => Object.values(c.controls).reduce((a,b) => a+b,0);
  const sum = (rows, get) => rows.reduce((a,c) => a+get(c),0);
  const seconds = sum(done,c => c.seconds);
  const wall = w.start ? (w.end || w.start+w.elapsed)-w.start : 0;
  const card = (title, value, note) => box("worker",small(title),make("strong",value),small(note));
  const panel = box("sustained");
  const distinct = curve.at(-1)?.unique || 0;
  const fresh = curve.filter((point,j) => !point.repeat && done.includes(campaigns[j])).length;
  const heading = w.end ? "Drained · offline audit separate" : w.start ? "Sustained run" : "Matched blocks";
  panel.append(box("heading",make("h3",heading),text(fmt(w.elapsed/3600,3)+" / 6 h observed","badge")),
    box("worker-list",
      card("Distinct inputs",fmt(distinct),fmt(campaigns.length-distinct)+" independent or matched repeats"),
      card("Window and drain",fmt(fresh)+" new · "+fmt(done.length-fresh)+" repeats",
        wall ? fmt(3600*fresh/wall)+" new per wall hour" : "Awaiting both physical groups"),
      card("Verified worker time",fmt(seconds/3600)+" h",
        seconds ? fmt(100*sum(done,controls)/seconds,1)+"% calibration and A/A" : "Waiting for complete receipts")));
  if (w.start) {
    panel.append(table(["Worker","Accepted time / wall","Comparisons","Controls","Longest contact gap"],
      w.contacts.map(contact => {
        const rows = done.filter(c => c.machine === contact.machine);
        const cost = sum(rows,c => c.seconds), overhead = sum(rows,controls);
        return [contact.machine,wall ? fmt(100*cost/wall,1)+"%" : "Pending",
          fmt(cost-overhead,1)+" s",fmt(overhead,1)+" s",
          text(fmt(contact.gap,1)+" / "+pool.ttl+" s",contact.gap > pool.ttl ? "bad" : "")];
      })));
    panel.append(small("Window plus drain. Open work, dispatch and idle intervals are outside accepted time. Contact gaps cover only the six-hour window."));
  }
  const problem = pool.workers.find(a => ["budget","paused","local-limit","fenced","revoked"].includes(a.activity));
  const failure = pool.tasks.find(t => ["invalid","expired","failed","cancelled","revoked"].includes(t.state));
  const busy = pool.leases.filter(l => l.state === "active");
  const reason = failure ? failure.name+" · "+failure.state : problem ? problem.machine+" · "+problem.activity :
    w.end ? "Queue drained" : busy.length ? "Awaiting complete receipts · "+busy.map(l => l.name+" ("+l.progress+" pairs)").join(", ") :
    pool.tasks.some(t => t.state === "queued") ? "Waiting for a compatible worker" : "Waiting for the next release";
  panel.append(make("p",reason,failure || problem ? "bad" : ""));
  if (!campaigns.length) return panel;
  const history = fold("coverage-"+index,"Coverage by acceptance · "+campaigns.length+" receipts",
    box("detail",table(["UTC","Campaign","Worker","Work","Distinct","Pairs","Controls"],
      campaigns.map((c,i) => [stamp(accepted.get(c.name)),c.name,c.machine,
        curve[i].repeat ? "Repeat" : "New",fmt(curve[i].unique),fmt(c.pairs),fmt(controls(c),1)+" s"]).reverse())));
  history.open = open.has(history.id);
  panel.append(history);
  const discrepancies = changes.filter(c => c.reference || c.verdict || c.outcomes.length);
  if (changes.length) {
    const eligible = done.filter(c => c.purpose === "primary" && ["mixed","repeat"].includes(c.workload));
    const review = fold("calibration-"+index,"Shared calibration · "+discrepancies.length+" of "+changes.length+" comparisons disagree",
      box("detail",...eligible.map(c => small(c.machine+" · "+title(c.workload)+" · common "+
        fmt(c.controls.common)+" s · dedicated "+fmt(c.controls.dedicated)+" s")),
        small("Any disagreement rules out substitution. Matched D1 and D16 controls only."),
        table(["Campaign","Policy","Depth","Changed reference","Changed verdict","Changed outcomes"],
          changes.map(r => [r.name,r.candidate,fmt(r.depth),r.reference ? "Yes" : "No",
            r.verdict ? "Yes" : "No",r.outcomes.map(m => measures[m]).join(", ") || "None"]))));
    review.open = open.has(review.id);
    panel.append(review);
  }
  if (done.length) panel.append(enginePanel(done,accepted,index));
  return panel;
}

function enginePanel(campaigns, accepted, index) {
  const series = new Map(), cells = [];
  for (const c of campaigns) for (const row of c.results) {
    const key = [c.machine,c.purpose,c.workload,"D"+row.depth,row.panel,"vs "+title(row.reference)].join(" · ");
    if (!series.has(key)) series.set(key,[]);
    const point = {...row, c, time:accepted.get(c.name)};
    cells.push(point);
    series.get(key).push(point);
  }
  const state = studySelection.get(index) || {};
  studySelection.set(index,state);
  const select = (label,values,current) => {
    const node = make("select");
    node.setAttribute("aria-label",label);
    for (const value of values) node.add(new Option(measures[value] || value,value));
    if (values.includes(current)) node.value = current;
    return node;
  };
  const filter = select("Local comparison",[...series.keys()],state.key);
  const metric = select("Study metric",Object.keys(cells[0].metrics),state.metric || "file_bytes");
  const body = box("study-body");
  function paint() {
    state.key = filter.value;
    state.metric = metric.value;
    const rows = series.get(filter.value);
    const m = metric.value;
    const score = r => r.metrics[m];
    const label = r => {
      const s = score(r);
      return box("",text(signed(s.median),s.outcome === "improved" ? "good" : s.outcome === "regressed" ? "bad" : ""),
        small(title(s.outcome)),small("IQR "+signed(s.low)+" to "+signed(s.high)),
        small("A/A ±"+fmt(s.tolerance,3)+(s.tolerance == null ? "" : "%")));
    };
    let best = null, last = null;
    const winners = new Map();
    for (const point of rows) {
      const previous = winners.get(point.time);
      if (score(point).outcome === "improved" && (!previous || score(previous).median < score(point).median))
        winners.set(point.time,point);
    }
    const timeline = rows.map(r => {
      const s = score(r);
      const winner = winners.get(r.time);
      if (winner && (!best || score(best).median < score(winner).median)) {
        best = winner;
        last = r.c.name;
      }
      const short = c => c.input != null && ["solo","dual"].includes(c.purpose);
      const peers = r.c.input != null || ["primary","confirmation"].includes(r.c.purpose) ?
        cells.filter(p => p.c.machine !== r.c.machine && p.c.input === r.c.input &&
          (p.c.purpose === r.c.purpose || (short(p.c) && short(r.c))) &&
          (r.c.input == null || p.reference === r.reference) && p.c.workload === r.c.workload &&
          p.panel === r.panel && p.depth === r.depth && p.candidate === r.candidate) : [];
      const outcomes = new Set([s.outcome,...peers.map(p => score(p).outcome)]);
      const uncertain = outcomes.delete("inconclusive");
      const agreement = !peers.length ? (r.c.purpose === "probe" ? "Exploration only" : "Pending") :
        outcomes.size > 1 ? (uncertain ? "Divergent · unresolved" : "Divergent") :
        uncertain ? "Unresolved" : (peers.length === 1 ? "Both " : "All ")+s.outcome;
      return [box("",stamp(r.time),small(r.c.name)),r.candidate,label(r),
        best ? box("",signed(score(best).median),small(best.candidate)) : "No gain",
        box("",agreement,...peers.flatMap(p => [small(p.c.machine+" · "+p.c.name+" vs "+title(p.reference)),label(p)])),
        title(r.decision)];
    });
    const stalled = new Set(rows.filter(r => !last || Date.parse(r.time)>Date.parse(accepted.get(last))).map(r => r.c.name)).size;
    body.replaceChildren(make("p",best ? "Best resolved gain "+signed(score(best).median)+" · "+best.candidate+" · "+stalled+" subsequent receipts without a higher gain" :
      "No resolved improvement on this metric. Review the losses and uncertainty below."),
      studyPlot(rows,score),table(["UTC","Policy","Signed change","Best so far","Other hosts","Local gates"],timeline.reverse()));
  }
  filter.onchange = metric.onchange = paint;
  paint();
  return box("worker",make("h3","Engine evidence"),box("line",filter,metric),
    small("Positive is better. Each row uses five pairs against its local control. Cross-host agreement concerns the selected metric only. D4 is diagnostic."),
    body);
}

function studyPlot(rows, score) {
  const plot = box("study-plot");
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  const points = rows.filter(r => score(r).median != null);
  if (!points.length) return small("No numeric contrasts available.");
  const times = [...new Set(points.map(r => Date.parse(r.time)))];
  const size = Math.max(1,...points.flatMap(r => [Math.abs(score(r).low),Math.abs(score(r).high)]));
  const y = n => 75-63*n/size;
  const variants = [...new Set(points.map(r => r.candidate))];
  const colors = ["#026959","#944326","#4659ac","#866917","#874284","#3a5857"];
  svg.setAttribute("viewBox","0 0 640 150");
  svg.setAttribute("role","img");
  svg.setAttribute("aria-label","Signed median and interquartile range over acceptance time. Exact values follow.");
  const add = (kind, attrs) => {
    const el = document.createElementNS(svg.namespaceURI,kind);
    for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
    svg.append(el);
    return el;
  };
  add("line",{x1:0,x2:640,y1:75,y2:75,stroke:"#82958e"});
  add("text",{x:1,y:70,fill:"#576c6a","font-size":12}).textContent = "0%";
  for (const r of points) {
    const i = variants.indexOf(r.candidate);
    const x = times.length === 1 ? 36+570*(i+.5)/variants.length :
      50+560*(Date.parse(r.time)-times[0])/(times.at(-1)-times[0])+(i-(variants.length-1)/2)*5;
    const s = score(r);
    add("line",{x1:x,x2:x,y1:y(s.low),y2:y(s.high),stroke:colors[i],"stroke-width":2});
    add("circle",{cx:x,cy:y(s.median),r:3.5,fill:colors[i]});
  }
  const legend = box("series-key",...variants.map((name,i) => text(name,"key-"+i)));
  const dates = stamp(points[0].time)+(times.length>1 ? " → "+stamp(points.at(-1).time) : "");
  plot.append(svg,legend,small(dates+" UTC · scale ±"+fmt(size)+"% · bars show the interquartile range"));
  return plot;
}
