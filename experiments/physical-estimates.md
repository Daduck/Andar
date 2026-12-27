# 4e | physical estimates

[Study protocol](physical-study.md) · [Results](physical-results.md) · [Run instructions](physical-run.md)

Positive medians indicate improvement. Changes are percentages with inclusive
quartiles and the local A/A tolerance. I means improved, R regressed,
U unchanged and ? inconclusive. The status uses unrounded values. Each
comparison contains five alternating pairs. E counts whole epochs per
member. S denotes second-4096-8. Common uses four epochs. Local uses
the chosen duration with independent calibration. Opposite uses the
other calibration control. Depth 4 is diagnostic. Read levels within a
single host and reference. No device counters were collected.

The interrupted mixed confirmation remains a single-host result.
The supplement uses a different input and separate budget. Keep it
independent. Absolute values are control / candidate within each row.

## Precision

Five LRU A/A pairs per length. Median measured seconds per member. Bands and early-to-late drift are percentages. Busy is the median Windows CPU busy percentage over a pair. Load is the median one-minute macOS load average at its end. These signals have different units and both include the experiment.

| Host | Depth | E | Seconds | Rate band | p99 band | Rate drift | p99 drift | Busy | Load |
|---|---|---|---|---|---|---|---|---|---|
| Windows | 1 | 1 | 0.7952 | 8.75 | 14.803 | 5.22 | 3.65 | 68.4 | — |
| Windows | 1 | 4 | 2.9986 | 7.969 | 11.79 | -6.06 | -11.8 | 65.6 | — |
| Windows | 1 | 16 | 13.4996 | 13.717 | 32.558 | 44.8 | 37.76 | 77.1 | — |
| Windows | 4 | 1 | 0.5387 | 7.302 | 5.0 | -2.71 | 0.47 | 69.2 | — |
| Windows | 4 | 4 | 2.2258 | 5.382 | 5.495 | -16.84 | -34.33 | 77.9 | — |
| Windows | 4 | 16 | 9.2415 | 25.101 | 12.893 | -23.27 | -24.03 | 78.7 | — |
| Windows | 16 | 1 | 0.5421 | 3.568 | 2.712 | 15.75 | 12.47 | 70.5 | — |
| Windows | 16 | 4 | 2.1016 | 10.375 | 6.923 | 7.31 | 5.46 | 67.8 | — |
| Windows | 16 | 16 | 8.5268 | 9.237 | 5.616 | 0.85 | -0.88 | 66.8 | — |
| macOS | 1 | 1 | 0.5536 | 1.05 | 3.125 | 11.24 | 13.68 | — | 9.48 |
| macOS | 1 | 4 | 2.3204 | 0.907 | 2.181 | 12.42 | 16.08 | — | 9.28 |
| macOS | 1 | 16 | 9.0524 | 2.126 | 7.164 | 16.4 | 16.28 | — | 9.48 |
| macOS | 4 | 1 | 0.304 | 6.048 | 10.065 | 28.74 | 37.49 | — | 12.86 |
| macOS | 4 | 4 | 1.1644 | 5.016 | 9.454 | -1.21 | -3.67 | — | 13.43 |
| macOS | 4 | 16 | 4.7129 | 1.269 | 3.691 | 3.59 | 7.8 | — | 13.1 |
| macOS | 16 | 1 | 0.2963 | 1.718 | 6.481 | -16.82 | -20.4 | — | 9.41 |
| macOS | 16 | 4 | 1.1094 | 2.747 | 4.554 | -17.4 | -31.88 | — | 10.1 |
| macOS | 16 | 16 | 4.5625 | 2.689 | 3.709 | -17.29 | -25.73 | — | 9.41 |

## Changes

The verdict applies to the cell. An unresolved control cannot qualify the candidate.

| Host | Input | Depth | Panel | E | Test | Control | File bytes | A rate | A p99 | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| Windows | mixed | 1 | common | 4 | S | lru | +19.74 [+19.74, +19.74] ±0.00 I | +28.66 [+23.67, +29.48] ±7.97 ? | +14.16 [+10.04, +16.00] ±12.09 ? | byte target missed |
| Windows | mixed | 1 | common | 4 | q2 | lru | +20.14 [+20.14, +20.14] ±0.00 I | +24.59 [+24.38, +26.17] ±7.97 ? | +14.41 [+12.29, +16.46] ±12.09 ? | inconclusive |
| Windows | mixed | 1 | common | 4 | direct | lru | -149.52 [-149.52, -149.52] ±0.00 R | -54.80 [-55.47, -54.41] ±7.97 ? | -44.30 [-60.31, -30.45] ±12.09 ? | byte target missed |
| Windows | mixed | 1 | local | 4 | S | lru | +19.74 [+19.74, +19.74] ±0.00 I | +21.26 [+12.56, +32.16] ±6.02 ? | +18.09 [+9.18, +27.13] ±11.34 ? | byte target missed |
| Windows | mixed | 16 | common | 4 | S | lru | +19.69 [+19.69, +19.71] ±0.00 I | +31.69 [+21.84, +32.01] ±3.29 I | +22.63 [+21.96, +25.53] ±3.36 I | byte target missed |
| Windows | mixed | 16 | common | 4 | q2 | lru | +20.10 [+20.10, +20.10] ±0.00 I | +28.14 [+27.38, +29.46] ±3.29 I | +25.25 [+24.10, +26.16] ±3.36 I | mixed target met |
| Windows | mixed | 16 | common | 4 | direct | lru | -149.66 [-149.66, -149.66] ±0.00 R | -66.04 [-67.55, -65.70] ±3.29 R | -157.06 [-160.51, -92.91] ±3.36 R | byte target missed |
| Windows | mixed | 16 | local | 1 | S | lru | +19.66 [+19.66, +19.68] ±0.01 I | +29.29 [+25.63, +52.28] ±3.94 I | +23.87 [+21.65, +31.55] ±4.02 I | byte target missed |
| Windows | mixed | 4 | common | 4 | S | lru | +19.72 [+19.71, +19.72] ±0.00 I | +37.96 [+29.13, +46.98] ±43.49 ? | +20.65 [+18.68, +26.76] ±19.49 ? | byte target missed |
| Windows | mixed | 4 | common | 4 | q2 | lru | +20.13 [+20.13, +20.13] ±0.00 I | +27.25 [+24.84, +43.81] ±43.49 ? | +20.51 [+15.86, +23.01] ±19.49 ? | inconclusive |
| Windows | mixed | 4 | common | 4 | direct | lru | -149.54 [-149.54, -149.54] ±0.00 R | -63.90 [-65.59, -62.71] ±43.49 ? | -96.01 [-97.92, -48.62] ±19.49 ? | byte target missed |
| Windows | mixed | 4 | local | 4 | S | lru | +19.73 [+19.72, +19.73] ±0.00 I | +32.66 [+28.16, +42.32] ±1.48 I | +22.99 [+19.92, +29.20] ±5.11 ? | byte target missed |
| macOS | mixed | 1 | common | 4 | S | lru | +19.74 [+19.74, +19.74] ±0.00 I | +24.32 [+23.26, +30.13] ±0.36 I | +12.22 [+11.23, +14.44] ±2.20 I | byte target missed |
| macOS | mixed | 1 | common | 4 | q2 | lru | +20.14 [+20.14, +20.14] ±0.00 I | +21.16 [+20.66, +21.57] ±0.36 I | +9.69 [+9.15, +11.84] ±2.20 I | mixed target met |
| macOS | mixed | 1 | common | 4 | direct | lru | -149.52 [-149.52, -149.52] ±0.00 R | -52.04 [-52.44, -50.30] ±0.36 R | -5.47 [-6.24, +3.03] ±2.20 ? | byte target missed |
| macOS | mixed | 1 | local | 1 | S | lru | +19.74 [+19.74, +19.74] ±0.00 I | +27.01 [+10.70, +27.53] ±1.55 I | +15.48 [-13.08, +15.81] ±2.77 ? | byte target missed |
| macOS | mixed | 16 | common | 4 | S | lru | +19.71 [+19.71, +19.71] ±0.00 I | +23.36 [+22.01, +23.50] ±1.10 I | +14.01 [+10.68, +16.35] ±2.85 I | byte target missed |
| macOS | mixed | 16 | common | 4 | q2 | lru | +20.12 [+20.11, +20.12] ±0.00 I | +10.00 [+9.17, +10.45] ±1.10 I | +3.85 [+3.54, +10.10] ±2.85 I | mixed target met |
| macOS | mixed | 16 | common | 4 | direct | lru | -149.61 [-149.62, -149.59] ±0.00 R | +99.58 [+91.54, +111.83] ±1.10 I | +52.81 [+50.04, +57.18] ±2.85 I | byte target missed |
| macOS | mixed | 16 | local | 4 | S | lru | +19.70 [+19.70, +19.70] ±0.01 I | +19.42 [+19.35, +20.79] ±1.61 I | +8.22 [+7.01, +9.21] ±8.09 ? | byte target missed |
| macOS | mixed | 4 | common | 4 | S | lru | +19.73 [+19.72, +19.73] ±0.00 I | +21.73 [+21.68, +27.01] ±3.57 I | +13.22 [+12.15, +15.40] ±4.79 I | byte target missed |
| macOS | mixed | 4 | common | 4 | q2 | lru | +20.13 [+20.13, +20.13] ±0.00 I | +10.02 [+7.42, +14.98] ±3.57 I | +9.62 [+3.33, +10.37] ±4.79 ? | inconclusive |
| macOS | mixed | 4 | common | 4 | direct | lru | -149.54 [-149.54, -149.53] ±0.00 R | -20.21 [-20.97, -18.63] ±3.57 R | +47.52 [+45.25, +48.73] ±4.79 I | byte target missed |
| macOS | mixed | 4 | local | 16 | S | lru | +19.73 [+19.72, +19.73] ±0.00 I | +18.36 [+16.63, +18.68] ±2.68 I | +6.61 [+4.89, +8.22] ±2.85 I | byte target missed |
| Windows | repeat | 1 | common | 4 | S | lru | +14.99 [+14.99, +14.99] ±0.00 I | +8.69 [+5.12, +15.15] ±4.65 I | +1.43 [-11.52, +3.72] ±6.45 ? | inconclusive |
| Windows | repeat | 1 | q2 | 4 | S | q2 | +58.14 [+58.14, +58.14] ±0.00 I | +70.68 [+67.25, +78.59] ±25.38 ? | -16.67 [-45.21, -10.76] ±6.08 ? | A guardrail missed |
| Windows | repeat | 16 | common | 4 | S | lru | +14.75 [+14.65, +14.76] ±0.02 I | +45.43 [+22.66, +51.23] ±3.94 I | +26.09 [+15.60, +27.67] ±9.05 ? | inconclusive |
| Windows | repeat | 16 | q2 | 4 | S | q2 | +58.31 [+58.30, +58.36] ±0.01 I | +75.67 [+71.05, +81.70] ±2.48 I | -34.08 [-34.51, -32.59] ±1.48 R | A guardrail missed |
| macOS | repeat | 1 | common | 4 | S | lru | +14.99 [+14.99, +14.99] ±0.00 I | +15.13 [+14.92, +15.69] ±0.32 I | +3.69 [+2.62, +4.03] ±0.75 I | control guardrails met |
| macOS | repeat | 1 | q2 | 4 | S | q2 | +58.14 [+58.14, +58.14] ±0.00 I | +93.73 [+93.31, +94.35] ±1.21 I | -6.59 [-6.67, -5.42] ±0.78 R | A guardrail missed |
| macOS | repeat | 16 | common | 4 | S | lru | +14.94 [+14.84, +14.96] ±0.02 I | +11.14 [+10.87, +11.59] ±2.41 I | +7.59 [+6.05, +10.23] ±1.99 I | control guardrails met |
| macOS | repeat | 16 | q2 | 4 | S | q2 | +58.13 [+58.11, +58.20] ±0.00 I | +40.15 [+37.07, +41.13] ±0.52 I | -13.36 [-16.08, -11.87] ±2.34 R | A guardrail missed |
| Windows | alone | 1 | common | 4 | S | lru | -2.90 [-2.90, -2.90] ±0.00 R | -6.70 [-9.19, -5.06] ±3.77 R | -3.21 [-4.30, -0.56] ±4.12 ? | A guardrail missed |
| Windows | alone | 16 | common | 4 | S | lru | -2.90 [-2.91, -2.89] ±0.01 R | +2.01 [+1.26, +2.48] ±4.43 U | +1.40 [+0.92, +1.59] ±5.13 ? | inconclusive |
| macOS | alone | 1 | common | 4 | S | lru | -2.90 [-2.90, -2.90] ±0.00 R | +1.16 [-2.29, +1.88] ±3.34 U | +2.19 [-0.73, +5.03] ±4.40 ? | inconclusive |
| macOS | alone | 16 | common | 4 | S | lru | -2.83 [-2.84, -2.82] ±0.01 R | +1.79 [+0.10, +1.86] ±1.65 ? | +4.86 [+2.28, +8.70] ±4.16 ? | inconclusive |
| Windows | alternate | 1 | common | 4 | S | lru | +29.53 [+29.53, +29.53] ±0.00 I | +39.69 [+39.54, +40.88] ±1.11 I | +10.00 [+9.82, +12.50] ±1.83 I | control guardrails met |
| Windows | alternate | 16 | common | 4 | S | lru | +29.66 [+29.65, +29.75] ±0.00 I | +42.47 [+28.34, +45.21] ±5.59 ? | +14.67 [+9.28, +14.93] ±4.09 I | inconclusive |
| macOS | alternate | 1 | common | 4 | S | lru | +29.53 [+29.53, +29.53] ±0.00 I | +35.71 [+35.71, +37.04] ±0.47 I | +3.40 [+2.67, +4.85] ±1.52 I | control guardrails met |
| macOS | alternate | 16 | common | 4 | S | lru | +29.67 [+29.65, +29.68] ±0.01 I | +28.71 [+27.53, +32.91] ±2.46 I | +9.22 [+8.75, +11.85] ±1.11 I | control guardrails met |
| Windows | uniform | 1 | common | 4 | S | clock | +0.17 [+0.17, +0.17] ±0.00 I | +3.80 [+2.96, +4.49] ±3.08 ? | +5.10 [+1.66, +5.41] ±11.33 ? | inconclusive |
| Windows | uniform | 16 | common | 4 | S | clock | +0.13 [+0.10, +0.17] ±0.00 I | +2.81 [+2.39, +3.85] ±0.99 I | +6.22 [+5.75, +6.98] ±1.62 I | control guardrails met |
| macOS | uniform | 1 | common | 4 | S | clock | +0.17 [+0.17, +0.17] ±0.00 I | +2.77 [+2.36, +3.29] ±7.35 ? | +3.81 [+2.88, +9.43] ±45.32 ? | inconclusive |
| macOS | uniform | 16 | common | 4 | S | clock | +0.16 [+0.15, +0.17] ±0.00 I | +24.49 [+19.19, +30.22] ±0.72 I | +19.81 [+17.30, +23.94] ±1.56 I | control guardrails met |
| Windows | shift-during | 1 | common | 4 | S | lru | +12.89 [+12.89, +12.89] ±0.00 I | +19.77 [+17.78, +20.24] ±1.35 I | +10.78 [+8.48, +11.11] ±2.96 I | control guardrails met |
| Windows | shift-during | 16 | common | 4 | S | lru | +12.80 [+12.79, +12.81] ±0.00 I | +21.45 [+18.89, +22.20] ±3.85 I | +15.01 [+14.46, +15.68] ±2.74 I | control guardrails met |
| macOS | shift-during | 1 | common | 4 | S | lru | +12.89 [+12.89, +12.89] ±0.00 I | +15.64 [+15.56, +15.71] ±0.43 I | +5.28 [+4.21, +6.67] ±3.04 I | control guardrails met |
| macOS | shift-during | 16 | common | 4 | S | lru | +12.82 [+12.79, +12.85] ±0.01 I | +18.74 [+17.30, +20.44] ±11.77 ? | +11.51 [+9.11, +16.65] ±20.98 ? | inconclusive |
| Windows | shift-after | 1 | common | 4 | S | lru | +14.90 [+14.90, +14.90] ±0.00 I | +20.09 [+19.42, +21.60] ±1.13 I | +9.33 [+8.93, +11.06] ±0.89 I | control guardrails met |
| Windows | shift-after | 16 | common | 4 | S | lru | +14.83 [+14.83, +14.85] ±0.00 I | +28.43 [+24.73, +33.64] ±3.30 I | +18.86 [+17.55, +19.48] ±2.37 I | control guardrails met |
| macOS | shift-after | 1 | common | 4 | S | lru | +14.90 [+14.90, +14.90] ±0.00 I | +17.01 [+9.04, +17.84] ±0.49 I | +6.21 [+6.17, +7.69] ±1.27 I | control guardrails met |
| macOS | shift-after | 16 | common | 4 | S | lru | +14.87 [+14.86, +14.88] ±0.00 I | +21.06 [+20.51, +21.09] ±0.42 I | +13.29 [+12.86, +14.11] ±0.81 I | control guardrails met |
| Windows | overlap | 1 | common | 4 | S | lru | +27.93 [+27.93, +27.93] ±0.00 I | +36.23 [+34.38, +36.69] ±2.54 I | +7.84 [+5.58, +8.50] ±3.03 I | control guardrails met |
| Windows | overlap | 16 | common | 4 | S | lru | +28.14 [+28.09, +28.17] ±0.01 I | +37.63 [+34.88, +43.81] ±3.84 I | +7.59 [+5.59, +10.44] ±3.50 I | control guardrails met |
| macOS | overlap | 1 | common | 4 | S | lru | +27.93 [+27.93, +27.93] ±0.00 I | +33.43 [+32.62, +37.39] ±0.68 I | +2.62 [+2.61, +2.92] ±0.65 I | control guardrails met |
| macOS | overlap | 16 | common | 4 | S | lru | +28.04 [+28.00, +28.05] ±0.01 I | +21.54 [+18.70, +22.52] ±6.57 ? | +4.93 [+4.60, +6.50] ±7.61 ? | inconclusive |
| Windows | partial | 1 | common | 4 | S | lru | +14.58 [+14.58, +14.58] ±0.00 I | +19.62 [+19.58, +20.61] ±2.39 I | +9.42 [+8.87, +9.45] ±3.45 I | control guardrails met |
| Windows | partial | 16 | common | 4 | S | lru | +14.61 [+14.60, +14.63] ±0.04 I | +18.54 [+15.31, +24.00] ±5.46 ? | +10.07 [+7.43, +13.82] ±3.72 I | inconclusive |
| macOS | partial | 1 | common | 4 | S | lru | +14.58 [+14.58, +14.58] ±0.00 I | +13.82 [+12.94, +16.29] ±0.54 I | +10.42 [+8.21, +13.07] ±0.97 I | control guardrails met |
| macOS | partial | 16 | common | 4 | S | lru | +14.93 [+14.80, +15.01] ±0.01 I | +10.35 [+10.10, +10.42] ±1.70 I | +8.01 [+6.09, +9.81] ±1.60 I | control guardrails met |
| Windows | range-2049 | 1 | common | 4 | S | lru | +14.43 [+14.43, +14.43] ±0.00 I | +15.15 [+12.87, +15.23] ±13.31 ? | +13.43 [+5.69, +16.73] ±19.69 ? | inconclusive |
| Windows | range-2049 | 1 | common | 4 | clock | lru | -56.78 [-56.78, -56.78] ±0.00 R | -29.50 [-30.42, -25.70] ±13.31 ? | -1.62 [-6.38, +0.21] ±19.69 ? | byte guardrail missed |
| Windows | range-2049 | 1 | opposite | 4 | S | clock | +45.42 [+45.42, +45.42] ±0.00 I | +63.21 [+62.38, +66.09] ±1.88 I | +6.81 [+6.38, +7.07] ±7.57 ? | inconclusive |
| Windows | range-2049 | 16 | common | 4 | S | lru | +14.76 [+14.66, +14.78] ±0.01 I | +16.43 [+13.38, +21.49] ±3.61 I | +7.78 [+7.49, +12.93] ±3.82 I | control guardrails met |
| Windows | range-2049 | 16 | common | 4 | clock | lru | -57.58 [-57.60, -57.55] ±0.01 R | -21.35 [-22.19, -20.98] ±3.61 R | +5.20 [+3.39, +6.15] ±3.82 ? | byte guardrail missed |
| Windows | range-2049 | 16 | opposite | 4 | S | clock | +45.80 [+45.80, +45.87] ±0.04 I | +67.91 [+63.65, +76.18] ±10.59 ? | +12.69 [+11.14, +15.94] ±5.82 ? | inconclusive |
| macOS | range-2049 | 1 | common | 4 | S | lru | +14.43 [+14.43, +14.43] ±0.00 I | +12.84 [+12.61, +14.36] ±0.44 I | +6.95 [+6.27, +7.60] ±1.94 I | control guardrails met |
| macOS | range-2049 | 1 | common | 4 | clock | lru | -56.78 [-56.78, -56.78] ±0.00 R | -28.18 [-29.17, -15.63] ±0.44 R | -0.32 [-1.64, +23.64] ±1.94 ? | byte guardrail missed |
| macOS | range-2049 | 1 | opposite | 4 | S | clock | +45.42 [+45.42, +45.42] ±0.00 I | +58.91 [+58.35, +63.72] ±4.38 I | +23.26 [+13.44, +25.00] ±9.38 ? | inconclusive |
| macOS | range-2049 | 16 | common | 4 | S | lru | +14.91 [+14.90, +14.92] ±0.01 I | +8.83 [+8.44, +13.27] ±1.03 I | +5.10 [+3.65, +5.58] ±2.15 I | control guardrails met |
| macOS | range-2049 | 16 | common | 4 | clock | lru | -56.93 [-57.00, -56.92] ±0.01 R | -11.43 [-14.05, -8.60] ±1.03 R | +7.06 [+6.26, +7.30] ±2.15 I | byte guardrail missed |
| macOS | range-2049 | 16 | opposite | 4 | S | clock | +45.77 [+45.77, +45.79] ±0.02 I | +22.88 [+21.41, +24.38] ±3.20 I | -3.27 [-4.24, -1.97] ±2.21 ? | inconclusive |
| Windows | range-2112 | 1 | common | 4 | S | lru | +12.91 [+12.91, +12.91] ±0.00 I | +18.17 [+13.42, +50.10] ±4.01 I | +10.99 [+8.70, +38.42] ±0.52 I | control guardrails met |
| Windows | range-2112 | 1 | common | 4 | clock | lru | -74.93 [-74.93, -74.93] ±0.00 R | -38.20 [-42.76, -27.21] ±4.01 R | -14.76 [-19.90, +12.83] ±0.52 ? | byte guardrail missed |
| Windows | range-2112 | 1 | opposite | 4 | S | clock | +50.22 [+50.22, +50.22] ±0.00 I | +75.79 [+69.85, +77.52] ±2.05 I | +7.14 [+4.39, +8.70] ±2.99 I | control guardrails met |
| Windows | range-2112 | 16 | common | 4 | S | lru | +13.18 [+13.17, +13.24] ±0.04 I | +5.88 [+5.73, +21.84] ±5.77 ? | +4.18 [+0.56, +14.58] ±3.90 ? | inconclusive |
| Windows | range-2112 | 16 | common | 4 | clock | lru | -59.62 [-59.64, -58.67] ±0.04 R | -23.44 [-27.88, -21.24] ±5.77 ? | +6.92 [+3.29, +8.54] ±3.90 ? | byte guardrail missed |
| Windows | range-2112 | 16 | opposite | 4 | S | clock | +45.34 [+45.29, +45.38] ±0.29 I | +59.05 [+37.79, +61.51] ±4.60 I | +3.05 [-4.72, +7.30] ±4.09 ? | inconclusive |
| macOS | range-2112 | 1 | common | 4 | S | lru | +12.91 [+12.91, +12.91] ±0.00 I | +14.57 [+12.32, +15.66] ±4.52 I | +13.99 [+12.35, +25.43] ±10.17 ? | inconclusive |
| macOS | range-2112 | 1 | common | 4 | clock | lru | -74.93 [-74.93, -74.93] ±0.00 R | -36.20 [-36.25, -34.42] ±4.52 R | -5.07 [-15.68, -4.95] ±10.17 ? | byte guardrail missed |
| macOS | range-2112 | 1 | opposite | 4 | S | clock | +50.22 [+50.22, +50.22] ±0.00 I | +67.50 [+64.72, +74.67] ±0.72 I | +11.17 [+2.23, +13.17] ±0.96 I | control guardrails met |
| macOS | range-2112 | 16 | common | 4 | S | lru | +13.26 [+13.23, +13.38] ±0.01 I | +13.76 [+10.07, +14.79] ±1.90 I | +5.61 [+4.77, +13.97] ±3.83 I | control guardrails met |
| macOS | range-2112 | 16 | common | 4 | clock | lru | -74.38 [-74.49, -73.81] ±0.01 R | -12.53 [-15.59, -8.99] ±1.90 R | +8.56 [+3.27, +11.36] ±3.83 ? | byte guardrail missed |
| macOS | range-2112 | 16 | opposite | 4 | S | clock | +50.21 [+50.17, +50.22] ±0.07 I | +32.18 [+30.66, +32.72] ±5.61 ? | +15.46 [+11.95, +16.50] ±9.60 ? | inconclusive |
| Windows | range-2176 | 1 | common | 4 | S | clock | +48.03 [+48.03, +48.03] ±0.00 I | +77.79 [+65.95, +79.19] ±0.84 I | +8.67 [+4.76, +11.79] ±3.48 I | control guardrails met |
| Windows | range-2176 | 1 | common | 4 | lru | clock | -26.58 [-26.58, -26.58] ±0.00 R | -17.24 [-18.36, -15.53] ±0.84 R | -1.60 [-2.63, +2.97] ±3.48 U | byte guardrail missed |
| Windows | range-2176 | 1 | opposite | 4 | S | lru | +58.94 [+58.94, +58.94] ±0.00 I | +109.97 [+105.23, +110.02] ±1.49 I | +9.42 [+5.32, +10.55] ±2.11 I | control guardrails met |
| Windows | range-2176 | 16 | common | 4 | S | clock | +48.24 [+48.23, +48.34] ±0.04 I | +65.04 [+64.11, +72.14] ±4.08 I | +5.44 [+4.01, +8.90] ±3.62 I | control guardrails met |
| Windows | range-2176 | 16 | common | 4 | lru | clock | -4.31 [-4.35, -4.31] ±0.04 R | -4.95 [-5.90, -2.78] ±4.08 ? | +4.10 [+1.38, +5.61] ±3.62 ? | inconclusive |
| Windows | range-2176 | 16 | opposite | 4 | S | lru | +50.43 [+50.36, +50.44] ±0.15 I | +85.60 [+83.54, +90.93] ±11.45 ? | +6.99 [+4.52, +10.33] ±8.19 ? | inconclusive |
| macOS | range-2176 | 1 | common | 4 | S | clock | +48.03 [+48.03, +48.03] ±0.00 I | +64.99 [+63.33, +66.76] ±12.14 ? | +5.56 [+4.76, +5.77] ±15.03 ? | inconclusive |
| macOS | range-2176 | 1 | common | 4 | lru | clock | -26.58 [-26.58, -26.58] ±0.00 R | -17.71 [-18.00, -17.13] ±12.14 ? | +0.70 [+0.01, +0.96] ±15.03 ? | byte guardrail missed |
| macOS | range-2176 | 1 | opposite | 4 | S | lru | +58.94 [+58.94, +58.94] ±0.00 I | +103.92 [+103.88, +106.77] ±1.85 I | +5.61 [+4.43, +12.94] ±3.39 I | control guardrails met |
| macOS | range-2176 | 16 | common | 4 | S | clock | +48.13 [+48.12, +48.14] ±0.03 I | +32.23 [+31.21, +32.74] ±0.70 I | -6.08 [-9.02, -0.44] ±2.28 ? | A guardrail missed |
| macOS | range-2176 | 16 | common | 4 | lru | clock | -13.70 [-13.75, -13.66] ±0.03 R | -7.26 [-7.31, -5.69] ±0.70 R | +4.25 [+2.25, +4.44] ±2.28 ? | byte guardrail missed |
| macOS | range-2176 | 16 | opposite | 4 | S | lru | +54.33 [+54.30, +54.35] ±0.03 I | +38.75 [+38.28, +38.95] ±1.25 I | -12.57 [-14.32, -12.40] ±1.28 R | A guardrail missed |
| Windows | Confirm mixed | 1 | common | 4 | S | lru | +19.67 [+19.67, +19.67] ±0.00 I | +28.39 [+27.56, +29.82] ±0.79 I | +13.47 [+13.40, +14.36] ±2.01 I | byte target missed |
| Windows | Confirm mixed | 16 | common | 4 | S | lru | +19.63 [+19.62, +19.63] ±0.00 I | +36.32 [+26.13, +37.98] ±8.90 ? | +24.30 [+23.50, +26.92] ±7.16 ? | byte target missed |
| Windows | Confirm repeat | 1 | common | 4 | S | lru | +14.35 [+14.35, +14.35] ±0.00 I | +15.69 [+10.07, +17.48] ±2.38 I | +6.70 [-1.09, +8.59] ±1.66 ? | inconclusive |
| Windows | Confirm repeat | 1 | q2 | 4 | S | q2 | +58.00 [+58.00, +58.00] ±0.00 I | +95.54 [+89.62, +97.55] ±2.19 I | -5.99 [-6.71, -1.81] ±4.07 ? | A guardrail missed |
| Windows | Confirm repeat | 16 | common | 4 | S | lru | +14.29 [+14.26, +14.29] ±0.02 I | +17.51 [+11.87, +20.41] ±9.45 ? | +9.00 [+7.44, +11.01] ±7.94 ? | inconclusive |
| Windows | Confirm repeat | 16 | q2 | 4 | S | q2 | +58.23 [+58.19, +58.23] ±0.01 I | +73.10 [+68.55, +84.90] ±1.00 I | -36.27 [-38.91, -35.94] ±3.80 R | A guardrail missed |
| macOS | Confirm repeat | 1 | common | 4 | S | lru | +14.35 [+14.35, +14.35] ±0.00 I | +16.23 [+15.30, +17.96] ±0.39 I | +9.34 [+6.25, +11.34] ±0.70 I | control guardrails met |
| macOS | Confirm repeat | 1 | q2 | 4 | S | q2 | +58.00 [+58.00, +58.00] ±0.00 I | +95.92 [+95.11, +96.00] ±1.24 I | -3.45 [-4.06, -1.71] ±2.74 ? | inconclusive |
| macOS | Confirm repeat | 16 | common | 4 | S | lru | +14.46 [+14.31, +14.50] ±0.03 I | +12.51 [+8.78, +13.07] ±6.84 ? | +16.27 [+12.45, +17.82] ±13.76 ? | inconclusive |
| macOS | Confirm repeat | 16 | q2 | 4 | S | q2 | +58.03 [+58.02, +58.03] ±0.01 I | +41.59 [+37.05, +44.15] ±4.09 I | -12.78 [-12.85, -7.22] ±3.64 R | A guardrail missed |
| Windows | Confirm alone | 1 | common | 4 | S | lru | -3.01 [-3.01, -3.01] ±0.00 R | +0.20 [-3.33, +2.20] ±6.54 ? | +1.90 [-2.68, +3.07] ±6.67 ? | inconclusive |
| Windows | Confirm alone | 16 | common | 4 | S | lru | -2.82 [-2.87, -2.80] ±0.01 R | -8.41 [-11.24, -5.64] ±1.94 R | -5.44 [-8.44, -3.18] ±1.92 R | A guardrail missed |
| macOS | Confirm alone | 1 | common | 4 | S | lru | -3.01 [-3.01, -3.01] ±0.00 R | -1.86 [-3.85, -1.08] ±3.42 ? | -0.77 [-0.77, +1.55] ±1.55 U | inconclusive |
| macOS | Confirm alone | 16 | common | 4 | S | lru | -2.85 [-2.87, -2.83] ±0.00 R | +3.72 [+3.00, +4.10] ±1.16 I | +1.26 [+0.86, +1.48] ±5.97 ? | inconclusive |
| Windows | Supplement mixed | 1 | common | 4 | S | lru | +19.80 [+19.80, +19.80] ±0.00 I | +27.48 [+27.42, +29.25] ±3.21 I | +14.21 [+12.11, +14.95] ±7.54 ? | byte target missed |
| Windows | Supplement mixed | 16 | common | 4 | S | lru | +19.73 [+19.73, +19.74] ±0.01 I | +29.33 [+26.81, +32.69] ±4.99 I | +25.13 [+22.81, +28.45] ±6.19 ? | byte target missed |
| macOS | Supplement mixed | 1 | common | 4 | S | lru | +19.80 [+19.80, +19.80] ±0.00 I | +24.63 [+20.54, +30.68] ±0.59 I | +12.05 [+11.84, +16.78] ±5.90 ? | byte target missed |
| macOS | Supplement mixed | 16 | common | 4 | S | lru | +19.75 [+19.74, +19.76] ±0.00 I | +20.26 [+20.14, +21.85] ±1.07 I | +9.95 [+8.55, +10.27] ±2.27 I | byte target missed |

## Levels

Median control / test per member. Peak RSS includes measurement buffers. Scan is the slowest individual B scan in seconds on either side. A dash means unavailable.

| Host | Input | Depth | Panel | E | Test | Control | File MiB | A requests/s | A p99 ns | CPU s | RSS MiB | Scan s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Windows | mixed | 1 | common | 4 | S | lru | 1664.4 / 1335.9 | 133985 / 172380 | 25000 / 21000 | 2.859 / 2.219 | 53.0 / 53.0 | 0.681 |
| Windows | mixed | 1 | common | 4 | q2 | lru | 1664.4 / 1329.2 | 136737 / 170726 | 24300 / 20700 | 2.828 / 2.281 | 52.9 / 53.0 | 0.677 |
| Windows | mixed | 1 | common | 4 | direct | lru | 1664.4 / 4153.1 | 135833 / 61391 | 24300 / 34200 | 2.844 / 6.281 | 52.9 / 27.0 | 1.177 |
| Windows | mixed | 1 | local | 4 | S | lru | 1664.4 / 1335.9 | 107375 / 131421 | 37600 / 30800 | 3.188 / 2.500 | 53.0 / 52.9 | 0.920 |
| Windows | mixed | 16 | common | 4 | S | lru | 1663.5 / 1335.9 | 172348 / 209996 | 617500 / 481900 | 4.344 / 3.703 | 53.3 / 53.3 | 0.652 |
| Windows | mixed | 16 | common | 4 | q2 | lru | 1663.5 / 1329.1 | 170060 / 220158 | 628100 / 463800 | 4.578 / 3.234 | 53.4 / 53.3 | 0.633 |
| Windows | mixed | 16 | common | 4 | direct | lru | 1663.5 / 4153.1 | 159274 / 51688 | 658700 / 1716000 | 4.641 / 10.125 | 53.4 / 27.9 | 1.601 |
| Windows | mixed | 16 | local | 1 | S | lru | 415.9 / 334.1 | 181138 / 243828 | 603200 / 458700 | 1.000 / 0.875 | 46.2 / 46.0 | 0.584 |
| Windows | mixed | 4 | common | 4 | S | lru | 1664.3 / 1336.1 | 179461 / 233022 | 112800 / 90100 | 4.219 / 3.203 | 52.9 / 53.0 | 0.665 |
| Windows | mixed | 4 | common | 4 | q2 | lru | 1664.3 / 1329.2 | 173871 / 249895 | 115600 / 86800 | 4.188 / 3.234 | 53.0 / 52.9 | 0.567 |
| Windows | mixed | 4 | common | 4 | direct | lru | 1664.3 / 4153.1 | 181994 / 63739 | 108000 / 218500 | 4.156 / 9.047 | 53.0 / 26.9 | 2.776 |
| Windows | mixed | 4 | local | 4 | S | lru | 1664.2 / 1336.0 | 161635 / 207147 | 118800 / 99500 | 4.312 / 3.438 | 53.3 / 53.0 | 0.779 |
| macOS | mixed | 1 | common | 4 | S | lru | 1664.4 / 1335.9 | 181736 / 224986 | 11583 / 10208 | 2.199 / 1.776 | 61.3 / 61.2 | 0.690 |
| macOS | mixed | 1 | common | 4 | q2 | lru | 1664.4 / 1329.2 | 182089 / 220976 | 11875 / 10500 | 2.195 / 1.808 | 61.3 / 61.2 | 0.487 |
| macOS | mixed | 1 | common | 4 | direct | lru | 1664.4 / 4153.1 | 175536 / 87180 | 12375 / 12041 | 2.256 / 4.583 | 61.2 / 29.5 | 0.913 |
| macOS | mixed | 1 | local | 1 | S | lru | 416.1 / 334.0 | 157254 / 190099 | 13708 / 12000 | 0.617 / 0.505 | 52.0 / 51.9 | 0.577 |
| macOS | mixed | 16 | common | 4 | S | lru | 1663.8 / 1335.9 | 325050 / 400991 | 212250 / 178417 | 11.282 / 9.634 | 66.6 / 67.0 | 0.250 |
| macOS | mixed | 16 | common | 4 | q2 | lru | 1663.9 / 1329.2 | 315153 / 346873 | 223541 / 200958 | 11.095 / 10.719 | 66.4 / 64.8 | 0.246 |
| macOS | mixed | 16 | common | 4 | direct | lru | 1663.8 / 4153.1 | 323162 / 675687 | 215042 / 93125 | 11.424 / 7.533 | 68.4 / 31.9 | 0.239 |
| macOS | mixed | 16 | local | 4 | S | lru | 1663.8 / 1336.1 | 357264 / 426647 | 190375 / 175750 | 13.420 / 11.259 | 64.9 / 65.3 | 0.213 |
| macOS | mixed | 4 | common | 4 | S | lru | 1664.3 / 1335.9 | 331828 / 414117 | 43791 / 38000 | 3.847 / 3.138 | 62.4 / 62.4 | 0.241 |
| macOS | mixed | 4 | common | 4 | q2 | lru | 1664.3 / 1329.2 | 345814 / 385054 | 40708 / 38542 | 3.768 / 3.321 | 62.1 / 62.4 | 0.227 |
| macOS | mixed | 4 | common | 4 | direct | lru | 1664.3 / 4153.1 | 343261 / 276464 | 42667 / 21875 | 3.767 / 5.668 | 62.5 / 31.2 | 0.235 |
| macOS | mixed | 4 | local | 16 | S | lru | 6657.2 / 5343.9 | 327116 / 389321 | 45208 / 40500 | 15.529 / 13.108 | 116.3 / 118.1 | 0.299 |
| Windows | repeat | 1 | common | 4 | S | lru | 654.5 / 556.4 | 313380 / 330084 | 20100 / 20700 | 1.250 / 1.109 | 52.9 / 52.9 | 0.311 |
| Windows | repeat | 1 | q2 | 4 | S | q2 | 1329.2 / 556.4 | 126946 / 201312 | 28200 / 32900 | 2.469 / 1.547 | 52.9 / 52.9 | 0.939 |
| Windows | repeat | 16 | common | 4 | S | lru | 649.6 / 553.7 | 426380 / 522986 | 577000 / 487000 | 2.016 / 1.703 | 53.4 / 53.3 | 0.260 |
| Windows | repeat | 16 | q2 | 4 | S | q2 | 1329.1 / 554.1 | 290172 / 509368 | 383200 / 505100 | 3.344 / 1.719 | 53.3 / 53.3 | 0.319 |
| macOS | repeat | 1 | common | 4 | S | lru | 654.5 / 556.4 | 356546 / 409038 | 11166 / 10833 | 1.119 / 0.975 | 61.2 / 61.2 | 0.201 |
| macOS | repeat | 1 | q2 | 4 | S | q2 | 1329.2 / 556.4 | 202534 / 392871 | 11250 / 12125 | 1.954 / 1.005 | 61.8 / 61.8 | 0.429 |
| macOS | repeat | 16 | common | 4 | S | lru | 653.3 / 555.8 | 482631 / 531804 | 225792 / 207959 | 10.133 / 9.323 | 63.6 / 63.9 | 0.143 |
| macOS | repeat | 16 | q2 | 4 | S | q2 | 1329.2 / 556.6 | 383870 / 532098 | 186459 / 211375 | 12.421 / 9.341 | 64.9 / 65.1 | 0.193 |
| Windows | alone | 1 | common | 4 | S | lru | 294.6 / 303.2 | 587710 / 548343 | 18600 / 19100 | 0.703 / 0.703 | 49.8 / 49.7 | — |
| Windows | alone | 16 | common | 4 | S | lru | 294.4 / 303.0 | 836075 / 856833 | 459000 / 451800 | 0.984 / 1.094 | 50.2 / 50.1 | — |
| macOS | alone | 1 | common | 4 | S | lru | 294.6 / 303.2 | 622061 / 622584 | 11416 / 11333 | 0.635 / 0.635 | 53.3 / 53.2 | — |
| macOS | alone | 16 | common | 4 | S | lru | 294.6 / 302.9 | 708100 / 715736 | 228708 / 213375 | 7.271 / 7.121 | 56.4 / 56.4 | — |
| Windows | alternate | 1 | common | 4 | S | lru | 1664.4 / 1172.9 | 141743 / 197637 | 22400 / 19800 | 2.781 / 1.984 | 52.9 / 52.9 | 0.637 |
| Windows | alternate | 16 | common | 4 | S | lru | 1663.5 / 1170.1 | 210604 / 298547 | 541100 / 464900 | 3.922 / 2.875 | 53.2 / 53.2 | 0.446 |
| macOS | alternate | 1 | common | 4 | S | lru | 1664.4 / 1172.9 | 173196 / 235973 | 11042 / 10625 | 2.305 / 1.691 | 61.2 / 61.2 | 0.501 |
| macOS | alternate | 16 | common | 4 | S | lru | 1663.9 / 1170.1 | 342131 / 450245 | 195042 / 174417 | 14.014 / 11.147 | 66.6 / 63.6 | 0.252 |
| Windows | uniform | 1 | common | 4 | S | clock | 2747.1 / 2742.4 | 81484 / 84731 | 29600 / 28300 | 4.750 / 4.578 | 49.7 / 49.7 | — |
| Windows | uniform | 16 | common | 4 | S | clock | 2745.5 / 2742.3 | 96799 / 99408 | 922500 / 865100 | 7.078 / 6.719 | 50.1 / 50.1 | — |
| macOS | uniform | 1 | common | 4 | S | clock | 2747.1 / 2742.4 | 112911 / 116623 | 13542 / 13209 | 3.536 / 3.426 | 51.8 / 51.8 | — |
| macOS | uniform | 16 | common | 4 | S | clock | 2746.2 / 2742.0 | 305801 / 380494 | 246292 / 204750 | 13.733 / 11.700 | 54.3 / 55.6 | — |
| Windows | shift-during | 1 | common | 4 | S | lru | 1691.0 / 1473.1 | 140928 / 166736 | 22500 / 20500 | 2.766 / 2.328 | 53.0 / 52.9 | 0.636 |
| Windows | shift-during | 16 | common | 4 | S | lru | 1690.1 / 1473.8 | 204749 / 248670 | 547700 / 463900 | 4.234 / 3.406 | 53.2 / 53.2 | 0.459 |
| macOS | shift-during | 1 | common | 4 | S | lru | 1691.0 / 1473.1 | 174846 / 205254 | 11250 / 10500 | 2.280 / 1.947 | 61.3 / 61.2 | 0.558 |
| macOS | shift-during | 16 | common | 4 | S | lru | 1690.5 / 1473.9 | 265895 / 313345 | 298000 / 248375 | 11.420 / 10.007 | 65.0 / 68.0 | 0.566 |
| Windows | shift-after | 1 | common | 4 | S | lru | 1707.5 / 1453.1 | 138732 / 167522 | 22600 / 20400 | 2.828 / 2.359 | 52.9 / 52.9 | 0.627 |
| Windows | shift-after | 16 | common | 4 | S | lru | 1706.7 / 1453.5 | 225937 / 286428 | 503700 / 408700 | 3.844 / 3.094 | 53.4 / 53.2 | 0.514 |
| macOS | shift-after | 1 | common | 4 | S | lru | 1707.5 / 1453.1 | 166391 / 196070 | 12958 / 12000 | 2.390 / 2.028 | 61.2 / 61.2 | 0.512 |
| macOS | shift-after | 16 | common | 4 | S | lru | 1706.9 / 1453.2 | 350863 / 422826 | 193375 / 168500 | 14.379 / 12.225 | 64.1 / 64.0 | 0.222 |
| Windows | overlap | 1 | common | 4 | S | lru | 1360.0 / 980.2 | 179453 / 243470 | 20000 / 18600 | 2.203 / 1.609 | 52.9 / 52.9 | 0.501 |
| Windows | overlap | 16 | common | 4 | S | lru | 1358.2 / 976.0 | 281095 / 393718 | 473300 / 434400 | 3.078 / 2.266 | 53.3 / 53.5 | 0.394 |
| macOS | overlap | 1 | common | 4 | S | lru | 1360.0 / 980.2 | 198989 / 270237 | 12791 / 12458 | 1.995 / 1.472 | 61.3 / 61.2 | 0.560 |
| macOS | overlap | 16 | common | 4 | S | lru | 1359.2 / 978.0 | 358395 / 428574 | 210584 / 201958 | 12.306 / 10.266 | 64.7 / 64.1 | 0.292 |
| Windows | partial | 1 | common | 4 | S | lru | 654.5 / 559.1 | 309677 / 373493 | 20200 / 18200 | 1.266 / 1.094 | 52.9 / 52.9 | 0.259 |
| Windows | partial | 16 | common | 4 | S | lru | 649.5 / 554.4 | 484650 / 576675 | 504700 / 454600 | 1.891 / 1.547 | 53.3 / 53.1 | 0.174 |
| macOS | partial | 1 | common | 4 | S | lru | 654.5 / 559.1 | 321054 / 373342 | 13708 / 12125 | 1.223 / 1.055 | 61.5 / 61.2 | 0.232 |
| macOS | partial | 16 | common | 4 | S | lru | 653.3 / 555.6 | 474219 / 521771 | 246416 / 225250 | 11.467 / 10.398 | 64.5 / 64.3 | 0.147 |
| Windows | range-2049 | 1 | common | 4 | S | lru | 655.1 / 560.6 | 249869 / 326998 | 25700 / 21400 | 1.500 / 1.234 | 53.0 / 52.9 | 0.638 |
| Windows | range-2049 | 1 | common | 4 | clock | lru | 655.1 / 1027.1 | 296777 / 220499 | 21000 / 20600 | 1.297 / 1.828 | 53.0 / 52.9 | 0.842 |
| Windows | range-2049 | 1 | opposite | 4 | S | clock | 1027.1 / 560.6 | 230909 / 380402 | 19600 / 17800 | 1.719 / 1.047 | 53.0 / 52.9 | 0.385 |
| Windows | range-2049 | 16 | common | 4 | S | lru | 650.0 / 554.2 | 496352 / 592598 | 492600 / 443400 | 1.641 / 1.484 | 53.3 / 53.2 | 0.191 |
| Windows | range-2049 | 16 | common | 4 | clock | lru | 650.0 / 1024.2 | 470052 / 361333 | 525300 / 497900 | 1.953 / 2.500 | 53.3 / 53.3 | 0.252 |
| Windows | range-2049 | 16 | opposite | 4 | S | clock | 1024.4 / 555.0 | 357743 / 603556 | 498100 / 431900 | 2.531 / 1.531 | 53.2 / 53.4 | 0.260 |
| macOS | range-2049 | 1 | common | 4 | S | lru | 655.1 / 560.6 | 342890 / 392216 | 12625 / 11792 | 1.160 / 1.014 | 61.3 / 61.2 | 0.308 |
| macOS | range-2049 | 1 | common | 4 | clock | lru | 655.1 / 1027.1 | 344356 / 242992 | 12875 / 13166 | 1.156 / 1.631 | 61.3 / 61.3 | 0.566 |
| macOS | range-2049 | 1 | opposite | 4 | S | clock | 1027.1 / 560.6 | 200087 / 315665 | 18625 / 14292 | 1.921 / 1.217 | 64.5 / 64.7 | 0.478 |
| macOS | range-2049 | 16 | common | 4 | S | lru | 653.9 / 556.4 | 434440 / 452355 | 241333 / 227875 | 10.209 / 8.542 | 64.7 / 65.4 | 0.170 |
| macOS | range-2049 | 16 | common | 4 | clock | lru | 653.9 / 1026.4 | 435253 / 381409 | 251167 / 234334 | 10.052 / 10.918 | 67.1 / 65.9 | 0.196 |
| macOS | range-2049 | 16 | opposite | 4 | S | clock | 1026.6 / 556.6 | 406889 / 504003 | 222042 / 227292 | 12.040 / 10.090 | 62.8 / 64.1 | 0.183 |
| Windows | range-2112 | 1 | common | 4 | S | lru | 685.2 / 596.7 | 264914 / 300473 | 25300 / 22300 | 1.438 / 1.266 | 52.9 / 52.9 | 0.526 |
| Windows | range-2112 | 1 | common | 4 | clock | lru | 685.2 / 1198.6 | 281739 / 177326 | 22600 / 24100 | 1.328 / 2.203 | 53.0 / 52.9 | 1.698 |
| Windows | range-2112 | 1 | opposite | 4 | S | clock | 1198.6 / 596.7 | 197755 / 347626 | 20500 / 19400 | 1.984 / 1.156 | 53.0 / 52.9 | 0.444 |
| Windows | range-2112 | 16 | common | 4 | S | lru | 679.9 / 590.2 | 497442 / 567129 | 490100 / 461200 | 1.812 / 1.656 | 53.3 / 53.2 | 0.159 |
| Windows | range-2112 | 16 | common | 4 | clock | lru | 680.0 / 1085.1 | 479241 / 345622 | 507400 / 490700 | 1.797 / 2.469 | 53.2 / 53.2 | 0.271 |
| Windows | range-2112 | 16 | opposite | 4 | S | clock | 1080.1 / 590.6 | 372680 / 577125 | 465700 / 460600 | 2.562 / 1.594 | 53.1 / 53.2 | 0.256 |
| macOS | range-2112 | 1 | common | 4 | S | lru | 685.2 / 596.7 | 296909 / 335126 | 18458 / 14541 | 1.285 / 1.130 | 61.2 / 61.7 | 0.550 |
| macOS | range-2112 | 1 | common | 4 | clock | lru | 685.2 / 1198.6 | 306699 / 195681 | 15666 / 19167 | 1.260 / 1.952 | 61.5 / 62.3 | 0.562 |
| macOS | range-2112 | 1 | opposite | 4 | S | clock | 1198.6 / 596.7 | 211015 / 358157 | 13292 / 12667 | 1.868 / 1.099 | 61.2 / 61.2 | 0.438 |
| macOS | range-2112 | 16 | common | 4 | S | lru | 684.7 / 593.0 | 422473 / 468052 | 246875 / 226458 | 8.997 / 8.168 | 66.4 / 67.1 | 0.244 |
| macOS | range-2112 | 16 | common | 4 | clock | lru | 684.5 / 1193.6 | 421740 / 368909 | 254125 / 225250 | 8.973 / 10.387 | 66.3 / 67.5 | 0.298 |
| macOS | range-2112 | 16 | opposite | 4 | S | clock | 1192.5 / 593.8 | 286579 / 374453 | 358250 / 299125 | 9.454 / 7.876 | 63.8 / 66.8 | 0.328 |
| Windows | range-2176 | 1 | common | 4 | S | clock | 1217.4 / 632.7 | 201018 / 357111 | 19500 / 17900 | 1.953 / 1.125 | 52.9 / 52.9 | 0.429 |
| Windows | range-2176 | 1 | common | 4 | lru | clock | 1217.4 / 1541.0 | 203776 / 169541 | 19000 / 19400 | 1.953 / 2.359 | 52.9 / 53.0 | 0.542 |
| Windows | range-2176 | 1 | opposite | 4 | S | lru | 1541.0 / 632.7 | 168925 / 348155 | 19300 / 17800 | 2.328 / 1.156 | 53.0 / 52.9 | 0.535 |
| Windows | range-2176 | 16 | common | 4 | S | clock | 1215.1 / 628.9 | 335841 / 554287 | 481200 / 455000 | 2.703 / 1.609 | 53.4 / 53.3 | 0.311 |
| Windows | range-2176 | 16 | common | 4 | lru | clock | 1215.2 / 1267.8 | 337785 / 322316 | 477000 / 461300 | 2.703 / 2.844 | 53.3 / 53.4 | 0.293 |
| Windows | range-2176 | 16 | opposite | 4 | S | lru | 1267.9 / 628.4 | 314761 / 582117 | 468100 / 434700 | 2.719 / 1.484 | 53.2 / 53.3 | 0.329 |
| macOS | range-2176 | 1 | common | 4 | S | clock | 1217.4 / 632.7 | 217365 / 353340 | 13125 / 12500 | 1.833 / 1.115 | 61.2 / 61.2 | 0.395 |
| macOS | range-2176 | 1 | common | 4 | lru | clock | 1217.4 / 1541.0 | 219595 / 180663 | 12959 / 12875 | 1.815 / 2.204 | 61.2 / 61.2 | 0.509 |
| macOS | range-2176 | 1 | opposite | 4 | S | lru | 1541.0 / 632.7 | 194501 / 397104 | 11875 / 10792 | 2.054 / 1.006 | 61.3 / 61.2 | 0.454 |
| macOS | range-2176 | 16 | common | 4 | S | clock | 1216.5 / 631.1 | 431085 / 566333 | 197958 / 210000 | 12.280 / 9.995 | 61.9 / 64.3 | 0.174 |
| macOS | range-2176 | 16 | common | 4 | lru | clock | 1216.4 / 1383.4 | 435474 / 405123 | 196167 / 189584 | 12.275 / 12.911 | 63.9 / 63.3 | 0.183 |
| macOS | range-2176 | 16 | opposite | 4 | S | lru | 1382.4 / 631.4 | 403972 / 559998 | 190667 / 215417 | 12.930 / 10.118 | 64.2 / 64.6 | 0.198 |
| Windows | Confirm mixed | 1 | common | 4 | S | lru | 1657.8 / 1331.8 | 159266 / 206217 | 19400 / 16700 | 2.484 / 1.938 | 53.0 / 52.9 | 0.571 |
| Windows | Confirm mixed | 16 | common | 4 | S | lru | 1656.8 / 1331.7 | 263609 / 353352 | 436400 / 331000 | 3.484 / 2.750 | 53.4 / 53.4 | 0.418 |
| Windows | Confirm repeat | 1 | common | 4 | S | lru | 651.0 / 557.6 | 338395 / 385715 | 18400 / 17600 | 1.156 / 1.047 | 52.9 / 52.9 | 0.251 |
| Windows | Confirm repeat | 1 | q2 | 4 | S | q2 | 1327.7 / 557.6 | 202126 / 387810 | 16600 / 17500 | 1.953 / 1.047 | 52.9 / 52.9 | 0.450 |
| Windows | Confirm repeat | 16 | common | 4 | S | lru | 647.0 / 554.6 | 533094 / 594000 | 469600 / 453600 | 1.766 / 1.625 | 53.2 / 53.3 | 0.176 |
| Windows | Confirm repeat | 16 | q2 | 4 | S | q2 | 1327.2 / 554.6 | 365722 / 634769 | 304100 / 414400 | 2.781 / 1.516 | 53.2 / 53.2 | 0.283 |
| macOS | Confirm repeat | 1 | common | 4 | S | lru | 651.0 / 557.6 | 321056 / 373163 | 13834 / 12542 | 1.224 / 1.058 | 62.5 / 63.0 | 0.233 |
| macOS | Confirm repeat | 1 | q2 | 4 | S | q2 | 1327.7 / 557.6 | 189174 / 370371 | 12208 / 12500 | 2.081 / 1.064 | 64.0 / 62.5 | 0.466 |
| macOS | Confirm repeat | 16 | common | 4 | S | lru | 650.6 / 556.6 | 352952 / 395679 | 312417 / 262459 | 9.637 / 8.900 | 67.9 / 67.2 | 0.208 |
| macOS | Confirm repeat | 16 | q2 | 4 | S | q2 | 1327.7 / 557.3 | 367157 / 499065 | 193292 / 218125 | 12.579 / 9.145 | 65.0 / 64.4 | 0.221 |
| Windows | Confirm alone | 1 | common | 4 | S | lru | 294.7 / 303.5 | 663165 / 662474 | 15900 / 15500 | 0.609 / 0.609 | 49.7 / 49.6 | — |
| Windows | Confirm alone | 16 | common | 4 | S | lru | 294.6 / 302.9 | 1145996 / 1018057 | 351300 / 380500 | 0.859 / 0.906 | 50.2 / 50.0 | — |
| macOS | Confirm alone | 1 | common | 4 | S | lru | 294.7 / 303.5 | 655042 / 642855 | 10792 / 10833 | 0.609 / 0.621 | 51.8 / 51.8 | — |
| macOS | Confirm alone | 16 | common | 4 | S | lru | 294.7 / 303.1 | 759994 / 779366 | 223916 / 222000 | 7.480 / 7.318 | 55.7 / 56.6 | — |
| Windows | Supplement mixed | 1 | common | 4 | S | lru | 1669.9 / 1339.2 | 157750 / 203082 | 19600 / 16700 | 2.484 / 1.984 | 53.0 / 52.9 | 0.563 |
| Windows | Supplement mixed | 16 | common | 4 | S | lru | 1668.8 / 1339.5 | 262897 / 340003 | 447300 / 339700 | 3.516 / 2.859 | 53.3 / 53.3 | 0.385 |
| macOS | Supplement mixed | 1 | common | 4 | S | lru | 1669.9 / 1339.2 | 163452 / 210925 | 12667 / 10708 | 2.399 / 1.888 | 61.6 / 61.2 | 0.663 |
| macOS | Supplement mixed | 16 | common | 4 | S | lru | 1669.4 / 1339.8 | 358509 / 434992 | 187083 / 168958 | 13.258 / 11.194 | 64.7 / 62.1 | 0.219 |

## Requests

Median control / test counts per epoch. A and B totals include hits, reads and shared fills. For A-only workloads B is absent. Shared fills cover both streams.

| Host | Input | Depth | Panel | E | Test | Control | A reads | B reads | A hits | B hits | Shared |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Windows | mixed | 1 | common | 4 | S | lru | 20441.0 / 9939.0 | 32768.0 / 32768.0 | 79559.0 / 90061.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | mixed | 1 | common | 4 | q2 | lru | 20441.0 / 9726.0 | 32768.0 / 32768.0 | 79559.0 / 90274.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | mixed | 1 | common | 4 | direct | lru | 20441.0 / 100000.0 | 32768.0 / 32768.0 | 79559.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | mixed | 1 | local | 4 | S | lru | 20441.0 / 9939.0 | 32768.0 / 32768.0 | 79559.0 / 90061.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | mixed | 16 | common | 4 | S | lru | 20411.0 / 9938.5 | 32768.0 / 32768.0 | 79491.2 / 90058.5 | 0.0 / 0.0 | 98.5 / 3.0 |
| Windows | mixed | 16 | common | 4 | q2 | lru | 20411.0 / 9722.2 | 32768.0 / 32768.0 | 79487.8 / 90274.5 | 0.0 / 0.0 | 98.2 / 2.8 |
| Windows | mixed | 16 | common | 4 | direct | lru | 20411.5 / 100000.0 | 32768.0 / 32768.0 | 79492.8 / 0.0 | 0.0 / 0.0 | 96.2 / 0.0 |
| Windows | mixed | 16 | local | 1 | S | lru | 20409.0 / 9954.0 | 32768.0 / 32768.0 | 79494.0 / 90043.0 | 0.0 / 0.0 | 97.0 / 3.0 |
| Windows | mixed | 4 | common | 4 | S | lru | 20436.5 / 9947.0 | 32768.0 / 32768.0 | 79545.2 / 90052.8 | 0.0 / 0.0 | 18.0 / 0.2 |
| Windows | mixed | 4 | common | 4 | q2 | lru | 20436.8 / 9725.0 | 32768.0 / 32768.0 | 79544.0 / 90275.0 | 0.0 / 0.0 | 18.2 / 0.0 |
| Windows | mixed | 4 | common | 4 | direct | lru | 20436.8 / 100000.0 | 32768.0 / 32768.0 | 79544.8 / 0.0 | 0.0 / 0.0 | 17.8 / 0.0 |
| Windows | mixed | 4 | local | 4 | S | lru | 20435.5 / 9941.8 | 32768.0 / 32768.0 | 79545.2 / 90057.8 | 0.0 / 0.0 | 18.5 / 0.5 |
| macOS | mixed | 1 | common | 4 | S | lru | 20441.0 / 9939.0 | 32768.0 / 32768.0 | 79559.0 / 90061.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | mixed | 1 | common | 4 | q2 | lru | 20441.0 / 9726.0 | 32768.0 / 32768.0 | 79559.0 / 90274.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | mixed | 1 | common | 4 | direct | lru | 20441.0 / 100000.0 | 32768.0 / 32768.0 | 79559.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | mixed | 1 | local | 1 | S | lru | 20441.0 / 9939.0 | 32768.0 / 32768.0 | 79559.0 / 90061.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | mixed | 16 | common | 4 | S | lru | 20423.2 / 9939.8 | 32768.0 / 32768.0 | 79533.8 / 90059.5 | 0.0 / 0.0 | 42.2 / 0.8 |
| macOS | mixed | 16 | common | 4 | q2 | lru | 20425.2 / 9725.2 | 32768.0 / 32768.0 | 79530.8 / 90274.8 | 0.0 / 0.0 | 43.5 / 0.2 |
| macOS | mixed | 16 | common | 4 | direct | lru | 20422.0 / 100000.0 | 32768.0 / 32768.0 | 79535.2 / 0.0 | 0.0 / 0.0 | 42.2 / 0.0 |
| macOS | mixed | 16 | local | 4 | S | lru | 20422.8 / 9944.0 | 32768.0 / 32768.0 | 79532.0 / 90055.2 | 0.0 / 0.0 | 45.2 / 0.8 |
| macOS | mixed | 4 | common | 4 | S | lru | 20437.5 / 9938.8 | 32768.0 / 32768.0 | 79548.8 / 90061.0 | 0.0 / 0.0 | 14.5 / 0.2 |
| macOS | mixed | 4 | common | 4 | q2 | lru | 20437.2 / 9726.0 | 32768.0 / 32768.0 | 79548.5 / 90274.0 | 0.0 / 0.0 | 13.5 / 0.0 |
| macOS | mixed | 4 | common | 4 | direct | lru | 20437.2 / 100000.0 | 32768.0 / 32768.0 | 79547.0 / 0.0 | 0.0 / 0.0 | 14.8 / 0.0 |
| macOS | mixed | 4 | local | 16 | S | lru | 20437.5 / 9941.7 | 32768.0 / 32768.0 | 79549.4 / 90058.2 | 0.0 / 0.0 | 13.1 / 0.1 |
| Windows | repeat | 1 | common | 4 | S | lru | 18877.0 / 13851.0 | 2048.0 / 3937.0 | 81123.0 / 86149.0 | 30720.0 / 28831.0 | 0.0 / 0.0 |
| Windows | repeat | 1 | q2 | 4 | S | q2 | 9726.0 / 13851.0 | 32768.0 / 3937.0 | 90274.0 / 86149.0 | 0.0 / 28831.0 | 0.0 / 0.0 |
| Windows | repeat | 16 | common | 4 | S | lru | 18717.5 / 13767.0 | 2048.0 / 3935.2 | 81057.0 / 86078.5 | 30720.0 / 28832.8 | 225.5 / 149.8 |
| Windows | repeat | 16 | q2 | 4 | S | q2 | 9722.5 / 13775.2 | 32768.0 / 3937.8 | 90275.0 / 86073.8 | 0.0 / 28830.2 | 3.5 / 144.8 |
| macOS | repeat | 1 | common | 4 | S | lru | 18877.0 / 13851.0 | 2048.0 / 3937.0 | 81123.0 / 86149.0 | 30720.0 / 28831.0 | 0.0 / 0.0 |
| macOS | repeat | 1 | q2 | 4 | S | q2 | 9726.0 / 13851.0 | 32768.0 / 3937.0 | 90274.0 / 86149.0 | 0.0 / 28831.0 | 0.0 / 0.0 |
| macOS | repeat | 16 | common | 4 | S | lru | 18837.2 / 13836.5 | 2048.5 / 3935.2 | 81099.8 / 86130.2 | 30719.5 / 28832.8 | 63.0 / 30.2 |
| macOS | repeat | 16 | q2 | 4 | S | q2 | 9725.5 / 13858.0 | 32768.0 / 3936.0 | 90274.2 / 86107.0 | 0.0 / 28832.0 | 0.5 / 33.8 |
| Windows | alone | 1 | common | 4 | S | lru | 9419.0 / 9692.0 | 0.0 / 0.0 | 90581.0 / 90308.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | alone | 16 | common | 4 | S | lru | 9412.8 / 9685.5 | 0.0 / 0.0 | 90582.2 / 90311.2 | 0.0 / 0.0 | 5.0 / 3.8 |
| macOS | alone | 1 | common | 4 | S | lru | 9419.0 / 9692.0 | 0.0 / 0.0 | 90581.0 / 90308.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | alone | 16 | common | 4 | S | lru | 9416.8 / 9683.8 | 0.0 / 0.0 | 90582.8 / 90316.0 | 0.0 / 0.0 | 0.8 / 0.5 |
| Windows | alternate | 1 | common | 4 | S | lru | 20441.0 / 13684.0 | 32768.0 / 23812.0 | 79559.0 / 86316.0 | 0.0 / 8956.0 | 0.0 / 0.0 |
| Windows | alternate | 16 | common | 4 | S | lru | 20413.2 / 13725.2 | 32768.0 / 23682.2 | 79489.5 / 86223.0 | 0.0 / 9085.8 | 95.5 / 51.5 |
| macOS | alternate | 1 | common | 4 | S | lru | 20441.0 / 13684.0 | 32768.0 / 23812.0 | 79559.0 / 86316.0 | 0.0 / 8956.0 | 0.0 / 0.0 |
| macOS | alternate | 16 | common | 4 | S | lru | 20424.2 / 13689.2 | 32768.0 / 23724.0 | 79533.5 / 86294.2 | 0.0 / 9044.0 | 42.2 / 16.5 |
| Windows | uniform | 1 | common | 4 | S | clock | 87821.0 / 87672.0 | 0.0 / 0.0 | 12179.0 / 12328.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | uniform | 16 | common | 4 | S | clock | 87769.8 / 87667.5 | 0.0 / 0.0 | 12185.0 / 12291.8 | 0.0 / 0.0 | 46.8 / 43.2 |
| macOS | uniform | 1 | common | 4 | S | clock | 87821.0 / 87672.0 | 0.0 / 0.0 | 12179.0 / 12328.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | uniform | 16 | common | 4 | S | clock | 87792.2 / 87658.0 | 0.0 / 0.0 | 12179.5 / 12311.2 | 0.0 / 0.0 | 28.0 / 28.5 |
| Windows | shift-during | 1 | common | 4 | S | lru | 21292.0 / 14326.0 | 32768.0 / 32768.0 | 78708.0 / 85674.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | shift-during | 16 | common | 4 | S | lru | 21263.5 / 14346.2 | 32768.0 / 32768.0 | 78638.0 / 85627.0 | 0.0 / 0.0 | 96.2 / 25.2 |
| macOS | shift-during | 1 | common | 4 | S | lru | 21292.0 / 14326.0 | 32768.0 / 32768.0 | 78708.0 / 85674.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | shift-during | 16 | common | 4 | S | lru | 21274.8 / 14349.2 | 32768.0 / 32768.0 | 78681.2 / 85635.5 | 0.0 / 0.0 | 45.0 / 15.2 |
| Windows | shift-after | 1 | common | 4 | S | lru | 21820.0 / 13686.0 | 32768.0 / 32768.0 | 78180.0 / 86314.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | shift-after | 16 | common | 4 | S | lru | 21793.2 / 13699.5 | 32768.0 / 32768.0 | 78103.2 / 86243.2 | 0.0 / 0.0 | 103.8 / 58.5 |
| macOS | shift-after | 1 | common | 4 | S | lru | 21820.0 / 13686.0 | 32768.0 / 32768.0 | 78180.0 / 86314.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | shift-after | 16 | common | 4 | S | lru | 21800.8 / 13687.5 | 32768.0 / 32768.0 | 78147.2 / 86292.8 | 0.0 / 0.0 | 51.8 / 21.0 |
| Windows | overlap | 1 | common | 4 | S | lru | 18901.0 / 15646.0 | 24576.0 / 15690.0 | 81099.0 / 84354.0 | 8192.0 / 17078.0 | 0.0 / 0.0 |
| Windows | overlap | 16 | common | 4 | S | lru | 18842.5 / 15651.2 | 24576.0 / 15553.2 | 81036.2 / 84228.8 | 8192.0 / 17214.8 | 122.5 / 123.0 |
| macOS | overlap | 1 | common | 4 | S | lru | 18901.0 / 15646.0 | 24576.0 / 15690.0 | 81099.0 / 84354.0 | 8192.0 / 17078.0 | 0.0 / 0.0 |
| macOS | overlap | 16 | common | 4 | S | lru | 18876.0 / 15638.2 | 24576.0 / 15632.0 | 81079.5 / 84326.8 | 8192.0 / 17136.0 | 44.8 / 32.5 |
| Windows | partial | 1 | common | 4 | S | lru | 18877.0 / 13936.0 | 2048.0 / 3939.0 | 81123.0 / 86064.0 | 30720.0 / 28829.0 | 0.0 / 0.0 |
| Windows | partial | 16 | common | 4 | S | lru | 18715.2 / 13789.5 | 2048.0 / 3939.0 | 81054.8 / 86064.5 | 30720.0 / 28829.0 | 230.0 / 148.0 |
| macOS | partial | 1 | common | 4 | S | lru | 18877.0 / 13936.0 | 2048.0 / 3939.0 | 81123.0 / 86064.0 | 30720.0 / 28829.0 | 0.0 / 0.0 |
| macOS | partial | 16 | common | 4 | S | lru | 18837.2 / 13825.2 | 2048.0 / 3938.0 | 81099.5 / 86143.8 | 30720.0 / 28830.0 | 63.5 / 31.0 |
| Windows | range-2049 | 1 | common | 4 | S | lru | 18894.0 / 13981.0 | 2049.0 / 3940.0 | 81106.0 / 86019.0 | 30719.0 / 28828.0 | 0.0 / 0.0 |
| Windows | range-2049 | 1 | common | 4 | clock | lru | 18894.0 / 20556.0 | 2049.0 / 12278.0 | 81106.0 / 79444.0 | 30719.0 / 20490.0 | 0.0 / 0.0 |
| Windows | range-2049 | 1 | opposite | 4 | S | clock | 20556.0 / 13981.0 | 12278.0 / 3940.0 | 79444.0 / 86019.0 | 20490.0 / 28828.0 | 0.0 / 0.0 |
| Windows | range-2049 | 16 | common | 4 | S | lru | 18731.0 / 13776.8 | 2049.0 / 3939.0 | 81041.0 / 86077.2 | 30719.0 / 28829.0 | 231.2 / 146.8 |
| Windows | range-2049 | 16 | common | 4 | clock | lru | 18730.0 / 20483.0 | 2049.0 / 12260.5 | 81045.2 / 79302.8 | 30719.0 / 20507.5 | 224.8 / 212.5 |
| Windows | range-2049 | 16 | opposite | 4 | S | clock | 20486.0 / 13802.5 | 12262.0 / 3940.5 | 79299.5 / 86045.0 | 20506.0 / 28827.5 | 213.0 / 152.0 |
| macOS | range-2049 | 1 | common | 4 | S | lru | 18894.0 / 13981.0 | 2049.0 / 3940.0 | 81106.0 / 86019.0 | 30719.0 / 28828.0 | 0.0 / 0.0 |
| macOS | range-2049 | 1 | common | 4 | clock | lru | 18894.0 / 20556.0 | 2049.0 / 12278.0 | 81106.0 / 79444.0 | 30719.0 / 20490.0 | 0.0 / 0.0 |
| macOS | range-2049 | 1 | opposite | 4 | S | clock | 20556.0 / 13981.0 | 12278.0 / 3940.0 | 79444.0 / 86019.0 | 20490.0 / 28828.0 | 0.0 / 0.0 |
| macOS | range-2049 | 16 | common | 4 | S | lru | 18855.0 / 13848.5 | 2049.5 / 3938.8 | 81085.2 / 86121.8 | 30718.5 / 28829.2 | 59.8 / 28.0 |
| macOS | range-2049 | 16 | common | 4 | clock | lru | 18853.8 / 20538.0 | 2051.5 / 12274.0 | 81085.5 / 79396.8 | 30716.5 / 20494.0 | 57.8 / 67.8 |
| macOS | range-2049 | 16 | opposite | 4 | S | clock | 20542.0 / 13862.2 | 12276.8 / 3934.0 | 79385.8 / 86107.5 | 20491.2 / 28834.0 | 72.2 / 27.8 |
| Windows | range-2112 | 1 | common | 4 | S | lru | 19793.0 / 15020.0 | 2112.0 / 4057.0 | 80207.0 / 84980.0 | 30656.0 / 28711.0 | 0.0 / 0.0 |
| Windows | range-2112 | 1 | common | 4 | clock | lru | 19793.0 / 21547.0 | 2112.0 / 16772.0 | 80207.0 / 78453.0 | 30656.0 / 15996.0 | 0.0 / 0.0 |
| Windows | range-2112 | 1 | opposite | 4 | S | clock | 21547.0 / 15020.0 | 16772.0 / 4057.0 | 78453.0 / 84980.0 | 15996.0 / 28711.0 | 0.0 / 0.0 |
| Windows | range-2112 | 16 | common | 4 | S | lru | 19623.8 / 14810.2 | 2112.0 / 4059.0 | 80145.0 / 85030.5 | 30656.0 / 28709.0 | 232.0 / 163.2 |
| Windows | range-2112 | 16 | common | 4 | clock | lru | 19628.0 / 20787.5 | 2112.0 / 13889.0 | 80139.5 / 79018.0 | 30656.0 / 18879.0 | 231.2 / 194.8 |
| Windows | range-2112 | 16 | opposite | 4 | S | clock | 20743.0 / 14818.0 | 13790.8 / 4060.8 | 79062.5 / 85027.2 | 18977.2 / 28707.2 | 192.8 / 158.8 |
| macOS | range-2112 | 1 | common | 4 | S | lru | 19793.0 / 15020.0 | 2112.0 / 4057.0 | 80207.0 / 84980.0 | 30656.0 / 28711.0 | 0.0 / 0.0 |
| macOS | range-2112 | 1 | common | 4 | clock | lru | 19793.0 / 21547.0 | 2112.0 / 16772.0 | 80207.0 / 78453.0 | 30656.0 / 15996.0 | 0.0 / 0.0 |
| macOS | range-2112 | 1 | opposite | 4 | S | clock | 21547.0 / 15020.0 | 16772.0 / 4057.0 | 78453.0 / 84980.0 | 15996.0 / 28711.0 | 0.0 / 0.0 |
| macOS | range-2112 | 16 | common | 4 | S | lru | 19745.2 / 14893.2 | 2137.8 / 4062.0 | 80188.0 / 85070.8 | 30630.2 / 28706.0 | 68.0 / 33.8 |
| macOS | range-2112 | 16 | common | 4 | clock | lru | 19745.2 / 21467.8 | 2140.0 / 16690.0 | 80189.5 / 78474.0 | 30628.0 / 16078.0 | 63.2 / 63.2 |
| macOS | range-2112 | 16 | opposite | 4 | S | clock | 21464.2 / 14918.5 | 16659.8 / 4060.2 | 78472.0 / 85048.8 | 16108.2 / 28707.8 | 63.8 / 36.0 |
| Windows | range-2176 | 1 | common | 4 | S | clock | 21581.0 / 16031.0 | 17338.0 / 4195.0 | 78419.0 / 83969.0 | 15430.0 / 28573.0 | 0.0 / 0.0 |
| Windows | range-2176 | 1 | common | 4 | lru | clock | 21581.0 / 20432.0 | 17338.0 / 28833.0 | 78419.0 / 79568.0 | 15430.0 / 3935.0 | 0.0 / 0.0 |
| Windows | range-2176 | 1 | opposite | 4 | S | lru | 20432.0 / 16031.0 | 28833.0 / 4195.0 | 79568.0 / 83969.0 | 3935.0 / 28573.0 | 0.0 / 0.0 |
| Windows | range-2176 | 16 | common | 4 | S | clock | 21514.2 / 15915.8 | 17330.8 / 4192.5 | 78286.2 / 83902.8 | 15437.2 / 28575.5 | 194.8 / 181.8 |
| Windows | range-2176 | 16 | common | 4 | lru | clock | 21518.8 / 20346.2 | 17331.2 / 20184.2 | 78286.2 / 79514.2 | 15436.8 / 12583.8 | 195.0 / 137.8 |
| Windows | range-2176 | 16 | opposite | 4 | S | lru | 20346.0 / 15897.0 | 20189.0 / 4192.2 | 79512.5 / 83919.0 | 12579.0 / 28575.8 | 140.5 / 180.2 |
| macOS | range-2176 | 1 | common | 4 | S | clock | 21581.0 / 16031.0 | 17338.0 / 4195.0 | 78419.0 / 83969.0 | 15430.0 / 28573.0 | 0.0 / 0.0 |
| macOS | range-2176 | 1 | common | 4 | lru | clock | 21581.0 / 20432.0 | 17338.0 / 28833.0 | 78419.0 / 79568.0 | 15430.0 / 3935.0 | 0.0 / 0.0 |
| macOS | range-2176 | 1 | opposite | 4 | S | lru | 20432.0 / 16031.0 | 28833.0 / 4195.0 | 79568.0 / 83969.0 | 3935.0 / 28573.0 | 0.0 / 0.0 |
| macOS | range-2176 | 16 | common | 4 | S | clock | 21553.2 / 15982.0 | 17338.2 / 4190.2 | 78380.8 / 83972.0 | 15429.8 / 28577.8 | 67.0 / 46.0 |
| macOS | range-2176 | 16 | common | 4 | lru | clock | 21549.5 / 20403.2 | 17336.5 / 23823.0 | 78383.5 / 79547.8 | 15431.5 / 8945.0 | 67.2 / 50.5 |
| macOS | range-2176 | 16 | opposite | 4 | S | lru | 20402.2 / 15989.0 | 23796.0 / 4191.2 | 79550.2 / 83968.2 | 8972.0 / 28576.8 | 49.2 / 42.5 |
| Windows | Confirm mixed | 1 | common | 4 | S | lru | 20229.0 / 9807.0 | 32768.0 / 32768.0 | 79771.0 / 90193.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | Confirm mixed | 16 | common | 4 | S | lru | 20198.5 / 9803.5 | 32768.0 / 32768.0 | 79711.5 / 90192.5 | 0.0 / 0.0 | 90.0 / 4.0 |
| Windows | Confirm repeat | 1 | common | 4 | S | lru | 18765.0 / 13861.0 | 2048.0 / 3965.0 | 81235.0 / 86139.0 | 30720.0 / 28803.0 | 0.0 / 0.0 |
| Windows | Confirm repeat | 1 | q2 | 4 | S | q2 | 9678.0 / 13861.0 | 32768.0 / 3965.0 | 90322.0 / 86139.0 | 0.0 / 28803.0 | 0.0 / 0.0 |
| Windows | Confirm repeat | 16 | common | 4 | S | lru | 18636.8 / 13771.0 | 2048.0 / 3955.0 | 81135.2 / 86071.0 | 30720.0 / 28813.0 | 231.0 / 158.0 |
| Windows | Confirm repeat | 16 | q2 | 4 | S | q2 | 9677.8 / 13781.8 | 32752.0 / 3953.8 | 90319.0 / 86069.2 | 16.0 / 28814.2 | 3.5 / 156.0 |
| macOS | Confirm repeat | 1 | common | 4 | S | lru | 18765.0 / 13861.0 | 2048.0 / 3965.0 | 81235.0 / 86139.0 | 30720.0 / 28803.0 | 0.0 / 0.0 |
| macOS | Confirm repeat | 1 | q2 | 4 | S | q2 | 9678.0 / 13861.0 | 32768.0 / 3965.0 | 90322.0 / 86139.0 | 0.0 / 28803.0 | 0.0 / 0.0 |
| macOS | Confirm repeat | 16 | common | 4 | S | lru | 18746.5 / 13835.2 | 2049.8 / 3953.5 | 81201.5 / 86140.0 | 30718.2 / 28814.5 | 50.2 / 24.8 |
| macOS | Confirm repeat | 16 | q2 | 4 | S | q2 | 9677.5 / 13862.2 | 32768.0 / 3953.8 | 90322.0 / 86110.2 | 0.0 / 28814.2 | 0.2 / 29.8 |
| Windows | Confirm alone | 1 | common | 4 | S | lru | 9420.0 / 9704.0 | 0.0 / 0.0 | 90580.0 / 90296.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | Confirm alone | 16 | common | 4 | S | lru | 9416.8 / 9682.5 | 0.0 / 0.0 | 90577.5 / 90311.5 | 0.0 / 0.0 | 4.5 / 6.5 |
| macOS | Confirm alone | 1 | common | 4 | S | lru | 9420.0 / 9704.0 | 0.0 / 0.0 | 90580.0 / 90296.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | Confirm alone | 16 | common | 4 | S | lru | 9420.2 / 9688.8 | 0.0 / 0.0 | 90579.2 / 90310.5 | 0.0 / 0.0 | 0.5 / 0.5 |
| Windows | Supplement mixed | 1 | common | 4 | S | lru | 20617.0 / 10045.0 | 32768.0 / 32768.0 | 79383.0 / 89955.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| Windows | Supplement mixed | 16 | common | 4 | S | lru | 20582.2 / 10054.2 | 32768.0 / 32768.0 | 79329.2 / 89942.5 | 0.0 / 0.0 | 88.5 / 3.2 |
| macOS | Supplement mixed | 1 | common | 4 | S | lru | 20617.0 / 10045.0 | 32768.0 / 32768.0 | 79383.0 / 89955.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| macOS | Supplement mixed | 16 | common | 4 | S | lru | 20600.0 / 10062.5 | 32768.0 / 32768.0 | 79365.0 / 89936.5 | 0.0 / 0.0 | 37.5 / 0.8 |
