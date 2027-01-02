// Run on a dashboard with all eight reviewed projections.
async page => {
  const expect = (ok, why) => {if (!ok) throw Error(why);};
  const base = new URL(page.url()).origin;
  const {followup,exposure} = await (await page.request.get(base+"/7b/progress.json")).json();
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  const widthOK = async () => expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"overflow "+page.url());
  for (const width of [1366,375]) {
    await page.setViewportSize({width,height:900});
    await page.goto(base+"/");
    await page.getByText("Connected",{exact:true}).waitFor();
    expect(await page.locator(".machine").count()===3,"machine count");
    expect((await page.locator("#stageCount").innerText()).includes("2 of 3"),"reviewed stages");
    expect(await page.locator(".journey li").count()===6 && !await page.locator("#matrix").isVisible(),"overview");
    await widthOK();
    await page.locator('nav [href="/roadmap/"]').click();
    await page.locator("#tracks .blocked").first().waitFor({timeout:5000});
    const plan = await page.locator("#tracks").innerText();
    expect((await page.locator("#milestone").innerText()).includes("7d.8c") && plan.includes("7d.8b · Blocked"),"next offline check");
    expect(plan.includes("7b.2") && !plan.includes("](experiments/"), "roadmap text");
    expect(plan.includes("7c.1") && (await page.locator("#plan > h2").innerText()).includes("on hold"),
      "physical observations cannot qualify 7d");
    expect((await page.locator("#postgres").innerText()).includes("1,202,584"), "offline coverage");
    expect(await page.locator("#gates progress").count()===13,"gate indicators");
    await widthOK();
    await page.locator('nav [href="/experiments/"]').click();
    await page.locator("#recent .row").first().waitFor();
    expect(await page.locator("#list .row").count()===8 && await page.locator("#recent .row").count()===22,"study count");
    await page.locator('#recent [href="/experiments/7c.2b/"]').click();
    expect((await page.locator('[data-view="7c.2b"]').innerText()).includes("3,503 samples"),"admission evidence");
    await widthOK();
    expect(await page.locator("#restartPairs tbody tr").count()===6 &&
      (await page.locator("#restartPairs").innerText()).includes("0.485%"),"calibration results");
    expect((await page.locator("#restartPairs").innerText()).includes("3.502%"),"holdout evidence");
    await page.locator('[data-view="7c.2b"] [href="/experiments/7c.3/"]').click();
    expect((await page.locator('[data-view="7c.3"]').innerText()).includes("3,072"),"fresh matrix");
    const completion=page.locator("#confirmationGate");
    expect(await completion.locator("tbody tr").count()===8 && await completion.locator(".bad").count()===6
      && (await completion.innerText()).includes("+6.17%") && (await completion.innerText()).includes("0.19%"),
      "confirmation gains, losses and control drift");
    await widthOK();
    await page.locator('[data-view="7c.3"] [href="/experiments/7d/"]').click();
    const shadow = await page.locator('[data-view="7d"]').innerText();
    expect(shadow.includes("72,008") && shadow.includes("58 pages and matched 20") &&
      shadow.includes("single-owner replay"), "batch rejection and offline scope");
    await widthOK();
    for (const [phase,proof] of [["7d.1","64 races"],["7d.2","9,271"],["7d.3","Missing source guarantee"],
        ["7d.4","261,120"],["7d.4c","35,350"],["7d.4d","222 pages"],["7d.6","261,120"],["7d.6c","165,482"],["7d.7","15 of 15"],["7d.7b","Zero outstanding"],["7d.5","Live pilot blocked"]]) {
      await page.locator(`section:visible [href="/experiments/${phase}/"]`).click();
      expect((await page.locator(`[data-view="${phase}"]`).innerText()).includes(proof),phase);
      await widthOK();
      if (phase==="7d.4") {
        expect((await page.locator("#serviceSummary").innerText()).includes("0 missed"),"normal");
        await page.selectOption("#offerRate","100000");
        expect((await page.locator("#serviceSummary").innerText()).includes("819 missed"),"saturation");
        await page.selectOption("#offerRate","500000");
        expect(await page.locator("#serviceBars progress").count()===16 &&
          (await page.locator("#serviceBars").innerText()).includes("51 / 128"),"width bias");
        await page.selectOption("#serviceView","reader");
        expect((await page.locator("#serviceBars").innerText()).includes("357 / 1,088"),"producer loss");
        await widthOK();
      }
      if (phase==="7d.6") {
        expect((await page.locator("#processCost").innerText()).includes("0/5"),"missed start gate");
        await page.selectOption("#offerRate","100000");
        expect((await page.locator("#serviceSummary").innerText()).includes("5,394 missed"),"process loss");
        await page.selectOption("#offerRate","500000");
        expect((await page.locator("#serviceBars").innerText()).includes("6 / 128"),"large requests");
        await page.selectOption("#serviceView","reader");
        expect((await page.locator("#serviceBars").innerText()).includes("116 / 1,088"),"producer bias");
        await widthOK();
      }
      if (phase==="7d.7") {
        await page.locator('[data-view="7d.7"] [href="/experiments/7d.8/"]').click();
        expect((await page.locator('[data-view="7d.8"]').innerText()).includes("1,265 missed pages") &&
          (await page.locator("#laneLoss").innerText()).includes("1,723") &&
          (await page.locator("#laneGain").innerText()).includes("70.93%"),"losses and service");
        await widthOK();
        await page.locator('[data-view="7d.8"] [href="/experiments/7d.8b/"]').click();
        const results=await page.locator("#readerLoss").innerText();
        expect(results.includes("8,569") && results.includes("7,745") &&
          (await page.locator("#burstCounts").innerText()).includes("1,223") &&
          await page.locator("#burstCounts progress").last().getAttribute("value")==="62","reader confirmation");
        await page.selectOption("#burstAt",{index:3});
        expect(await page.locator("#burstCounts progress").last().getAttribute("value")==="243","refusal time");
        await page.selectOption("#burstAt",{index:4});
        expect(await page.locator("#burstCounts progress").last().getAttribute("value")==="410","burst timeline");
        await widthOK();
        await page.locator('[data-view="7d.8b"] [href="/experiments/7d.7/"]').click();
        const summary=await page.locator("#stageSummary").innerText();
        expect(summary.includes("764 / 3600") && summary.includes("54 refused") && summary.includes("Drain excluded (1 s)"),"failed stage");
        expect((await page.locator("#minuteDetail").innerText()).includes("Minute 13 (44 seconds)"),"partial minute");
        expect(await page.locator("#trend rect").count()===13 &&
          await page.locator("#trend rect").last().getAttribute("fill")==="#a23a20","saturation");
        await widthOK();
        await page.selectOption("#measure","0");
        await page.selectOption("#stage","1");
        expect((await page.locator("#stageSummary").innerText()).includes("153,000,000"),"second stage");
        expect(await page.locator("#trend rect").count()===15,"quarter hour");
        expect((await page.locator("#windowStats").innerText()).includes("Mean 0.53 · Worst 24"),"window totals");
        await page.selectOption("#stage","0");
        expect((await page.locator("#stageSummary").innerText()).includes("51,000,000"),"first stage");
        expect(await page.locator("#trend rect").count()===5,"minute bars");
        await page.selectOption("#measure","2");
        expect((await page.locator("#windowStats").innerText()).includes("Worst 0.5864 ms"),"finish delay");
        await page.locator("#trend rect").nth(1).click();
        expect((await page.locator("#minuteDetail").innerText()).includes("Minute 2"),"chart selection");
        await page.locator("#inspectMinute").press("Home");
        expect((await page.locator("#minuteDetail").innerText()).includes("0.3513 ms"),"first minute");
        await widthOK();
      }
      if (phase==="7d.2") {
        expect((await page.locator("#queueWork").innerText()).includes("119,688"),"missed pages");
        expect((await page.locator("#queueCost").innerText()).includes("1,812"),"successful p99");
      }
    }
    await page.locator("#back").click();
    await page.locator('#recent [href="/experiments/7c.1/"]').click();
    await page.locator("#sqlGate tbody tr").first().waitFor();
    expect(await page.locator("#sqlGate tbody tr").count()===8 &&
      (await page.locator("#sqlGate").innerText()).includes("14.13%") &&
      await page.locator("#sqlGate .good").count()===7,"forwarding decision");
    await widthOK();
    await page.goto(base+"/experiments/6b.1/");
    await page.selectOption("#physicalBudget","8 GiB");
    const files=await page.locator("#filePolicies").innerText();
    expect(files.includes("Adaptive") && files.replace(/[^0-9]/g,"").includes("17408"),"large file totals");
    await page.selectOption("#sourcePrice","1 unit");
    expect((await page.locator("#adaptiveCosts").innerText()).includes("-13.82%"),"cost split");
    await page.goto(base+"/machines/");
    if (await page.locator("body[data-operations]").count()) {
      await page.locator("#operations table").waitFor({timeout:5000});
      expect((await page.locator("#opSummary").innerText()).includes("interruptions"),"operations");
    }
    await page.goto(base+"/experiments/6a.1/");
    const bands=await page.locator("#reuseBands").innerText();
    expect(bands.includes("+77.96%") && bands.includes("+45.79%") && bands.includes("-324.6%"),"handle tradeoff");
    await page.goto(base+"/experiments/6b/");
    expect((await page.locator("#tierResult").innerText()).includes("180.5 MiB saved"),"SSD fit");
    await page.selectOption("#budget","16 GiB");
    expect((await page.locator("#fixedValues tbody tr").first().innerText()).includes("25"),
      "fixed population fits larger tier");
    await page.selectOption("#tierCase","over");
    expect((await page.locator("#tierResult").innerText()).includes("0 MiB saved") &&
      (await page.locator("#tierValues").innerText()).includes("617"),"SSD write penalty");
    await widthOK();
    await page.goto(base+"/experiments/");
    if (await page.locator("#history").isVisible()) {
      await page.selectOption("#layer","Model");
      const history=await page.locator("#timeline").innerText();
      expect(history.includes("+36.61%")&&history.includes("-38.75%"),"history signs");
      await page.selectOption("#layer","SQL");
      expect((await page.locator("#timeline").innerText()).includes("inconclusive"),"ambiguity");
      if (followup) {
        expect((await page.locator("#timeline").innerText()).includes("5 of 12 pairs failed"),"stock gate");
        if (exposure) expect((await page.locator("#timeline").innerText()).includes("6 of 24 pairs failed"),"larger stock gate");
        await page.selectOption("#layer","File");
        expect((await page.locator("#timeline").innerText()).includes("3,660 pages · No candidate timing"),"binary replay");
      }
    }
    await widthOK();
    for (const [key,label] of [["5c","Direct read width"],["7a","365 verified"],["7b","0 of 8 cold"]]) {
      await page.goto(base+"/"+key+"/");
      await page.locator("#records").getByText(label,{exact:false}).first().waitFor({timeout:5000});
      if (key==="5c") {
        await page.locator("#records summary").last().click({timeout:5000});
        expect((await page.locator("#records details").last().innerText()).includes("+29.17%"),"width effect");
      }
      if (key==="7b") {
        const text = await page.locator("#records").innerText();
        for (const token of ["8 of 8 cold","-9.99%","inconclusive","110 / 710","710 / 710"])
          expect(text.includes(token),token);
        expect((await page.locator("#context").innerText()).includes("22,320"),"replayed blocks");
        if (followup) {
          for (const token of ["5 of 12 pairs failed","10.82%","3,390 records","3,660 pages","No candidate timing"])
            expect(text.includes(token),token);
        } else expect(!text.includes("7b.1"),"unexpected follow-up");
        if (exposure) {
          for (const token of ["6 of 24 pairs failed","1,546–1,738","16.08%","933,566 binary records","483,268 pages"])
            expect(text.includes(token),token);
        }
      }
      if (key==="7a") expect(await page.getByText("Offline LRU",{exact:true}).count()===2,"cache controls");
      await widthOK();
    }
    await page.goto(base+"/experiments/");
    await page.locator('#list [href="/5b/"]').click();
    await page.locator("#results").waitFor();
    expect((await page.locator("#changes").innerText()).includes("+36.61%"),"cost");
    await page.selectOption("#reference","interference");
    expect((await page.locator("#changes").innerText()).includes("-38.75%"),"loss");
    await page.selectOption("#profile","fault-5-r2");
    expect((await page.locator("#verdict").innerText()).includes("Incomplete"),"incomplete");
    await page.selectOption("#profile","workload-sparse");
    await page.selectOption("#reference","paired");
    await page.selectOption("#arm","range-512");
    await page.selectOption("#seed","4");
    await page.locator("#model summary").click();
    expect(await page.locator("#pairs tbody tr").count()===5,"five pairs");
    await widthOK();
  }
  for(const study of ["e6","e7","4g","5a"]) {
    await page.goto(base+(study==="5a"?"/#workers":"/"+study+"/"));
    await page.getByText("Saved study",{exact:true}).waitFor({timeout:8000});
    expect(page.url().includes("/"+study+"/"),study+" route");
    await widthOK();
    await page.locator(".homeLink").click();
  }
  await page.route(base+"/machines/", async route=>{
    const response=await route.fetch();
    const body=(await response.text()).replace(/<body[^>]*>/, "<body data-matrix data-tasks data-operations>");
    await route.fulfill({response,body});
  });
  // Isolate synthetic task clocks from newer live jobs in the collector sample.
  await page.route("**/status.json", async route=>{
    const signal=await (await route.fetch()).json();
    for(const machine of Object.values(signal.machines)) if(machine.sample) machine.sample.job=null;
    await route.fulfill({json:signal});
  });
  await page.route("**/operations.json",route=>{
    const now=Math.floor(Date.now()/1000);
    return route.fulfill({json:[{node:"north",study:"7c.2",state:"running",at:now,
      since:now-120,done:6,total:24,wait:20}]});
  });
  await page.route("**/tasks.json",route=>route.fulfill({json:{west:{
    study:"7c.1",state:"running",at:100,since:10,done:72,total:288,wait:62,interruptions:1
  }}}));
  await page.route("**/forwarding.json",route=>route.fulfill({json:{rehearsal:true,units:{
    "sync-8":{state:"recorded",attempt:2,prior:"busy",done:24},
    "sync-128":{state:"incomplete",attempt:1,done:7},
    "worker-8":{state:"stale",attempt:1,done:3},
    "worker-128":{state:"missing"}
  }}}));
  for (const width of [1366,375]) {
    await page.setViewportSize({width,height:900});
    await page.goto(base+"/machines/");
    await page.getByText("1 of 4 series recorded").waitFor({timeout:5000});
    await page.getByText(/Observed wait 1m 2s · Interruptions 1/).waitFor({timeout:5000});
    expect((await page.locator("#fleet").innerText()).includes("7C.1 · last reported · 72/288"),
      "stale job cannot be running");
    await page.getByText(/About 5m 0s left · low confidence/).waitFor({timeout:5000});
    const text=await page.locator("#matrix").innerText();
    for(const label of ["No official results","First stopped · Other work","7 / 24","No recent receipts","No journal"])
      expect(text.includes(label),label);
    expect(await page.locator("#series progress").count()===4,"matrix progress");
    await widthOK();
  }
  await page.unroute("**/forwarding.json");
  await page.route("**/forwarding.json",route=>route.abort());
  await page.reload();
  await page.getByText("Journal status unavailable.").waitFor({timeout:5000});
  expect(await page.locator("#series progress").count()===0,"clear stale progress");
  await page.unroute("**/tasks.json");
  await page.unroute("**/operations.json");
  await page.unroute(base+"/machines/");
  await page.unroute("**/forwarding.json");
  await page.unroute("**/status.json");
  await page.route("**/status.json",route=>route.abort());
  await page.reload();
  await page.getByText("Status stale").waitFor();
  expect(await page.getByText("Unknown",{exact:true}).count()===3,"stale states");
  await page.unroute("**/status.json");
  await page.reload();
  await page.getByText("Connected",{exact:true}).waitFor();
  expect(!errors.length,errors.join(", "));
  return "Desktop, mobile, costs, losses, faults, study routes and stale states verified";
}
