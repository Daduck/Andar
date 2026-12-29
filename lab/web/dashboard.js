"use strict";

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
  ["5b","Shared object reads","Cost, latency and fairness · 24 profiles × 5 seeds"],
  ["5a","PostgreSQL 19 under pressure","Memory, hot lookups and concurrent scans"],
  ["4g","Rust and Blood","Rust retained · Blood on hold"],
  ["e7","Scaling to three machines","Throughput and machine-hours"],
  ["e6","Sustained experiments","Protected lookups and replication"]
];
function fleet(alive, peers) {
  const names = [["North","Windows · Coordinator"],["West","Windows · Worker"],["South","macOS · ARM64 worker"]];
  $("fleet").replaceChildren(...names.map(([name,role], i) => {
    const card = el("div",undefined,"machine");
    const state = i ? peers[i-1] : alive;
    const label = state == null ? "Unknown" : state ? i ? "On tailnet" : "Serving" : "Offline";
    card.append(el("b",name),el("small",role),el("span",label,"status "+(state ? "good" : state === false ? "bad" : "")));
    return card;
  }));
}
async function overview() {
  let last = 0;
  function stale() {
    $("health").textContent = "Status stale";
    $("health").className = "bad";
    $("sample").textContent = "No current signal";
    fleet(null, []);
  }
  async function check() {
    try {
      const data = await read("/status.json");
      if (location.hash==="#workers" && data.studies.includes("5a")) {
        location.replace("/5a/#workers");
        return;
      }
      const items = studies.filter(([id])=>data.studies.includes(id));
      $("list").replaceChildren(...items.map(([id,title,info])=>{
        const link = el("a",undefined,"row");
        link.href = "/"+id+"/";
        const detail = el("div");
        detail.append(el("b",title),el("small",info));
        link.append(el("strong",id.startsWith("e") ? id.toUpperCase() : id), detail);
        return link;
      }));
      last = Date.now();
      $("health").textContent = "Connected";
      $("health").className = "good";
      $("sample").textContent = data.checked ? "Checked "+new Date(data.checked*1000).toLocaleTimeString() : "No peer signal";
      fleet(true, data.peers);
    } catch { stale(); }
  }
  await check();
  setInterval(check,30000);
  window.addEventListener("hashchange",()=>{if (location.hash==="#workers") check();});
  setInterval(()=>{if (Date.now()-last>50000) stale();},5000);
  document.addEventListener("visibilitychange",()=>{if (!document.hidden) check();});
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
  $(id).replaceChildren(result);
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
if (location.pathname==="/5b/") {
  model().catch(()=>{$("receipt").textContent="Study unavailable. Reload to retry.";});
} else {
  overview();
}
