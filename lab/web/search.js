"use strict";

function showSearches(searches) {
  const section = $("searches");
  const opened = new Set([...section.querySelectorAll("details[open]")].map(d => d.id));
  const focus = section.contains(document.activeElement) ? document.activeElement.closest("[id]")?.id : null;
  const previous = new Map([...section.querySelectorAll("select")].map(d => [d.id,d.value]));
  const solo = searches.length && !data.length;
  for (const id of ["progress","log"]) {
    const link = document.querySelector('nav a[href="#'+id+'"]') || $("search-"+id);
    link.id = "search-"+id;
    link.href = "#" + (solo ? id+"-0" : id);
    link.textContent = solo ? (id==="progress" ? "Search" : "Evidence") : title(id==="log" ? "trials" : id);
  }
  section.hidden = !searches.length;
  section.replaceChildren();
  if (searches.length>1) showComparable(searches,section,previous);
  searches.forEach((s,i) => {
    const panel = box("panel");
    const id = suffix => suffix+"-"+i;
    const time = t => stamp(new Date(t*1000).toISOString());
    const points = n => (n>0?"+":n<0?"−":"")+fmt(Math.abs(n));
    const delta = n => text(signed(n),tone(n));
    const select = (name, label, entries) => {
      const field = make("select");
      field.id = id(name);
      for (const [k,v] of entries) field.add(new Option(v,k));
      if (entries.some(([k])=>k===previous.get(field.id))) field.value = previous.get(field.id);
      const wrap = make("label",label);
      wrap.append(field);
      return [wrap,field];
    };
    const status = text("","badge status");
    status.onTick = () => {
      const waiting = s.next && Date.now() < s.next*1000;
      const stale = s.reserved && Date.now()/1000-s.utc > (s.deadline || 60)+5;
      const state = stale ? "Check worker" : s.reserved ? "Measuring" : waiting ? "Scheduled" : title(s.state);
      status.textContent = state + (s.reason ? " · "+s.reason : "");
      status.className = "badge status " + (stale || s.reason ? "bad" : "good");
    };
    status.onTick();
    const round = s.current?.round || s.history.at(-1)?.round || 0;
    const c = s.current;
    const where = c ? [c.arm,c.stage,c.candidate,c.workload,c.depth && "d"+c.depth,c.epochs && c.epochs+" epochs · pair "+c.repeat].filter(Boolean).join(" · ") : "";
    const next = !s.next ? "No run scheduled" : s.next>s.utc ? "Next window "+time(s.next)+" UTC" :
      s.reserved ? "Next job after this attempt" : "Ready to run";
    const rejected = s.history.filter(r=>r.decision==="lower robust score").length;
    const progress = box("line", make("h2",s.alias+" · "+title(s.preset)),status);
    progress.id = id("progress");
    const study = s.protocol===3;
    const phase = study || s.protocol===2 ? fmt(s.used.seconds/3600,2)+" worker hours" : "Round "+round+" / "+s.rounds;
    const done = study ? s.history.filter(r=>r.stage==="extend").length+" full evaluations" :
      s.protocol===2 ? s.precision.length+" series" : rejected+" screens outscored";
    panel.append(progress,box("line",make("strong",s.worker+" · "+phase),
      text(s.accepted+" accepted · "+s.losses.length+" excluded · "+done)),
      box("line",text(where ? where+" — "+c.why : "No pending work"),small(next)),
      small(s.remaining ? (c.stage==="screen"?"Up to ":"")+s.remaining+" left in this block · Later work depends on verified results" : "Queue closed"));
    const budget = box("budget");
    for (const [k,label,unit] of [["trials","Attempts",""],["seconds","Worker","s"],
          ["cpu_seconds","CPU budget","lane s"],["memory_mib","Peak RAM","MiB"],["disk_mib","Storage","MiB"]]) {
      const meter = make("progress");
      meter.setAttribute("aria-label",label);
      meter.max = s.limits[k];
      meter.value = s.used[k];
      budget.append(box("",small(label), make("strong",fmt(s.used[k],1)+" "+unit),meter,
        small(fmt(Math.max(0,s.limits[k]-s.used[k]),1)+" "+unit+" left")));
    }
    panel.append(budget,small("UTC window "+s.hours.join("–")+" h · "+s.interval+" s between rounds · Includes active reservations. RAM shows observed peak and headroom."));
    if (s.losses.length) panel.append(fold(id("losses"),"Excluded attempts · "+s.losses.length,
      table(["Stage","Candidate","Reason","Charged"],s.losses.map(r=>[r.stage,r.candidate||"—",r.reason,duration(r.seconds)]))));
    section.append(panel);
    if (s.precision?.length) showPrecision(s,section,id);
    if (s.protocol===2) {
      const anchor = make("span");
      anchor.id = id("log");
      panel.after(anchor);
      return;
    }
    if (study) showReuse(s,section,id,select);
    else if (!s.history.length) return;
    else {
    const cards = box("arm-grid");
    for (const arm of s.arms) {
      const group = s.history.filter(r=>r.arm===arm.arm);
      const trend = box("trend");
      for (const r of group) {
        const part = box("",small("R"+r.round),text(points(r.score),tone(r.score)),make("strong",points(r.best)));
        part.title = r.candidate+" · "+r.why+" · "+time(r.utc)+" UTC";
        trend.append(part);
      }
      cards.append(box("worker",box("line",make("h3",title(arm.arm)),text(arm.candidate+" · "+points(arm.score),"badge")),
        small("First best in round "+arm.firstBest+" · "+fmt(arm.seconds,3)+" / "+s.armLimit+" s"),
        trend,small("Last score "+points(arm.latest)+" · Gain "+(arm.gainPerHour==null ? "unavailable" :
          points(arm.gainPerHour)+" points / worker-hour"))));
    }
    section.append(make("h3","Policy search · verified simulation"),cards,
      small("Each round shows the new score above its running best. Higher is better. Score = mean savings + half the worst loss. Hourly rates use screening time only."));
    const lineage = table(["Round","Arm","Candidate","Parent","Selection","Mean","Worst","Worker","Decision"],
      s.history.map(r=>[String(r.round),title(r.arm),r.candidate,r.parent,r.why,delta(r.mean),delta(r.worst),fmt(r.seconds,3)+" s",r.decision]));
    const cells = s.history[0].cells.filter(r=>r.mib===16).map(r=>[r.workload,title(r.workload)]);
    const [label,workload] = select("sensitivity","Workload",cells);
    const sensitivity = box("");
    function showCells() {
      const unique = [...new Map(s.history.map(r=>[r.candidate,r])).values()];
      sensitivity.replaceChildren(table(["Setting","Parameters","16 MiB","32 MiB"],
        unique.map(r=>{
          const p = r.parameters;
          return [r.candidate,p.width ? "Window "+p.width+" · bypass at "+p.threshold : "Probation "+p.probation16+"/16",
            ...r.cells.filter(x=>x.workload===workload.value).map(x=>
              box("",bar(x.delta),small(fmt(x.bytes/1048576,1)+" MiB vs "+title(x.reference))))];
        })));
    }
    workload.onchange = showCells;
    showCells();
    section.append(fold(id("lineage"),"Selection history and parameter effects",
      box("detail",lineage,box("heading controls",make("h3","Simulated source bytes"),label),sensitivity)));
    }
    const heading = make("h3","Buffered file evidence · 32 MiB");
    heading.id = id("log");
    section.append(heading);
    if (!s.rows.length) {
      section.append(small("No file comparisons or independent confirmation yet."));
      return;
    }
    const verdicts = box("worker-list");
    for (const v of s.verdicts) {
      verdicts.append(box("worker",box("line",make("strong",(v.candidate==="short-lru"?"Engine · ":"Policy · ")+v.candidate),
        text(title(v.decision),"badge "+(v.decision==="rejected"?"bad":""))),
        small(v.passed+" / "+(v.total||28)+" cells passed · "+v.uncertain+" with unresolved measures"),
        small(v.checked+" / "+(v.reserved||4)+" reserved cells started · No automatic promotion")));
    }
    section.append(verdicts);
    const recent = s.rows.filter(r=>r.stage==="comparison").sort((a,b)=>b.utc-a.utc)[0];
    if (recent) section.append(box("line latest",make("strong","Latest · "+recent.candidate+" vs "+title(recent.reference)),
      text(title(recent.workload)+" · d"+recent.depth+" · "+recent.count+" pairs"),
      ...["file_bytes","A_requests_per_second","A_p99_ns"].map((k,j)=>box("",small(["Bytes","A rate","A p99"][j]),delta(recent.metrics[k].median)))));
    const [pick,stage] = select("contrast","Evidence",[
      ["policy","Policy"],...(study ? [] : [["engine","Engine · fixed LRU"]]),["confirmation","Independent checks"],
      ["direct","Uncached"],["noise","A/A noise"],...(study ? [] : [["overhead","Observer cost"]]),["calibration","Calibration"]]);
    const [measure,metric] = select("measure","Measure",Object.keys(s.rows[0].metrics).map(k=>[k,measures[k]]));
    const values = box("search-table");
    const timeline = box("timeline");
    function evolution(selected) {
      const pairs = selected.filter(r=>r.history);
      timeline.replaceChildren();
      timeline.hidden = !pairs.length;
      if (!pairs.length) return;
      const key = r => [r.candidate,r.workload,r.depth].join("-");
      const [wrap,series] = select("series","Matched series",
        pairs.map(r=>[key(r),r.candidate+" · "+title(r.workload)+" · d"+r.depth]));
      const chart = box("chart-body");
      const plot = () => {
        const row = pairs.find(r=>key(r)===series.value);
        const index = row.measures.indexOf(metric.value);
        const values = row.history.map(p=>p.changes[index]);
        const seconds = row.history.reduce((sum,p)=>sum+p.seconds,0);
        const label = time(row.history[0].utc)+" — "+time(row.utc)+" UTC · "+duration(seconds)+" worker time";
        chart.replaceChildren(small(label));
        if (values.some(n=>n==null)) {
          chart.append(small("No complete relative series for this measure."));
          return;
        }
        const medians = values.map((_,i)=>{
          const ordered = values.slice(0,i+1).sort((a,b)=>a-b);
          return (ordered[Math.floor(i/2)]+ordered[Math.ceil(i/2)])/2;
        });
        const scale = Math.max(.01,...values.map(Math.abs));
        const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
        svg.setAttribute("viewBox","0 0 640 128");
        svg.setAttribute("role","img");
        svg.setAttribute("aria-label","Signed changes by cumulative worker time. Dark line shows running median.");
        const shape = (tag,attrs,tip) => {
          const el = document.createElementNS(svg.namespaceURI,tag);
          for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
          if (tip) {
            const title = document.createElementNS(svg.namespaceURI,"title");
            title.textContent = tip;
            el.append(title);
          }
          svg.append(el);
        };
        shape("line",{x1:0,x2:640,y1:64,y2:64,stroke:"#a5b4ac"});
        let elapsed = 0;
        const y = n => 64-58*n/scale;
        const points = values.map((v,i)=>{
          const p = row.history[i];
          const w = 640*p.seconds/seconds;
          const x = 640*elapsed/seconds;
          elapsed += p.seconds;
          shape("rect",{x:x+w*.1,y:Math.min(64,y(v)),width:w*.8,height:Math.max(.5,Math.abs(y(v)-64)),
            fill:v<0?"#c86040":"#3b9981"},"Pair "+(i+1)+" · "+signed(v)+" · "+time(p.utc)+" UTC");
          return [x+w/2,y(medians[i])].join(",");
        });
        shape("polyline",{points:points.join(" "),stroke:"#102f30","stroke-width":2.5,fill:"none"});
        if (row.traffic) chart.append(fileDetail(row));
        chart.append(svg,box("line",text("Latest pair "+signed(values.at(-1)),tone(values.at(-1))),
          text("Median "+signed(medians.at(-1))),
          text(values.length<5?"Waiting for five pairs":"Best median from pair 5 "+signed(Math.max(...medians.slice(4))))),
          small("Bars show signed change per pair over cumulative worker time. The line follows the median. Use all pairs and the noise band for decisions."));
      };
      series.onchange = plot;
      timeline.append(box("heading controls",make("h3","Pair history · "+measures[metric.value]),wrap),chart);
      plot();
    }
    function compare() {
      const selected = s.rows.filter(r=>{
        if (r.stage!=="comparison") return r.stage===stage.value;
        if (r.workload.startsWith("reserved")) return stage.value==="confirmation";
        const kind = r.candidate==="short-lru"?"engine":r.candidate==="direct"?"direct":"policy";
        return kind===stage.value;
      });
      evolution(selected);
      const lines = selected.map(r=>{
        const m = r.metrics[metric.value];
        const interval = m.low==null?"—":signed(m.low)+" … "+signed(m.high);
        return [box("",text(title(r.workload)+" · d"+r.depth),small(r.candidate+" vs "+title(r.reference))),
          String(r.count),box("",text(fmt(m.reference,4)),small("→ "+fmt(m.value,4))),
          box("",bar(m.median),small(interval)),box("",text(title(m.outcome)),small("Band ±"+(m.tolerance==null?"—":fmt(m.tolerance)+"%"))),
          box("",text(r.decision),small(r.frontier?"On observed frontier":""))];
      });
      values.replaceChildren(lines.length ? table(["Workload","Pairs","Median","Change · IQR","Resolution","Cell"],lines) :
        make("p","No completed pairs in this view.","hint"));
    }
    if (study && s.rows.some(r=>r.stage==="comparison")) section.append(frontierPanel(s,id,select));
    stage.onchange = metric.onchange = compare;
    compare();
    section.append(box("heading controls",pick,measure),
      make("p","Changes are paired. Positive is better. Depth 4 is diagnostic. The frontier compares observed bytes, A rate, A p99, CPU and peak RSS within the same cell and reference. It cannot settle an uncertain result.","hint"),
      timeline,values);
  });
  for (const key of opened) if ($(key)) $(key).open = true;
  if (focus) {
    const node = $(focus);
    (node?.querySelector("summary") || node)?.focus({preventScroll:true});
  }
}
