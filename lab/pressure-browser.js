// Run against a 5a monitor with at least one real instrumented lookup trial.
async page => {
  const expect = (ok, reason) => {if (!ok) throw Error(reason);};
  const origin = new URL(page.url()).origin;
  const response = await page.request.get(origin+"/progress.json");
  const actual = await response.json();
  const host = actual.pressure.hosts[0];
  const index = host.rows.findIndex(row=>row.timeline && row.scans.length && row.samples.length>2);
  expect(index>=0,"missing lookup and scan");
  const errors = [];
  page.on("pageerror",err=>errors.push(err.message));
  const checkWidth = async () => expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"5a overflow");
  for (const width of [1366,375]) {
    await page.setViewportSize({width,height:900});
    await page.goto(origin+"/");
    const picker = page.getByLabel(host.label+" receipt");
    await picker.selectOption(String(index));
    if(actual.pressure.supplement) await page.getByText("Supplemental checks",{exact:true}).waitFor();
    if(actual.pressure.supplement?.state==="Review") {
      await page.getByText("Stopped for review",{exact:true}).first().waitFor();
    }
    expect((await page.title()).includes("5a"),"study identity");
    const first = page.locator(".sql").first();
    expect(await first.locator("svg").count()>=3,"time series");
    expect(await first.locator("svg").first().locator("rect").count()===host.rows[index].scans.length,"scan markers");
    await first.getByRole("slider").press("End");
    expect((await first.locator("output").innerText()).includes("After"),"keyboard navigation");
    await checkWidth();
  }
  const score = (median,outcome) => ({median,outcome,low:median-1,high:median+1,material:true,tolerance:1});
  const fixture = {...host, rows:[{...host.rows[index],stage:"primary",target:"pressure",clients:8}],
    exclusions:[[2,"incomplete lookup stream"]], comparisons:[{stage:"primary",condition:"pressure",clients:8,
      p99:score(-22,"regressed"),rate:score(8,"improved"),recovery:{left:[0],right:[null],outcome:"censored"}}]};
  const peer = {...fixture,label:"Worker 2",state:"In progress",at:"2000-01-01T00:00:00Z", comparisons:[{...fixture.comparisons[0],p99:score(-22,"inconclusive")}]};
  const sample = {...actual,pressure:{...actual.pressure,supplement:null,hosts:[fixture,peer]}};
  let fresh = true;
  await page.route("**/progress.json",route=>route.fulfill({json:sample,headers:{"X-Fresh":fresh?"1":"0"}}));
  try {
    await page.goto(origin+"/");
    await page.getByText("Unresolved",{exact:true}).first().waitFor();
    await page.getByText("Check contact",{exact:true}).first().waitFor();
    const body = await page.locator("#workers").innerText();
    for(const label of ["incomplete lookup stream","−22%","+8%","Censored","H5 · Recovery"])
      expect(body.includes(label),"fixture "+label);
    await checkWidth();
    fresh=false;
    await page.getByText("Stale data",{exact:true}).waitFor({timeout:17000});
    expect(await page.locator(".sql").count()===2,"lost snapshot");
    fresh=true;
    sample.pressure.hosts.pop();
    await page.getByText("Connected",{exact:true}).waitFor({timeout:10000});
    expect(await page.locator(".sql").count()===1,"stale worker");
    expect(!errors.length,errors.join(", "));
    return "5a desktop, mobile, controls, conflicting evidence, exclusions and recovery passed";
  } finally {
    await page.unroute("**/progress.json");
    await page.goto(origin+"/");
  }
}
