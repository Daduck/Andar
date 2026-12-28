"use strict";

function showPressure(study) {
  const section = $("workers");
  section.hidden = false;
  document.title = "5a · PostgreSQL 19 · AndarDB";
  document.querySelector("#overview h1").textContent = "5a · PostgreSQL 19";
  const cards = box("worker-list");
  for (const host of study.hosts) {
    cards.append(box("worker",box("line",make("strong",host.label),text(host.state,"badge")),
      small(host.role), make("p",host.detail)));
  }
  section.append(cards);
  const panel = box("sustained");
  panel.append(box("heading",make("h2","Memory pressure"),text(study.phase,"badge")),
    make("p",study.note));
  const rows = study.pilots;
  if (rows.length) panel.append(make("h3","Sizing pilots"),
    table(["Observed","History","Clients","Load","p99 before","p99 during","p99 after","Block reads"],
      rows.map(r => [title(r.condition),fmt(r.size)+" MiB",fmt(r.clients),title(r.mode),
        ...r.p99.map(v=>fmt(v)+" µs"),r.reads==null?"Unknown":fmt(r.reads)+" MiB"])),
    small("Pilot data only. Block reads are charged inside the Linux VM. They cannot establish physical SSD traffic."));
  section.append(panel);
}
