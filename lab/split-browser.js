// Run against the local split preview. Never depends on a signed-in session.
async page => {
  const base = new URL(page.url()).origin;
  if (!base.startsWith("http://127.0.0.1:")) throw Error("Local preview required");
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  const requests = [];
  page.on("request", r => requests.push(r.url()));
  for (const width of [1440, 390]) {
    await page.setViewportSize({width,height:900});
    await page.goto(base);
    await page.locator("summary").first().click();
    if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth ||
        getComputedStyle(document.querySelector("h1")).fontSize === "32px")) throw Error("Layout");
  }
  if (requests.some(u => u !== base + "/")) throw Error("Unexpected presentation request");
  await page.getByRole("link",{name:"Dashboard"}).click();
  await page.waitForSelector(".journey");
  await page.locator('nav [href="/dashboard/experiments/"]').click();
  await page.waitForSelector("#timeline .finding");
  const studies = await page.locator("#list .row").evaluateAll(links => links.map(a => a.pathname));
  if (studies.length !== 8 || studies.some(p=>!p.startsWith("/dashboard/"))) throw Error("Studies");
  const snapshots = await page.locator("#timeline a[download]").evaluateAll(links => links.map(a => a.pathname));
  if (!snapshots.length || snapshots.some(p=>!p.startsWith("/dashboard/history/"))) throw Error("Snapshots");
  const latest = await page.locator("#recent .row").evaluateAll(links => links.map(a => a.pathname));
  if (latest.length !== 22 || !latest.includes("/dashboard/experiments/7d.8b/") || !latest.includes("/dashboard/experiments/7d.8/") ||
      latest.some(p=>!p.startsWith("/dashboard/experiments/"))) throw Error("Research links");
  for (const path of latest) {
    await page.goto(base+path);
    await page.waitForSelector("#back");
    if (!await page.locator("#home h1").textContent().then(s=>s.startsWith(path.split("/")[3])) ||
        await page.locator("#home > section:visible").count()!==1 ||
        await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)) throw Error(path);
  }
  await page.locator('nav [href="/dashboard/machines/"]').click();
  await page.waitForSelector("#fleet .machine");
  await page.locator('nav [href="/dashboard/roadmap/"]').click();
  await page.waitForSelector("#tracks .blocked");
  const roadmap=base+"/dashboard/roadmap.json";
  const focus=page.locator("#milestone");
  for (const active of [true,false]) {
    const rows=[["Platform","E8",active?"Active":"Verified","Archive"],
      ["Storage","7d","Planned","Replay"],["Storage","7d live","Blocked","Hold"]];
    await page.route(roadmap,route=>route.fulfill({json:rows}),{times:1});
    await page.reload();
    await page.waitForSelector("#tracks .blocked");
    const expected=active?"Active · Platform · E8 · Archive":"Planned · Storage · 7d offline · Replay";
    if (await focus.textContent()!==expected) throw Error("Roadmap focus");
  }
  await page.locator("nav .brand").click();
  await page.locator("#check-edition summary").click();
  const check = page.getByRole("button",{name:"Check served files"});
  const output = page.locator("#check-edition p[role=status]");
  await check.click();
  await page.waitForFunction(()=>!document.querySelector("#check-edition button").disabled);
  const receipt = await output.innerText();
  if (!/^\d+ files · sample \d+ · SHA-256 [0-9a-f]{64}$/.test(receipt)) throw Error(receipt);
  if (await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)) throw Error("Receipt overflow");
  await page.route(base+"/status.json", route=>route.fulfill({headers:{"Cache-Control":"no-store"},json:{checked:1}}));
  await check.click();
  await page.waitForFunction(()=>!document.querySelector("#check-edition button").disabled);
  if (!(await output.innerText()).includes("Sample outside freshness window")) throw Error("Stale receipt");
  await page.getByRole("button",{name:"Check archive only"}).click();
  await page.waitForFunction(()=>!document.querySelector("#check-edition button").disabled);
  const archive = await output.innerText();
  if (!/^\d+ static files · status excluded · SHA-256 [0-9a-f]{64}$/.test(archive) ||
      parseInt(archive)!==parseInt(receipt)-1) throw Error(archive);
  await page.unroute(base+"/status.json");
  const target = base + snapshots[0];
  await page.route(target, route=>route.fulfill({status:200,body:"{}",contentType:"text/html"}));
  await check.click();
  await page.waitForFunction(()=>!document.querySelector("#check-edition button").disabled);
  if (!(await output.innerText()).includes("Unexpected response at "+snapshots[0])) throw Error("Bad type accepted");
  await page.unroute(target);
  for (const path of studies) {
    await page.goto(base + path);
    await page.waitForFunction(()=> document.querySelector(".homeLink") ||
      document.querySelector("#context")?.textContent.includes("2026") ||
      document.querySelector("table"));
    const home = page.locator('a[href="/dashboard/"]').first();
    if (!await home.count()) throw Error("Missing return link at " + path);
  }
  if (requests.some(u=>u!==base+"/" && u!==base+"/status.json" && !u.startsWith(base+"/dashboard/")))
    throw Error("Request escaped the dashboard");
  if (errors.length) throw Error(errors.join(", "));
  return {studies:studies.length,snapshots:snapshots.length,receipt,archive};
}
