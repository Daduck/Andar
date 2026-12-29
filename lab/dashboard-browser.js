// Run on a dashboard with all five reviewed projections.
async page => {
  const expect = (ok, why) => {if (!ok) throw Error(why);};
  const base = new URL(page.url()).origin;
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  const widthOK = async () => expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"overflow "+page.url());
  for (const width of [1366,375]) {
    await page.setViewportSize({width,height:900});
    await page.goto(base+"/");
    await page.getByText("Connected",{exact:true}).waitFor();
    expect(await page.locator(".machine").count()===3,"machine count");
    expect(await page.locator(".row").count()===5,"study count");
    await widthOK();
    await page.locator('[href="/5b/"]').click();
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
    await page.locator("summary").click();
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
  await page.route("**/status.json",route=>route.abort());
  await page.reload();
  await page.getByText("Status stale").waitFor();
  expect(await page.getByText("Unknown",{exact:true}).count()===3,"stale states");
  await page.unroute("**/status.json");
  await page.reload();
  await page.getByText("Serving",{exact:true}).waitFor();
  expect(!errors.length,errors.join(", "));
  return "Desktop, mobile, costs, losses, faults, study routes and stale states verified";
}
