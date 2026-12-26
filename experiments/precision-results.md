# Measurement quality on one computer

**Choose duration per depth.** Longer members helped the depth 16
WSL2 baseline resolve smaller differences. At depth 1 the shortest WSL2
members already met both targets. The longest members at that depth
had a rate band over 30%. A run with more requests can still span
a change in host conditions. The data do not establish its cause.

The [frozen design](reuse-study.md) specified 3% for A request rate and
5% for A p99. All six depth series extended from five to nine pairs
per length based on the first five baseline pairs alone. Each OS completed
116 jobs including 111 pairs with no failures. Both used the same
physical computer at different times. Never pool their measurements.

| Environment | Depth | Epochs selected | Rate band | A p99 band | Both targets |
|---|---:|---:|---:|---:|---|
| Windows | 1 | 4 | 2.62% | 5.48% | No, fallback |
| Windows | 16 | 4 | 2.51% | 2.50% | Yes |
| Windows | 4 | 1 | 1.46% | 2.09% | Diagnostic only |
| WSL2 | 1 | 1 | 1.89% | 3.85% | Yes |
| WSL2 | 16 | 16 | 1.05% | 4.58% | Yes |
| WSL2 | 4 | 16 | 2.61% | 8.34% | Diagnostic fallback |

Selection describes this binary. The long study recalibrates on its
own release and uses a floor of four epochs. No setting can substitute
a favorable settling or instrumented run for its missing evidence.

## Reproduction and limits

Use revision `e2aedab` with Rust 1.101.0, Python 3.12.3, x86-64,
a fresh native checkout and the [precision preset](campaigns.md#precision-and-reuse-search).
Run one foreground worker under the shared lock. Windows paused after
both primary depths. All 78 jobs were reconciled before resuming with
the same binary and journal. WSL2 ran uninterrupted. Both completed
offline verification. The ledger reports the following costs, excluding
the journal and build outputs.

| System | Occupied seconds | Lane seconds | Attempt MiB | Peak worker MiB |
|---|---:|---:|---:|---:|
| Windows | 1,190.47 | 9,622.13 | 692.29 | 83.06 |
| WSL2 | 565.15 | 3,537.72 | 693.71 | 104.01 |

Each epoch runs 20,000 A warmup requests, 100,000 measured A requests
and 32,768 measured B requests on the small mixed schedule at 32 MiB.
A fresh reader separates epochs. The member process, file and OS cache
can persist between epochs. A and B complete in every accepted pair.
Input checks warm the file before timing. The extra settling pass uses
a disposable reader. It did not consistently reduce variation. Order
tracing on WSL2 at depth 16 changed median rate by −29.50% and median
p99 by −35.03% on the positive-is-better scale. Treat it as a cost
diagnostic. Never score those samples as ordinary trials.

Read the detailed tables within each environment. Time and warmup
are median seconds per member. Pair seconds include orchestration and
both members. Busy is the median percentage of OS CPU ticks in use
during a pair, including the experiment. WSL2 sees its guest. Memory
is maximum reported process RSS in MiB. Bands show the larger absolute
paired quartile. Effects show the median signed paired change. Drift
compares median levels in the early and late halves, dropping the
middle pair. Each slash separates rate and p99 except in the order
column, which gives reference first / reference second for rate,
then the same split for p99. Values are percentages.

On Windows at depth 16 with four epochs, the paired bands fit the
targets even as the late rate level rose 32.47%. Splitting those nine
pairs by order gives +0.62% versus −7.17% for rate. Small order groups
are descriptive. Always retain order, elapsed time and the full series
alongside the paired estimate.

## Windows

| Depth | Stage | n | Time | Warm | Busy | RSS | Bands | Effects | Order | Drift | Pair s |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| 1 | precision ×1 | 9 | 0.682 | 0.065 | 46.0 | 45.8 | 2.43/14.02 | -0.74/+0.00 | -0.65/-4.68 · +0.95/-7.98 | -2.69/-4.05 | 2.31 |
| 1 | precision ×4 | 9 | 2.701 | 0.257 | 44.8 | 53.0 | 2.62/5.48 | +0.12/+0.47 | +2.62/-1.45 · +5.48/-2.62 | -0.15/+0.70 | 7.56 |
| 1 | precision ×16 | 9 | 10.792 | 1.035 | 50.8 | 81.0 | 32.82/63.51 | -7.38/-10.70 | -9.19/-0.35 · -11.85/-0.48 | -4.04/-6.41 | 29.73 |
| 1 | settling ×4 | 5 | 2.722 | 0.253 | 42.9 | 52.9 | 1.99/3.37 | -1.59/-1.80 | -1.59/-1.98 · -1.80/-3.10 | +2.94/+5.17 | 9.08 |
| 1 | overhead ×1 | 5 | 0.701 | 0.067 | 44.7 | 76.5 | 9.64/7.35 | -8.02/-3.38 | -6.53/-9.70 · -3.18/-7.96 | +2.80/+5.82 | 2.33 |
| 16 | precision ×1 | 9 | 0.551 | 0.053 | 50.3 | 46.7 | 3.65/3.26 | +1.01/+0.03 | +0.32/+2.33 · -1.18/+1.32 | +14.00/+14.65 | 2.05 |
| 16 | precision ×4 | 9 | 2.194 | 0.209 | 48.1 | 53.6 | 2.51/2.50 | -1.37/+0.53 | +0.62/-7.17 · +1.52/-4.85 | +32.47/+21.46 | 6.44 |
| 16 | precision ×16 | 9 | 9.207 | 0.872 | 60.7 | 81.7 | 6.54/3.64 | -4.36/+0.69 | -3.16/-5.45 · +2.28/-1.47 | +31.62/+20.12 | 25.16 |
| 16 | settling ×4 | 5 | 2.208 | 0.207 | 51.2 | 53.7 | 5.96/2.27 | +4.80/+1.99 | +5.96/-8.57 · +2.27/-7.55 | +2.88/+2.50 | 7.66 |
| 16 | overhead ×1 | 5 | 0.548 | 0.051 | 50.4 | 77.4 | 5.63/4.05 | -2.12/+0.74 | -2.12/-3.80 · +1.86/-1.66 | -0.37/-2.71 | 2.00 |
| 4 | precision ×1 | 9 | 0.527 | 0.051 | 46.2 | 46.8 | 1.46/2.09 | -0.18/+0.30 | +1.46/-1.84 · +1.37/-1.37 | +1.38/+0.29 | 1.98 |
| 4 | precision ×4 | 9 | 2.098 | 0.199 | 47.8 | 54.5 | 2.68/1.75 | +0.22/-0.20 | +0.22/+1.44 · -0.20/+0.28 | +0.39/-0.10 | 6.25 |
| 4 | precision ×16 | 9 | 8.363 | 0.799 | 49.1 | 83.1 | 1.80/2.23 | +0.12/+0.10 | +0.12/+0.47 · +0.10/-0.05 | +2.26/+1.72 | 23.17 |
| 4 | settling ×4 | 5 | 2.112 | 0.199 | 47.4 | 54.5 | 2.10/0.98 | -0.22/-0.29 | -2.10/+1.83 · -0.98/+1.61 | -1.71/-0.89 | 7.39 |
| 4 | overhead ×1 | 5 | 0.539 | 0.051 | 48.6 | 70.3 | 6.19/1.72 | -4.93/-0.50 | -6.19/-0.92 · -0.91/+2.10 | +0.07/-0.25 | 1.95 |

## Linux under WSL2

| Depth | Stage | n | Time | Warm | Busy | RSS | Bands | Effects | Order | Drift | Pair s |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| 1 | precision ×1 | 9 | 0.483 | 0.047 | 7.5 | 44.6 | 1.89/3.85 | +1.26/+1.26 | -0.51/+1.57 · -1.49/+2.89 | -3.72/-6.35 | 1.47 |
| 1 | precision ×4 | 9 | 1.920 | 0.174 | 7.4 | 51.7 | 3.60/5.45 | -2.05/-0.75 | -2.74/+0.19 · -4.41/-0.49 | -2.29/-3.66 | 4.81 |
| 1 | precision ×16 | 9 | 7.894 | 0.681 | 7.6 | 79.7 | 31.46/8.02 | +6.26/+4.50 | +0.95/+8.53 · +1.30/+4.74 | -12.88/-11.96 | 19.22 |
| 1 | settling ×4 | 5 | 2.784 | 0.262 | 7.9 | 54.1 | 13.44/8.87 | +1.00/+0.75 | +13.44/-12.34 · +0.75/+15.42 | +46.14/+39.73 | 8.44 |
| 1 | overhead ×1 | 5 | 0.581 | 0.070 | 7.6 | 75.9 | 15.44/17.79 | -6.74/-16.72 | -6.74/-15.66 · -16.72/-35.50 | +67.77/+33.26 | 1.90 |
| 16 | precision ×1 | 9 | 0.214 | 0.069 | 29.1 | 45.4 | 5.62/18.00 | +0.07/-0.98 | +0.07/-2.72 · -0.98/-7.37 | +2.34/+12.51 | 0.97 |
| 16 | precision ×4 | 9 | 0.823 | 0.187 | 38.8 | 52.8 | 4.33/9.94 | +2.39/+2.72 | +1.46/+3.37 · +1.86/+6.19 | +2.21/+7.37 | 2.61 |
| 16 | precision ×16 | 9 | 3.306 | 0.464 | 44.2 | 97.1 | 1.05/4.58 | +0.39/+3.98 | +0.44/+0.20 · +4.50/+2.63 | -0.35/-0.25 | 9.07 |
| 16 | settling ×4 | 5 | 0.907 | 0.152 | 40.0 | 53.2 | 5.13/13.86 | -3.02/+2.33 | +5.13/-3.87 · +13.86/-2.58 | +8.28/+13.68 | 3.39 |
| 16 | overhead ×1 | 5 | 0.291 | 0.087 | 26.9 | 80.5 | 33.43/46.75 | -29.50/-35.03 | -29.50/-29.01 · -46.75/-15.09 | +10.84/+26.41 | 1.25 |
| 4 | precision ×1 | 9 | 0.154 | 0.067 | 14.3 | 44.6 | 6.15/17.05 | +2.64/+5.78 | -2.94/+4.40 · +4.87/+14.71 | +4.30/+12.29 | 0.83 |
| 4 | precision ×4 | 9 | 0.613 | 0.171 | 16.9 | 51.8 | 2.32/8.92 | -1.63/-1.80 | -1.74/+0.34 · -5.24/+0.61 | +0.66/+6.18 | 2.16 |
| 4 | precision ×16 | 9 | 2.481 | 0.394 | 19.5 | 96.2 | 2.61/8.34 | -1.26/-1.75 | -1.26/+0.42 · -1.75/+1.22 | +0.78/-0.29 | 7.27 |
| 4 | settling ×4 | 5 | 0.627 | 0.125 | 24.5 | 52.1 | 6.26/18.20 | -3.29/-8.44 | -3.29/-7.67 · -8.44/-20.02 | +1.57/+2.21 | 2.58 |
| 4 | overhead ×1 | 5 | 0.183 | 0.076 | 19.8 | 90.0 | 33.28/121.14 | -29.95/-117.70 | -29.95/-27.77 · -117.70/-117.41 | +6.57/+12.32 | 0.97 |
