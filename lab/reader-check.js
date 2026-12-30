// Bind to one reviewed edition and sample using lab.access_check.
async page => {
  const review = /* review */ null;
  if (new URL(page.url()).origin !== review.origin) throw Error("Unexpected reader origin");
  return page.evaluate(async ({origin, checked, expected}) => {
    if (location.origin !== origin) throw Error("Unexpected reader origin");
    const paths = Object.keys(expected);
    for (const path of paths) {
      const [hash, mime] = expected[path];
      const res = await fetch(path, {
        mode: "same-origin", redirect: "error", cache: "no-store", signal: AbortSignal.timeout(8000)
      });
      const type = (res.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
      const cache = (res.headers.get("Cache-Control") || "").toLowerCase().split(",").map(s => s.trim());
      if (res.status !== 200 || res.url !== origin + path ||
          !(type === mime || (mime === "text/javascript" && type === "application/javascript")) ||
          (path === "/" && expected["/dashboard/"] ? !cache.includes("no-cache") && !cache.includes("no-store") :
           !cache.includes("no-store") || (location.protocol === "https:" && !cache.includes("private")))) {
        throw Error("Unexpected response at " + path);
      }
      const bytes = await crypto.subtle.digest("SHA-256", await res.arrayBuffer());
      const sum = Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2, "0")).join("");
      if (hash !== sum) throw Error("Content changed at " + path);
    }
    const age = Math.floor(Date.now()/1000) - checked;
    if (age < 0 || age >= 180) throw Error("Sample outside freshness window");
    return {matched: paths.length, checked};
  }, review);
}
