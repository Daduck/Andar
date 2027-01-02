// Installed only on the private split dashboard. Verification requires an owner click.
if (location.pathname === "/dashboard/") {
  const paths = /* inventory */ null;
  const origin = location.origin;
  const files = {...paths};
  delete files["/status.json"];
  const panel = el("details");
  const button = el("button", "Check served files");
  const archive = el("button", "Check archive only");
  const watch = el("button", "Watch recovery");
  const output = el("p");
  output.setAttribute("role", "status");
  panel.append(el("summary", "Check this edition"),
    el("p", "Compare the receipt with the approved release and the matching status sample on the controller."),
    button, " ", archive,
    el("p", "For a planned outage, start while connected. Keep this page visible for up to 15 minutes. This check cannot stop the controller."),
    watch, output);
  panel.id = "check-edition";
  $("home").append(panel);

  const fullLine = ({checked, hashes, digest}) =>
    Object.keys(hashes).length+" files · sample "+checked+" · SHA-256 "+digest;
  const archiveLine = ({hashes, digest}) =>
    Object.keys(hashes).length+" static files · status excluded · SHA-256 "+digest;

  button.onclick = () => verify(false);
  archive.onclick = () => verify(true);
  async function verify(staticOnly) {
    button.disabled = archive.disabled = watch.disabled = true;
    output.textContent = "Reading files…";
    try {
      output.textContent = staticOnly ? archiveLine(await readFiles({origin, paths:files}))
        : fullLine(await collectReceipt({origin, paths}));
    } catch (error) {
      output.textContent = "No receipt. " + error.message;
    } finally {
      button.disabled = archive.disabled = watch.disabled = false;
    }
  }

  // Observe ordinary refreshes. Only read an edition during the outage and twice after it.
  let stop;
  watch.onclick = async () => {
    if (stop) return stop.abort();
    stop = new AbortController();
    const {signal} = stop;
    const now = () => Math.floor(Date.now()/1000);
    const limit = now()+900;
    const timeout = setTimeout(()=>stop.abort("Watch timed out."), 900000);
    const progress = el("span");
    output.replaceChildren(progress);
    button.disabled = archive.disabled = true;
    watch.textContent = "Stop watching";
    const status = {origin, paths:{"/status.json":paths["/status.json"]}, signal};
    const check = () => {
      if (signal.aborted || now() >= limit || document.hidden) throw Error("Check interrupted");
    };
    function nextSample() {
      check();
      return new Promise((resolve,reject)=>{
        const cancel = () => reject(Error("Check interrupted"));
        signal.addEventListener("abort",cancel,{once:true});
        panel.addEventListener("sample",event=>{
          signal.removeEventListener("abort",cancel);
          resolve(event.detail);
        },{once:true,signal});
      });
    }
    function ageOf(stamp) {
      check();
      const elapsed = now()-stamp;
      if (!Number.isSafeInteger(stamp) || stamp <= 0 || elapsed < 0) throw Error("Invalid sample");
      return elapsed;
    }
    try {
      progress.textContent = "Checking the starting sample…";
      const first = await collectReceipt(status);
      let stamp = first.checked;
      progress.textContent = "Ready. Waiting for stale status.";
      while (ageOf(stamp)<180) {
        const observed = await nextSample();
        if (observed < stamp) throw Error("Sample moved backwards");
        stamp = observed;
      }
      document.addEventListener("visibilitychange",()=>{
        if (document.hidden) stop.abort("Page hidden. The watch stopped.");
      },{signal});
      progress.textContent = "Checking the archive during stale status…";
      const before = await readFiles(status);
      const start = now();
      if (before.checked!==stamp || ageOf(stamp)<180) throw Error("Stale sample changed");
      const saved = await readFiles({origin,paths:files,signal});
      const after = await readFiles(status);
      if (before.digest!==after.digest || ageOf(after.checked)<180) throw Error("Archive check missed the outage");
      output.prepend(el("span","Stale sample "+stamp+" · archive read "+start+"–"+now()),
        el("br"),el("span",archiveLine(saved)),el("br"));
      for (let i=1;i<=2;i++) {
        progress.textContent = "Waiting for recovery sample "+i+" of 2…";
        let observed;
        do {
          observed = await nextSample();
          if (observed < stamp) throw Error("Sample moved backwards");
        } while (ageOf(observed)>=180 || observed===stamp);
        const live = await collectReceipt({origin,paths,signal});
        check();
        if (live.checked!==observed || Object.keys(files).some(p=>live.hashes[p]!==saved.hashes[p]))
          throw Error("Sample or edition changed during verification");
        stamp = live.checked;
        progress.before(el("span",fullLine(live)),el("br"));
      }
      progress.textContent = "Compare these receipts with the controller.";
    } catch (error) {
      const reason = typeof signal.reason==="string" ? signal.reason : "Check stopped.";
      const next = output.firstChild===progress ? "" :
        " Save the receipts above before checking again. Once connected, use Check served files for a separate receipt.";
      progress.textContent = "Incomplete. "+(signal.aborted?reason:error.message)+next;
    } finally {
      clearTimeout(timeout);
      stop.abort();
      stop = null;
      button.disabled = archive.disabled = false;
      watch.textContent = "Watch recovery";
    }
  };
}
