"use strict";

const sqlChoice = new Map();
const sqlLabels = {parallel:"Parallel scans",load:"8,000 lookups/s",preflight:"Readiness checks",noise:"A/A control",primary:"Fixed scans",
  confirm:"Reserved seeds","mixed-noise":"Mixed A/A",ram:"Double memory",buffers:"Double shared buffers",
  serial_io:"I/O concurrency 1",light:"Without sampling",continuous:"Continuous scans",scan:"Scans alone"};
const sqlStage = stage => sqlLabels[stage] || stage;
const mib = v => v == null ? "Unknown" : fmt(v/1048576)+" MiB";

function showPressure(study) {
  const section = $("workers");
  section.hidden = false;
  document.title = "5a · PostgreSQL 19 · AndarDB";
  document.querySelector("#overview h1").textContent = "5a · PostgreSQL 19";
  const journals = study.supplement ? [...study.hosts,study.supplement] : study.hosts;
  const cards = box("worker-list");
  for (const host of journals) {
    const stopped=host.state==="Review";
    const state = text(stopped ? "Stopped for review" : host.state,"badge");
    const detail=stopped ? sqlStage(host.stage)+" · "+host.exclusions.at(-1)[1] : host.detail;
    const count = host.rows.length;
    state.onTick = () => {
      if (["In progress","Between trials"].includes(host.state) && Date.now()-Date.parse(host.at)>180000) {
        state.textContent="Check contact";
        state.className="badge bad";
      }
    };
    const bar = make("progress");
    bar.max=host.planned;
    bar.value=count;
    bar.setAttribute("aria-label",host.label+" members recorded");
    cards.append(box("worker",box("line",make("strong",host.label),state),small(host.role),
      make("p",detail),bar,small(count+" / "+host.planned+" recorded · "+host.exclusions.length+" excluded"),
      small(host.at ? stamp(host.at)+" UTC · "+host.platform : "No measurements")));
  }
  section.append(cards);
  const findings = journals.flatMap(host=>host.comparisons.map(c=>{
    const last=host.rows.filter(r=>r.stage===c.stage && r.target===c.condition && r.clients===c.clients).at(-1);
    return {...c,at:last.at};
  }));
  const latest = findings.map(r=>r.at).sort().at(-1);
  const progress = small("");
  progress.className="comparison-age";
  progress.onTick = () => {
    progress.textContent = latest ? "Last complete comparison "+duration(Math.max(0,(Date.now()-Date.parse(latest))/1000))+
      " ago. A completed comparison can be inconclusive." : "Awaiting a complete comparison. Controls and preflight are excluded.";
  };
  progress.onTick();
  const participants=study.hosts.filter(h=>h.state!=="Unavailable");
  const done=participants.length && participants.every(h=>h.state==="Finished");
  const phase=done ? "Main schedule finished" : sqlStage(study.phase);
  section.append(box("heading",make("h2","Memory pressure"),text(phase,"badge")),
    make("p",study.note),progress);
  const primary=findings.filter(c=>c.stage==="primary");
  if(primary.length) {
    if(done && participants.length>=2) {
      const losses=primary.filter(c=>[c.p99,c.rate].some(s=>s.material && s.outcome==="regressed"));
      const unresolved=primary.filter(c=>c.p99.outcome==="inconclusive").length;
      section.append(make("p",fmt(participants.length)+" completed hosts · "+
        fmt(losses.length)+" of "+fmt(primary.length)+" local fixed-scan comparisons show a material loss. "+
        fmt(unresolved)+" have unresolved p99. Check independent replay before drawing conclusions."));
    }
    const verdicts=[];
    for (const condition of ["resident","cached","pressure"]) {
      for (const clients of [1,8]) {
        const cells=primary.filter(c=>c.condition===condition && c.clients===clients);
        const verdict=key=>{
          const outcomes=cells.map(c=>c[key]);
          if (!outcomes.length) return "Pending";
          if (outcomes.some(s=>s.outcome==="inconclusive")) return "Unresolved";
          const losses=outcomes.filter(s=>s.material && s.outcome==="regressed").length;
          if (cells.length===1) return losses ? "Local loss" : "No local material loss";
          if (losses===cells.length) return text("Loss on all hosts","bad");
          return losses ? "Divergent" : "No material loss observed";
        };
        verdicts.push([title(condition),fmt(clients),fmt(cells.length),verdict("p99"),verdict("rate")]);
      }
    }
    section.append(make("h3","Fixed scans · provisional evidence"),
      table(["Start state","Clients","Hosts","Lookup p99","Completion rate"],verdicts),
      small("A material loss requires a resolved median of at least 10% for p99 or 5% for completion rate. Local outcomes still need independent replication."));
    section.append(make("h3","What the evidence supports"),
      table(["Hypothesis",...study.hosts.map(h=>h.label)],sqlHypotheses(study.hosts)),
      small("Fixed scans use eight clients here. Check both client counts above. An unclear result cannot establish protection. A setting needs a resolved gain and a check of reporting cost."));
  }
  for (const host of journals) {
    if (host===study.supplement) section.append(make("h2","Supplemental checks"),
      small("Same primary host, separate controls. These observations cannot establish replication."));
    if (host.exclusions.length) section.append(make("h3",host.label+" · Exclusions"),
      table(["Attempt","Reason"],host.exclusions.map(([n,s])=>[fmt(n),s])));
    if (!host.rows.length) continue;
    const panel = box("sustained sql");
    const choice=make("select");
    choice.setAttribute("aria-label",host.label+" receipt");
    choice.add(new Option(host.state==="Finished" ? "Last mixed workload" : "Latest receipt",""));
    for (const [i,r] of [...host.rows.entries()].reverse()) {
      choice.add(new Option((i+1)+" · "+sqlStage(r.stage)+" · "+r.target+" · "+r.clients+" clients · "+r.mode+" · "+r.variant,i));
    }
    const detail=box("");
    const draw=()=>{
      const lastMixed=host.rows.findLastIndex(r=>r.timeline && r.scans.length);
      const index=choice.value==="" ? (host.state==="Finished" && lastMixed>=0 ? lastMixed : host.rows.length-1) : Number(choice.value);
      detail.replaceChildren(sqlReceipt(host.rows[index],index+1));
    };
    choice.value = sqlChoice.get(host.label) || "";
    choice.onchange=()=>{sqlChoice.set(host.label,choice.value);draw();};
    draw();
    panel.append(box("heading",make("h3",host.label+" · "+host.revision),choice),detail);
    if (host.comparisons.length) {
      panel.append(make("h3","Local comparisons"),small("Positive changes favor the second workload. Each row uses five pairs. IQR is the middle half of the changes. A wide A/A band can leave a large effect unresolved."),
        table(["Panel","Target","Clients","Lookup p99","Completions / s","Report cost","Recovery"],
          host.comparisons.map(c=>[sqlStage(c.stage),title(c.condition),fmt(c.clients),sqlScore(c.p99),sqlScore(c.rate),
            c.scan_seconds ? sqlScore(c.scan_seconds) : "—",
            box("",title(c.recovery.outcome),small("A / B in seconds"),small([c.recovery.left,c.recovery.right]
              .map(v=>v.map(t=>t==null?"?":t).join(", ")).join(" / ")))])),
        small("Recovery needs three consecutive seconds in band. ? marks a censored observation. Check the independent replay before qualification."));
    } else panel.append(small("No complete five-pair comparison yet."));
    section.append(panel);
  }
  section.append(small("Block reads are attributed to the Linux cgroup. The VM may cache physical device traffic. High memory use alone does not establish pressure."));
}

function sqlHypotheses(hosts) {
  const primary=(h,target)=>h.comparisons.find(c=>c.stage==="primary" && c.condition===target && c.clients===8);
  const outcome=s=>!s || s.outcome==="inconclusive" ? "Unresolved" :
    s.material ? title(s.outcome) : "Within practical limit";
  const questions=[
    ["H1 · Resident lookup p99",h=>outcome(primary(h,"resident")?.p99)],
    ["H2 · Cache absorbs reads",h=>{
      const scans=h.rows.filter(r=>r.stage==="primary" && r.target==="cached" && r.clients===8 && r.mode==="fixed");
      if(scans.length!==5) return "Unresolved";
      return scans.every(r=>r.sql.history_reads*8192>=r.bytes*.2 && r.kernel.rbytes!=null &&
        r.kernel.rbytes<=r.bytes*.05) ? "Consistent with cache" : "Check block reads";
    }],
    ["H3 · Pressure p99 and rate",h=>{
      const c=primary(h,"pressure");
      return c ? outcome(c.p99)+" / "+outcome(c.rate) : "Unresolved";
    }],
    ["H4 · Active pages under pressure",h=>{
      const scans=h.rows.filter(r=>r.stage==="primary" && r.target==="pressure" && r.clients===8 && r.mode==="fixed");
      return scans.length===5 && scans.every(r=>r.sql.hot_reads!=null) ?
        fmt(scans.reduce((sum,r)=>sum+r.sql.hot_reads,0))+" active reads over five runs" : "Unresolved";
    }],
    ["H5 · Recovery under pressure",h=>title(primary(h,"pressure")?.recovery.outcome || "unresolved")],
    ["H6 · p99 with more RAM",h=>outcome(h.comparisons.find(c=>c.stage==="ram")?.p99)]
  ];
  return questions.map(([label,review])=>[label,...hosts.map(h=>h.rows.length ? review(h) : "No data")]);
}

function sqlScore(score) {
  const color=score.material ? (score.outcome==="improved"?"good":"bad") : "";
  return box("",text(signed(score.median),color),small(title(score.outcome)),
    small("IQR "+signed(score.low)+" to "+signed(score.high)),small("A/A ±"+fmt(score.tolerance)+"%"));
}

function sqlReceipt(row,index) {
  const section=box("");
  section.append(make("p","#"+index+" · "+sqlStage(row.stage)+" · "+row.mode+" · "+row.variant+
    " · "+row.clients+" clients · "+stamp(row.at)+" UTC"),
    small("Target "+row.target+" · Observed "+row.observed+" · "+fmt(row.size)+" MiB history · "+
      fmt(row.cap)+" MiB cap · "+row.scans.length+" scans · "+(row.seconds==null?"No timed scan":fmt(row.seconds*1000,1)+" ms median")),
    box("worker-list",
      box("worker",small("History heap · hits / reads"),make("strong",fmt(row.sql.history_hits)+" / "+fmt(row.sql.history_reads))),
      box("worker",small("Active heap and index · hits / reads"),make("strong",fmt(row.sql.hot_hits)+" / "+fmt(row.sql.hot_reads))),
      box("worker",small("Linux block reads · file refaults"),make("strong",mib(row.kernel.rbytes)+" · "+fmt(row.kernel.workingset_refault_file)))));
  if (row.timeline) {
    section.append(sqlTimeline(row),table(["Lookups","Offered / s","Done / s","p50 µs","p95 µs","p99 µs","p99.9 µs","Queue p99 µs"],
      [["Before",row.before,4],["Exposure",row.during,12],["After",row.after,10]].map(([name,s,t])=>
        [name,fmt(s.offered/t),fmt(s.rate),fmt(s.p50),fmt(s.p95),fmt(s.p99),fmt(s.p999),fmt(s.wait99)])));
  }
  return section;
}

function sqlTimeline(row) {
  const chart=box("timeline");
  const marker=make("input");
  marker.type="range"; marker.min=0; marker.max=row.timeline.length-1; marker.value=5;
  marker.setAttribute("aria-label","Inspect second");
  const cursor=[];
  const bands=[["Lookup p99",row.timeline.map(r=>r.p99),"µs"],
    ["Completed lookups",row.timeline.map(r=>r.done),"/ s"]];
  if (row.samples.length===row.timeline.length+1) {
    bands.push(["Memory in use",row.samples.slice(1).map(s=>s.current/1048576),"MiB"],
      ["Block reads",row.samples.slice(1).map(s=>s.rbytes==null?null:s.rbytes/1048576),"MiB"]);
  }
  chart.append(small("0–27 seconds · Shading shows actual scan intervals. Use the slider to inspect each second."));
  const svg=(tag,attrs)=>{
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
    return el;
  };
  for (const [label,values,unit] of bands) {
    if(values.some(v=>v==null))continue;
    const max=Math.max(1,...values), step=810/values.length;
    const line=svg("svg",{viewBox:"0 0 810 60",preserveAspectRatio:"none",role:"img","aria-label":label});
    for(const [a,b] of row.scans) line.append(svg("rect",{x:a*step,width:Math.max(1,(b-a)*step),height:60,fill:"#f8dab1"}));
    line.append(svg("polyline",{points:values.map((v,i)=>((i+.5)*step)+","+(57-54*v/max)).join(" "),
      fill:"none",stroke:"#026959","stroke-width":2,"vector-effect":"non-scaling-stroke"}));
    const guide=svg("line",{y1:0,y2:60,stroke:"#172f30","stroke-width":2});
    const readout=make("strong");
    line.append(guide);
    chart.append(box("heading",small(label),readout),line);
    cursor.push(i=>{
      for(const attr of ["x1","x2"]) guide.setAttribute(attr,(i+.5)*step);
      readout.textContent=fmt(values[i])+" "+unit;
    });
  }
  const time=make("output");
  marker.oninput=()=>{
    const i=Number(marker.value);
    for(const update of cursor)update(i);
    time.textContent=i+"–"+(i+1)+" s · "+(i<5?"Before":i<17?"Exposure":"After");
  };
  marker.oninput();
  chart.append(marker,time);
  return chart;
}
