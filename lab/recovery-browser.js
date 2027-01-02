// A controlled clock and synthetic status, never a production outage or an owner session.
async page => {
  const base = new URL(page.url()).origin;
  if (!base.startsWith("http://127.0.0.1:")) throw Error("Local preview required");
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  const live = await (await page.request.get(base+"/status.json")).json();
  const start = Math.floor(Date.now()/1000);
  let sample = start;
  let changed = false;
  let archives = 0;
  let recoverDuringRead = false;
  await page.setViewportSize({width:375,height:900});
  const time = offset=>page.clock.setFixedTime(new Date((start+offset)*1000));
  await time(0);
  await page.route(base+"/status.json",route=>route.fulfill({
    headers:{"Cache-Control":"no-store"},json:{...live,checked:sample}
  }));
  await page.route(base+"/dashboard/roadmap.json",async route=>{
    archives++;
    if (recoverDuringRead) sample=start+180;
    if (changed) return route.fulfill({headers:{"Cache-Control":"no-store"},json:[]});
    await route.continue();
  });
  await page.goto(base+"/dashboard/");
  await page.locator("#check-edition summary").click();
  const startButton = page.getByRole("button",{name:"Watch recovery"});
  const output = page.locator("#check-edition [role=status]");
  const wait = text=>output.filter({hasText:text}).waitFor({timeout:8000});
  const refresh = async()=>{
    const seen = page.waitForResponse(base+"/status.json",{timeout:3000});
    await page.evaluate(()=>document.dispatchEvent(new Event("visibilitychange")));
    await seen;
  };
  const hide = ()=>page.evaluate(()=>{
    Object.defineProperty(document,"hidden",{value:true,configurable:true});
    document.dispatchEvent(new Event("visibilitychange"));
    delete document.hidden;
  });
  const begin = async()=>{
    sample=start;
    await time(0);
    await startButton.click();
    await wait("Ready.");
  };
  await begin();
  await page.getByRole("button",{name:"Stop watching"}).click();
  await wait("Incomplete.");
  if (archives) throw Error("Archive traffic before expiry");
  await begin();
  await hide();
  await time(179);
  await refresh();
  await time(180);
  await refresh();
  await wait("Waiting for recovery sample 1");
  if (archives!==1) throw Error("Stale reads");
  sample=start+181;
  await time(181);
  await refresh();
  await wait("Waiting for recovery sample 2");
  await refresh();
  await time(241);
  sample=start+241;
  await refresh();
  await wait("Compare these receipts");
  const lines=await output.innerText();
  if (archives!==3 || !lines.includes("Stale sample "+start) ||
      !lines.includes("static files · status excluded") ||
      ![181,241].every(n=>lines.includes("files · sample "+(start+n)+" · SHA-256 ")) ||
      await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))
    throw Error("Missing receipts or overflow");
  await begin();
  await time(180);
  await refresh();
  await wait("Waiting for recovery sample 1");
  await hide();
  await wait("Incomplete. Page hidden.");
  const partial=await output.innerText();
  if (!partial.includes("static files · status excluded") ||
      !partial.includes("Save the receipts") || partial.includes("files · sample") ||
      partial.includes("Compare these receipts")) throw Error("Invalid partial receipt");
  await begin();
  await time(180);
  recoverDuringRead=true;
  await refresh();
  await wait("Archive check missed the outage");
  recoverDuringRead=false;
  await begin();
  await time(180);
  await refresh();
  await wait("Waiting for recovery sample 1");
  sample=start+190;
  await time(190);
  changed=true;
  await refresh();
  await wait("edition changed");
  await begin();
  await time(901);
  await refresh();
  await wait("Check interrupted");
  if (errors.length) throw Error(errors.join(", "));
  return lines;
}
