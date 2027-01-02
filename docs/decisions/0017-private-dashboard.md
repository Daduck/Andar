# 0017 · Private research dashboard

Status: accepted design for E8. Cloud activation requires independent
cost and access checks. [0016](0016-range-observer.md) still holds.

## Keep the website independent of the lab

Publish a reviewed edition as Workers Static Assets. Serve HTML, code,
approved numerical projections and a chronological index without running
a Worker script. A static response can serve an old study even if the
entire fleet is asleep. A tunnel depends on a running origin. A dynamic
Worker on each refresh would also compete for shared CPU allowance.

For a live signal, use one small object in a dedicated R2 Standard bucket
behind the same Access-protected hostname. A specific route without a
Worker lets the status path reach the bucket. Other paths use the
assets-only Worker. Require an authenticated owner for every research
path. Disable development and preview URLs. Never cache status or allow
the writer to access other buckets. Validate with empty resources before uploading any
evidence. Do not change another application's routes or account defaults.

## Separate the presentation from the research

The public surface is one fixed HTML page at exactly `/`. It has no
scripts, external resources or telemetry. Keep the application on the
entire hostname and add only an [exact public path](https://developers.cloudflare.com/changelog/post/2026-12-09-access-public-path-overrides/)
after the split edition is in place. Scoping Access only to `/dashboard`
would leave the separate bucket route and any legacy paths unprotected.
Keep the original `/status.json` path to retain the reviewed cache rule
and single object. Each write requires login challenges on both
`/dashboard/` and `/status.json`. Remove the exception before any rollback
to an older edition that served private content at the root.

Use `Cache-Control: no-transform` on both static surfaces. The first
anonymous check found an injected analytics script despite the page
policy blocking execution. The [verified release](../private-dashboard.md#permanent-edition)
preserves the approved bytes without changing zone-wide analytics.
Retain the private no-store rule and compare complete responses.

Keep the long-running controller in the Windows user's session. Recheck
usage and endpoint configuration at startup and every six hours. Separate
the local Wrangler usage check from the bucket-scoped upload. The
[operator guide](../private-dashboard.md#windows-logon) describes the
limitations of the forecast, login dependency and credential rotation.

North polls the already approved local and SSH probes, projects each
result under a fixed alias, then replaces one object over HTTPS. This
avoids distributing cloud credentials or expanding remote privileges.
A stopped collector makes all readings stale. Never infer an offline
computer solely from a missed heartbeat. Keep job monitoring and job
admission separate. No inbound commands, task submission or promotion.
Use the local reader as a fallback and keep raw evidence local.

Use the [S3 API](https://developers.cloudflare.com/r2/api/tokens/) for
live writes because R2 object permissions scoped to one bucket do not
work through the Cloudflare REST API. Keep the CLI simulator for local
checks. A successful simulation does not establish live authorization.
The [operator procedure](../private-dashboard.md#live-writer) separates
the deployment identity from the status writer.

## Budget and stopping conditions

The target is zero incremental spend. Require current account-wide usage,
capacity forecasts and an owner-approved host before activation. Stop
updates on expired usage evidence or insufficient margin. No paid add-ons,
hosted builds, tunnels, database, queue or extra scheduled cloud jobs.
Keep a last known good edition, retain unsuccessful measurements and
reconcile bytes before switching releases. A previous local approval
does not by itself authorize a public mirror.
