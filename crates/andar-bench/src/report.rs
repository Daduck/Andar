use andar_bench::{
    replay::{PERIODS, Trial},
    workload::{Case, Profile},
};
use andar_core::cache::Policy;
use serde_json::json;
use std::fmt::Write;

pub struct Report {
    pub html: String,
    pub results: String,
    pub summary: String,
    pub rereads: String,
}

impl Report {
    pub fn new(p: Profile, seed: u64) -> Self {
        let html = format!(
            r#"<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AndarDB · scan interference</title>
<link rel="icon" href="data:,">
<style>
body{{margin:3rem auto;max-width:970px;padding:0 4%;font:16px/1.5 system-ui;color:#162e38;background:#f9faf7}}
h1,h2{{letter-spacing:-.03em}}h2{{margin:2em 0 .4em}}small,b{{color:#116352}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
th,td{{padding:.5rem;text-align:right;border-bottom:1px solid #cdd9d7}}:first-child:is(td,th){{text-align:left}}
section{{overflow:auto}}svg{{width:100%;display:block}}.map{{display:flex;height:16px;gap:1px;margin:4px 0;background:#e6eeed}}i{{flex:1;background:#006350}}
aside{{border-left:4px solid #126c61;padding:.9em 1em;background:#e6eeed}}
.map i:nth-child(33){{margin-left:5px}}
@media(max-width:760px){{
 body{{margin:1.5rem auto}} h2{{margin:1.25em 0 .4em}}
 tr:first-child{{display:none}} tr{{display:block;margin-bottom:1em}}
 td{{display:flex;justify-content:space-between;padding:.25rem 0}}
 td:first-child{{color:#116352;font-weight:bold}}
 td[data-label]::before{{content:attr(data-label)}}
 svg text{{font-size:23px}}
}}
</style><main><b>AndarDB / SIMULATION</b><h1>Can active pages survive a scan?</h1>
<p>{} · seed {seed} · {} slots · 8 KiB pages · {} warmup points excluded</p>
<p>A makes frequent point lookups. B reads each page once. Each miss costs one simulated page read.</p>
<!--mixed-->
<p>Negative deltas mean fewer source bytes than the stronger reference for each workload. The middle half of A is the scan interval in mixed and shift. Recovery counts the next 1,000 A requests or the remaining requests if fewer. These counts cannot predict latency, physical reads or SQL throughput.</p>"#,
            p.name,
            p.slots,
            p.warm()
        );
        Self{html,results:String::new(),summary:"case,policy,requests,hits,misses,rereads,source_bytes,bytes_per_request,reference,delta_bytes,metadata_bytes\n".into(),
        rereads:"case,policy,sequence,dataset,relation,block\n".into()}
    }
    pub fn add(&mut self, p: Profile, group: &[Trial]) {
        let reference = group
            .iter()
            .filter(|t| t.policy != Policy::ScanResistant)
            .min_by_key(|t| t.total.bytes())
            .unwrap();
        let case = reference.case.name();
        let heading = match reference.case {
            Case::Alone => "A alone",
            Case::Mixed => "A with a full scan of B",
            Case::Shift => "A changes its active range after the scan",
            Case::Uniform => "Uniform random lookups in A",
            Case::Scan => "B alone",
        };
        let baseline = reference.policy.name();
        write!(self.html,"<h2>{heading}</h2><section><table><tr><th>Policy<th>Hits<th>Misses<th>Source bytes<th>Δ vs {baseline}<th>A middle misses<th>B served<th>A recovery misses").unwrap();
        for t in group {
            let name = t.policy.name();
            let c = t.total;
            let delta = c.bytes() as i64 - reference.total.bytes() as i64;
            writeln!(
                self.summary,
                "{case},{name},{},{},{},{},{},{:.2},{},{delta},{}",
                c.requests(),
                c.hits,
                c.misses,
                c.rereads,
                c.bytes(),
                c.bytes() as f64 / c.requests() as f64,
                reference.policy.name(),
                t.metadata
            )
            .unwrap();
            let during = t.counts[2];
            if t.case == Case::Mixed && t.policy == Policy::ScanResistant {
                let summary = format!(
                    "<aside><b>Mixed workload · {:+.2}% source bytes vs {baseline}</b><br>Scan-resistant admission recorded {} A misses during the scan. The reference recorded {}. Both served all {} B requests.</aside>",
                    100.0 * delta as f64 / reference.total.bytes() as f64,
                    during[0].misses,
                    reference.counts[2][0].misses,
                    during[1].requests()
                );
                self.html = self.html.replace("<!--mixed-->", &summary);
            }
            write!(
                self.html,
                "<tr><td>{name}<td data-label='Hits'>{}<td data-label='Misses'>{}<td data-label='Source bytes'>{}<td data-label='Δ vs {baseline}'>{delta:+}<td data-label='A middle misses'>{}<td data-label='B served'>{}<td data-label='A recovery misses'>{}",
                c.hits,
                c.misses,
                c.bytes(),
                during[0].misses,
                during[1].requests(),
                t.counts[4][0].misses
            )
            .unwrap();
            for (period, counts) in PERIODS.iter().zip(t.counts) {
                for (dataset, count) in ["A", "B"].iter().zip(counts) {
                    if count.requests() == 0 {
                        continue;
                    }
                    let row = json!({"mode":"simulation","case":case,"policy":name,"period":period,
                        "dataset":dataset,"repeat":1,"hits":count.hits,"misses":count.misses,"rereads":count.rereads,
                        "source_bytes":count.bytes(),"device_bytes":null,"metadata_bytes":t.metadata});
                    writeln!(self.results, "{row}").unwrap();
                }
            }
            for (seq, db, block) in &t.rereads {
                writeln!(self.rereads, "{case},{name},{seq},{db},1,{block}").unwrap();
            }
        }
        self.html.push_str("</table></section>");
        if !matches!(reference.case, Case::Mixed | Case::Shift) {
            return;
        }
        self.html.push_str(
            "<h3>A hit rate per 1,000 requests</h3><p>The shaded interval marks the B scan.</p>",
        );
        if p.points < 4000 {
            self.html
                .push_str("<p>Tiny has one window. Use small for a time series.</p>");
        }
        for t in group {
            write!(self.html,r##"<b>{}</b><svg viewBox="0 0 890 155" role="img" aria-label="Hit percentage by A request window"><rect x="260" y="12" width="400" height="100" fill="#f3e5c4"/><path d="M60 12H860M60 62H860M60 112H860" stroke="#bccbc9"/><g font-size="13"><text y="18">100%</text><text y="116">0%</text><text x="60" y="137">0</text><text x="860" text-anchor="end" y="137">{} A requests</text></g>"##,t.policy.name(),p.points).unwrap();
            for (i, hits) in t.windows.iter().enumerate() {
                let width = 800.0 / t.windows.len() as f64;
                let height = *hits as f64 / 10.;
                write!(self.html,r##"<rect x="{}" width="{width}" y="{}" height="{height}" fill="#126c61"><title>Window {} · {height}%</title></rect>"##,60.+i as f64*width,112.-height,i+1).unwrap();
            }
            self.html.push_str("</svg><small>Before / midpoint / end of scan · A left, B right · darker means more resident pages</small>");
            for bins in &t.heat {
                self.html.push_str("<div class=map>");
                for (i, n) in bins.iter().enumerate() {
                    write!(
                        self.html,
                        "<i title='Range {i}: {n} pages' style='opacity:{}'></i>",
                        *n as f64 * 32. / p.half as f64
                    )
                    .unwrap();
                }
                self.html.push_str("</div>");
            }
        }
    }
    pub fn artifacts(&self) -> [(&'static str, &str); 4] {
        [
            ("summary.csv", &self.summary),
            ("results.jsonl", &self.results),
            ("rereads.csv", &self.rereads),
            ("report.html", &self.html),
        ]
    }
}
