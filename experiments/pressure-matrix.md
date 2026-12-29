# 5a | Local paired observations

See the [protocol](pressure-study.md) for seed ranges, order and decisions.
Each effect row uses five pairs in seed order. The first two values are
separate medians in the indicated unit. Changes, inclusive quartiles and
maximum absolute local A/A changes are percentages. Positive favors the
second workload. Classification uses unrounded values. Each panel name
specifies the schedule stage, reference state and lookup clients.

Recovery starts at the last scan finish or second 17 in lookup controls.
Times and A/A differences are seconds. Extra request-seconds measure
exposure latency including queueing. Positive means more waiting.
A question mark denotes censoring or an unavailable counter.

Resource medians cover the whole measured interval on the scanning side.
Settings include their own mixed stock reference. SQL reads count 8 KiB
blocks. Linux reads are cgroup MiB, stalls are memory PSI some in ms
and CPU includes all container processes. Scan time is per report.

## Series 1 · linux/amd64

| Panel | Metric | A, B | Changes | Q1, median, Q3 | A/A | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| primary / resident / 1 | p99 µs | 584.00, 545.00 | 84.775, -0.358, 13.703, 6.678, 5.657 | 5.657, 6.678, 13.703 | 65.957 | inconclusive |
| primary / resident / 1 | done/s | 2008.08, 2008.33 | 0.012, -0.004, -0.004, -0.004, 0.000 | -0.004, -0.004, 0.000 | 0.021 | unchanged |
| primary / resident / 8 | p99 µs | 414.00, 427.00 | 4.405, -4.774, -86.797, -3.140, 3.226 | -4.774, -3.140, 3.226 | 785.276 | inconclusive |
| primary / resident / 8 | done/s | 2001.58, 2002.00 | -0.012, -0.008, 0.021, 0.008, -0.004 | -0.008, -0.004, 0.008 | 0.086 | unchanged |
| primary / cached / 1 | p99 µs | 527.00, 540.00 | -8.434, 59.946, 4.814, 3.911, -3.226 | -3.226, 3.911, 4.814 | 36.976 | inconclusive |
| primary / cached / 1 | done/s | 2001.00, 2001.00 | -0.004, -0.004, 0.000, 0.000, 0.000 | -0.004, 0.000, 0.000 | 0.017 | unchanged |
| primary / cached / 8 | p99 µs | 421.00, 406.00 | 35.144, 11.778, 0.244, -2.457, 3.563 | 0.244, 3.563, 11.778 | 15.297 | inconclusive |
| primary / cached / 8 | done/s | 2001.42, 2001.50 | -0.062, 0.004, 0.046, -0.013, 0.041 | -0.013, 0.004, 0.041 | 0.029 | inconclusive |
| primary / pressure / 1 | p99 µs | 490.00, 635.00 | -16.290, -719.963, -53.191, -6.554, -29.592 | -53.191, -29.592, -16.290 | 340.169 | inconclusive |
| primary / pressure / 1 | done/s | 1999.42, 1999.33 | -0.004, 0.033, -0.017, -0.004, -0.004 | -0.004, -0.004, -0.004 | 0.058 | unchanged |
| primary / pressure / 8 | p99 µs | 415.00, 418.00 | 1.205, -6.948, -2.676, 3.981, 0.000 | -2.676, 0.000, 1.205 | 62.489 | inconclusive |
| primary / pressure / 8 | done/s | 1993.67, 1993.42 | -0.017, -0.013, -0.013, -0.008, 0.008 | -0.013, -0.013, -0.008 | 0.025 | unchanged |
| confirm / pressure / 8 | p99 µs | 395.00, 420.00 | -14.441, 1.914, -7.089, -6.995, -13.671 | -13.671, -7.089, -6.995 | 62.489 | inconclusive |
| confirm / pressure / 8 | done/s | 1993.75, 1993.50 | 0.063, -0.004, -0.017, 0.008, -0.017 | -0.017, -0.004, 0.008 | 0.025 | unchanged |
| ram / pressure / 8 | p99 µs | 410.00, 408.00 | 4.315, -7.031, 13.439, 1.687, 1.463 | 1.463, 1.687, 4.315 | 4.680 | unchanged |
| ram / pressure / 8 | done/s | 2014.50, 2014.42 | -0.008, 0.000, -0.004, 0.004, 0.004 | -0.004, 0.000, 0.004 | 0.008 | unchanged |
| ram / pressure / 8 | scan ms | 784.05, 302.82 | 62.343, 58.792, 60.217, 60.842, 60.660 | 60.217, 60.660, 60.842 | 13.691 | inconclusive |
| buffers / pressure / 8 | p99 µs | 407.00, 407.00 | 0.000, 5.024, -6.494, 0.490, -3.465 | -3.465, 0.000, 0.490 | 4.680 | unchanged |
| buffers / pressure / 8 | done/s | 2004.42, 2004.25 | -0.008, -0.004, -0.004, -0.008, -0.004 | -0.008, -0.004, -0.004 | 0.008 | unchanged |
| buffers / pressure / 8 | scan ms | 834.95, 446.07 | 52.017, 45.678, 43.299, 41.220, 47.222 | 43.299, 45.678, 47.222 | 13.691 | inconclusive |
| serial_io / pressure / 8 | p99 µs | 397.00, 412.00 | -2.284, -7.557, 3.148, -0.240, -3.778 | -3.778, -2.284, -0.240 | 4.680 | unchanged |
| serial_io / pressure / 8 | done/s | 1995.92, 1996.00 | 0.000, -0.008, -0.012, 0.017, 0.004 | -0.008, 0.000, 0.004 | 0.008 | unchanged |
| serial_io / pressure / 8 | scan ms | 774.79, 1991.50 | -155.811, -157.038, -156.313, -172.142, -151.461 | -157.038, -156.313, -155.811 | 13.691 | inconclusive |
| light / pressure / 8 | p99 µs | 410.00, 413.00 | -0.732, 0.000, -1.364, -3.069, -13.212 | -3.069, -1.364, -0.732 | 4.680 | unchanged |
| light / pressure / 8 | done/s | 2004.42, 2004.75 | -0.025, 0.017, -0.004, 0.000, -0.004 | -0.004, -0.004, 0.000 | 0.008 | unchanged |
| light / pressure / 8 | scan ms | 795.70, 790.50 | -1.080, -0.793, 0.131, 0.653, -0.510 | -0.793, -0.510, 0.131 | 13.691 | inconclusive |
| continuous / pressure / 8 | p99 µs | 403.00, 449.00 | -4.907, -15.000, 5.134, -6.313, -14.888 | -14.888, -6.313, -4.907 | 62.489 | inconclusive |
| continuous / pressure / 8 | done/s | 1994.00, 1994.08 | -0.004, 0.017, 0.004, 0.004, 0.008 | 0.004, 0.004, 0.008 | 0.025 | unchanged |

| Panel | Recovery A | Recovery B | A/A | Decision | Extra request-s |
| --- | --- | --- | --- | --- | --- |
| primary / resident / 1 | 2, 0, 0, 0, 1 | 2, 4, 5, 2, 0 | 4 | within noise | -3.295, 0.002, -0.196, -0.104, -0.094 |
| primary / resident / 8 | 0, 0, 0, 0, 2 | 0, 0, 0, 0, 0 | 0 | within noise | -0.176, 0.097, 1.004, -0.114, -0.111 |
| primary / cached / 1 | 1, ?, 1, 0, 1 | 0, 3, 0, 8, 1 | ? | censored | 0.146, -1.608, 0.011, -0.010, -0.034 |
| primary / cached / 8 | 4, 2, ?, 0, 3 | 2, ?, 0, 0, 0 | ? | censored | -0.774, -0.351, 0.123, 0.068, -0.067 |
| primary / pressure / 1 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 | 2 | within noise | 0.436, 3.907, 0.706, 0.358, 0.348 |
| primary / pressure / 8 | 0, 3, 0, 0, 0 | 0, 0, 0, 1, 0 | 3 | within noise | 0.115, 0.202, -0.008, 0.023, 0.131 |
| confirm / pressure / 8 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 5 | 3 | within noise | 0.272, 0.086, 0.189, 0.136, 0.260 |
| ram / pressure / 8 | 8, 0, 5, 3, 3 | 0, 0, 4, ?, ? | ? | censored | -0.234, -0.042, -0.143, -0.180, -0.049 |
| buffers / pressure / 8 | 0, 3, 0, 2, 0 | 0, 2, 0, 0, 0 | ? | censored | -0.015, -0.020, -0.032, -0.065, -0.016 |
| serial_io / pressure / 8 | 0, 2, 4, 6, 0 | 0, 7, 5, 4, 8 | ? | censored | 0.052, 0.081, 0.086, 0.018, 0.060 |
| light / pressure / 8 | 0, 0, 2, 9, 0 | ?, 4, 1, 0, ? | ? | censored | 0.015, -0.021, -0.017, 0.075, 0.122 |
| continuous / pressure / 8 | 0, 0, 3, 5, 1 | 0, 0, 0, 0, 0 | 3 | within noise | 0.431, 0.468, 0.286, 0.384, 0.602 |

| Panel | Variant | n | Scan ms | History reads | Hot reads | Linux MiB | File refaults | Stall ms | CPU s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| primary / resident / 1 | stock | 5 | 17.75 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 6.88 |
| primary / resident / 8 | stock | 5 | 19.83 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 7.32 |
| primary / cached / 1 | stock | 5 | 50.23 | 36796.00 | 0.00 | 0.00 | 0.00 | 0.00 | 7.17 |
| primary / cached / 8 | stock | 5 | 52.31 | 36802.00 | 0.00 | 0.00 | 0.00 | 0.00 | 7.46 |
| primary / pressure / 1 | stock | 5 | 792.78 | 593964.00 | 0.00 | 3796.38 | 971872.00 | 58.71 | 13.08 |
| primary / pressure / 8 | stock | 5 | 919.95 | 593970.00 | 0.00 | 3796.79 | 972226.00 | 64.45 | 13.70 |
| confirm / pressure / 8 | stock | 5 | 875.68 | 593970.00 | 0.00 | 3797.11 | 972061.00 | 68.07 | 13.62 |
| ram / pressure / 8 | ram | 5 | 302.82 | 593970.00 | 0.00 | 0.00 | 0.00 | 0.00 | 9.33 |
| ram / pressure / 8 | stock | 5 | 784.05 | 593970.00 | 0.00 | 3798.73 | 972476.00 | 63.87 | 13.42 |
| buffers / pressure / 8 | buffers | 5 | 446.07 | 528810.00 | 0.00 | 3382.72 | 865977.00 | 55.67 | 12.54 |
| buffers / pressure / 8 | stock | 5 | 834.95 | 593970.00 | 0.00 | 3797.02 | 972036.00 | 65.49 | 13.43 |
| serial_io / pressure / 8 | serial_io | 5 | 1991.50 | 593786.00 | 1.00 | 3797.46 | 972343.00 | 74.29 | 13.07 |
| serial_io / pressure / 8 | stock | 5 | 774.79 | 593970.00 | 1.00 | 3798.09 | 972310.00 | 64.87 | 13.37 |
| light / pressure / 8 | light | 5 | 790.50 | 593934.00 | 0.00 | 3795.30 | 971643.00 | 64.10 | 12.98 |
| light / pressure / 8 | stock | 5 | 795.70 | 593970.00 | 0.00 | 3770.19 | 972237.00 | 64.24 | 13.45 |
| continuous / pressure / 8 | stock | 5 | 765.61 | 2375424.00 | 0.00 | 15161.62 | 3881550.00 | 249.49 | 31.48 |
| scan / resident / 0 | stock | 1 | 17.76 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.72 |
| scan / cached / 0 | stock | 1 | 49.53 | 34342.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.91 |
| scan / pressure / 0 | stock | 1 | 791.59 | 591566.00 | 0.00 | 3780.00 | 967679.00 | 60.90 | 6.79 |

## Series 2 · linux/arm64

| Panel | Metric | A, B | Changes | Q1, median, Q3 | A/A | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| primary / resident / 1 | p99 µs | 1075.00, 1069.00 | 4.779, -0.659, 2.698, -1.095, -8.460 | -1.095, -0.659, 2.698 | 8.590 | unchanged |
| primary / resident / 1 | done/s | 2008.83, 2007.83 | -0.050, 0.004, 0.000, 0.000, -0.012 | -0.012, 0.000, 0.000 | 0.021 | unchanged |
| primary / resident / 8 | p99 µs | 1036.00, 1045.00 | -2.574, -0.405, -1.544, -1.855, 1.135 | -1.855, -1.544, -0.405 | 8.576 | unchanged |
| primary / resident / 8 | done/s | 2001.50, 2001.58 | 0.000, 0.000, 0.004, -0.004, 0.000 | 0.000, 0.000, 0.000 | 0.021 | unchanged |
| primary / cached / 1 | p99 µs | 1064.00, 1070.00 | 9.610, -3.352, -7.224, -3.682, 2.444 | -3.682, -3.352, 2.444 | 5.634 | unchanged |
| primary / cached / 1 | done/s | 2000.92, 2001.08 | 0.012, -0.008, 0.008, 0.004, 0.000 | 0.000, 0.004, 0.008 | 0.021 | unchanged |
| primary / cached / 8 | p99 µs | 1047.00, 1033.00 | -0.389, 5.090, -1.508, 2.770, -4.536 | -1.508, -0.389, 2.770 | 5.076 | unchanged |
| primary / cached / 8 | done/s | 2001.58, 2001.58 | -0.008, 0.000, -0.021, 0.004, 0.004 | -0.008, 0.000, 0.004 | 0.008 | unchanged |
| primary / pressure / 1 | p99 µs | 1086.00, 1036.00 | 0.385, 0.000, 3.891, 10.904, 0.184 | 0.184, 0.385, 3.891 | 8.108 | unchanged |
| primary / pressure / 1 | done/s | 1999.33, 1999.33 | 0.000, 0.000, -0.013, -0.012, 0.000 | -0.012, 0.000, 0.000 | 0.008 | inconclusive |
| primary / pressure / 8 | p99 µs | 1081.00, 1017.00 | 1.555, 4.617, 6.198, 1.254, 7.208 | 1.555, 4.617, 6.198 | 5.030 | inconclusive |
| primary / pressure / 8 | done/s | 1993.75, 1993.67 | 0.000, -0.004, 0.000, 0.000, -0.008 | -0.004, 0.000, 0.000 | 0.029 | unchanged |
| confirm / pressure / 8 | p99 µs | 1051.00, 1031.00 | 1.488, 1.874, -1.456, 1.903, 4.636 | 1.488, 1.874, 1.903 | 5.030 | unchanged |
| confirm / pressure / 8 | done/s | 1993.75, 1993.67 | -0.008, 0.000, -0.004, 0.000, 0.008 | -0.004, 0.000, 0.000 | 0.029 | unchanged |
| ram / pressure / 8 | p99 µs | 1017.00, 1049.00 | -4.067, -7.778, 1.377, 9.584, -4.026 | -4.067, -4.026, 1.377 | 8.058 | unchanged |
| ram / pressure / 8 | done/s | 2014.17, 2014.17 | 0.000, 0.004, 0.008, -0.008, -0.004 | -0.004, 0.000, 0.004 | 0.004 | unchanged |
| ram / pressure / 8 | scan ms | 202.78, 160.11 | 26.256, 21.763, 19.893, 19.813, 22.889 | 19.893, 21.763, 22.889 | 6.146 | improved (material) |
| buffers / pressure / 8 | p99 µs | 1024.00, 1009.00 | -4.004, -2.169, 6.919, -0.400, 5.243 | -2.169, -0.400, 5.243 | 8.058 | unchanged |
| buffers / pressure / 8 | done/s | 2004.33, 2004.33 | 0.000, -0.021, 0.000, 0.004, 0.000 | 0.000, 0.000, 0.000 | 0.004 | unchanged |
| buffers / pressure / 8 | scan ms | 204.25, 200.54 | -2.500, 4.054, 5.212, -0.538, -0.294 | -0.538, -0.294, 4.054 | 6.146 | unchanged |
| serial_io / pressure / 8 | p99 µs | 1071.00, 1020.00 | 4.898, 1.067, 4.482, 6.900, 2.802 | 2.802, 4.482, 4.898 | 8.058 | unchanged |
| serial_io / pressure / 8 | done/s | 1996.08, 1995.92 | 0.000, 0.004, 0.004, 0.008, -0.008 | 0.000, 0.004, 0.004 | 0.004 | unchanged |
| serial_io / pressure / 8 | scan ms | 205.13, 446.65 | -123.746, -124.861, -115.060, -100.404, -117.809 | -123.746, -117.809, -115.060 | 6.146 | regressed (material) |
| light / pressure / 8 | p99 µs | 1026.00, 1018.00 | -1.929, -0.197, -1.655, -0.594, 1.559 | -1.655, -0.594, -0.197 | 8.058 | unchanged |
| light / pressure / 8 | done/s | 2004.42, 2004.75 | -0.008, 0.017, 0.000, -0.004, 0.000 | -0.004, 0.000, 0.000 | 0.004 | unchanged |
| light / pressure / 8 | scan ms | 201.20, 208.87 | -4.659, 7.569, -3.682, -3.295, -4.458 | -4.458, -3.682, -3.295 | 6.146 | unchanged |
| continuous / pressure / 8 | p99 µs | 1026.00, 751.00 | 23.136, 24.755, 29.304, 28.248, 26.803 | 24.755, 26.803, 28.248 | 5.030 | improved (material) |
| continuous / pressure / 8 | done/s | 1993.92, 1993.92 | 0.000, -0.025, 0.000, 0.000, -0.046 | -0.025, 0.000, 0.000 | 0.029 | unchanged |

| Panel | Recovery A | Recovery B | A/A | Decision | Extra request-s |
| --- | --- | --- | --- | --- | --- |
| primary / resident / 1 | 0, 4, 0, 3, 0 | 4, 0, 3, 0, 1 | ? | censored | -0.053, -0.073, -0.140, -0.167, 0.156 |
| primary / resident / 8 | 0, 0, 1, 0, ? | 0, 0, 0, 0, 0 | ? | censored | 0.064, -0.018, -0.065, 0.104, -0.034 |
| primary / cached / 1 | 4, 0, 5, 0, 2 | 0, 3, 7, 0, 5 | 3 | within noise | -0.233, 0.312, -0.103, 0.033, -0.102 |
| primary / cached / 8 | 0, 0, ?, 2, 4 | 2, 0, 0, 3, 3 | ? | censored | -0.146, -0.477, 0.022, -0.128, -0.016 |
| primary / pressure / 1 | 2, 7, 0, 0, 0 | 0, 2, 0, 0, 0 | ? | censored | -0.216, -0.337, -0.416, -0.530, -0.449 |
| primary / pressure / 8 | 0, ?, 0, 0, 0 | 0, ?, 4, 0, ? | ? | censored | -0.217, -0.316, -0.447, -0.232, -0.303 |
| confirm / pressure / 8 | 2, ?, 0, 1, ? | 0, 5, 0, 0, 0 | ? | censored | -0.274, -0.277, -0.058, -0.294, -0.341 |
| ram / pressure / 8 | ?, 4, 0, ?, 3 | ?, 9, 0, 0, 7 | ? | censored | 0.112, 0.247, -0.048, -0.243, 0.149 |
| buffers / pressure / 8 | 0, 0, 5, 2, 5 | 0, 0, 0, 0, 0 | ? | censored | 0.105, 0.131, -0.056, 0.039, -0.073 |
| serial_io / pressure / 8 | 5, 0, 7, 0, 0 | 0, 0, 4, 1, 0 | ? | censored | -0.188, -0.122, -0.170, -0.257, -0.182 |
| light / pressure / 8 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 2 | ? | censored | 0.117, -0.029, 0.003, 0.060, 0.047 |
| continuous / pressure / 8 | 0, 0, 0, ?, 5 | 2, 0, 5, 6, ? | ? | censored | -3.067, -3.100, -3.140, -3.081, -3.202 |

| Panel | Variant | n | Scan ms | History reads | Hot reads | Linux MiB | File refaults | Stall ms | CPU s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| primary / resident / 1 | stock | 5 | 33.86 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 5.38 |
| primary / resident / 8 | stock | 5 | 34.15 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 6.07 |
| primary / cached / 1 | stock | 5 | 59.64 | 36796.00 | 0.00 | 0.00 | 0.00 | 0.00 | 5.60 |
| primary / cached / 8 | stock | 5 | 60.17 | 36802.00 | 0.00 | 0.00 | 0.00 | 0.00 | 6.15 |
| primary / pressure / 1 | stock | 5 | 201.47 | 593964.00 | 0.00 | 1545.92 | 395755.00 | 14.27 | 6.63 |
| primary / pressure / 8 | stock | 5 | 204.52 | 593970.00 | 0.00 | 2017.25 | 516416.00 | 19.95 | 7.18 |
| confirm / pressure / 8 | stock | 5 | 203.95 | 593970.00 | 0.00 | 2225.71 | 569781.00 | 18.87 | 7.22 |
| ram / pressure / 8 | ram | 5 | 160.11 | 593970.00 | 0.00 | 0.00 | 0.00 | 0.00 | 6.94 |
| ram / pressure / 8 | stock | 5 | 202.78 | 593970.00 | 0.00 | 1628.36 | 416861.00 | 15.83 | 7.18 |
| buffers / pressure / 8 | buffers | 5 | 200.54 | 528810.00 | 0.00 | 1820.66 | 466089.00 | 20.21 | 7.15 |
| buffers / pressure / 8 | stock | 5 | 204.25 | 593970.00 | 0.00 | 1738.13 | 444962.00 | 19.09 | 7.18 |
| serial_io / pressure / 8 | serial_io | 5 | 446.65 | 593786.00 | 1.00 | 2025.03 | 518408.00 | 3.15 | 7.17 |
| serial_io / pressure / 8 | stock | 5 | 205.13 | 593970.00 | 1.00 | 1635.22 | 418616.00 | 18.12 | 7.13 |
| light / pressure / 8 | light | 5 | 208.87 | 593934.00 | 0.00 | 1853.20 | 474404.00 | 29.15 | 6.28 |
| light / pressure / 8 | stock | 5 | 201.20 | 593970.00 | 0.00 | 1592.43 | 407661.00 | 15.66 | 7.25 |
| continuous / pressure / 8 | stock | 5 | 191.97 | 9348870.00 | 2355.00 | 32552.67 | 8331355.00 | 547.77 | 26.58 |
| scan / resident / 0 | stock | 1 | 33.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.18 |
| scan / cached / 0 | stock | 1 | 59.08 | 34342.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.38 |
| scan / pressure / 0 | stock | 1 | 204.67 | 591566.00 | 0.00 | 1572.54 | 402570.00 | 14.29 | 2.50 |
