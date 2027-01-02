# E8 · Private dashboard operator guide

[Decision](decisions/0017-private-dashboard.md) · [Publication boundary](progress-website.md#publication-boundary)
· [Milestones](../PLAN.md#dashboard-milestones) · [Checklist](../BACKLOG.md#e8--private-dashboard)

## Permanent edition

On 2 January 2027 the reviewed release put the project overview,
roadmap, machine signals and study pages under one private entry point.
The [section routes](progress-website.md#research-dashboard) added eleven
pages. The loopback reader matched all 25 findings and ten distinct
historical snapshots to the approved archive.

After the exact root exception, the anonymous response initially
contained 367 extra bytes of analytics markup. The content security
policy blocked the script. Adding `no-transform` to the static headers
restored the exact 9,026-byte introduction and its policy. The 52
private addresses still redirected anonymous requests to Access.
The static build had no code bindings or preview endpoint.

The encrypted writer replaced the pilot. After a controlled task stop
and start, two successive uploads 60 seconds apart matched independent
R2 reads. The same collector remained active. On the final release,
the signed-in browser then matched all 51 static responses and the
status object twice. These adjacent samples were 60 seconds apart.
Independent R2 reads matched the two inputs (762 and 763 bytes).
All three machines reported contact.

The controlled stop and start exercised a manual
restart of the scheduled task. Later exercises verified [unattended restart](#recovery-exercise-on-2027-01-02)
and [archive access during a controller outage](#owner-outage-verification).

## Private activation evidence

On 30 December 2026 the operator verified the existing free Access
plan, available seats, identity provider, proxied wildcard and absence
of a conflicting record or route. A separate exact-email policy protects
the whole hostname. The existing shared policy allowed another address
and was left unchanged. The policy tester approved the only active user.
The account forecast passed with four visible tabs and twice the modeled
traffic. Recheck usage before renewing the time-limited writer review.

The empty edition served its placeholder after owner login. The separate
status path reached the empty Standard bucket and returned object not
found. The proxied record, certificate, ownership, two routes and exact
status cache bypass were verified. Development and preview endpoints
were disabled. During Access propagation two early probes stopped on
missing or unverifiable challenges. All 40 paths subsequently challenged
anonymous requests before and after the reviewed deployment.

The static build matched all 40 local files including the header file.
The authenticated HTTPS overview linked 25 findings. All eight study
pages opened. The displayed JSON for all ten distinct archived snapshots
matched the SHA-256 digests in their links. The 7b page showed the six
failed stock pairs. With no status object the browser reported stale
status and three unknown hosts.

After the live writer started, two consecutive samples taken 60 seconds
apart were read back independently through the R2 API. Both 761-byte
objects matched their local samples byte for byte and matched the logged
digests. Both reported three reachable hosts with fresh readings. R2
returned JSON with `Cache-Control: private, no-store`. All 40 paths
still challenged anonymous readers. The storage readback does not
establish what the signed-in browser received through the custom domain.
See the [remaining checks](../BACKLOG.md#e8--private-dashboard).

### Interrupted uploads

On 30 December 2026 the pilot skipped three scheduled uploads under
a temporary hold. Collection continued. The signed-in overview showed
stale status and three stale machine readings. A direct R2 read at
211 seconds matched the last published bytes. The 7b archive still
showed six failed pairs, 933,566 records and 483,268 replayed pages.
After the hold expired, the next upload matched the new local sample.
The open overview returned to connected with all three machines online.

All three physical hosts independently verified the Access login
redirect on the overview, 7b and status during the interruption. The
Mac's Python installation could not validate the certificate chain.
The system curl client verified it with default TLS checks. These were
anonymous requests. Only the controller had a signed-in reader during
this first exercise.

## Split deployment

Use the [reviewed source sequence](#review-and-rebuild). For a split
release add `--split` to the final build command. For example, with one
reviewed projection directory:

```powershell
$site = python -m lab.edition --split "$private/review.json" "$private/releases" "$source"
if ($LASTEXITCODE) { throw 'Split edition rejected' }
python -m lab.preview "$site" "$private/status.json" --port 8791
```

Run `lab/split-browser.js` with the local Playwright CLI against that
preview. The presentation must load in one request. The study pages
and snapshot links must stay under `/dashboard/`. Compare the split
JSON byte for byte with the corresponding approved edition.

Keep the whole hostname protected while deploying the reviewed split
build. Follow the [activation checks](#private-activation-and-rollback)
with the current controller. A legacy writer requires a challenge at
the root and must be replaced before opening it. Check all private
paths with the anonymous command below, including both dashboard URL
forms and the independent status object.

In the existing application under Destinations, use
[Manage public paths](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/#make-specific-paths-public)
to add only the exact path `/`. Do not enter `/*` or narrow the Access
hostname to a subdirectory. Save and run:

```powershell
python -m lab.access_check "$site" anonymous "$dashboardHost" "$team" --public
```

Require all challenges and an exact match for the anonymous HTML and
its content security policy. If any check fails, remove the public path
and verify the root challenge. Always restore full protection before
rolling back to an edition that served private content at the root.

On 30 December 2026 the split release kept the original JSON bytes.
All 41 private paths challenged anonymous requests after deployment.
This result alone cannot confirm public access to the introduction.
The [receipt check](#owner-browser-receipts) changed only the dashboard
script and stylesheet. All 41 private challenges passed again. Browser
access was interrupted after the first successful receipt. A new pair
on the same release matched all 40 static responses and the exact
status bytes twice. The upload journal confirmed adjacent writes. Both
samples (762 and 766 bytes) also matched independent R2 reads with
private, no-store metadata. This verified the pilot before opening the
introduction. A denied signed-in identity still needs a separate test.

The first 98 pilot uploads all matched their logged digests. North and
south reported contact in all 98. West reported contact in 89. All nine
unknown readings on west matched a local 30-second SSH inspection
timeout at the same timestamp. Each preserved the last sample and
reported contact again on the next upload. The deadline explains why
these readings were withheld. It does not identify what delayed SSH or
explain the earlier loopback run.

## Local acceptance

The three physical probes returned CPU, memory, availability and tool
signals. The first reviewed edition contains eight studies, 21 findings,
37 readable paths and a response header file. The local browser checks
covered mobile and desktop, both signs, ambiguous results, offline and
unknown hosts, clock skew, suspended collection, recovery and reading
history without status. The static dry run reproduced the files and a
local R2 round trip preserved the combined status bytes. This establishes
local behavior only. The separate HTTPS observations are recorded above.

The eight-hour loopback check on 30 December 2026 recorded a current
response in all 480 scheduled minutes, with 475 distinct collector
timestamps. The oldest response was 65 seconds old. Two hosts had
480 fresh samples each. The third had 470 fresh and ten stale readings,
each fresh again at the next poll. All 33 sweeps matched the 37 archived
routes byte for byte. These observations cannot establish uninterrupted
peer connectivity or identify the cause of an individual missed probe.
All ten stale readings followed a collector timestamp gap of 86–88
seconds, then a 32–33 second interval. That pattern fits a 30-second
inspection timeout. The original run did not record the cause.

## Review and rebuild

Use a private working directory outside the checkout for configuration,
releases and samples. In the PowerShell examples `$private` is its absolute
path and `$source` is an existing directory of [reviewed projections](progress-website.md#research-dashboard).
Always start from the repository root. Read every nested value before
pinning. Keep the originals and prior review records.

Create `dates.json` with an array of objects, one per source directory in
oldest to newest order. For one edition use the following shape. Dates
record when the results entered the research record, in UTC.

```json
[{"e6":"2026-12-27","e7":"2026-12-28","4g":"2026-12-28","5a":"2026-12-29","5b":"2026-12-29","5c":"2026-12-29","7a":"2026-12-29","7b":"2026-12-29"}]
```

```powershell
python -m lab.edition --candidate "$private/dates.json" "$private/draft.json" "$source"
```

Compare the draft's raw SHA-256 pins, dates and projected field shapes
with the reviewed inputs. Shape hashes cover nested paths and types.
A hash cannot authorize its own input. After independent review, save
the approved array separately as `review.json`. Append the same sequence
of source directories to both commands for a multi-edition rebuild.
The latest edition provides the study pages. The timeline keeps each
distinct projection once and links its exact historical JSON. A changed
reference or workload gets its own comparison. Never average across hosts.

```powershell
$site = python -m lab.edition "$private/review.json" "$private/releases" "$source"
if ($LASTEXITCODE) { throw 'Edition rejected' }
python -m lab.preview "$site" "$private/status.json" --port 8791
```

Open [the loopback preview](http://127.0.0.1:8791/). Without a collector,
the archive remains readable and the signal is stale. Use the browser
procedure in [AGENTS.md](../AGENTS.md#verification) on this port with
`lab/dashboard-browser.js` and `lab/edition-browser.js` during collection.
Both intentionally interrupt the status request inside the browser.

## Read-only collection

Run the following on the Windows controller in another terminal. Use
`--once` for one sample, or leave it running for one sample per minute.

```powershell
python -m lab.telemetry "$private/probes.json" "$private/status.json" --once
```

For intermittent misses, add `--diagnostics` to the collector at startup.
Keep stderr local. A missed probe emits only the Unix timestamp, fixed
role and a category. An explicit inspector SSH deadline is distinct from
the collector's own timeout. Other failures remain unclassified where
necessary. The status object and admission rules are unchanged.

The private settings object contains `west` and `south` SSH aliases and
absolute paths `windows_probe` and `mac_probe` to the approved read-only
activity inspectors. The Windows inspector takes the alias before
`--require-idle`. The Mac inspector targets its pinned host. Both must
recognize the expected identity. Verify host keys separately. Optional
`rust_home` points to the Windows worker's tool root containing
`cargo/bin`. Optional `tailscale` and `peers` point to the local executable
and a private JSON array of two node IDs in west, south order.

Optional `jobs` maps aliases to private local report paths. Each report
contains a study key in `study`, integer `done` and `total`, Unix seconds
in `at` and a `state` of running, paused, waiting, failed or finished.
Missing or invalid configured reports withhold readiness. Only a fresh
sample can describe current capacity. A failed probe retains its old
timestamp. Only explicit network evidence can mark a host offline.
Samples expire at 180 seconds. The browser polls every 30 seconds when
visible and backs off on errors. No dashboard state admits a job.

Host Docker reflects the probe account. An optional `vm_check` records
the last independently verified guest test on west. It requires Unix
seconds in `at`, a numeric three-part `version` and `powered_off` set to
true. Check the guest result, shutdown log, process exit and closed port
before recording it. Collection never boots a VM.

## Local cloud rehearsal

Use the official [Cloudflare CLI](https://github.com/cloudflare/cf)
1.4.0, MIT or Apache-2.0, installed separately from the project. Set
`$cf` to its absolute executable path. Use a dedicated, empty CLI working
directory with no inherited application settings. Keep its output outside
the release. A valid status sample must be less than two minutes old.

```powershell
python -m lab.cloud_budget
python -m lab.relay "$private/status.json" --cf "$cf" --once
& $cf r2 objects get status.json --bucket-name andar-research-status --local --persist-to "$private/r2-local"
Copy-Item bench/dashboard/cloudflare.config.ts "$private/cli/cloudflare.config.ts"
Push-Location "$private/cli"
try { & $cf deploy "$site" --dry-run } finally { Pop-Location }
```

Compare the returned object with the canonical, sorted compact JSON.
Confirm the build output has exactly the release files, no script or
bindings, name `andar-research`, trailing slashes, no fallback page,
and development and preview URLs disabled. A dry run changes no traffic.

## Cost gate

[Static assets](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/)
have no per-request charge when no script runs. Verify the existing
[Standard storage allowance](https://developers.cloudflare.com/r2/pricing/)
across the whole account. The model uses a 31-day month, one combined
replacement per minute and one continuously visible tab.

| Hosts | Maximum modeled bytes | Combined writes | Separate writes | Reads |
|---:|---:|---:|---:|---:|
| 3 | 4,096 | 44,640 | 133,920 | 89,280 |
| 10 | 11,264 | 44,640 | 446,400 | 89,280 |
| 100 | 103,424 | 44,640 | 4,464,000 | 89,280 |

Only three hosts are implemented. The relay enforces 4 KiB. Forecast
all other usage through the end of the billing period. Allow for tabs,
restarts, retries, object metadata and operator checks. Require the
forecast plus twice the modeled contribution to stay within 80% of
10 GB-month, one million Class A and ten million Class B operations.
The check is a forecast, never a hard spending cap. Expiry stops new
writes. Existing readers could still incur reads. Disable the status
route at the access layer if the margin disappears. If the account
cannot support zero incremental spend, keep the deployment local.

## Private activation and rollback

1. Confirm account, plan, billing headroom, existing DNS, wildcard
   behavior and ownership. Stop on any conflict or missing permission.
   Require a dedicated hostname and existing free Access capacity.
2. Protect the entire hostname with [Cloudflare Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/).
   Allow only the approved owner's exact email. Verify the identity
   provider. No domain-wide grants, bypass policies or alternate endpoints.
   Only a verified split deployment may expose the exact public root.
3. Before uploading data, test with empty resources. Use a dedicated
   [Standard bucket](https://developers.cloudflare.com/r2/buckets/public-buckets/)
   named `andar-research-status` with its development URL disabled.
   Check the proxied custom domain. Use [specific routes](https://developers.cloudflare.com/workers/configuration/routing/routes/)
   for the assets-only Worker on `/*` and a more specific route with no
   Worker on `/status.json*`. Only that object belongs in the bucket.
   Require cache bypass and private no-store headers on status. Do not
   assume the assets header file applies to R2.
4. [Check every route](#one-off-route-checks) including scripts, archived JSON and status.
   Check a denied identity and the sole allowed identity. Verify redirects,
   status freshness, MIME types and route precedence. Review the exact
   dry-run bytes before releasing them. Keep deployment credentials
   separate from the bucket-scoped writer on the controller.
5. The relay uses local simulation unless explicitly given `--live-review`
   with a private JSON path. Its keys are the reviewed 32-character
   lowercase hexadecimal account ID in `account`, `host`, the full Access `team`
   hostname, verified booleans `access`, `no_cache`, `private_routes` and
   `budget`. The budget holds Unix seconds `checked` and `until` at most
   24 hours apart, integer `tabs`, booleans `standard` and `static_only`,
   plus `other` with forecast `storage` in bytes, `writes` and `reads`.
   Both `/dashboard/` and `/status.json` must challenge anonymous requests
   before each write.
   The [live writer](#live-writer) derives the exact S3 endpoint from
   the reviewed account and pins the bucket and object in code.
   A changed review or expired sample or budget stops the upload.
   A successful PUT cannot establish the bucket's access policy.
6. Reconcile all served bytes and two successive samples. Stop collection,
   wait for stale status, then verify the archive from another machine
   with the controller offline. Restore collection and confirm recovery.
   If a gate fails, stop the relay, deny access, detach only the dedicated
   routes as needed and return to the last reviewed local edition.
   Never fall through to an unprotected origin or remove unrelated routes.

## Live writer

The local simulator uses `cf`. For live operation use the controller's
system [curl](https://curl.se/docs/manpage.html#--aws-sigv4) with SigV4
and response header support (tested with Windows curl 8.23.0,
[curl license](https://curl.se/docs/copyright.html)). No SDK is required.
Use only a dedicated R2 Object Read & Write key scoped to the single
Standard bucket. [Cloudflare supports this permission only through S3](https://developers.cloudflare.com/r2/api/tokens/).
Do not grant account-wide storage access to make a REST request work.

Supply the access key ID and secret access key to the private controller
process as `ANDAR_R2_KEY_ID` and `ANDAR_R2_SECRET`. Keep both out of
the review file, command history, repository, workers and logs. The
writer passes the credentials to curl on standard input. It disables
configuration files, proxies and redirects and sends a single HTTPS PUT
with a content digest and private no-store metadata. It checks the HTTP
status, final URL, byte count and presence of a single-part ETag.
Independently verify served bytes with the owner browser.

After all activation checks with empty resources, hold a validated
sample in a separate file for the one-shot test. Use a fresh filename
for each sample. Use the same file for the corresponding reader check.

```powershell
python -m lab.relay "$private/sample.json" --live-review "$private/live.json" --once
```

For continuous service use the collector's rotating `status.json`
and omit `--once`. Stop on loss of protection or budget headroom.

## Windows logon

Use a private installation outside Git, writable only by the controller
user and administrators. Copy the pinned `lab` package and both
PowerShell scripts from `bench/dashboard` there. Keep the approved live
review as `review.json`. Set `controller.json` to an object with absolute
paths for `python`, `wrangler`, `probes` and `status`. Use the same probe
settings and status file as the collector. Set the optional `pilot` field
only to the dedicated directory of a pilot that honors a `stop` file.

1. Run `powershell.exe -NoProfile -File .\controller.ps1 -CheckOnly`
   from that directory. This uses the local Wrangler session for usage
   and configuration reads. It neither uploads nor requires the S3 key.
2. Run `powershell.exe -NoProfile -STA -File .\configure.ps1`. Enter the
   dedicated Object Read & Write key for the status bucket only. Both
   fields are protected with Windows current-user encryption in
   `writer.dpapi`. Wait for the save confirmation. Never copy it to a
   worker or put secrets in arguments.
3. Use a single limited, interactive Task Scheduler entry at this user's
   logon with a second time trigger repeating every five minutes. Use
   **IgnoreNew** to skip starts while an instance is running. Keep the
   logon trigger, principal, action, working directory and limits intact.
   Verify the next scheduled start and confirm recovery after a failed
   process. Do not rely solely on the configured restart count.
   Set the private directory as the working directory. Run
   `powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -File .\controller.ps1`
   with overlapping starts disabled and no execution time limit. The
   local lock also prevents concurrent controllers. The controller
   checks for an existing collector using the same output before starting
   one. The first successful replacement upload retires the pilot.
   The last two confirmed inputs are kept in `published.json` and
   `previous.json` for offline comparison. An unconfirmed `pending.json`
   is never evidence of a successful write.
4. Inspect `controller-state.json` and the served sample. An active task
   can still be waiting for credentials or an approved review. To pause
   uploads, create an empty `hold` file. To end supervision, create an
   empty `stop` file. Keep it present throughout maintenance, including
   scheduled starts. Neither action kills a separate collector. To
   rotate the key, hold uploads, move the encrypted file to a private
   backup, configure the replacement and resume. Verify delivery before
   revoking the old key and removing its backup.

`lab.usage` uses the existing [Wrangler CLI](https://github.com/cloudflare/workers-sdk/tree/main/packages/wrangler)
(tested with 4.173.1, MIT or Apache-2.0) for the read-only account
check at startup and every six hours. It counts
all R2 operations in both classes, doubles the higher of the rolling
31-day total and 31 times the last day, and doubles the sum of peak
payload and metadata sizes by bucket. Minimum reserves are 4 GB,
100,000 writes and one million reads before adding the dashboard budget.
These are conservative forecasts. Adaptive metrics may lag. The model
cannot guarantee a spending cap. Missing coverage, an expired login,
changed endpoints or insufficient margin suspend new writes. Restore
the approved local login if needed. The controller retries failed
reviews after 15 minutes. A sleeping or logged-out controller cannot
publish new samples. The static site remains available.

## One-off route checks

After confirming the host and budget, set `$dashboardHost` and `$team` to
the exact reviewed DNS names, without schemes or paths. With Access in
place, run the anonymous check against empty resources first, then repeat
after release. It verifies the local edition before making any request.
It checks the root, status and each remaining reader path once, stops at
the first missing challenge and never follows redirects. This cannot
prove which identities Access will admit. Verify the policy and test a
denied identity separately.

```powershell
python -m lab.access_check "$site" anonymous "$dashboardHost" "$team"
```

### Owner browser receipts

On the split overview, expand **Check this edition** and select
**Check served files**. This performs one read per served file, including
the introduction and status. It never follows redirects or sends the
receipt elsewhere. The check rejects an unexpected URL, MIME type or
cache policy and requires a sample less than 180 seconds old. It displays
the file count, sample time and a digest over the sorted map of paths to
SHA-256 content hashes. Merely seeing a receipt does not prove a match.

On the controller, use the reviewed edition and the exact sample
retained for that upload. Repeat for the next successful upload and
compare each complete line to the corresponding browser result. Check
the two upload timestamps against the journal and read back the object
independently. For the local preview only, add `--preview` to account
for differences in JSON formatting.

```powershell
python -m lab.access_check "$site" receipt "$private/sample.json"
```

### Archive checks during an outage

On a second device, use a separate owner login. Never copy a session
between machines. While collection and publication are both stopped,
wait for stale status (at least 180 seconds). Reload the overview,
the roadmap and a historical experiment. Under **Check this edition**
select **Check archive only**. Compare the full result with the
offline digest of the pinned split edition.

```powershell
python -m lab.access_check "$site" archive
```

This covers the public introduction and every static reader response.
It excludes the separate status object and cannot prove freshness.
**Check served files** must still reject an expired sample. Require
two consecutive fresh receipts after recovery. Keep the last reviewed
split release available during rollback, including its access controls.

### Watch recovery on the owner device

For a planned exercise, the owner can collect the same files in
one foreground session. Open the private overview on a second
physical device while the status is fresh. Expand **Check this
edition** and choose **Watch recovery**. Wait for **Ready**, notify
the controller operator and return to the page. Keep it visible
and awake through the stale period and both recovery checks. The
owner can stop watching at any time. No browser action can schedule
an outage, change a job or send a receipt to the controller.

Use the existing status refreshes as triggers. A watch lasts at most
15 minutes. A missing or invalid response cannot count as stale
evidence. Read all static routes including overview, roadmap and
historical experiments, bracketed by matching no-store reads of the
same expired sample. Check the same static hashes in two complete
receipts with increasing fresh samples. A changed edition or sample
during a check fails the exercise. Navigating away discards the
results. Hiding the page after the stale check begins stops the watch.
If interrupted, save any complete lines before starting another check.
Keep a verified archive receipt and collect missing recovery receipts
with **Check served files** on consecutive fresh uploads of the same
edition. Report that the watch stopped and verify each line separately.

A complete watch adds at most five status requests and
three passes over the static inventory, with no new polling loop.

Compare the displayed stale sample and archive read interval with
the actual controller stop log. Compare the archive line with
`lab.access_check` in archive mode. Preserve the two corresponding
published samples privately before rotation. Recompute both full
receipts as above. Verify the pair is consecutive in the controller
record. A watch by itself cannot establish physical separation,
controller shutdown, the approved release or consecutive writes.

For a local rehearsal, use `lab/recovery-browser.js` against the
loopback split preview in a fresh Playwright browser. The browser
substitutes status and advances its clock. Exercise cancellation,
a temporary switch to another app while waiting, status recovery
during the archive read, changed static content and expiry. Compare
the resulting archive digest with the offline edition. Never use
this simulated clock for live evidence.

### Independent reader

In a separate owner browser session opened with Playwright CLI, sign in
on the reviewed dashboard origin. Open the private overview before
running the check. The presentation's security policy disallows fetches.
Keep the profile and checks private.
For each of two successive samples use the exact validated status file
from the corresponding one-shot relay write and a new output filename.
Run before the next write. The generator works offline and stores only
the origin, routes, expected types, hashes and collection timestamp in
the script alongside the verifier. Never transfer browser credentials.

```powershell
$check = "$private/reader-$([guid]::NewGuid()).js"
python -m lab.access_check "$site" reader "$private/sample.json" "$check" --host "$dashboardHost"
if ($LASTEXITCODE) { throw 'Reader check generation failed' }
playwright-cli run-code --filename="$check"
```

Require the full route count and increasing `checked` timestamps.
Redirects, mismatched bytes or MIME, missing private no-store headers
and samples outside the 180-second window fail the check. A new sample
during verification requires a fresh check. For a local rehearsal open
the loopback preview, use the collector's `status.json` and replace `--host "$dashboardHost"` with
`--port 8791`. The preview uses its own JSON serialization and no-store
headers. A rehearsal does not establish private HTTPS or outage survival.

### Live job evidence

Use one controller-local job file per machine under the private
installation. Add absolute paths to the probe settings under
`jobs`, keyed by `north`, `west` and `south`. Initialize empty slots
as JSON null. The running collector reads settings only at startup.
Use `lab.operations` on a local copy of a supervisor record or a
complete-line receipt snapshot, with `--signal` pointing to the
corresponding file. Keep the operation journal outside the release.
Use `--wait` only for measured deferrals. Leave unknown waits unset.
Use `--cause` for an observed category. Never infer a cause from CPU
at a single boundary or a missing connection.

A waiting, paused or running job prevents an idle verdict. An old
heartbeat makes admission unknown. A recorded job completed capture
only. A successful process exit by itself cannot certify SQL results.
No task parameters, commands, credentials or supervisor logs enter
the public site. The object writer accepts only bounded reviewed
fields. A browser cannot dispatch work.

### Recovery exercise on 2027-01-02

The deployed overview with an archive-only receipt returned two exact
owner receipts across 53 files, samples 1798850718 and 1798850778.
They matched consecutive confirmed inputs 60 seconds apart. The
operator also confirmed denial after authentication with a second
identity. A separate ARM64 host verified the exact public page and
five Access challenges during both controller interruptions, including
an experiment and the history index. These checks cover anonymous
access. They cannot establish authenticated archive availability.

The collector and writer were both stopped. A deliberate collision
with the controller's single-instance lock caused the scheduled
action to exit with code 1. After 368 seconds the task was still
stopped despite three configured five-minute retries. The first
recovery was manual. Keep this failure in the record.

The same limited task then gained a five-minute time trigger. The
logon trigger, principal, action and existing settings were unchanged.
After another lock collision, the next scheduled start ran without
operator input 134 seconds after failure. One collector restarted.
The old input was rejected as stale. A fresh upload followed 61
seconds after automatic start. The independent object read matched
the expected status bytes, including the waiting state, 236 seconds
of observed wait and the admission window category. At no point did
this exercise require logging off, rebooting or disabling Access.

A second independent object read matched 60 seconds later with
307 seconds of observed wait. The static rollback redeployed the
previous reviewed split directory, verified 100% allocation to the
replacement and restored the archive-check edition. Only the private
dashboard script differed. Both builds matched their pinned 53 files
including headers. The controller verified the public introduction
and all 53 anonymous challenges after each change. The ARM64 check
also passed after both changes. A version allocation check cannot
substitute for a signed-in receipt during the interruption.

### Forwarding results edition

On 2027-01-02 the reviewed edition at `a86e1ab` added the new
forwarding results and live shadow decision to the existing overview
and experiment pages. The public introduction, route set, history
and status writer stayed unchanged. The production version received
100% of traffic. The controller verified the public page and all 53
anonymous challenges. ARM64 independently obtained the public page
and login redirects for both dashboard entry points, the restart
study, history and status. Two consecutive object reads matched
the controller. The loopback roadmap and history matched the release.

The local browser rejected a stale status receipt and verified all
52 static files with status excluded. This rehearsal and the two earlier
53-file live receipts left the independent outage check open.

### Owner outage verification

On 2027-01-02 a second device with an independent owner session read
the split release at `a88af93`. The collector and writer were stopped
from at least 1798876763 through 1798876976 (Unix seconds). The
status sample stayed at 1798876687. An independent object read at
age 189 seconds confirmed the exact bytes. The controller verified
the public introduction and 53 login challenges. The ARM64 host
independently verified the introduction and five challenges.

The owner read all 52 static files from 1798876896 to 1798876899,
209–212 seconds after the last sample. The browser checked the same
expired status before and after the read. The archive digest matched
the pinned edition offline, SHA-256
`7e692df561f265e2b64410d455828268a992a064e7c0a4bff79394ce136d1da1`.
This digest excludes status and applies only to that edition.

The foreground watch stopped before the first recovery receipt.
The operator kept the archive receipt and resumed the task at
1798876977. One collector restarted. The writer rejected the old
sample, then published at 1798877038, 1798877097 and 1798877157.
Independent R2 reads matched the three successive samples
1798876992, 1798877041 and 1798877102. This was a controlled restart.
The earlier lock collision tested unattended recovery separately.

After recovery the owner used **Check served files** twice on the
same edition. Both 53-file receipts matched the pinned static files
and their respective published status bytes. The controller's rotation
record paired samples 1798877952 and 1798878012, published at 1798877991
and 1798878051 respectively. The second sample immediately followed
the first. A direct R2 read also matched the second sample while it
was current. These manual checks completed the recovery evidence.
The automatic watch itself remained incomplete.

### Release after recovery verification

The split edition built at `e75a57d` on 2027-01-02 records the
operational result and the [offline page test](../experiments/forwarding.md#independent-release-result).
Its 52-file archive digest is
`312a9975d35b90ed72a56bfdb8370f9636f6ae5349f24b5223204b47f849d85d`.
The local browser reproduced it. The deployment matched all 53
packaged files including headers and received all traffic. The
public introduction and historical projections were unchanged.

After deployment the controller verified the public introduction,
all 53 anonymous challenges and two consecutive R2 samples 60 seconds
apart. The ARM64 host verified the introduction and five challenges.
The loopback reader matched 29 milestones and 25 historical findings.
The signed-in outage evidence above belongs to the preceding edition.

### Concurrent queue release

On 2027-01-02 the edition built at `89b001c` added the three private
[7d sections](progress-website.md). The local split browser reproduced
55 static files excluding the status object (archive SHA-256
`a35e5fb0772f720bbf6813fc4c89ba36baf49a171478c9455ac3dfa81609e5e6`).
The desktop, mobile and simulated recovery checks passed. All 33
previously readable local editions retained identical routes and bytes.

The deployment matched all 56 packaged files including headers and
received all traffic. The presentation, historical projections and
headers were unchanged. The controller verified the public page,
56 anonymous challenges and two successive R2 samples 72 seconds apart.
All three machines were reachable in both samples. The ARM64 reviewer
verified the public page and eight challenges including all three new
paths. Loopback matched 32 milestones and 25 historical findings.
No new signed-in outage exercise was conducted for this edition.

### Scheduled load release

The 2027-01-02 edition built at `e556646` added four protected pages
for [7d.4 and the live decision](progress-website.md). Desktop and
mobile checks passed, including switching between reader and width
coverage. All four rate views matched the retained seed 901 journal.
The split preview reproduced 59 static files excluding status
(SHA-256 `9a17f1754348c2728de96bddb3848acfabca35c27673b7a4afeaed217ff9cb11`)
and the simulated recovery passed. All 35 previously readable local
editions retained the same route bytes.

All 60 packaged files including headers matched the deployment build.
The new version received all traffic. The public page, headers and
historical projections were unchanged. The controller verified the
public page, 60 anonymous challenges and two successive R2 samples
60 seconds apart with three reachable machines. ARM64 verified the
public page and nine challenges including all four new pages. Loopback
matched 34 milestones and 25 historical findings. No signed-in outage
test was repeated on this edition.

### Process handoff release

The 2027-01-02 edition built at `0154727` added two protected pages
for [7d.6](../experiments/process-shadow.md) and updated the live
checklist. The controller matched all four rate views to the seed 1001
journal. Desktop and mobile navigation, fault states and simulated
recovery passed. All 37 previously readable local editions retained
their route bytes. The preview and independent archive receipt agreed
on 61 static files excluding the status object (SHA-256
`7da8940950eb2265bd69508a71f2083614a4350547c346ec9e92d627d8ba94e3`).

The build matched all 62 files including headers. The new version
received all traffic. The public page, headers and historical projections
were unchanged. The controller checked the public page and 62 anonymous
Access challenges. ARM64 checked the public page and eight challenges.
Two consecutive verified R2 samples were 60 seconds apart. All three
machines were reachable and their latest completed offline work appeared
in the protected projection. Loopback matched 35 milestones and 25
historical findings. These checks do not repeat an authenticated outage
or a second identity test.

### Continuous load release

The 2027-01-02 edition built at `e672d94` records two passes and a
stopped hour trial for [7d.7](../experiments/transaction-seal.md).
The protected stage selector reproduces the three summaries independently
replayed on ARM64. Desktop and mobile checks covered saturation, the
44-second partial minute, the excluded drain, both earlier passes and
the next offline milestone. The split preview, simulated recovery and
controller agreed on 63 static files excluding status (SHA-256
`98341756ed60a739a63530dbbc36e218e2f35cad2ede83f8f875c73b759be8bd`).

All 64 packaged files including headers matched the deployment build.
The final version received all traffic. The public page and historical
projections were unchanged. The controller verified the public page,
64 anonymous challenges and consecutive R2 samples 60 seconds apart
with all three machines reachable. ARM64 checked the public page and
eight challenges including both phase pages and the live decision.
Loopback matched 37 milestones and 25 historical findings. No signed-in
outage or second-identity test was repeated for this release.

### Finite queue controls release

The 2027-01-02 edition built at `ef7d184` added the protected
[7d.8 comparison](../experiments/lane-pressure.md). The preflight
stopped before upload when the new route was required on the preceding
edition. After `053ac3a` all 47 previously readable local editions
returned identical route maps. The new route remains mandatory on
current shells. Mobile and desktop checks covered the two loss
mechanisms, reader savings, the endurance counter and navigation.
The preview, simulated recovery and controller agreed on 64 static
files excluding status (SHA-256
`d136b9096b9567746938c96c71b2e53b45dbfab1d8cc018ef50f2efa853ea98a`).

All 65 files including headers matched the deployment build. The new
version received all traffic. The public page and historical projections
were unchanged. The controller verified the public page, 65 anonymous
challenges and two consecutive R2 samples with three reachable machines.
ARM64 verified the public page and nine challenges including 7d.8.
Loopback matched 38 milestones and 25 historical findings. No signed-in
outage or second-identity test was repeated for this release.

### Reader assistance release

The 2027-01-02 edition at `d62092d` added the [7d.8b results](../experiments/reader-help.md#confirmation-result).
All 49 readable predecessor editions retained identical route bytes.
An existing invalid edition remained excluded. An initial build check
flagged four existing study routes that also serve the shared shell.
Require both their old and new hashes to match the corresponding
reviewed shell. The public page, headers, history and projections
remained unchanged.

The follow-up at `1af8e8b` corrected two intermediate refusal counts
from issue to publication time. Both local and ARM64 replay matched
the new chart and the original decision. Only the dashboard script
changed in the second deployment. Desktop and mobile navigation,
simulated outage recovery and the local archive check passed. The
final receipt covers 65 static files excluding status (SHA-256
`9e01cafd2c35ed5366d177ed5bb2a944af9e821c0041cb16098ca6e9e12d12b4`).

All 66 packaged files including headers matched the deployment build.
The final version received all traffic. The controller verified the
public page, 66 anonymous challenges and two consecutive R2 samples
60 seconds apart with all three machines reachable. ARM64 verified
the public page and ten challenges. No signed-in outage or independent
identity check was repeated. No new service, scheduled job or budget
change was required.
