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
  await page.waitForSelector("#timeline .finding");
  const studies = await page.locator("#list .row").evaluateAll(links => links.map(a => a.pathname));
  if (studies.length !== 8 || studies.some(p=>!p.startsWith("/dashboard/"))) throw Error("Studies");
  const snapshots = await page.locator("#timeline a[download]").evaluateAll(links => links.map(a => a.pathname));
  if (!snapshots.length || snapshots.some(p=>!p.startsWith("/dashboard/history/"))) throw Error("Snapshots");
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
  return {studies:studies.length,snapshots:snapshots.length};
}
