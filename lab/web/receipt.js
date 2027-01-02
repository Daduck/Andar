// Shared by the signed-in overview and the independent Playwright reader.
async function readFiles({origin, paths, signal}) {
  if (location.origin !== origin) throw Error("Unexpected reader origin");
  async function digest(bytes) {
    const hash = await crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(hash), x => x.toString(16).padStart(2, "0")).join("");
  }
  const hashes = {};
  let checked;
  for (const path of Object.keys(paths).sort()) {
    const timeout = AbortSignal.timeout(8000);
    const res = await fetch(path, {
      mode:"same-origin", redirect:"error", cache:"no-store",
      signal:signal ? AbortSignal.any([signal, timeout]) : timeout
    });
    const type = (res.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
    const cache = (res.headers.get("Cache-Control") || "").toLowerCase().split(",").map(s => s.trim());
    const mime = paths[path];
    const publicRoot = path === "/" && paths["/dashboard/"];
    if (res.status !== 200 || res.url !== origin + path ||
        !(type === mime || (mime === "text/javascript" && type === "application/javascript")) ||
        (publicRoot ? !cache.includes("no-cache") && !cache.includes("no-store") :
         !cache.includes("no-store") || (location.protocol === "https:" && !cache.includes("private")))) {
      throw Error("Unexpected response at " + path);
    }
    const bytes = await res.arrayBuffer();
    hashes[path] = await digest(bytes);
    if (path === "/status.json") checked = JSON.parse(new TextDecoder().decode(bytes)).checked;
  }
  return {checked, hashes, digest:await digest(new TextEncoder().encode(JSON.stringify(hashes)))};
}

async function collectReceipt(spec) {
  const receipt = await readFiles(spec);
  const age = Math.floor(Date.now()/1000) - receipt.checked;
  if (!Number.isSafeInteger(receipt.checked) || age < 0 || age >= 180) throw Error("Sample outside freshness window");
  return receipt;
}
