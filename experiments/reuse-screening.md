# E5 screening evidence

Three searches on one host. Use the [protocol](reuse-study.md) and
[decision](../docs/decisions/0009-reuse.md). These are deterministic
source bytes. No file timing enters the optimizer.

**All three arms chose second-touch admission with an unconditional
admission every eighth miss.** Fixed chose 4,096 history entries,
random 16,384 and adaptive 8,192. Each arm saw the same development
inputs and paid for its own evaluations. Rank on the number of cells
with over 5% extra bytes, then worst and mean savings. The mixed target
is an additional gate. Do not round before applying it.

## Independent ARM64 replay

A second physical computer became available during the run. The operator
reported two byte-identical native macOS ARM64 outputs for the following
development check on revision `8caf16aa87aec4f3adeb891ec2fc7b0715568a8c`
and Rust 1.101.0. Both files were 36,090 bytes. The operator also reported
20 passing Rust tests, formatting, Clippy and the verified demo.

```sh
python3 -m lab.slot
target/release/andar-bench __reuse second-4096-8 211 full
```

We compared the reported digests with the accepted Linux x86-64 quick
and extend rows joined by cell. Each row has 20 fields. Canonicalize
the JSON with sorted keys and compact separators. Excluding only
`cache_bytes` and `metadata_and_flights_bytes`, the SHA-256 digests
matched over all 87 cells. The complete files differed. Substituting
the reported ARM64 allocation at each cap in a separate copy reproduced
both the reported complete canonical digest and the raw file digest,
including the final newline.

| MiB | Slots on both | Linux charged B | macOS charged B | Linux overhead B | macOS overhead B |
|---:|---:|---:|---:|---:|---:|
| 16 | 2,011 | 16,770,235 | 16,770,251 | 296,123 | 296,139 |
| 24 | 3,029 | 25,159,573 | 25,159,589 | 346,005 | 346,021 |
| 32 | 4,047 | 33,548,911 | 33,548,927 | 395,887 | 395,903 |

The extra 16 bytes did not cost a slot here. Object layout is
platform-dependent. No individual field was isolated as the cause.
Keep the actual allocation on each platform. This is operator-assisted
functional replication of one setting and seed. It contributes no time
samples, new training observations, network receipts or E3 acceptance.

## Coverage and cost

Each run allowed 900 seconds and 32 first-pass evaluations per arm.
Rotate the arm order and wait at least one second between rounds.
Run numbers 1, 2 and 3 correspond to search seeds 29, 71 and 137
and synthetic input seeds 211, 223 and 227. Each first pass (quick)
uses eight cells. A full evaluation (extend) adds the remaining 79.
Every execution must reproduce exactly on a second invocation.

| Method | Unique settings quick / full | No losses quick / full | Mixed target quick / full | Both gates quick / full |
|---|---:|---:|---:|---:|
| Fixed | 32 / 16 | 47 / 3 | 33 / 18 | 16 / 0 |
| Random | 46 / 35 | 48 / 1 | 31 / 20 | 15 / 0 |
| Adaptive | 41 / 16 | 67 / 9 | 31 / 7 | 20 / 0 |

Unique settings count each name once across runs. Other counts use all
96 quick and 48 full evaluations per arm. The adaptive arm found the
lowest worst-case loss on the full matrix in all three runs at matched
count and matched time. It extended fewer distinct settings than the
random arm. All arms found zero fully qualifying screens per hour.
The 51 promising quick observations show how a limited panel could be
misleading. Only half the candidates were extended. The untested cells
are unknown.

Fixed reached the first quick byte qualification after 0.22, 0.72
and 0.26 seconds respectively. Random took 1.82, 2.36 and 1.00 seconds.
Adaptive took 1.12, 1.19 and 2.47 seconds. The quick lead did not
predict the full ranking. Together the arms touched all 48 settings.

The 432 arm jobs consumed 196.71 occupied seconds including 87.70 ms
of planner transitions. The 21 controls and one fully charged
interruption cost 51.72 seconds separately. Setup, idle windows,
journal reconstruction and later file validation are outside the arm
race. Prior visits count evaluations another arm had already performed
at this stage and input. Comparisons are independent of their order.
Time in each full row includes that arm's entire first pass. First
best records when the best setting in that row was first observed.
Gain/h describes the drop in loss count since the first setting
at that stage per occupied hour. Short runs inflate these rates.

| Run | Method | Stage | Best | Losses | Worst | Mean | s | Planner ms | First best s | Since best | Prior visits | Gain/h |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | fixed | quick | second-16384-128 | 0 | +13.23 | +22.78 | 4.26 | 2.93 | 1.60 | 20 | 17 | 845.13 |
| 1 | random | quick | second-16384-128 | 0 | +13.23 | +22.78 | 4.15 | 3.46 | 0.52 | 28 | 14 | 0.00 |
| 1 | adaptive | quick | second-16384-128 | 0 | +13.23 | +22.78 | 3.83 | 4.81 | 1.01 | 23 | 18 | 0.00 |
| 1 | fixed | extend | second-4096-8 | 0 | -2.38 | +20.77 | 22.83 | 7.31 | 10.43 | 10 | 6 | 946.26 |
| 1 | random | extend | feedback-1024-64 | 1 | -13.18 | +12.85 | 23.05 | 7.85 | 16.12 | 5 | 5 | 0.00 |
| 1 | adaptive | extend | second-8192-8 | 0 | -1.96 | +20.01 | 20.75 | 9.56 | 14.33 | 5 | 3 | 173.53 |
| 2 | fixed | quick | second-16384-0 | 0 | +13.05 | +22.91 | 5.26 | 3.56 | 4.18 | 8 | 15 | 684.66 |
| 2 | random | quick | second-8192-32 | 0 | +12.93 | +23.40 | 5.31 | 4.50 | 1.82 | 24 | 16 | 678.35 |
| 2 | adaptive | quick | second-16384-0 | 0 | +13.05 | +22.91 | 4.86 | 13.94 | 3.55 | 10 | 19 | 741.49 |
| 2 | fixed | extend | second-4096-8 | 0 | -2.56 | +20.67 | 22.93 | 10.00 | 11.75 | 10 | 5 | 942.05 |
| 2 | random | extend | second-1024-8 | 1 | -8.93 | +23.19 | 22.84 | 8.76 | 9.74 | 12 | 4 | 1,261.06 |
| 2 | adaptive | extend | second-16384-8 | 0 | -2.34 | +18.91 | 20.72 | 18.94 | 16.50 | 4 | 4 | 173.73 |
| 3 | fixed | quick | second-16384-0 | 0 | +12.92 | +22.82 | 4.03 | 3.08 | 3.04 | 8 | 15 | 893.07 |
| 3 | random | quick | second-16384-0 | 0 | +12.92 | +22.82 | 4.07 | 3.77 | 0.61 | 27 | 14 | 0.00 |
| 3 | adaptive | quick | second-16384-0 | 0 | +12.92 | +22.82 | 3.98 | 4.70 | 1.49 | 20 | 20 | 0.00 |
| 3 | fixed | extend | second-4096-8 | 0 | -2.78 | +20.60 | 21.82 | 7.51 | 10.37 | 10 | 6 | 989.71 |
| 3 | random | extend | second-16384-8 | 0 | -2.59 | +18.94 | 21.85 | 7.94 | 16.00 | 5 | 6 | 164.73 |
| 3 | adaptive | extend | second-8192-8 | 0 | -2.42 | +19.84 | 19.92 | 9.83 | 14.60 | 5 | 4 | 180.69 |

## Matched effort

The time cutoff is the shortest completed arm at this stage for this
run. A full evaluation includes its first-pass costs. Within each
column the values give completed evaluations, best loss count and
worst signed savings at the cutoff. The table above compares equal
counts. No candidate observation transfers from one arm to another.

| Run | Stage | Cutoff s | Fixed | Random | Adaptive |
|---:|---|---:|---|---|---|
| 1 | quick | 3.834 | 28 / 0 / +13.23 | 29 / 0 / +13.23 | 32 / 0 / +13.23 |
| 1 | extend | 20.745 | 15 / 0 / -2.38 | 15 / 1 / -13.18 | 16 / 0 / -1.96 |
| 2 | quick | 4.855 | 28 / 0 / +13.05 | 28 / 0 / +12.93 | 32 / 0 / +13.05 |
| 2 | extend | 20.722 | 13 / 0 / -2.56 | 14 / 1 / -8.93 | 16 / 0 / -2.34 |
| 3 | quick | 3.975 | 31 / 0 / +12.92 | 31 / 0 / +12.92 | 32 / 0 / +12.92 |
| 3 | extend | 19.924 | 14 / 0 / -2.78 | 14 / 0 / -2.59 | 16 / 0 / -2.42 |

## Decisions at equal counts

Each sequence lists the best observed number of losses after each
evaluation. Smaller is better. The full matrix starts a new curve.

| Run | Arm | Stage | Best loss count, in order |
|---:|---|---|---|
| 1 | fixed | quick | 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 1 | random | quick | 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 1 | adaptive | quick | 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 1 | fixed | extend | 6 2 2 2 2 0 0 0 0 0 0 0 0 0 0 0 |
| 1 | random | extend | 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 |
| 1 | adaptive | extend | 1 1 1 1 1 1 1 1 1 0 0 0 0 0 0 0 |
| 2 | fixed | quick | 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 2 | random | quick | 1 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 2 | adaptive | quick | 1 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 2 | fixed | extend | 6 2 2 2 2 0 0 0 0 0 0 0 0 0 0 0 |
| 2 | random | extend | 9 9 9 1 1 1 1 1 1 1 1 1 1 1 1 1 |
| 2 | adaptive | extend | 1 1 1 1 1 1 1 1 1 0 0 0 0 0 0 0 |
| 3 | fixed | quick | 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 3 | random | quick | 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 3 | adaptive | quick | 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 |
| 3 | fixed | extend | 6 2 2 2 2 0 0 0 0 0 0 0 0 0 0 0 |
| 3 | random | extend | 1 1 1 1 1 1 1 1 1 1 0 0 0 0 0 0 |
| 3 | adaptive | extend | 1 1 1 1 1 1 1 1 1 0 0 0 0 0 0 0 |

## What the entries bought

Among 30 distinct full ghost setting/input combinations, the best
lost more than 5% on six cells. The best of 28 feedback combinations
lost on one. Among 43 second-touch combinations the best lost on none.
These are selected subsets. The ranking cannot establish a universal
winner over all possible settings.

Run 1, 32 MiB, repeat. Counts exclude warmup. Returns count full-key
history matches, including returns that influence admission or queue
allocation. Bypass counts misses with no fill. Direct bypasses all
requests. History entries consume 16 bytes each.

| Setting | Slots | A misses | B hits | A / B admits | A / B bypass | Returns | Evictions |
|---|---:|---:|---:|---:|---:|---:|---:|
| lru | 4,055 | 18,942 | 30,720 | 18,942 / 2,048 | 0 / 0 | 0 | 20,974 |
| clock | 4,055 | 20,510 | 20,513 | 20,510 / 12,255 | 0 / 0 | 0 | 32,749 |
| scan-resistant | 4,055 | 9,423 | 105 | 9,423 / 7 | 0 / 32,656 | 0 | 9,414 |
| window-32 | 4,055 | 9,423 | 105 | 9,423 / 7 | 0 / 32,656 | 0 | 9,414 |
| resident-2q | 4,055 | 9,684 | 0 | 9,684 / 32,768 | 0 / 0 | 0 | 42,436 |
| q2 | 4,055 | 9,684 | 0 | 9,684 / 32,768 | 0 / 0 | 0 | 42,436 |
| direct | 0 | 100,000 | 0 | 0 / 0 | 100,000 / 32,768 | 0 | 0 |
| second-4096-8 | 4,047 | 13,893 | 28,804 | 3,886 / 2,048 | 10,007 / 1,916 | 4,224 | 4,212 |
| second-16384-8 | 4,023 | 14,975 | 28,894 | 5,053 / 2,048 | 9,922 / 1,826 | 5,440 | 5,420 |
| second-8192-8 | 4,039 | 14,390 | 28,864 | 4,448 / 2,048 | 9,942 / 1,856 | 4,812 | 4,795 |

Q2 misses every B access. Second-touch with 4,096 entries restores
28,804 B hits while costing 4,209 more A misses than Q2. LRU still
has more B hits, yet second-touch saves enough A misses to reduce
combined bytes. Increasing the tag budget from 64 to 256 KiB brings
90 more B hits but costs another 1,082 A misses on this input.

## Sensitivity

Run 1, signed percentage savings against the lower-byte LRU or CLOCK
in each cell. The three columns per setting are 16, 24 and 32 MiB.
LRU has 2,019, 3,037 and 4,055 slots respectively. The relative ranges
stay fixed within each cap. Reverse-16 is a controlled replay.

| Workload | Q2 | Second 4,096 | Second 8,192 | Second 16,384 |
|---|---:|---:|---:|---:|
| mixed | +30.91 / +29.03 / +20.28 | +24.84 / +27.53 / +19.89 | +24.38 / +27.59 / +19.93 | +23.55 / +27.45 / +19.93 |
| order-4 | +30.91 / +29.03 / +20.28 | +24.79 / +27.57 / +19.89 | +24.52 / +27.60 / +19.90 | +23.40 / +27.38 / +19.93 |
| order-16 | +30.91 / +29.03 / +20.28 | +24.89 / +27.57 / +19.89 | +24.29 / +27.58 / +19.93 | +23.45 / +27.40 / +19.93 |
| order-64 | +30.91 / +29.03 / +20.28 | +24.98 / +27.55 / +19.89 | +24.46 / +27.57 / +19.92 | +23.44 / +27.39 / +19.92 |
| shuffle | +30.91 / +29.03 / +20.28 | +24.78 / +27.58 / +19.90 | +24.31 / +27.55 / +19.93 | +23.31 / +27.31 / +19.91 |
| repeat | +30.91 / +29.03 / -102.25 | +11.46 / +33.30 / +14.93 | +10.29 / +31.92 / +12.84 | +9.17 / +30.62 / +10.20 |
| alternate | +30.91 / +29.03 / +20.28 | +21.99 / +24.38 / +29.72 | +20.49 / +23.78 / +29.08 | +19.02 / +23.11 / +28.10 |
| shift-during | +14.84 / +11.37 / +9.39 | +22.17 / +21.38 / +12.99 | +21.97 / +21.83 / +13.51 | +21.18 / +21.89 / +13.70 |
| shift-after | +22.65 / +21.95 / +17.42 | +22.07 / +22.58 / +15.07 | +21.70 / +22.71 / +15.26 | +21.02 / +22.66 / +15.40 |
| recurring | +30.64 / +31.30 / +19.76 | +25.39 / +32.57 / +20.82 | +24.82 / +32.52 / +20.88 | +23.73 / +32.23 / +20.88 |
| uniform | +0.06 / +0.11 / +0.11 | +0.03 / +0.06 / +0.16 | -0.03 / +0.01 / +0.16 | -0.07 / +0.02 / +0.07 |
| alone | +33.72 / +9.00 / +0.11 | +37.11 / +8.44 / -2.38 | +33.62 / +8.60 / -1.96 | +29.44 / +8.58 / -2.18 |
| order-32 | +30.91 / +29.03 / +20.28 | +24.78 / +27.54 / +19.88 | +24.40 / +27.58 / +19.93 | +23.35 / +27.41 / +19.92 |
| range-1536 | +30.91 / +5.49 / +17.78 | +19.41 / +40.30 / +11.81 | +17.29 / +39.48 / +12.23 | +15.20 / +38.23 / +12.03 |
| range-2016 | +30.91 / +29.03 / -106.85 | +11.54 / +35.01 / +15.40 | +10.34 / +33.55 / +13.77 | +9.36 / +32.05 / +10.52 |
| range-2047 | +30.91 / +29.03 / -102.32 | +11.45 / +33.37 / +15.13 | +10.33 / +32.10 / +12.73 | +9.14 / +30.59 / +10.18 |
| range-2049 | +30.91 / +29.03 / -102.12 | +11.40 / +33.36 / +15.16 | +10.31 / +31.90 / +12.76 | +9.29 / +30.56 / +10.33 |
| range-2176 | +30.91 / +29.03 / -9.04 | +11.41 / +28.00 / +48.20 | +10.19 / +26.72 / +46.84 | +9.08 / +25.60 / +45.42 |
| range-3072 | +30.91 / +29.03 / +20.28 | +12.42 / +12.37 / +31.28 | +11.09 / +11.68 / +30.29 | +9.89 / +10.65 / +29.28 |
| below | +30.91 / +29.03 / +20.28 | +20.17 / +24.75 / +32.13 | +18.39 / +23.64 / +31.06 | +16.00 / +22.26 / +29.91 |
| at | +30.91 / +29.03 / +20.28 | +11.57 / +12.67 / +17.69 | +10.35 / +11.71 / +16.26 | +9.34 / +10.93 / +15.43 |
| above | +30.91 / +29.03 / +20.28 | +11.72 / +11.48 / +18.32 | +10.49 / +10.63 / +12.88 | +9.50 / +10.13 / +12.41 |
| twice | +30.91 / +29.03 / +16.94 | +22.88 / +24.19 / +15.47 | +22.67 / +24.44 / +15.51 | +21.69 / +24.34 / +15.41 |
| gap-short | +30.91 / +29.03 / +20.28 | +23.10 / +24.18 / +18.83 | +22.55 / +24.38 / +18.87 | +21.65 / +24.26 / +18.73 |
| gap-long | +30.91 / +29.03 / +20.28 | +25.00 / +27.55 / +20.34 | +24.09 / +27.47 / +20.37 | +21.51 / +24.46 / +18.76 |
| overlap | +30.91 / +15.87 / +37.62 | +12.85 / +4.49 / +28.23 | +11.59 / +2.35 / +26.37 | +10.32 / +0.68 / +24.43 |
| interleaved | +30.91 / +29.03 / -102.25 | +21.79 / +39.25 / +1.31 | +20.49 / +38.37 / -0.34 | +18.77 / +38.01 / -1.52 |
| partial | +30.91 / +29.03 / -102.25 | +11.41 / +33.28 / +15.03 | +10.34 / +32.17 / +13.24 | +9.25 / +30.41 / +9.88 |
| reverse-16 | +30.88 / +29.03 / +20.25 | +24.73 / +27.57 / +19.86 | +24.42 / +27.59 / +19.88 | +23.50 / +27.40 / +19.89 |
