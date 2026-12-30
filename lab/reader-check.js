// Bind to one reviewed edition and sample using lab.access_check.
async page => {
  const review = /* review */ null;
  const collect = /* collect */ null;
  if (new URL(page.url()).origin !== review.origin) throw Error("Unexpected reader origin");
  const {checked, hashes} = await page.evaluate(collect, {origin:review.origin, paths:review.paths});
  for (const [path, expected] of Object.entries(review.expected)) {
    if (hashes[path] !== expected) throw Error("Content changed at " + path);
  }
  if (checked !== review.checked) throw Error("Wrong sample");
  return {matched:Object.keys(hashes).length, checked};
}
