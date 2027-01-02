// Exercise timeouts and suspended clients only in a local browser.
async page => {
  const expect = (ok, message) => {if (!ok) throw Error(message);};
  const base = new URL(page.url()).origin;
  const live = await (await page.request.get(base+"/status.json")).json();
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  const now = Math.floor(Date.now()/1000);
  const study = page.locator("#list .row");
  const history=page.locator("#timeline .finding");
  const flags=page.locator("#fleet .status");
  const ready=async()=>{
    await page.reload();

    await page.waitForFunction(()=>document.querySelector("#health").textContent!=="Connecting");
    expect(await flags.count()===3, "missing machines");
  };
  await page.setViewportSize({width:375,height:900});
  const sample={at:now, cpu:32, free:16400, total:32768, reason:"busy",gate:false,
    tools:{docker:"denied",rust:"available",python:"available"},
    job:{at:now,study:"5a",state:"running",done:5,total:7}};
  let state={...live, checked:now, machines:{
    north:{reachable:true,sample}, west:{reachable:false,sample}, south:{reachable:null,sample:null}}};
  await page.route("**/status.json",route=>route.fulfill({json:state}));
  await ready();
  expect((await flags.allTextContents()).join()==="Online,Offline,Unknown","network states");
  expect((await page.locator("#fleet").innerText()).includes("5/7"),"work report");
  sample.job={study:"7c.2b",since:now-120,at:now,wait:60,state:"interrupted",cause:"build",done:5,total:24};
  await ready();
  const report=await page.locator("#fleet").innerText();
  expect(report.includes("7C.2B · interrupted · 5/24") && report.includes("Reported reason · Build") &&
    report.includes("Observed wait 1m 0s"),"bounded interruption");
  state.checked=now-300;
  await ready();
  expect((await flags.allTextContents()).join()==="Stale,Stale,Unknown","old reports");
  expect(!await page.locator("#fleet meter").count(),"old capacity");
  state.checked=now+3600;
  await ready();
  expect(await page.locator("#health").innerText()==="Status stale","clock skew");
  await page.unroute("**/status.json");
  await page.route("**/status.json",route=>route.abort());
  await ready();
  await page.locator('nav [href="/experiments/"]').click();
  await history.first().waitFor({timeout:5000});
  expect(await study.count()===8 && await history.count()>=20, "history missing");
  await page.locator('#list [href="/7b/"]').click();
  await page.getByText("Observer cost",{exact:true}).waitFor({timeout:5000});
  await page.unroute("**/status.json");
  await page.goto(base);
  await ready();
  expect(await page.locator("#health").innerText()==="Connected","recovery");
  expect(!errors.length,errors.join(", "));
  return "Old, offline, busy, unknown, clock skew, suspended collector, independent archive and recovery passed";
}