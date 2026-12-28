// Run with playwright-cli run-code --filename lab/browser-check.js against the local site.
// All fixtures live in the browser. The campaign journal is never modified.
async page => {
  const expect = (condition, label) => { if (!condition) throw Error(label); };
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  const live = await page.request.get(page.url().split("#")[0]+"progress.json");
  expect(live.ok(), "missing snapshot");
  const actual = await live.json();
  const search = actual.searches?.[0];
  expect(actual.native?.some(n=>n.completed.length) || search?.accepted || actual.pools?.some(p=>p.sustained?.campaigns.length || p.scale?.campaigns.length || (p.scale && p.leases.some(l=>l.state==='accepted'))) || actual.campaigns.some(c => c.attempts.some(a => a.state === "accepted")), "no real data");
  if (actual.native?.some(n=>n.completed.length)) {
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      await page.goto(page.url());
      const view = page.locator(".language");
      await view.first().waitFor();
      expect(await view.count() === actual.native.length,"missing language study");
      const cells = actual.native.reduce((n,r)=>n+r.completed.length,0);
      expect(await view.locator("tbody tr").count() === cells,"native cell count");
      expect((await view.first().innerText()).includes("Rust versus Blood"),"native title");
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"language overflow");
    }
  }
  const scale = actual.pools?.findIndex(p=>p.scale);
  if (scale >= 0) {
    const real = actual.pools[scale];
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      await page.goto(page.url());
      const view = page.locator(".sustained").filter({hasText:"Physical scaling"}).first();
      await view.getByText("Marginal gain").first().waitFor();
      expect((await page.title()).includes("E7") && (await page.locator("h1").innerText()).includes("E7"),"E7 identity");
      if (real.scale.finished) {
        await view.getByText("Drained · offline audit separate",{exact:true}).waitFor();
        const rows = view.locator("table").nth(2).locator("tbody tr");
        const workers = real.scale.windows.flatMap(w => w.workers);
        expect(await rows.count() === workers.length,"window worker count");
        const groups = new Set(workers.map(w => w.machine));
        expect(groups.size === 3,"three physical workers");
        const visible = await rows.allTextContents();
        for (const name of groups) expect(visible.some(r=>r.includes(name)),"missing worker "+name);
      }
      if (real.scale.campaigns.length) {
        await view.getByLabel("Study metric").selectOption("A_p99_ns");
        expect(await view.locator(".series-key").isVisible(),"missing E7 comparison");
        await view.locator("summary").first().click();
        expect(await view.locator("details tbody tr").count() === real.scale.campaigns.length,"E7 receipts");
      }
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"E7 overflow");
    }
    // Test failure reporting without routing the entire multi-MiB study through the browser driver.
    const broken = {version:1,campaigns:[],pools:[{...real,log:[],leases:[],
      tasks:[{state:"failed",name:"test-interruption",total:13}],
      scale:{finished:false,blocks:[],windows:[],campaigns:[]}}]};
    await page.route("**/progress.json",route=>route.fulfill({json:broken,headers:{"X-Fresh":"1"}}));
    try {
      await page.goto(page.url());
      await page.getByText("Stopped · test-interruption failed",{exact:true}).waitFor();
    } finally {
      await page.unroute("**/progress.json");
      await page.goto(page.url());
    }
  }
  const completed = actual.pools?.findIndex(p=>p.sustained?.window.end);
  if (completed >= 0) {
    const real = actual.pools[completed].sustained;
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      await page.goto(page.url());
      const view = page.locator(".sustained").filter({hasText:"Queue drained"}).first();
      await view.getByLabel("Study metric").selectOption("A_p99_ns");
      expect((await page.title()).includes("E6") && (await page.locator("h1").innerText()).includes("E6"),"E6 identity");
      expect(await view.locator(".series-key").isVisible(),"no series legend");
      await page.locator("#coverage-"+completed+" summary").click();
      expect(await page.locator("#coverage-"+completed+" tbody tr").count()===real.campaigns.length,"receipt history");
      await page.locator("#coverage-"+completed+" summary").click();
      await page.locator("#calibration-"+completed+" summary").click();
      expect(await page.locator("#calibration-"+completed+" tbody tr").count()===real.changes.length,"controls");
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"sustained overflow");
    }
  }
  if (search?.protocol === 3 && search.history.length) {
    expect(!/97000(381|399|427)|return-jitter|search_seed|sha256|\.andar/.test(JSON.stringify(search)), "private study data");
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      await page.goto(page.url());
      const view = page.locator("#searches");
      await view.locator(".reuse-grid").first().waitFor();
      await page.locator("#fidelity-0").selectOption("quick");
      for (const word of ["Adaptive","Random","Fixed","Latest worst","worker hours"]) {
        expect((await view.innerText()).includes(word),word);
      }
      await page.locator("#matched-0 summary").click();
      expect(await page.locator('#matched-0 td[data-label="Equal time"]').first().isVisible(),"no equal-cost comparison");
      await page.locator("#matrix-reuse-0 summary").click();
      await page.locator("#setting-0").selectOption("1/"+search.history[0].candidate);
      await page.locator("#sensitivity-0").selectOption("repeat");
      expect((await view.innerText()).includes("KiB tags"),"no charged history");
      if (search.precision.length) {
        await page.locator("#precision-0 summary").click();
        expect((await view.innerText()).includes("Drift"),"no precision");
      }
      if (search.rows.some(r=>r.stage==="comparison")) {
        await page.locator("#pareto-0 summary").click();
        await page.locator("#measure-0").selectOption("A_p99_ns");
        expect(await view.locator(".timeline svg").first().isVisible(),"no paired history");
        if (search.verdicts.some(v=>v.checked)) {
          await page.locator("#contrast-0").selectOption("confirmation");
          expect((await view.innerText()).includes("Reserved 1"),"independent checks");
        }
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),"study overflow");
    }
  }
  if (search?.arms.length === 2 && search.rows.some(r=>r.candidate==="short-lru")) {
    expect(!/8602812[13]|order-32|sha256|\.andar/.test(JSON.stringify(search)), "private search data");
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      await page.goto(page.url());
      const view = page.locator("#searches");
      await view.locator(".arm-grid").waitFor();
      for (const word of ["Adaptive","Fixed","worker-hour","Latest","Peak RAM"]) {
        expect((await view.innerText()).includes(word),word);
      }
      await page.locator("#lineage-0 summary").click();
      await page.locator("#sensitivity-0").selectOption("repeat");
      expect((await view.innerText()).includes("Probation"),"missing parameter history");
      await page.locator("#contrast-0").selectOption("engine");
      await page.locator("#measure-0").selectOption("A_p99_ns");
      expect((await view.locator(".search-table").first().innerText()).includes("short-lru"),"engine series");
      expect(await view.locator(".timeline svg").first().isVisible(),"no paired history");
      expect((await view.innerText()).includes("Latest pair"),"missing latest delta");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),"pair overflow");
      await page.locator("#contrast-0").selectOption("confirmation");
      if (search.verdicts.some(v=>v.checked)) {
        expect((await view.innerText()).includes("Reserved 1"),"independent checks");
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),"search overflow");
    }
  }
  expect(!/private-test|[A-Z]:\\|\/home\/|\.sqlite|hostname|binary_sha256|Cargo.lock/i.test(JSON.stringify(actual)),
         "unexpected private field");
  const base = page.url().split("#")[0];
  const fixture = (baseline, name) => {
    const run = {alias:name, machine:"Linux 1", profile:"small", layer:"buffered",
      state:"finished", queued:0, total:2, seconds:5, remaining:{seconds:60,trials:5},
      updated:"2026-01-03T10:00:00.000+00:00", scan_limit:10};
    run.attempts = ["accepted","expired","accepted","superseded","invalid"].map((state,i) => {
      const row = {time:"2026-01-0"+(i+1)+"T10:00:00.000+00:00", hours:i/3600, seq:i,
        job:i===0?0:1, attempt:i || 1, seconds:1, state, reference:baseline, stage:"comparison",
        seed:42, depth:1, candidate:"scan-resistant", reason:i===4?"checksum":"late", scores:[]};
      const score = (metric,reference,value,delta) => ({workload:"mixed",candidate:"scan-resistant",
        metric,reference,value,delta,count:i===0?1:2,median:delta,low:delta,high:delta,
        outcome:delta>0?"improved":"regressed",confirmed:i===0});
      if (state==="accepted") row.scores = [
        score("file_bytes",100,i===0?80:110,i===0?20:-10),
        score("A_requests_per_second",100,110,10),score("A_p99_ns",10,12,-20),
        score("peak_rss_bytes",41943040,33554432,20),score("device_bytes",null,null,null)];
      return row;
    });
    return run;
  };
  const sample = {version:1,campaigns:[fixture("lru","fixture-a"),fixture("clock","fixture-b")]};
  sample.pools = [{ttl:10, workers:[
    {machine:"Linux 1",group:1,seen:new Date().toISOString(),activity:"active",
     capacity:{cpus:8,ram:24576,lanes:17,memory_mib:2048,layers:["buffered"]}},
    {machine:"Linux 2",group:2,seen:"2025-01-03T10:00:00Z",activity:"idle"}],
    pace:{completed:4,campaigns:2,per_hour:12},
    replication:[{workload:"mixed",depth:16,panel:"primary",
      status:{file_bytes:"below target",A_requests_per_second:"divergent",A_p99_ns:"inconclusive"},
      cells:["Linux 1","Linux 2"].map((machine,i)=>({machine,reference:i?"clock":"lru",
        effects:{file_bytes:{delta:19+i,outcome:"improved"},
          A_requests_per_second:{delta:i?-9:9,outcome:i?"regressed":"improved"},
          A_p99_ns:{delta:1,outcome:"inconclusive"}}}))}],
    leases:[{machine:"Linux 1",state:"active",generation:2,progress:1,name:"fixture-a"}],
    tasks:[{name:"fixture-a",total:2,state:"active"}],
    log:[{time:"2026-01-03T10:00:00Z",name:"fixture-a",state:"late",generation:1,machine:"Linux 2"}],
    remaining:{seconds:30,cpu_seconds:60,trials:3,disk_mib:50}}];
  const score = (median,outcome) => ({median,outcome,low:median-1,high:median+1,tolerance:2});
  const fleet = sample.pools[0];
  const study = fleet.sustained = {
    window:{start:10,end:null,elapsed:100,contacts:[{machine:"Linux 1",gap:3},{machine:"Linux 2",gap:50}]},
    changes:[{name:"primary-0-0",candidate:"shield-4",depth:16,reference:true,verdict:false,outcomes:[]}],
    curve:[{unique:1,repeat:false},{unique:1,repeat:true}],campaigns:[]
  };
  for (const [i,worker] of fleet.workers.entries()) {
    const name = "primary-0-"+i;
    fleet.log.push({time:"2026-01-03T10:0"+i+":00Z",name,state:"accepted",machine:worker.machine});
    study.campaigns.push({name,machine:worker.machine,workload:"mixed",purpose:"primary",
      pairs:13,seconds:20,controls:{common:7,dedicated:8},
      results:[{panel:"common",depth:16,candidate:"shield-4",reference:i?"clock":"lru",
        decision:"byte target missed",metrics:{file_bytes:score(17,"improved"),
          A_p99_ns:score(i?0:-8,i?"inconclusive":"regressed")}}]});
  }
  // A third disagreeing receipt must never be hidden by the first agreeing peer.
  const three = structuredClone(fleet);
  delete three.sustained;
  delete three.replication;
  three.workers.push({...three.workers[1],machine:"Linux 3",group:3});
  three.workers.push({machine:"macOS 4",group:4,activity:"enrolled",seen:null});
  three.scale = {finished:false,blocks:[],windows:[],campaigns:[]};
  three.log = [];
  for (const [i,worker] of three.workers.slice(0,3).entries()) {
    const row = structuredClone(study.campaigns[0]);
    Object.assign(row,{machine:worker.machine,name:"scale-b0-"+(i+1)+"-5",input:5,
      purpose:i ? "dual" : "solo",repeat:i>0,unique:1});
    if (i===2) row.results[0].metrics.file_bytes = score(-13,"regressed");
    three.scale.campaigns.push(row);
    three.log.push({time:"2026-01-03T10:0"+i+":00Z",name:row.name,state:"accepted",machine:row.machine});
  }
  await page.route("**/progress.json",route=>route.fulfill({
    json:{version:1,pools:[three],campaigns:[]},headers:{"X-Fresh":"1"}
  }));
  try {
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      await page.goto(base);
      const panel = page.locator(".sustained");
      await page.getByText("Enrolled · waiting for worker",{exact:true}).waitFor();
      await panel.getByLabel("Study metric").selectOption("file_bytes");
      const body = await panel.locator(".study-body").innerText();
      for (const label of ["Divergent","Linux 2","Linux 3","−13%"])
        expect(body.includes(label),"three-host comparison "+label);
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"three-host overflow");
    }
  } finally {
    await page.unroute("**/progress.json");
  }
  const loss = structuredClone(sample.pools[0].replication[0]);
  loss.panel = "confirmation";
  loss.cells.pop();
  for (const key of Object.keys(loss.status)) loss.status[key] = "incomplete";
  sample.pools[0].replication.push(loss);
  let fresh = true;
  await page.route("**/progress.json", route => route.fulfill({
    json:sample, headers:{"X-Fresh":fresh?"1":"0"}
  }));
  try {
    for (const width of [1366,375]) {
      await page.setViewportSize({width,height:900});
      sample.pools[0].workers[0].seen = new Date().toISOString();
      await page.goto(base);
      await page.getByText("Connected",{exact:true}).waitFor();
      const workers = page.locator("#workers");
      for (const label of ["Busy","Offline","1 / 2"]) expect((await workers.innerText()).includes(label),label);
      const studyView = workers.locator(".sustained");
      expect((await studyView.innerText()).includes("Both improved"),"replication");
      await studyView.getByLabel("Study metric").selectOption("A_p99_ns");
      for (const label of ["−8%","Unresolved","1 new · 1 repeats","1 of 1 comparisons disagree"])
        expect((await studyView.innerText()).includes(label),label);
      await studyView.locator("#coverage-0 summary").click();
      expect(await studyView.locator("#coverage-0 tbody tr").count()===2,"coverage");
      expect(await studyView.locator(".study-plot svg").isVisible(),"signed history");
      await workers.locator("#agreement-0 summary").click();
      for (const word of ["Below target","Divergent","Inconclusive","Incomplete after task loss","24 GiB","12 jobs per wall hour"])
        expect((await workers.innerText()).includes(word),word);
      expect(await workers.locator("#agreement-0").getByText("Incomplete",{exact:true}).count()===3,"lost peer");
      await workers.locator("#pool-log-0 summary").click();
      expect((await workers.innerText()).includes("Late"),"late delivery missing");
      await page.locator("#matrix summary").click();
      expect((await page.locator("#matrix").innerText()).includes("−10%"),"matrix missing");
      expect(await page.locator("#tradeoff option").count()===2,"separate memory series");
      await page.locator("#tradeoff").selectOption({index:1});
      expect((await page.locator(".trade-key").innerText()).includes("32 MiB"),"memory scale");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),"matrix overflow");
      const panels = page.locator(".panel");
      expect(await panels.count()===2 && await page.locator("#charts .point").count()===4, "series or exclusions");
      const content = await page.locator("#charts").innerText();
      for (const text of ["vs LRU","vs CLOCK","−10%","Best confirmed +20%"])
        expect(content.includes(text), text);
      await page.locator("#toggle").click();
      await page.locator("#campaign").selectOption("fixture-a");
      expect(await panels.count()===1, "campaign filter");
      await page.locator("#metric").selectOption("A_requests_per_second");
      expect((await panels.innerText()).includes("+10%"),"throughput sign");
      await page.locator("#metric").selectOption("A_p99_ns");
      expect((await panels.innerText()).includes("−20%"),"latency sign");
      await page.locator("#metric").selectOption("device_bytes");
      expect((await panels.innerText()).includes("Unavailable") && !await page.locator("#charts .point").count(),
             "unknown data");
      await page.locator("#axis").selectOption("hours");
      await page.locator("#metric").selectOption("bytes");
      await page.locator(".panel summary").focus();
      await page.keyboard.press("Enter");
      expect(await page.locator(".panel table").isVisible(), "keyboard table");
      await page.locator("#outcome").selectOption("invalid");
      await page.locator("#trials summary").click();
      expect((await page.locator("#trials").innerText()).includes("checksum"), "reason");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "overflow");
      await page.locator("#reset").click();
      expect(await page.locator("#trials summary").count()===10,"missing attempts");
      expect(!await page.locator('button:not(#reset,#more,#toggle)').count(), "control");
    }
    fresh = false;
    await page.getByText("Stale data",{exact:true}).waitFor({timeout:16000});
    expect(await page.locator(".panel").count()===2,"lost snapshot");
    fresh = true;
    sample.campaigns.pop();
    await page.getByText("Connected",{exact:true}).waitFor({timeout:10000});
    expect(await page.locator(".panel").count()===1,"refresh");
    expect(!errors.length,errors.join(", "));
    return "Desktop, mobile, signed metrics, retries, stale state and recovery passed";
  } finally {
    await page.unroute("**/progress.json");
    await page.goto(base);
  }
}
