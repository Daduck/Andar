// Installed only on the private split dashboard. No automatic verification traffic.
if (location.pathname === "/dashboard/") {
  const paths = /* inventory */ null;
  const panel = el("details");
  const button = el("button", "Check served files");
  const archive = el("button", "Check archive only");
  const output = el("p");
  output.setAttribute("role", "status");
  panel.append(el("summary", "Check this edition"),
    el("p", "Compare the receipt with the approved release and the matching status sample on the controller."),
    button, " ", archive, output);
  panel.id = "check-edition";
  $("home").append(panel);
  button.onclick = () => verify(false);
  archive.onclick = () => verify(true);
  async function verify(staticOnly) {
    button.disabled = archive.disabled = true;
    output.textContent = "Reading files…";
    try {
      if (staticOnly) {
        const files = {...paths};
        delete files["/status.json"];
        const {hashes, digest} = await readFiles({origin:location.origin, paths:files});
        output.textContent = Object.keys(hashes).length+" static files · status excluded · SHA-256 "+digest;
        return;
      }
      const {checked, hashes, digest} = await collectReceipt({origin:location.origin, paths});
      output.textContent = Object.keys(hashes).length+" files · sample "+checked+" · SHA-256 "+digest;
    } catch (error) {
      output.textContent = "No receipt. " + error.message;
    } finally {
      button.disabled = archive.disabled = false;
    }
  }
}
