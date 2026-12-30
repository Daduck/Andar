// Installed only on the private split dashboard. No automatic verification traffic.
if (location.pathname === "/dashboard/") {
  const paths = /* inventory */ null;
  const panel = el("details");
  const button = el("button", "Check served files");
  const output = el("p");
  output.setAttribute("role", "status");
  panel.append(el("summary", "Check this edition"),
    el("p", "Compare the receipt with the approved release and the matching status sample on the controller."),
    button, output);
  panel.id = "check-edition";
  $("home").append(panel);
  button.onclick = async () => {
    button.disabled = true;
    output.textContent = "Reading files…";
    try {
      const {checked, hashes, digest} = await collectReceipt({origin:location.origin, paths});
      output.textContent = Object.keys(hashes).length+" files · sample "+checked+" · SHA-256 "+digest;
    } catch (error) {
      output.textContent = "No receipt. " + error.message;
    } finally {
      button.disabled = false;
    }
  };
}
