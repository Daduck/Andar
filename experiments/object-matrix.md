# 5b | Paired matrix

[Interpretation](object-results.md) · [Frozen protocol](object-study.md)

Each row compares a strategy with its own 8 KiB point report. Positive
percentages favor the strategy. Five cost changes follow seed order
51001–51005. Brackets give inclusive quartiles. Worst p99 and rate
select a database separately in each pair before taking the median.
Service is for lookups. A small or missing baseline can make a relative
loss extreme or undefined. Zero is distinct from an unavailable value.
The last column counts pairs with both traces complete. Incomplete pairs
are diagnostic only. Every row lacks full coverage. The service and cost
gates apply to individual pairs as specified in the protocol.

The default is db100-d16. Other profiles replace the named factor.
Range, bypass and prefer use 128 KiB. Numeric suffixes specify KiB.
See the [reader](../docs/progress-website.md#research-dashboard) for
both references, per-seed effects, absolute measures, recovery and bills.

| Profile | Strategy | Five cost changes (%) | Cost median [Q1, Q3] | Bytes | Worst p99 | Worst rate | Both complete | Exclusions |
|---|---|---|---|---:|---:|---:|---:|---|
| cache_mib-0 | range | -0.85, -0.86, -0.86, -0.87, -0.87 | -0.86 [-0.87, -0.86] | -13.79 | +89.52 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| cache_mib-0 | bypass | -0.85, -0.86, -0.86, -0.87, -0.87 | -0.86 [-0.87, -0.86] | -13.79 | +89.52 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| cache_mib-0 | prefer | -0.93, -0.93, -0.94, -0.93, -0.93 | -0.93 [-0.93, -0.93] | -13.86 | +89.76 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| cache_mib-32 | range | +32.75, +32.26, +32.63, +32.33, +32.56 | +32.56 [+32.33, +32.63] | -0.13 | +93.77 | +0.00 | 5/5 | unresolved, extra bytes |
| cache_mib-32 | bypass | +43.90, +43.14, +43.53, +43.85, +43.66 | +43.66 [+43.53, +43.85] | +11.02 | +94.11 | +0.00 | 5/5 | unresolved |
| cache_mib-32 | prefer | +43.90, +43.14, +43.53, +43.85, +43.66 | +43.66 [+43.53, +43.85] | +11.02 | +94.11 | +0.00 | 5/5 | unresolved |
| cache_mib-8 | range | +18.67, +18.16, +18.49, +18.70, +18.32 | +18.49 [+18.32, +18.67] | -3.31 | +98.45 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| cache_mib-8 | bypass | +24.65, +24.13, +24.47, +24.83, +24.60 | +24.60 [+24.47, +24.65] | +2.73 | +98.48 | +0.00 | 5/5 | unresolved |
| cache_mib-8 | prefer | +24.65, +24.13, +24.47, +24.83, +24.60 | +24.60 [+24.47, +24.65] | +2.73 | +98.48 | +0.00 | 5/5 | unresolved |
| db10-d1 | range | +40.52, +39.72, +40.25, +40.04, +40.13 | +40.13 [+40.04, +40.25] | +0.00 | +58.71 | +0.00 | 5/5 | report limit, unresolved |
| db10-d1 | bypass | +40.52, +39.72, +40.25, +40.04, +40.13 | +40.13 [+40.04, +40.25] | +0.00 | +58.71 | +0.00 | 5/5 | report limit, unresolved |
| db10-d1 | prefer | +40.52, +39.72, +40.25, +40.04, +40.13 | +40.13 [+40.04, +40.25] | +0.00 | +58.15 | -6.81 | 5/5 | report limit, unresolved, service loss |
| db10-d16 | range | +34.28, +33.49, +33.91, +33.70, +33.78 | +33.78 [+33.70, +33.91] | -0.55 | +95.56 | +0.00 | 5/5 | unresolved, extra bytes |
| db10-d16 | bypass | +43.72, +42.72, +43.33, +43.03, +43.27 | +43.27 [+43.03, +43.33] | +8.85 | +95.89 | +0.00 | 5/5 | unresolved |
| db10-d16 | prefer | +43.72, +42.72, +43.33, +43.03, +43.27 | +43.27 [+43.03, +43.33] | +8.85 | +95.89 | +0.00 | 5/5 | unresolved |
| db100-d1 | range | +37.44, +36.76, +37.22, +37.03, +37.12 | +37.12 [+37.03, +37.22] | +0.00 | +52.51 | +0.00 | 5/5 | report limit, unresolved |
| db100-d1 | bypass | +37.44, +36.76, +37.22, +37.03, +37.12 | +37.12 [+37.03, +37.22] | +0.00 | +52.51 | +0.00 | 5/5 | report limit, unresolved |
| db100-d1 | prefer | +37.44, +36.76, +37.22, +37.03, +37.12 | +37.12 [+37.03, +37.22] | +0.00 | +51.97 | -100.00 | 5/5 | report limit, unresolved, service loss |
| db100-d16 | range | +26.93, +26.51, +26.83, +26.67, +26.79 | +26.79 [+26.67, +26.83] | -1.18 | +97.67 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| db100-d16 | bypass | +36.75, +36.37, +36.80, +36.38, +36.61 | +36.61 [+36.38, +36.75] | +8.67 | +97.77 | +0.00 | 5/5 | unresolved |
| db100-d16 | prefer | +36.75, +36.37, +36.80, +36.38, +36.61 | +36.61 [+36.38, +36.75] | +8.67 | +97.77 | +0.00 | 5/5 | unresolved |
| db100-d16 | range-32 | +21.36, +21.03, +21.25, +21.15, +21.24 | +21.24 [+21.15, +21.25] | -1.13 | +95.39 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| db100-d16 | range-512 | +28.34, +27.89, +28.22, +28.06, +28.18 | +28.18 [+28.06, +28.22] | -1.18 | +97.67 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| db100-d16 | range-1024 | +28.58, +28.12, +28.44, +28.29, +28.40 | +28.40 [+28.29, +28.44] | -1.18 | +97.67 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| db1000-d1 | range | +29.79, +29.36, +29.61, +29.45, +29.55 | +29.55 [+29.45, +29.61] | +0.00 | +44.63 | +0.00 | 5/5 | report limit, unresolved |
| db1000-d1 | bypass | +29.79, +29.36, +29.61, +29.45, +29.55 | +29.55 [+29.45, +29.61] | +0.00 | +44.63 | +0.00 | 5/5 | report limit, unresolved |
| db1000-d1 | prefer | +29.79, +29.36, +29.61, +29.45, +29.55 | +29.55 [+29.45, +29.61] | +0.00 | +44.17 | -100.00 | 5/5 | report limit, unresolved, service loss |
| db1000-d16 | range | +23.37, +23.11, +23.35, +23.23, +23.19 | +23.23 [+23.19, +23.35] | -0.94 | +98.04 | +0.00 | 5/5 | unresolved, extra bytes |
| db1000-d16 | bypass | +28.78, +28.29, +28.59, +28.53, +28.49 | +28.53 [+28.49, +28.59] | +4.30 | +98.15 | +0.00 | 5/5 | unresolved |
| db1000-d16 | prefer | +28.78, +28.29, +28.59, +28.53, +28.49 | +28.53 [+28.49, +28.59] | +4.30 | +98.15 | +0.00 | 5/5 | unresolved |
| depth-4 | range | +26.00, +25.98, +26.13, +25.89, +25.63 | +25.98 [+25.89, +26.00] | -7.02 | +76.64 | -33.33 | 5/5 | report limit, unresolved, service loss, extra bytes |
| depth-4 | bypass | +30.69, +30.75, +30.78, +30.48, +30.43 | +30.69 [+30.48, +30.75] | -2.43 | +83.01 | +0.00 | 5/5 | report limit, unresolved, extra bytes |
| depth-4 | prefer | +30.70, +30.74, +30.82, +30.59, +30.45 | +30.70 [+30.59, +30.74] | -2.32 | +83.90 | +0.00 | 5/5 | report limit, unresolved, extra bytes |
| fault-1-r1 | range | +26.36, +26.05, +26.05, +26.13, +26.15 | +26.13 [+26.05, +26.15] | -2.04 | +98.52 | +0.00 | 1/5 | incomplete, report limit, unresolved, extra bytes |
| fault-1-r1 | bypass | +36.21, +35.94, +36.13, +35.88, +36.02 | +36.02 [+35.94, +36.13] | +7.85 | +98.75 | +0.00 | 1/5 | incomplete, report limit, unresolved |
| fault-1-r1 | prefer | +36.21, +35.94, +36.13, +35.88, +36.02 | +36.02 [+35.94, +36.13] | +7.85 | +98.75 | +0.00 | 1/5 | incomplete, report limit, unresolved |
| fault-5-r0 | range | +24.30, +23.85, +23.77, +24.46, +23.83 | +23.85 [+23.83, +24.30] | -5.48 | +97.38 | +0.00 | 0/5 | incomplete, report limit, unresolved, service loss, extra bytes |
| fault-5-r0 | bypass | +33.97, +34.04, +33.90, +34.20, +33.92 | +33.97 [+33.92, +34.04] | +4.62 | +99.54 | +0.00 | 0/5 | incomplete, report limit, unresolved |
| fault-5-r0 | prefer | +33.97, +34.04, +33.90, +34.20, +33.92 | +33.97 [+33.92, +34.04] | +4.62 | +99.56 | +0.00 | 0/5 | incomplete, report limit, unresolved |
| fault-5-r1 | range | +24.07, +24.12, +23.32, +24.21, +23.42 | +24.07 [+23.42, +24.12] | -5.58 | +92.85 | +0.00 | 0/5 | incomplete, report limit, unresolved, extra bytes |
| fault-5-r1 | bypass | +33.87, +34.26, +33.49, +34.19, +33.58 | +33.87 [+33.58, +34.19] | +4.59 | +99.46 | +0.00 | 0/5 | incomplete, report limit, unresolved |
| fault-5-r1 | prefer | +33.87, +34.26, +33.49, +34.19, +33.58 | +33.87 [+33.58, +34.19] | +4.59 | +99.53 | +0.00 | 0/5 | incomplete, report limit, unresolved |
| fault-5-r2 | range | +24.01, +24.16, +23.32, +24.15, +23.33 | +24.01 [+23.33, +24.15] | -5.62 | +93.00 | +0.00 | 1/5 | incomplete, report limit, unresolved, extra bytes |
| fault-5-r2 | bypass | +33.79, +34.27, +33.48, +34.15, +33.48 | +33.79 [+33.48, +34.15] | +4.54 | +99.46 | +0.00 | 1/5 | incomplete, report limit, unresolved |
| fault-5-r2 | prefer | +33.79, +34.27, +33.48, +34.15, +33.48 | +33.79 [+33.48, +34.15] | +4.54 | +99.53 | +0.00 | 1/5 | incomplete, report limit, unresolved |
| mib_s-16 | range | +26.98, +26.48, +26.77, +26.68, +26.78 | +26.77 [+26.68, +26.78] | -1.22 | +95.00 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| mib_s-16 | bypass | +36.70, +36.29, +36.73, +36.34, +36.56 | +36.56 [+36.34, +36.70] | +8.57 | +95.07 | +0.00 | 5/5 | unresolved |
| mib_s-16 | prefer | +36.70, +36.29, +36.73, +36.34, +36.56 | +36.56 [+36.34, +36.70] | +8.57 | +95.07 | +0.00 | 5/5 | unresolved |
| mib_s-256 | range | +26.94, +26.51, +26.84, +26.65, +26.76 | +26.76 [+26.65, +26.84] | -1.18 | +98.16 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| mib_s-256 | bypass | +36.77, +36.38, +36.81, +36.38, +36.61 | +36.61 [+36.38, +36.77] | +8.67 | +98.20 | +0.00 | 5/5 | unresolved |
| mib_s-256 | prefer | +36.77, +36.38, +36.81, +36.38, +36.61 | +36.61 [+36.38, +36.77] | +8.67 | +98.20 | +0.00 | 5/5 | unresolved |
| ms-10 | range | +27.72, +27.26, +27.63, +27.45, +27.56 | +27.56 [+27.45, +27.63] | -0.09 | +74.89 | +0.00 | 5/5 | unresolved, extra bytes |
| ms-10 | bypass | +37.45, +37.04, +37.50, +37.07, +37.30 | +37.30 [+37.07, +37.45] | +9.67 | +76.98 | +0.00 | 5/5 | unresolved |
| ms-10 | prefer | +37.45, +37.04, +37.50, +37.07, +37.30 | +37.30 [+37.07, +37.45] | +9.67 | +76.98 | +0.00 | 5/5 | unresolved |
| ms-100 | range | +25.91, +25.89, +26.07, +25.79, +25.53 | +25.89 [+25.79, +25.91] | -7.11 | +76.95 | -33.33 | 5/5 | report limit, unresolved, service loss, extra bytes |
| ms-100 | bypass | +30.54, +30.65, +30.63, +30.38, +30.34 | +30.54 [+30.38, +30.63] | -2.52 | +83.51 | +0.00 | 5/5 | report limit, unresolved, extra bytes |
| ms-100 | prefer | +30.51, +30.64, +30.65, +30.45, +30.35 | +30.51 [+30.45, +30.64] | -2.44 | +84.28 | +0.00 | 5/5 | report limit, unresolved, extra bytes |
| ms-5 | range | +27.77, +27.32, +27.64, +27.50, +27.57 | +27.57 [+27.50, +27.64] | -0.02 | +60.16 | +0.00 | 5/5 | unresolved, extra bytes |
| ms-5 | bypass | +37.49, +37.08, +37.52, +37.11, +37.32 | +37.32 [+37.11, +37.49] | +9.71 | +64.08 | +0.00 | 5/5 | unresolved |
| ms-5 | prefer | +37.49, +37.08, +37.52, +37.11, +37.32 | +37.32 [+37.11, +37.49] | +9.71 | +64.08 | +0.00 | 5/5 | unresolved |
| ms-50 | range | +22.84, +22.24, +22.38, +22.40, +22.45 | +22.40 [+22.38, +22.45] | -7.16 | +98.14 | +0.00 | 5/5 | report limit, unresolved, extra bytes |
| ms-50 | bypass | +33.07, +32.61, +32.88, +32.60, +32.74 | +32.74 [+32.61, +32.88] | +3.15 | +99.34 | +0.00 | 5/5 | report limit, unresolved |
| ms-50 | prefer | +33.07, +32.61, +32.88, +32.60, +32.74 | +32.74 [+32.61, +32.88] | +3.15 | +99.36 | +0.00 | 5/5 | report limit, unresolved |
| workload-repeat | range | +9.06, +8.82, +9.04, +8.92, +8.97 | +8.97 [+8.92, +9.04] | -0.23 | +0.00 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| workload-repeat | bypass | +16.59, +16.70, +16.89, +16.25, +16.56 | +16.59 [+16.56, +16.70] | -20.20 | +0.00 | +0.00 | 5/5 | unresolved, service loss, extra bytes, cost target |
| workload-repeat | prefer | +16.59, +16.70, +16.89, +16.25, +16.56 | +16.59 [+16.56, +16.70] | -20.20 | +0.00 | +0.00 | 5/5 | unresolved, service loss, extra bytes, cost target |
| workload-shift | range | +25.90, +25.47, +25.79, +25.69, +25.89 | +25.79 [+25.69, +25.89] | -1.36 | +97.24 | +0.00 | 5/5 | unresolved, service loss, extra bytes |
| workload-shift | bypass | +32.56, +32.07, +32.44, +32.28, +32.45 | +32.44 [+32.28, +32.45] | +5.28 | +97.24 | +0.00 | 5/5 | unresolved |
| workload-shift | prefer | +32.56, +32.07, +32.44, +32.28, +32.45 | +32.44 [+32.28, +32.45] | +5.28 | +97.24 | +0.00 | 5/5 | unresolved |
| workload-sparse | range | -2.82, -2.81, -2.83, -2.83, -2.75 | -2.82 [-2.83, -2.81] | -226.22 | +90.34 | +0.00 | 5/5 | unresolved, service loss, extra bytes, cost target |
| workload-sparse | bypass | +6.78, +6.97, +7.05, +6.72, +6.85 | +6.85 [+6.78, +6.97] | -216.62 | +90.75 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| workload-sparse | prefer | +6.76, +6.93, +7.03, +6.71, +6.88 | +6.88 [+6.76, +6.93] | -216.58 | +97.27 | +0.00 | 5/5 | unresolved, extra bytes, cost target |
| workload-sparse | range-32 | -7.17, -6.99, -7.04, -7.09, -7.14 | -7.09 [-7.14, -7.04] | -96.52 | -6.14 | -14.29 | 5/5 | unresolved, service loss, extra bytes, cost target |
| workload-sparse | range-512 | +8.44, +8.27, +8.35, +8.33, +8.40 | +8.35 [+8.33, +8.40] | -226.24 | +90.51 | +0.00 | 5/5 | unresolved, service loss, extra bytes, cost target |
| workload-sparse | range-1024 | +10.33, +10.11, +10.25, +10.20, +10.25 | +10.25 [+10.20, +10.25] | -226.25 | +90.51 | +0.00 | 5/5 | unresolved, service loss, extra bytes, cost target |
| workload-uniform | range | +5.35, +5.40, +5.21, +5.50, +5.28 | +5.35 [+5.28, +5.40] | -5.06 | +50.87 | +16.01 | 5/5 | report limit, unresolved, extra bytes, cost target |
| workload-uniform | bypass | +5.90, +5.92, +5.72, +6.02, +5.79 | +5.90 [+5.79, +5.92] | -4.51 | +52.72 | +16.67 | 5/5 | report limit, unresolved, extra bytes, cost target |
| workload-uniform | prefer | +5.95, +5.95, +5.76, +6.02, +5.85 | +5.95 [+5.85, +5.95] | -4.47 | +53.56 | +16.67 | 5/5 | report limit, unresolved, extra bytes, cost target |
