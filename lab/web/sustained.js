"use strict";

// Keep the selected local comparison stable when new workers report.
const studySelection = new Map();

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
      const peer = ["primary","confirmation"].includes(r.c.purpose) && cells.find(p =>
        p.c.machine !== r.c.machine && p.c.purpose === r.c.purpose && p.c.workload === r.c.workload &&
        p.panel === r.panel && p.depth === r.depth && p.candidate === r.candidate);
      const agreement = !peer ? (r.c.purpose === "probe" ? "Exploration only" : "Pending") :
        [s.outcome,score(peer).outcome].includes("inconclusive") ? "Unresolved" :
        s.outcome === score(peer).outcome ? "Both "+s.outcome : "Divergent";
      return [box("",stamp(r.time),small(r.c.name)),r.candidate,label(r),
        best ? box("",signed(score(best).median),small(best.candidate)) : "No gain",
        box("",agreement,...(peer ? [small(peer.c.machine+" vs "+title(peer.reference)),label(peer)] : [])),
        title(r.decision)];
    });
    const stalled = new Set(rows.filter(r => !last || Date.parse(r.time)>Date.parse(accepted.get(last))).map(r => r.c.name)).size;
    body.replaceChildren(make("p",best ? "Best resolved gain "+signed(score(best).median)+" · "+best.candidate+" · "+stalled+" subsequent receipts without a higher gain" :
      "No resolved improvement on this metric. Review the losses and uncertainty below."),
      studyPlot(rows,score),table(["UTC","Policy","Signed change","Best so far","Other host","Local gates"],timeline.reverse()));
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
