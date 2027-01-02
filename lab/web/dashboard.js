"use strict";

const dashboardRoot = new URL(".", document.currentScript.src).pathname;
const studyPath = location.pathname.slice(dashboardRoot.length);
const $ = id => document.getElementById(id);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
async function read(path) {
  const response = await fetch(path, {cache:"no-store",signal:AbortSignal.timeout(15000)});
  if (!response.ok) throw Error();
  return response.json();
}
const studies = [
  ["7b","PostgreSQL read visibility","Trace coverage, observer cost and offline cache reuse"],
  ["7a","Frozen PostgreSQL pages","Two independent exports · Byte-for-byte verification"],
  ["5c","Linux read accounting","Memory pressure, direct reads and alignment"],
  ["5b","Shared object reads","Cost, latency and fairness · 24 profiles × 5 seeds"],
  ["5a","PostgreSQL 19 under pressure","Memory, hot lookups and concurrent scans"],
  ["4g","Rust and Blood","Rust retained · Blood on hold"],
  ["e7","Scaling to three machines","Throughput and machine-hours"],
  ["e6","Sustained experiments","Protected lookups and replication"]
];
const roles = [["North","Windows · Coordinator"],["West","Windows · Worker"],["South","macOS · ARM64"]];
const reasons = {activity:"Household activity",cpu:"CPU load",display:"Display in use",
  disk:"Disk space",memory:"Memory pressure",power:"Power or lid",controller:"Serving",
  unknown:"Activity unknown",busy:"Work detected",idle:"Idle check passed",
  gap:"Sampling gap",runner:"CI job",andar:"Benchmark",build:"Build",install:"Installation",
  media:"Media playback or encoding",python:"Python process",vm:"Other virtual machine",
  review:"Independent review",window:"Waiting for a quiet window"};
const age = at => Math.floor(Date.now()/1000)-at;
const fresh = at => Number.isInteger(at) && age(at)>=-5 && age(at)<180;
const when = at => new Date(at*1000).toLocaleString("en-GB",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit",second:"2-digit"});

function duration(s) {
  return Math.floor(s/60)+"m "+(s%60)+"s";
}
const phaseTitle = id => id==="7d"?"7d offline":id;
function estimate(job) {
  if(job.state!=="running" || !fresh(job.at)) return "";
  const elapsed=job.at-job.since-(job.wait??0);
  if(job.done<2 || job.done>=job.total || elapsed<1) return "ETA unknown · too few observations";
  const seconds=Math.round(elapsed*(job.total-job.done)/job.done);
  return "About "+duration(seconds)+" left · low confidence, assumes steady progress";
}
function journal(rows) {
  $("operations").hidden=false;
  $("opSummary").textContent=rows?rows.filter(r=>r.state==="interrupted").length+" interruptions":"Unavailable";
  table("opRows",["Last report","Machine","Phase","State","Progress","Observed wait","Disk MiB","Read MiB","Write MiB"],
    (rows??[]).map(r=>[when(r.at),r.node,phaseTitle(r.study),
      ["running","waiting","paused"].includes(r.state)&&!fresh(r.at)?"stale":r.state,
      r.done+" / "+r.total,r.wait==null?"—":duration(r.wait),
      ...[r.disk,r.reads,r.writes].map(n=>n==null?"—":fmt(n))]));
}
function machines(data, current, tasks, observations) {
  $("fleet").replaceChildren(...roles.map(([name,role], i) => {
    const card = el("article",undefined,"machine");
    const detail = data?.machines?.[name.toLowerCase()], row = detail?.sample;
    const signal = current ? detail?.reachable : null;
    const live = signal===true && fresh(row?.at);
    const legacy = current && data && !data.machines;
    const online = legacy ? (i ? data.peers?.[i-1] : true) : signal;
    const label = live ? "Online" : online===false ? "Offline" :
      legacy && online ? (i?"On tailnet":"Serving") : row ? "Stale" : "Unknown";
    card.append(el("b",name),el("small",role),
      el("span",label,"status "+(live||legacy&&online?"good":online===false?"bad":"")));
    const body = el("div",undefined,"sample");
    if (row) body.append(el("small","Last contact · "+when(row.at)));
    if (live) {
      body.append(el("strong",reasons[row.reason]||"Unknown"));
      for (const [title,note,value] of [
        ["CPU",row.cpu==null?"Unknown":fmt(row.cpu)+"%",row.cpu],
        [i===2?"Free + inactive":"Available",fmt(row.free/1024)+" / "+fmt(row.total/1024)+" GiB",100*row.free/row.total]]) {
        const line=el("div",undefined,"gauge");
        line.append(el("span",title),el("b",note));
        const meter=el("meter");
        meter.setAttribute("aria-label",title+" · "+name);
        meter.max=100;
        meter.value=value??0;
        body.append(line);
        if (value!=null) body.append(meter);
      }
      const list=el("div",undefined,"tools");
      for(const [key,title] of [["rust","Rust"],["python","Python"],["docker","Host Docker"]]) {
        const state=row.tools[key];
        list.append(el("small",title+" · "+state,state==="available"?"good":""));
      }
      body.append(list);
    }
    const vm=row?.vm_check;
    if (vm) body.append(el("small","Ubuntu VM · Docker "+vm.version+" · passed and shut down · "+when(vm.at)));
    const task=tasks?.[name.toLowerCase()];
    const observed=observations?.find(r=>r.node===name.toLowerCase());
    const job=[observed,task,row?.job].filter(Boolean).sort((a,b)=>b.at-a.at)[0];
    if (job) {
      const ended=["failed","finished","recorded","interrupted"].includes(job.state);
      const state=ended||live&&fresh(job.at)?job.state:"last reported";
      body.append(el("small",phaseTitle(job.study).toUpperCase()+" · "+state+" · "+job.done+"/"+job.total+" · "+when(job.at)));
      if(job.cause) body.append(el("small","Reported reason · "+reasons[job.cause]));
      if(job===row?.job && job.since) {
        body.append(el("small",job.wait==null?"Wait unmeasured":"Observed wait "+duration(job.wait)));
        if(job.state==="recorded") body.append(el("small","Capture complete · Verdict pending"));
        const note=live && job.wait!=null ? estimate(job) : "";
        if(note) body.append(el("small",note));
      }
      if(job===observed) {
        const note=live?estimate(job):"";
        body.append(el("small","Job observation only"));
        if(note) body.append(el("small",note));
        if(job.disk!=null) body.append(el("small","Job files · "+fmt(job.disk/1024,2)+" GiB"));
      }
      if(job===task) body.append(el("small","Observed "+duration(task.at-task.since)+
        " · Observed wait "+duration(task.wait)+" · Interruptions "+task.interruptions));
    } else if (live) body.append(el("small","No task report"));
    if(tasks===null) body.append(el("small","Local tasks unavailable","bad"));
    card.append(body);
    return card;
  }));
}
const recent = [
  ["7d.8b","Can one reader cover for another?","8,569 misses fell to zero · Simultaneous restarts still overflow"],
  ["7d.8","Why the queue fills","One delayed producer fixed offline · Reader stalls still lose pages"],
  ["7d.7","Continuous load","2/3 stages passed · The pool filled in second 764 of the hour trial"],
  ["7d.7b","Transaction decisions","Two expected commits · No live bytes"],
  ["7d.6","Process handoff","10/15 passed · Five runs missed the start deadline"],
  ["7d.6c","Source lifetime","Open · A savepoint rollback let a writer through"],
  ["7d.5","Live pilot decision","Blocked · Protect the source and prevent saturation"],
  ["7d.4d","PostgreSQL verification window","Verified metadata · Worker completions crossed process boundaries"],
  ["7d.4c","Can a frozen page change?","Negative · A rolled-back row lock changed a frozen heap under SHARE"],
  ["7d.4","Scheduled load","15 of 15 passed · Explore coverage by producer and read size"],
  ["7d.3","Earlier live decision","Blocked · Coverage, copy safety and source identity remain open"],
  ["7d.2","Queue under load","Incomplete · The 4 MiB pool matched 31.25% at 16 producers"],
  ["7d.1","Concurrent ownership","Verified offline · Two architectures reproduced the fault checks"],
  ["7d","Page retention","Blocked · 93.09% of batches exceed the proposed copy queue"],
  ["7c.3","Repeat SQL forwarding","8 of 8 within budget · Six negative medians"],
  ["7c.2b","Restart stability","Verified · Both independent boots passed"],
  ["7c.2","Restart calibration","Stopped · One boot completed, two attempts refused"],
  ["7c.1","SQL forwarding cost","7 of 8 within budget · Stock drift reached 14.13%"],
  ["6b.1","Adaptive cache admission","0 of 32 model checks passed · Five file budgets verified"],
  ["6b","RAM and SSD budgets","Explore the cost of caching a scan"],
  ["6a.2","Shared file handles","macOS p99 improved but throughput fell 20.90%"],
  ["6a.1","Keeping files open","Faster point reads · Range regressions"]
];
function catalog(ids) {
  links("list",studies.filter(([id])=>ids.includes(id)),dashboardRoot);
}
function links(target,items,root) {
  $(target).replaceChildren(...items.map(([id,title,info])=>{
    const link = el("a",undefined,"row");
    link.href = root+id+"/";
    const detail = el("div");
    detail.append(el("b",title),el("small",info));
    link.append(el("strong",id.startsWith("e") ? id.toUpperCase() : id), detail);
    return link;
  }));
}
async function milestones() {
  const rows=await read(dashboardRoot+"roadmap.json");
  const active=rows.filter(r=>r[2]==="Active");
  const focus=active.length ? active : rows.filter(r=>r[2]==="Planned").slice(0,1);
  $("milestone").textContent=focus.map(([track,id,state,detail])=>
    [state,track,phaseTitle(id),detail].join(" · ")).join(" · ");
  for (const track of ["Storage","Platform"]) {
    const ul=el("ol",undefined,"track");
    for(const [,id,state,detail] of rows.filter(r=>r[0]===track)) {
      const li=el("li",undefined,state.toLowerCase());
      li.append(el("b",id+" · "+state),el("span",detail));
      ul.append(li);
    }
    $("tracks").append(el("h3",track),ul);
  }
}
async function historyView() {
  const events=await read(dashboardRoot+"history.json");
  if (!events.length) return;
  $("history").hidden=false;
  const filter=$("layer");
  for(const name of new Set(events.map(e=>e.layer))) filter.add(new Option(name,name));
  const draw=()=>{
    const rows=events.filter(e=>!filter.value||e.layer===filter.value);
    $("timeline").replaceChildren(...rows.map(e=>{
      const item=el("div",undefined,"finding");
      const source=el("a",e.key.toUpperCase()+" · "+e.layer);
      source.href=dashboardRoot+e.key+"/";
      const what=el("div");
      what.append(source,el("small",e.day));
      const info=el("div");
      info.append(el("b",e.title),el("small",e.reference));
      const result=el("div");
      if(e.band) result.append(metric("",e.band));
      result.append(el("small",[e.value,e.verdict].filter(Boolean).join(" · ")));
      const archive=el("a","Snapshot");
      archive.href=dashboardRoot+"history/"+e.key+"/"+e.source+".json";
      archive.download=e.key+"-"+e.day+".json";
      what.append(archive);
      item.append(what,info,result);
      return item;
    }));
  };
  filter.onchange=draw;
  draw();
}
const seriesLabels = {"sync-8":"Sync · 8", "sync-128":"Sync · 128",
  "worker-8":"Worker · 8", "worker-128":"Worker · 128"};
const stops = {busy:"Other work",active:"User activity",unknown:"Activity unknown",gap:"Sampling gap"};
async function forwarding() {
  const box=$("matrix"), list=$("series"), note=$("matrixNote");
  box.hidden=false;
  try {
    const {units,rehearsal}=await read("/forwarding.json");
    $("matrixTitle").textContent="7c.1 · "+(rehearsal?"Local rehearsal":"Forwarding journals");
    const states={missing:"No journal",invalid:"Check journal",recorded:"Recorded",
      empty:"No receipts yet",incomplete:"Partial log",stale:"No recent receipts",...stops};
    let recorded=0;
    const cards=Object.entries(seriesLabels).map(([id,label])=>{
      const {state,attempt,done,prior}=units[id];
      const card=el("div",undefined,"sheet");
      const title=el("div",undefined,"line");
      title.append(el("strong",label),el("small",(done??"–")+" / 24"));
      const bar=el("progress");
      bar.max=24;
      bar.value=done??0;
      bar.setAttribute("aria-label",label+" recorded members");
      const warning=stops[state]||state==="invalid"||state==="stale";
      const detail=(attempt?"Attempt "+attempt+" · ":"")+states[state];
      card.append(title,bar,el("small",detail,warning?"bad":""));
      if(prior) card.append(el("small","First stopped · "+stops[prior],"bad"));
      if(state==="recorded") recorded++;
      return card;
    });
    list.replaceChildren(...cards);
    $("matrixCount").textContent=recorded+" of 4 series recorded";
    note.textContent=(rehearsal?"Simulated host checks. No official results. ":"Journal counts alone cannot qualify a run. ")+
      "Counts show completed log entries in the latest attempt. Each series has 12 pairs.";
  } catch {
    list.replaceChildren();
    $("matrixCount").textContent="";
    note.textContent="Journal status unavailable.";
  }
}
function scheduledLoad(processes=false) {
  // One fixed-seed observation per rate. Do not mix with five-run costs.
  const full = n=>Array(16).fill(n);
  const runs = processes ? {
    5000:[72,full(1088),full(128)],
    20000:[205,full(1088),full(128)],
    100000:[512,[763,757,713,850,702,610,837,738,768,707,834,791,865,707,648,724],
      [111,104,104,99,94,98,97,94,95,86,91,92,92,79,72,81]],
    500000:[512,[185,358,189,188,154,153,163,143,196,178,152,148,252,116,133,140],
      [72,60,53,48,42,36,32,23,21,20,29,15,14,10,11,6]]
  } : {
    5000:[90,full(1088),full(128)],
    20000:[302,full(1088),full(128)],
    100000:[512,[1033,1049,1050,1047,1041,1043,1045,1047,1037,1042,1039,1011,1027,1029,1018,1031],
      [124,122,122,121,123,123,123,124,121,121,122,123,122,121,120,123]],
    500000:[512,[540,466,373,357,694,661,504,476,634,517,599,559,723,576,608,537],
      [93,88,85,84,78,81,71,73,66,66,73,72,62,51,50,51]]
  };
  function render() {
    const [peak,readers,widths]=runs[$("offerRate").value];
    const byWidth=$("serviceView").value==="width";
    const total=byWidth?128:1088;
    const matched=readers.reduce((a,b)=>a+b,0);
    const number=n=>n.toLocaleString("en-US");
    $("serviceSummary").textContent=number(matched)+" / 17,408 pages matched · "+
      number(17408-matched)+" missed · Peak "+peak+" / 512 slots";
    $("serviceBars").replaceChildren(...(byWidth?widths:readers).map((count,i)=>{
      const item=el("div"),bar=el("progress");
      const label=byWidth?(i===0?"1 page":(i+1)+" pages"):"Reader "+(i+1);
      bar.max=total; bar.value=count; bar.setAttribute("aria-label",label+" coverage");
      item.append(el("span",label),bar,el("span",number(count)+" / "+number(total)));
      return item;
    }));
  }
  $("offerRate").onchange=render;
  $("serviceView").onchange=render;
  render();
  if (processes) {
    $("processService").append($("offerRate").closest(".service-controls"),$("serviceSummary"),$("serviceBars"));
    table("processCost",["Producers","Passed","Pages/s","p50 / p95 / p99 µs","CPU ms"],[
      [1,"5/5","170,034","17.6 / 33.2 / 46.7","109 / 219"],
      [4,"5/5","169,997","19.2 / 36.5 / 45.5","438 / 219"],
      [16,"0/5","169,850","266 / 1,572.6 / 2,104.1","1,500 / 219"]
    ]);
    table("processLag",["16 producers","Run 1","Run 2","Run 3","Run 4","Run 5"],[
      ["Threads",0.202,0.543,0.026,0.036,0.274],
      ["Processes",1.004,1.854,1.279,1.077,1.663],
      ["Sleep diagnostic",0.332,0.302,0.295,0.301,0.296]
    ]);
    return;
  }
  table("scheduledCost",["Producers","Peak slots","Pages/s","p50 / p95 / p99 µs","CPU ms","Peak MiB"],[
    [1,30,"170,065","14.6 / 37.7 / 52.5","109 / 16","8.81"],
    [4,59,"170,064","15.2 / 43.1 / 54.1","375 / 0","9.23"],
    [16,302,"170,062","13.3 / 53.9 / 1,080.3","1,672 / 31","11.15"]
  ]);
}
// Only reviewed aggregate projections from lab.continuous --summary.
const endurance = [{"commit_bound":12837888,"drain":0,"failure":null,"global_peak":347,"matched":51000000,"means":[0.8067,108.7633,110261.3333,1.61],"measured":300,"minutes":[[24,319,351300,7],[21,347,337100,6],[19,328,301100,5],[17,329,322300,6],[18,325,586400,6]],"offered":51000000,"passed":true,"private_growth":-110592,"refused":0,"target":300,"worst":[24,347,586400,7]},{"commit_bound":19252224,"drain":0,"failure":null,"global_peak":369,"matched":153000000,"means":[0.53,101.0733,113176.3333,1.7367],"measured":900,"minutes":[[16,317,446500,7],[16,315,321300,6],[15,309,318200,8],[16,332,287200,7],[11,304,321600,7],[17,369,348400,6],[17,363,342600,6],[17,343,309600,5],[19,353,344600,6],[20,338,354900,6],[18,310,312200,6],[18,347,316700,6],[18,338,306400,6],[24,289,386000,6],[18,362,476400,5]],"offered":153000000,"passed":true,"private_growth":-86016,"refused":0,"target":900,"worst":[24,369,476400,8]},{"commit_bound":31757312,"drain":1,"failure":764,"global_peak":512,"matched":129879532,"means":[0.7736,103.127,117854.5812,1.7343],"measured":764,"minutes":[[15,320,405100,5],[19,331,360800,6],[17,296,351300,5],[21,395,322100,5],[17,339,436100,6],[20,350,316200,8],[16,331,317400,7],[21,367,373300,7],[27,406,310100,6],[20,347,341300,6],[18,363,357200,7],[21,337,298700,6],[100,512,293700,7]],"offered":129880000,"passed":false,"private_growth":-45056,"refused":54,"target":3600,"worst":[100,512,436100,8]}];

function enduranceView() {
  const stage=$("stage"), measure=$("measure"), slider=$("inspectMinute");
  const comma=n=>n.toLocaleString("en-US");
  const ms=n=>Number((n/1e6).toFixed(4))+" ms";
  for(const [i,row] of endurance.entries()){
    stage.add(new Option(row.target/60+" min · "+(row.passed?"Passed":"Stopped"),String(i)));
  }
  stage.value=String(endurance.length-1);
  if (endurance.at(-1).global_peak===512) measure.value="1";
  function render(reset) {
    const row=endurance[Number(stage.value)], minutes=row.minutes, metric=Number(measure.value);
    slider.max=minutes.length;
    if(reset) slider.value=minutes.length;
    const pos=Number(slider.value)-1;
    const limit=[200,512,5000000,null][metric];
    const max=Math.max(1,...minutes.map(m=>m[metric]));
    const number=n=>metric===2?ms(n):comma(n);
    const unit=[" late starts"," occupied slots"," finish delay"," pending"][metric];
    $("stageSummary").classList.toggle("bad",!row.passed);
    $("stageSummary").textContent=(row.passed?"Passed":"Stopped")+" · "+row.measured+" / "+row.target+
      " seconds · "+comma(row.matched)+" of "+comma(row.offered)+" pages matched · "+comma(row.refused)+" refused requests"+
      (row.failure?" · First failure in second "+row.failure+" · Drain excluded ("+row.drain+" s)":"");
    $("windowStats").textContent=measure.selectedOptions[0].textContent+" per second · Mean "+
      number(row.means[metric])+" · Worst "+number(row.worst[metric]);
    $("stageBudget").textContent="Peak "+row.global_peak+" / 512 slots · Commit bound "+
      (row.commit_bound/1048576).toFixed(2)+" MiB including the mapping · "+
      (row.private_growth===null?"Growth unmeasured":"Private change "+(row.private_growth/1048576).toFixed(2)+" MiB");
    $("scale").textContent="Scale 0–"+number(max)+(limit?" · "+(metric===1?"Capacity ":"Limit ")+number(limit):"");
    $("endMinute").textContent="Minute "+minutes.length;
    const observed=Math.min(60,row.measured-pos*60);
    const [late,peak,tail,pending]=minutes[pos];
    $("minuteDetail").textContent="Minute "+(pos+1)+(observed<60?" ("+observed+" seconds)":"")+" · "+late+" late starts · "+peak+
      " slots · "+ms(tail)+" finish delay · "+pending+" pending";
    const graphic=document.createElementNS("http://www.w3.org/2000/svg","svg");
    graphic.setAttribute("viewBox","0 0 600 120");
    graphic.setAttribute("role","img");
    graphic.setAttribute("aria-label","Worst second per minute. Maximum "+number(row.worst[metric])+unit);
    const width=600/minutes.length;
    for(const [i,minute] of minutes.entries()) {
      const value=minute[metric],h=120*value/max;
      const bar=document.createElementNS(graphic.namespaceURI,"rect");
      const failed=limit && (value>limit || (metric===1 && value===limit));
      for(const [k,v] of Object.entries({x:i*width+1,y:120-h,width:width-2,height:h,
          fill:failed?"#a23a20":i===pos?"#006955":"#86c0b4"})) bar.setAttribute(k,v);
      const title=document.createElementNS(graphic.namespaceURI,"title");
      title.textContent="Minute "+(i+1)+" · "+number(value)+unit;
      bar.append(title);
      graphic.append(bar);
    }
    graphic.onclick=event=>{
      const bounds=graphic.getBoundingClientRect();
      slider.value=1+Math.floor((event.clientX-bounds.left)/bounds.width*minutes.length);
      render(false);
    };
    $("trend").replaceChildren(graphic);
  }
  stage.onchange=()=>render(true);
  measure.onchange=slider.oninput=()=>render(false);
  render(true);
}

function readerResults() {
  table("readerLoss",["Pause","Private lanes","With help"],[
    ["None","0","0"],["One producer","0","0"],["One reader","8,569","0"],["All producers","6,158","7,745"]]);
  $("readerChange").replaceChildren(metric("p99 latency",[-1.32,-0.15,2.88]),
    metric("Pages/s",[0.023,0.024,0.064]));
  const counts=[[624,484,155,0],[1223,866,438,75],[1376,994,858,184],
    [1420,1003,1003,252],[1437,1022,1022,410]];
  const draw=()=>{
    const values=counts[$("burstAt").selectedIndex];
    $("burstCounts").replaceChildren(...["Issued","Published","Released","Refused"].map((label,i)=>{
      const row=el("div"), bar=el("progress");
      bar.max=1500;
      bar.value=values[i];
      bar.setAttribute("aria-label",label+" pages");
      row.append(el("small",label),bar,el("b",values[i].toLocaleString("en-US")));
      return row;
    }));
  };
  $("burstAt").onchange=draw;
  draw();
}

function localResults() {
  if (studyPath==="experiments/7d.8b/") readerResults();
  if (studyPath==="experiments/7d.8/") {
    $("laneGain").replaceChildren(metric("1 producer",[66.24,66.26,66.77]),
      metric("16 producers",[70.62,70.93,71.11]));
    table("laneLoss",["8 ms pause","Original check","Grouped check"],[
      ["One producer","0","0"],["All producers","3,752","1,779"],["One reader","1,635","1,723"]]);
  }
  const passed=endurance.filter(r=>r.passed).length;
  if (studyPath==="experiments/7d.7/") enduranceView();
  $("durabilityGate").classList.toggle("bad",passed<endurance.length);
  $("durabilityGate").textContent=passed+"/3 endurance stages passed · Synthetic process queue";
  if (studyPath==="experiments/7d.4/") scheduledLoad();
  if (studyPath==="experiments/7d.6/") scheduledLoad(true);
  for(const [stage,text,done,total] of [
    ["6a.2","Handle sweeps",2,2],["6b.1","File budgets",5,5],
    ["7c.2b","Restart boots",6,6],["7c.3","SQL cost checks",8,8],["7d.1","Architectures",2,2],
    ["7d.2","Runs reconciled",54,54],["7d.4","Scheduled checks",15,15],
    ["7d.4d","Read paths",2,2],["7d.6","Process checks",10,15],
    ["7d.6","Fault checks",12,12],["7d.7","Fresh arrivals",15,15],["7d.7","Endurance stages",passed,3],["7d.5","Live comparisons",0,1]]) {
    const cell=el("div"),bar=el("progress");
    bar.max=total; bar.value=done; bar.setAttribute("aria-label",stage+" "+text);
    cell.append(el("b",stage+" · "+done+"/"+total),bar,el("span",text));
    $("gates").append(cell);
  }
  table("queueWork",["Producers","Coverage","During load","After drain","Refused reads","Lost pages"],[
    [1,"99.80%","172,050","173,734",29,346],
    [4,"90.67%","156,089","157,836","1,387","16,244"],
    [16,"31.25%","52,284","54,392","12,232","119,688"]
  ]);
  table("queueCost",["Producers","Pool mean / peak","Pages/s","p50 / p95 / p99 µs","CPU ms","Peak MiB"],[
    [1,"306.3 / 512","1,929,281","155 / 206 / 240","31.25 / 15.62","8.59"],
    [4,"479.6 / 512","2,952,506","144 / 342 / 420","62.50 / 31.25","9.32"],
    [16,"488.7 / 512","1,733,199","221 / 1,553 / 1,812","0 / 0","10.93"]
  ]);
  table("restartPairs",["Boot","Pause","First cold","Worst cold","Worst stream"],[
    ["1 · A","None","0.860%","2.411%","1.414%"],
    ["2 · B","2 s","0.485%","1.629%","1.781%"],
    ["3 · B","2 s","0.306%","1.647%","2.918%"],
    ["4 · A","None","2.268%","3.199%","4.599%"],
    ["5 · Validation","2 s","1.395%","3.502%","1.778%"],
    ["6 · Validation","2 s","0.121%","2.665%","2.999%"]
  ]);
  $("handleTails").append(metric("Windows · p99",[-14.5,5.05,17.3]),metric("macOS · p99",[52.0,54.46,58.2]));
  const files=()=>{
    const k=$("physicalBudget").selectedIndex, n=4*2**k;
    $("fileCase").textContent=(k===4?"Windows":"macOS")+" · "+n+" shards · "+
      fmt(n*320/1024,2)+" GiB of source pages · two passes";
    table("filePolicies",["Policy","Source MiB","Cache reads MiB","Cache writes MiB"],
      [["LRU",144,128,144],["Bypass",272,0,16],["Second touch",272,0,144],["Adaptive",272,0,144]]
        .map(([name,...counts])=>[name,...counts.map(x=>fmt(x*n))]));
  };
  const costsBySplit=()=>{
    const i=$("sourcePrice").selectedIndex;
    table("adaptiveCosts",["RAM / SSD","Median saving","Worst loss"],
      [["2 / 10 GiB",[-6.57,-1.72],[21.68,5.56]],["4 / 8 GiB",[-7.66,-2.09],[24.27,6.55]],
       ["8 / 4 GiB",[-13.82,-4.05],[43.84,12.51]]].map(([label,gain,loss])=>[label,pct(gain[i]),fmt(loss[i],2)+"%"]));
  };
  $("physicalBudget").onchange=files; files();
  $("sourcePrice").onchange=costsBySplit; costsBySplit();
  const costs=[["sync-8 stream",0.09,[-2.14,-1.71,-1.63],"within budget"],
    ["sync-8 cold",14.13,[-2.44,-1.82,-1.34],"inconclusive"],
    ["sync-128 stream",0.5,[-0.76,-0.72,-0.11],"within budget"],
    ["sync-128 cold",0.97,[-1.41,-1.4,-0.01],"within budget"],
    ["worker-8 stream",2.59,[-1.03,1.14,4.71],"within budget"],
    ["worker-8 cold",0.68,[2.47,2.91,3.63],"within budget"],
    ["worker-128 stream",3.09,[-1.84,-1.62,-0.93],"within budget"],
    ["worker-128 cold",0.29,[-2.53,-1.95,-1.7],"within budget"]];
  table("sqlGate",["Method · KiB · profile","Verdict","Stock drift","Median","Middle half"],
    costs.map(([key,drift,[low,mid,high],state])=>
      [key,state,fmt(drift,2)+"%",pct(mid),pct(low)+" to "+pct(high)]));
  for (const [i,row] of Array.from($("sqlGate").querySelectorAll("tbody tr")).entries()) {
    row.cells[1].className=costs[i][3]==="within budget"?"good":"bad";
  }
  // Rounded for display after the signed cost gates were evaluated offline.
  const repeat=[
    [0.89,-4.89,-1.66,-1.48], [0.19,-3.33,-2.99,-2.94],
    [1.98,-3.60,-1.94,-1.40], [0.48,-1.28,-0.26,0.03],
    [1.26,2.39,2.76,4.68], [0.06,0.13,6.17,6.84],
    [1.21,-2.18,-1.63,-1.27], [0.74,-2.40,-2.01,-1.52]
  ];
  table("confirmationGate",["Method · KiB · profile","1 Jan drift","2 Jan drift","2 Jan median","Middle half"],
    repeat.map(([drift,low,mid,high],i)=>
      [costs[i][0],fmt(costs[i][1],2)+"%",fmt(drift,2)+"%",pct(mid),pct(low)+" to "+pct(high)]));
  for (const [i,row] of Array.from($("confirmationGate").querySelectorAll("tbody tr")).entries()) {
    row.cells[3].className=repeat[i][2]>0?"good":"bad";
  }
  $("reuseBands").replaceChildren(
    el("h3","Windows · x86-64"),
    metric("1 reader · 64 slots",[77.73,77.96,78.48]),
    metric("16 readers · 64 slots",[82.20,82.73,82.99]),
    metric("4 readers · 1 slot",[-295.98,-289.46,-288.74]),
    el("h3","macOS · ARM64"),
    metric("1 reader · 64 slots",[44.94,45.79,45.95]),
    metric("16 readers · 64 slots",[81.73,82.18,83.38]),
    metric("16 readers · 1 slot",[-332.90,-324.60,-323.36]));
  // Reviewed per-trace payload totals in MiB from experiments/tier-study.md.
  const cases={disk:[722,376,195.5],once:[361,195.5,195.5],ram:[240,75,75],
    over:[1204,617,617],reuse:[1083,556.5,195.5]};
  const draw=()=>{
    const [direct,ram,tier]=cases[$("tierCase").value];
    const saved=ram-tier;
    $("tierResult").textContent=fmt(saved)+" MiB saved at the source versus RAM alone. "+
      fmt(tier)+" MiB written to the cache. No latency estimate.";
    table("tierValues",["Reader","Source MiB","SSD reads MiB","SSD writes MiB"],
      [["Direct",fmt(direct),0,0],["RAM",fmt(ram),0,0],["RAM + SSD",fmt(tier),fmt(saved),fmt(tier)]]);
  };
  // Fixed 25 GiB model. RAM source, tier source and cache writes, in GiB.
  const fixed=[
    [[96,96,96],[96,96,48],[96,96,48]],
    [[96,96,96],[96,49,1],[96,49,1]],
    [[96,49,49],[96,49,1],[96,49,1]],
    [[96,49,49],[49,49,1],[49,49,1]],
    [[49,49,49],[49,49,1],[49,49,1]],
    [[49,49,49],[49,49,1],[49,49,1]],
    [[49,25,25],[49,49,1],[49,49,25]]
  ];
  const capacity=()=>table("fixedValues",["Scan admission","RAM source GiB","Tier source GiB","Tier writes GiB"],
    fixed[$("budget").selectedIndex].map((counts,i)=>[["Immediate","Bypass","Second touch"][i],...counts]));
  $("budget").onchange=capacity;
  capacity();
  $("tierCase").onchange=draw;
  draw();
}
async function overview() {
  const view=studyPath.split("/").at(-2)||"overview";
  const detail=recent.find(([id])=>id===view);
  const title=detail ? view+" · "+detail[1] :
    {overview:"Research overview",machines:"Machine status",roadmap:"Project roadmap",experiments:"Experiments"}[view];
  document.title=title+" · AndarDB";
  document.querySelector("#home h1").textContent=title;
  for (const node of document.querySelectorAll("[data-view]"))
    node.hidden=!node.dataset.view.split(" ").includes(view);
  for (const link of document.querySelectorAll("nav a:not(.brand)"))
    if (link.pathname===dashboardRoot+(detail?"experiments/":studyPath)) link.setAttribute("aria-current","page");
  $("back").hidden=!detail;
  $("home").hidden=false;
  if (view==="overview") $("stageCount").textContent=endurance.filter(r=>r.passed).length+" of 3 endurance stages passed";
  if (detail || view==="roadmap") localResults();
  if (view==="experiments") links("recent",recent,dashboardRoot+"experiments/");
  let tasks, observations, latest=null, seen=0, busy=false, failures=0, timer;
  function paint() {
    const current=latest && Date.now()-seen<90000 && (!latest.machines || fresh(latest.checked));
    $("health").textContent=current?"Connected":"Status stale";
    $("health").className=current?"good":"bad";
    $("sample").textContent=latest?.checked?"Checked "+when(latest.checked):"No current signal";
    machines(latest,current,tasks,observations);
  }
  async function check() {
    if (busy||document.hidden) return;
    busy=true;
    clearTimeout(timer);
    if (view==="machines" && dashboardRoot==="/" && document.body.hasAttribute("data-matrix")) forwarding();
    try {
      if (dashboardRoot==="/" && document.body.hasAttribute("data-tasks")) {
        tasks=await read("/tasks.json").catch(()=>null);
      }
      if (dashboardRoot==="/" && document.body.hasAttribute("data-operations")) {
        observations=await read("/operations.json").catch(()=>null);
        if(view==="machines") journal(observations);
      }
      const data=await read("/status.json");
      if (!Array.isArray(data.studies)) throw Error();
      latest=data;
      if (!document.hidden) $("check-edition")?.dispatchEvent(new CustomEvent("sample",{detail:data.checked}));
      seen=Date.now();
      failures=0;
      if (!data.machines) catalog(data.studies);
    } catch {
      seen=0;
      failures++;
    } finally {
      busy=false;
      paint();
      timer=setTimeout(check,Math.min(300000,30000*2**Math.min(4,failures)));
    }
  }
  const route=()=>{if(location.hash==="#workers") location.replace(dashboardRoot+"5a/#workers");};
  route();
  window.addEventListener("hashchange",route);
  catalog(studies.map(s=>s[0]));
  if(view==="roadmap") milestones().catch(()=>$("tracks").textContent="Roadmap unavailable.");
  if(view==="experiments") historyView().catch(()=>{$("history").hidden=false;$("timeline").textContent="History unavailable.";});
  machines(null,false);
  setInterval(paint,15000);
  document.addEventListener("visibilitychange",()=>{if (!document.hidden){paint();check();}});
  await check();
}
const fmt = (n, digits=1) => n == null ? "—" : n.toLocaleString("en-US",{maximumFractionDigits:digits});
const pct = n => n == null ? "—" : (n>0?"+":"")+fmt(n,2)+"%";
const ms = us => us == null ? "—" : fmt(us/1000,3);
function table(id, headers, rows) {
  const result = el("table");
  const head = result.createTHead().insertRow();
  head.append(...headers.map(label=>el("th",label)));
  const body = result.createTBody();
  for (const cells of rows) body.insertRow().append(...cells.map((v,i)=>el(i?"td":"th",v)));
  (typeof id==="string" ? $(id) : id).replaceChildren(result);
}
function metric(label,[low,n,high]) {
  const row = el("div",undefined,"metric");
  const value = el("b",pct(n),n<0?"bad":n>0?"good":"");
  value.append(el("small",pct(low)+" to "+pct(high)));
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 200 10");
  svg.setAttribute("preserveAspectRatio","none");
  svg.setAttribute("aria-hidden","true");
  const width = Math.min(100,Math.abs(n));
  for (const [x,w,color] of [[n<0?100-width:100,width,n<0?"#ba4527":"#00846a"],[99.7,0.6,"#536969"]]) {
    const rect = document.createElementNS(svg.namespaceURI,"rect");
    for (const [key,v] of Object.entries({x,width:w,height:10,fill:color})) rect.setAttribute(key,v);
    svg.append(rect);
  }
  row.append(el("span",label),svg,value);
  return row;
}
const names = {alone:"No report",point:"Point · 8 KiB",range:"Range · 128 KiB",bypass:"Bypass · 128 KiB",prefer:"Bypass + priority · 128 KiB"};
const nameOf = key => names[key] || "Range · "+key.split("-")[1]+" KiB";
const metrics = {cost:"Total cost",gets:"GETs",bytes:"Wire bytes",p99:"Lookup p99",throughput:"Lookup rate",worst:"Worst DB p99",rate:"Worst DB rate",tiny:"Tiny DB p99",wake:"Sleeper p99"};
const describe = key => key.replace(/^db(\d+)-d(\d+)$/,"$1 databases · depth $2")
  .replace(/^ms-(\d+)$/,"Latency · $1 ms").replace(/^mib_s-(\d+)$/,"Bandwidth · $1 MiB/s")
  .replace(/^cache_mib-(\d+)$/,"Cache · $1 MiB").replace(/^fault-(\d+)-r(\d+)$/,"Faults · $1% · retries $2")
  .replace("workload-","Report / lookups · ").replace("depth-","Depth · ");
async function model() {
  $("home").hidden = true;
  $("model").hidden = false;
  document.title = "5b · AndarDB";
  const data = await read("./progress.json");
  $("receipt").textContent = "Virtual model · "+data.recorded+" / "+data.planned+" matched runs · "+data.latest.slice(0,10)+" UTC";
  const profile = $("profile"), arm = $("arm"), ref = $("reference"), seed = $("seed");
  for (const key of Object.keys(data.panels)) profile.add(new Option(describe(key),key));
  profile.value = "db100-d16";
  for (let i=0;i<5;i++) seed.add(new Option(String(51001+i),String(i)));
  function show() {
    const rows = data.panels[profile.value];
    const selected = rows.find(row=>row.arm===arm.value);
    const comparison = selected[ref.value], bands = comparison.bands;
    $("verdict").textContent = comparison.reasons.includes("incomplete") ? "Incomplete · No savings claim" :
      comparison.reasons.length ? "No broad recommendation" : "Meets this comparison only";
    $("caution").textContent = comparison.reasons.join(" · ").replace("unresolved","Insufficient per-database evidence")
      .replace("report limit","Report late or unfinished").replace("cost target","Cost target missed");
    $("changes").replaceChildren(...Object.entries(metrics).map(([k,label])=>metric(label,bands[k])));
    table("totals",["Median","Cost","Cost / useful MiB","GETs","Wire MiB","Useful MiB","p99 ms","Lookups/s","Report ms","Retries","Failed pages","Complete"],
      rows.map(r=>[nameOf(r.arm),fmt(r.cost),fmt(r.per_mib),fmt(r.gets),fmt(r.bytes/1048576),fmt(r.useful/1048576),ms(r.p99),fmt(r.rate,3),ms(r.scan_us),fmt(r.retries),fmt(r.failed_pages),r.complete+"/5"]));
    $("recovery").textContent = "Aggregate recovery after report vs no report, by seed · "+selected.recovery.map(v=>typeof v==="number"?v+" s":v).join(" / ")+". Requires three consecutive qualifying seconds.";
    const effect = comparison.pairs[Number(seed.value)];
    $("coverage").textContent = effect.sparse+" active databases lack paired p99 or rate coverage. Costs cover the whole trace. Service counts cover exposure.";
    const labels = ["Worst p99","Worst rate","Tiny","Sleeper"];
    table("tenant",["Selection","DB","Strategy","Cost","Offered","Samples","p99 ms","Done","Rate/s","Misses","Rereads","Failed","Recovery (s)"],
      effect.service.flatMap((pair,i)=>pair ? pair.map(r=>[labels[i],r.db,nameOf(r.arm),fmt(r.cost),r.offered,r.samples,ms(r.p99),r.done,fmt(r.rate,3),r.misses,r.rereads,r.failed,r.recovery??"—"]) : [[labels[i],"—","Unresolved"]]));
    table("pairs",["Seed","Complete","On time",...Object.values(metrics),"100 / GET","10,000 / GET"],
      comparison.pairs.map((r,i)=>[51001+i,r.complete?"Yes":"No",r.timely?"Yes":"No",...[...Object.keys(metrics),"cheap","dear"].map(k=>pct(r[k]))]));
  }
  function options() {
    const previous = arm.value;
    const rows = data.panels[profile.value].filter(r=>r[ref.value]);
    arm.replaceChildren(...rows.map(r=>new Option(nameOf(r.arm),r.arm)));
    arm.value = rows.some(r=>r.arm===previous) ? previous : "prefer";
    $("scenario").textContent = "Base · 100 databases, depth 16, 25 ms, 64 MiB/s, 16 MiB cache, no faults. Selected settings override the base. Bypass skips report admission. Priority favors up to eight lookups before a waiting report.";
    show();
  }
  profile.onchange = ref.onchange = options;
  arm.onchange = seed.onchange = show;
  options();
  $("results").hidden = false;
}
function savedTable(headers, rows, host=$("records")) {
  const box = el("div", undefined, "sheet scroll");
  box.tabIndex = 0;
  host.append(box);
  table(box, headers, rows);
}
function ioResults(cells) {
  $("context").textContent = "The 64 MiB payload produced identical files on Windows, Linux and ARM64 macOS. The counters below cover the Linux guest only. Physical SSD traffic remains open.";
  const host = $("records");
  for (const [cap,narrow] of [[48,false],[160,false],[160,true]]) {
    const rows = cells.filter(c=>c.cap===cap && c.narrow===narrow);
    host.append(el("h2",cap+" MiB · "+(narrow?"Direct read width":"Buffered vs direct")));
    host.append(el("p",narrow?"4 KiB vs 512-byte rounding. Positive values favor smaller requests.":
      "Same 4 KiB rounding. Negative values mean direct reads cost more than buffered reads."));
    for (const row of rows) {
      const item = el("details");
      const title = (row.stride===1?"Scan":"Permutation")+" · Depth "+row.depth;
      item.append(el("summary",title+" · "+row.verdict));
      const change = row.process.changes;
      if (change && change.every(v=>v!=null)) {
        const sorted = [...change].sort((a,b)=>a-b);
        item.append(metric("Process bytes",[sorted[1],sorted[2],sorted[3]]));
      }
      item.append(el("p","Reference minus candidate in MiB. A zero baseline has no percentage. A/A shows absolute variation."));
      host.append(item);
      const numbers = [row.process,row.guest].map((r,i)=>{
        const mib = n => n==null ? "—" : fmt(n/1048576,3);
        return [i?"Cgroup":"Process",mib(r.noise),...(r.deltas||Array(5).fill(null)).map(mib),mib(r.band?.[1])];
      });
      savedTable(["Counter","A/A","Pair 1","2","3","4","5","Median"],numbers,item);
    }
  }
}
function pageResults(cells) {
  $("context").textContent = "Two independent 50,000-row fixtures. All exported pages matched byte for byte after reopening the Rust snapshot. Each fixture also passed six rejection checks.";
  const host = $("records");
  for (const r of cells) {
    host.append(el("h2",r.method+" · "+r.pages+" verified pages"),
      el("p",r.heap+" heap + "+r.index+" index + "+(r.pages-r.heap-r.index)+" auxiliary pages. "+r.padding+" padding slot excluded."));
    savedTable(["Query","State","Plan reads","Plan hits","Resident blocks"],r.plans.map(p=>[p.workload,p.phase,p.reads,p.hits,p.resident]));
    host.append(el("p",r.observations+" residency observations · "+r.unique+" distinct blocks. Residence cannot reconstruct the read sequence."));
    if (r.cache) {
      savedTable(["Offline LRU","Slots","Allocated bytes","Hits","Misses"],r.cache.map(c=>[c.cap+" MiB",c.slots,fmt(c.used),c.hits,c.misses]));
      host.append(el("p","Offline residency replay only. Every cache decision matched an independent LRU after reopening."));
    }
  }
}
function traceResults(rows, host) {
  const sum = key => rows.reduce((total,row)=>total+row[key],0);
  const label = r => r.method+" · "+r.width+" KiB";
  $("context").textContent = fmt(sum("pairs"))+" paired operations · "+sum("unresolved")+" unresolved · "+fmt(sum("replayed"))+" completed pages replayed offline. Includes retries and repeated reads.";
  host.append(el("h2","Coverage of a cold scan"),
    el("p","All four scans covered 222 heap pages. The next scan hit all 222 in PostgreSQL’s shared buffers, invisible to the observer. Worker completions ran in another process."));
  savedTable(["Method and limit","Operations","Multi-page","Worker completions","All replayed pages"],
    rows.map(r=>[label(r),r.operations,r.vector,r.workers,fmt(r.replayed)]));
  host.append(el("p",sum("faults")+" injected trials recovered, including "+sum("partial")+" partial reads with a retry. The other trials checked I/O errors and statement cancellation."),
    el("h2","Observer cost"),
    el("p","Negative means slower than the original server. A/A compares two unmodified runs. Variation above 5% makes the comparison inconclusive."));
  savedTable(["Method and limit","Median","A/A","Decision","Pair 1","2","3","4","5"],
    rows.map(r=>[label(r),pct(r.band[1]),pct(r.noise),r.verdict,...r.changes.map(pct)]));
  host.append(el("h2","Would a second cache help?"),
    el("p","Each column shows hits out of remaining page reads after warmup. Each restart begins with an empty cache. This tiny heap fits in 4 MiB. No speed or physical I/O savings were measured here."));
  savedTable(["Method and limit","Offline LRU","Run 1","2","3","4","5"],
    rows.flatMap(r=>[1,4].map((cap,k)=>[label(r),cap+" MiB",...r.cache.map((row,i)=>row[k]+" / "+r.reads[i])])));
}
function followupResults({cells,day}, host) {
  const label = r => r.method+" · "+r.width+" KiB";
  const sum = key => fmt(cells.reduce((total,row)=>total+row[key],0));
  const passed = r => r.noise.filter((n,i)=>r.matched[i] && n<=5).length;
  const failed = cells.reduce((n,r)=>n+3-passed(r),0);
  host.append(el("h2","7b.1 · Stock stability"),
    el("p",day+" · "+failed+" of 12 pairs failed. Each pair compares two runs of unmodified PostgreSQL over 64 scans. Every pair must match work and stay within 5% variation."),
    el("p","The three percentages show absolute differences from the first run in each pair. A smaller difference means better repeatability."));
  savedTable(["Method and limit","Pair 1","Pair 2","Pair 3","Passed"],
    cells.map(r=>[label(r),...r.noise.map(n=>fmt(n,2)+"%"),passed(r)+" / 3"]));
  host.append(el("h2","7b.1 · Binary capture"),
    el("p",sum("records")+" records accounted for · "+sum("replayed")+" pages replayed. No candidate timing. These correctness checks exclude the timing runs in the original study below."));
  savedTable(["Method and limit","Records","Paired operations","Fault markers","Replayed pages"],
    cells.map(r=>[label(r),fmt(r.records),fmt(r.pairs),r.faults,fmt(r.replayed)]));
}
function exposureResults({cells,day,activity}, host, guest=false) {
  const rows = cells.flatMap(r=>["stream","cold"].map(profile=>{
    const data=r[profile];
    const passed=data.noise.filter((n,i)=>data.matched[i] && n<=5).length;
    return {name:r.method+" · "+r.width+" KiB",profile,data,passed};
  }));
  const failures=rows.reduce((n,r)=>n+3-r.passed,0);
  const total=key=>fmt(cells.reduce((n,r)=>n+r[key],0));
  const heading=activity?"Guarded guest · 1 million rows":
    guest?"Independent guest · 1 million rows":"Sustained and cold reads · 400,000 rows";
  const match=guest?"match every scan against the guest reference":"match total reads and hits";
  host.append(el("h2","7b.2 · "+heading));
  if (activity) {
    host.append(el("p",activity.members+" runs · "+fmt(activity.samples)+" host samples · "+activity.max_gap_ms+" ms longest gap. All host receipts matched the guest. Short bursts between samples may go undetected."));
  } else if (guest) {
    host.append(el("p","Diagnostic only. Other work may have overlapped the first measurement. This run cannot qualify the observer for timing."));
  }
  host.append(
    el("p",day+" · "+failures+" of 24 pairs failed. Each pair compares two runs of unmodified PostgreSQL. All must "+match+" and stay within 5% variation."),
    el("p","Stream repeats 32 scans. Cold also evicts the table from shared buffers before each scan. The range shows blocks read per scan out of "+(guest?"4,425":"1,770")+". Each percentage is the absolute difference in execution time."));
  savedTable(["Method and limit","Profile","Blocks read","Pair 1","Pair 2","Pair 3","Passed"],
    rows.map(({name,profile,data,passed})=>[name,profile,
      data.low===data.high?fmt(data.low):fmt(data.low)+"–"+fmt(data.high),
      ...data.noise.map((n,i)=>fmt(n,activity?3:2)+"%"+(!data.matched[i]?" · work mismatch":n>5?" · fail":"")),passed+" / 3"]));
  host.append(el("p",total("records")+" binary records · "+total("replayed")+" pages replayed separately. No candidate timing. A configured read limit does not tell us how many pages PostgreSQL actually combined."));
}
function visibilityResults(cells, observer, followup, exposure, guest, guarded) {
  $("context").textContent = "Read operations can cover multiple blocks. These counters lack block identities.";
  const host = $("records");
  if (guarded) exposureResults(guarded,host,true);
  if (guest) exposureResults(guest,host,true);
  if (exposure) exposureResults(exposure,host);
  if (followup) followupResults(followup,host);
  if (observer) traceResults(observer,host);
  if (followup) {
    $("context").textContent="Original 7b study · "+$("context").textContent;
  }
  for (const prepared of [false,true]) {
    const group = cells.filter(c=>c.prepared===prepared);
    const ok = group.filter(c=>c.passes[0].reconciled).length;
    host.append(el("h2",prepared?"With preparation":"Original intervals"),
      el("p",ok+" of "+group.length+" cold intervals matched execution reads. Backend counters can include planning and other work."));
    for (const phase of ["cold","warm","repeat"]) {
      const item = el("details");
      item.open = phase==="cold";
      item.append(el("summary",phase+" · "+(phase==="cold"?"First execution":"Shared buffer control")));
      host.append(item);
      savedTable(["Query","Method","Limit KiB","Operations","Backend blocks","Plan reads","Plan hits","Read match"],group.map(c=>{
        const r = c.passes.find(p=>p.phase===phase);
        return [c.workload,c.method,c.width,r.operations,r.bytes/8192,r.plan_reads,r.plan_hits,r.reconciled?"Yes":"Unresolved"];
      }),item);
    }
  }
}
async function evidence(key) {
  $("home").hidden=true;
  $("evidence").hidden=false;
  const title = key+" · "+studies.find(s=>s[0]===key)[1];
  $("studyName").textContent = title;
  document.title=title+" · AndarDB";
  const data = await read("./progress.json");
  ({"5c":ioResults,"7a":pageResults,"7b":visibilityResults})[key](data.cells,data.observer,data.followup,data.exposure,data.guest,data.guarded);
}
if (["5c/","7a/","7b/"].includes(studyPath)) {
  evidence(studyPath.slice(0,-1)).catch(()=>{$("context").textContent="Study unavailable. Reload to retry.";});
} else if (studyPath==="5b/") {
  model().catch(()=>{$("receipt").textContent="Study unavailable. Reload to retry.";});
} else {
  overview();
}
