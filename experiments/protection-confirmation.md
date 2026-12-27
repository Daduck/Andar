# 4f | local file effects

[Study results](sustained-results.md) · [Decision rules](protection-study.md)

Each cell shows a signed median percentage, inclusive first and third
quartiles, then the absolute A/A tolerance and outcome. Positive is better.
Each contrast uses five pairs. The noise band comes from five other
local pairs. Gates use full precision. A value rounded to zero may still
be nonzero. W denotes Windows and M denotes macOS. Each host has its own
control and independent timing. A local pass cannot qualify a policy.

## Mixed

| Policy | Host | Depth | Reference | File bytes | A rate | A p99 | Local gate |
|---|---|---:|---|---|---|---|---|
| pace-8 | W | 1 | LRU | +19.822 [+19.822, +19.822] ±0.000 improved | +26.030 [+25.876, +26.248] ±1.526 improved | +10.909 [+10.909, +12.048] ±3.049 improved | byte target missed |
| pace-8 | M | 1 | LRU | +19.822 [+19.822, +19.822] ±0.000 improved | +23.675 [+23.274, +28.365] ±0.844 improved | +10.858 [+9.671, +15.491] ±4.713 improved | byte target missed |
| pace-8 | W | 16 | LRU | +19.783 [+19.781, +19.792] ±0.005 improved | +31.307 [+30.305, +32.736] ±1.463 improved | +26.507 [+26.409, +27.955] ±1.924 improved | byte target missed |
| pace-8 | M | 16 | LRU | +19.805 [+19.797, +19.811] ±0.008 improved | +22.441 [+22.208, +22.572] ±0.279 improved | +10.926 [+10.238, +11.019] ±0.402 improved | byte target missed |
| shield-4 | W | 1 | LRU | +19.822 [+19.822, +19.822] ±0.000 improved | +26.140 [+26.132, +26.448] ±0.898 improved | +11.515 [+11.310, +12.281] ±2.994 improved | byte target missed |
| shield-4 | M | 1 | LRU | +19.822 [+19.822, +19.822] ±0.000 improved | +24.208 [+24.124, +24.375] ±0.149 improved | +8.989 [+7.339, +9.134] ±0.784 improved | byte target missed |
| shield-4 | W | 16 | LRU | +19.784 [+19.782, +19.792] ±0.008 improved | +30.594 [+27.428, +33.984] ±1.586 improved | +28.817 [+26.140, +28.964] ±1.559 improved | byte target missed |
| shield-4 | M | 16 | LRU | +19.816 [+19.814, +19.819] ±0.008 improved | +22.539 [+22.038, +23.316] ±0.838 improved | +10.358 [+10.167, +11.414] ±2.504 improved | byte target missed |
| weigh-3 | W | 1 | LRU | +20.022 [+20.022, +20.022] ±0.000 improved | +26.860 [+26.834, +29.094] ±0.551 improved | +13.450 [+10.714, +15.341] ±1.198 improved | mixed target met |
| weigh-3 | M | 1 | LRU | +20.022 [+20.022, +20.022] ±0.000 improved | +25.283 [+23.929, +25.445] ±0.397 improved | +12.276 [+4.187, +12.818] ±1.124 improved | mixed target met |
| weigh-3 | W | 16 | LRU | +19.962 [+19.961, +19.984] ±0.003 improved | +33.373 [+27.980, +33.899] ±2.170 improved | +28.993 [+24.717, +31.752] ±1.919 improved | byte target missed |
| weigh-3 | M | 16 | LRU | +20.047 [+20.028, +20.055] ±0.002 improved | +25.479 [+25.316, +26.253] ±0.667 improved | +12.288 [+11.642, +12.465] ±0.492 improved | mixed target met |

## Repeat against calibrated control

| Policy | Host | Depth | Reference | File bytes | A rate | A p99 | Local gate |
|---|---|---:|---|---|---|---|---|
| pace-8 | W | 1 | LRU | +15.068 [+15.068, +15.068] ±0.000 improved | +16.711 [+16.526, +17.277] ±1.642 improved | +7.429 [+5.882, +8.840] ±2.941 improved | control guardrails met |
| pace-8 | M | 1 | LRU | +15.068 [+15.068, +15.068] ±0.000 improved | +16.937 [+15.931, +17.131] ±1.328 improved | +3.372 [+2.532, +3.372] ±1.653 improved | control guardrails met |
| pace-8 | W | 16 | LRU | +14.943 [+14.933, +15.010] ±0.024 improved | +21.030 [+15.113, +23.316] ±4.758 improved | +14.584 [+10.487, +15.925] ±3.835 improved | control guardrails met |
| pace-8 | M | 16 | LRU | +15.449 [+15.441, +15.454] ±0.014 improved | +9.956 [+9.850, +10.634] ±1.200 improved | +7.191 [+5.340, +8.846] ±4.586 improved | control guardrails met |
| shield-4 | W | 1 | LRU | +15.438 [+15.438, +15.438] ±0.000 improved | +17.617 [+12.707, +18.340] ±2.512 improved | +6.250 [+1.163, +7.182] ±4.233 inconclusive | inconclusive |
| shield-4 | M | 1 | LRU | +15.438 [+15.438, +15.438] ±0.000 improved | +16.676 [+15.615, +16.863] ±0.190 improved | +2.511 [+1.261, +2.969] ±0.408 improved | control guardrails met |
| shield-4 | W | 16 | LRU | +15.579 [+15.531, +15.589] ±0.022 improved | +32.965 [+31.919, +36.328] ±2.584 improved | +16.259 [+13.780, +18.486] ±2.250 improved | control guardrails met |
| shield-4 | M | 16 | LRU | +15.584 [+15.530, +15.655] ±0.035 improved | +10.893 [+10.592, +11.027] ±0.474 improved | +7.100 [+6.962, +8.735] ±3.126 improved | control guardrails met |
| weigh-3 | W | 1 | LRU | +22.437 [+22.437, +22.437] ±0.000 improved | +27.507 [+26.538, +28.288] ±6.769 inconclusive | +10.215 [+10.112, +11.892] ±7.805 inconclusive | inconclusive |
| weigh-3 | M | 1 | LRU | +22.437 [+22.437, +22.437] ±0.000 improved | +26.346 [+25.791, +26.351] ±0.413 improved | +4.213 [+3.797, +4.213] ±0.000 improved | control guardrails met |
| weigh-3 | W | 16 | LRU | +23.368 [+23.329, +23.392] ±0.012 improved | +31.993 [+19.742, +34.713] ±3.524 improved | +14.944 [+13.062, +17.472] ±3.412 improved | control guardrails met |
| weigh-3 | M | 16 | LRU | +24.431 [+24.236, +24.538] ±0.022 improved | +12.697 [+12.218, +13.066] ±1.379 improved | +6.442 [+1.883, +6.530] ±3.253 inconclusive | inconclusive |

## Repeat against fixed LRU

| Policy | Host | Depth | Reference | File bytes | A rate | A p99 | Local gate |
|---|---|---:|---|---|---|---|---|
| pace-8 | W | 1 | LRU | +15.068 [+15.068, +15.068] ±0.000 improved | +18.865 [+17.982, +20.370] ±2.603 improved | +8.840 [+7.738, +8.876] ±4.118 improved | control guardrails met |
| pace-8 | M | 1 | LRU | +15.068 [+15.068, +15.068] ±0.000 improved | +16.910 [+16.689, +17.315] ±0.462 improved | +3.358 [+2.957, +3.772] ±0.413 improved | control guardrails met |
| pace-8 | W | 16 | LRU | +15.015 [+14.839, +15.016] ±0.030 improved | +24.218 [+10.729, +24.660] ±19.089 inconclusive | +13.493 [+6.738, +13.942] ±12.609 inconclusive | inconclusive |
| pace-8 | M | 16 | LRU | +15.536 [+15.507, +15.543] ±0.026 improved | +11.524 [+9.349, +11.751] ±1.442 improved | +4.935 [+4.749, +6.836] ±5.641 inconclusive | inconclusive |
| shield-4 | W | 1 | LRU | +15.438 [+15.438, +15.438] ±0.000 improved | +18.320 [+17.190, +20.795] ±1.347 improved | +8.287 [+7.865, +12.565] ±2.162 improved | control guardrails met |
| shield-4 | M | 1 | LRU | +15.438 [+15.438, +15.438] ±0.000 improved | +17.779 [+17.651, +17.921] ±0.240 improved | +3.372 [+3.372, +4.178] ±0.000 improved | control guardrails met |
| shield-4 | W | 16 | LRU | +15.489 [+15.458, +15.491] ±0.019 improved | +21.417 [+16.262, +23.468] ±3.818 improved | +11.139 [+8.489, +12.378] ±2.193 improved | control guardrails met |
| shield-4 | M | 16 | LRU | +15.553 [+15.530, +15.594] ±0.008 improved | +11.515 [+10.509, +11.948] ±0.809 improved | +7.558 [+6.669, +7.730] ±5.258 inconclusive | inconclusive |
| weigh-3 | W | 1 | LRU | +22.437 [+22.437, +22.437] ±0.000 improved | +28.203 [+26.340, +30.663] ±1.347 improved | +11.667 [+8.235, +12.139] ±2.424 improved | control guardrails met |
| weigh-3 | M | 1 | LRU | +22.437 [+22.437, +22.437] ±0.000 improved | +26.130 [+25.771, +26.151] ±0.199 improved | +3.797 [+3.797, +3.797] ±0.413 improved | control guardrails met |
| weigh-3 | W | 16 | LRU | +23.244 [+23.222, +23.460] ±0.007 improved | +37.394 [+24.882, +44.091] ±10.062 inconclusive | +18.305 [+14.843, +20.894] ±5.281 inconclusive | inconclusive |
| weigh-3 | M | 16 | LRU | +24.449 [+24.282, +24.567] ±0.016 improved | +13.626 [+13.102, +13.763] ±0.849 improved | +7.077 [+6.530, +9.466] ±2.555 improved | control guardrails met |

## Repeat against fixed Q2

| Policy | Host | Depth | Reference | File bytes | A rate | A p99 | Local gate |
|---|---|---:|---|---|---|---|---|
| pace-8 | W | 1 | Q2 | +58.231 [+58.231, +58.231] ±0.000 improved | +95.539 [+93.796, +99.181] ±1.016 improved | −1.863 [−3.750, −1.274] ±1.258 regressed | control guardrails met |
| pace-8 | M | 1 | Q2 | +58.231 [+58.231, +58.231] ±0.000 improved | +103.002 [+102.502, +103.293] ±0.610 improved | +2.957 [+2.542, +2.957] ±0.415 improved | control guardrails met |
| pace-8 | W | 16 | Q2 | +58.458 [+58.437, +58.477] ±0.003 improved | +84.500 [+79.585, +93.801] ±4.971 improved | −22.738 [−29.535, −20.657] ±7.394 inconclusive | A guardrail missed |
| pace-8 | M | 16 | Q2 | +58.551 [+58.530, +58.562] ±0.001 improved | +46.027 [+44.964, +46.816] ±2.078 improved | −21.021 [−22.114, −14.441] ±0.412 regressed | A guardrail missed |
| shield-4 | W | 1 | Q2 | +58.412 [+58.412, +58.412] ±0.000 improved | +98.050 [+95.514, +100.527] ±1.883 improved | −0.617 [−4.375, +0.000] ±1.863 inconclusive | inconclusive |
| shield-4 | M | 1 | Q2 | +58.412 [+58.412, +58.412] ±0.000 improved | +103.046 [+102.897, +103.941] ±0.398 improved | +2.947 [+2.944, +2.957] ±0.417 improved | control guardrails met |
| shield-4 | W | 16 | Q2 | +58.674 [+58.631, +58.679] ±0.001 improved | +72.353 [+62.416, +82.582] ±3.634 improved | −27.290 [−38.289, −22.148] ±2.884 regressed | A guardrail missed |
| shield-4 | M | 16 | Q2 | +58.557 [+58.544, +58.562] ±0.002 improved | +45.529 [+45.327, +52.827] ±0.775 improved | −15.828 [−19.744, −9.985] ±0.549 regressed | A guardrail missed |
| weigh-3 | W | 1 | Q2 | +61.854 [+61.854, +61.854] ±0.000 improved | +115.511 [+114.053, +116.950] ±2.036 improved | +1.274 [+0.610, +2.564] ±2.484 inconclusive | inconclusive |
| weigh-3 | M | 1 | Q2 | +61.854 [+61.854, +61.854] ±0.000 improved | +117.917 [+114.492, +118.615] ±0.177 improved | +3.372 [+2.532, +3.396] ±0.417 improved | control guardrails met |
| weigh-3 | W | 16 | Q2 | +62.575 [+62.562, +62.603] ±0.003 improved | +96.746 [+92.120, +102.105] ±7.136 inconclusive | −28.122 [−28.171, −22.268] ±5.230 inconclusive | A guardrail missed |
| weigh-3 | M | 16 | Q2 | +62.872 [+62.775, +62.874] ±0.001 improved | +48.053 [+48.050, +48.854] ±0.993 improved | −14.486 [−14.785, −14.454] ±1.863 regressed | A guardrail missed |

## A alone

| Policy | Host | Depth | Reference | File bytes | A rate | A p99 | Local gate |
|---|---|---:|---|---|---|---|---|
| pace-8 | W | 1 | LRU | −3.255 [−3.255, −3.255] ±0.000 regressed | +0.449 [−2.011, +0.573] ±9.692 inconclusive | +0.000 [+0.000, +2.857] ±10.983 inconclusive | inconclusive |
| pace-8 | M | 1 | LRU | −3.255 [−3.255, −3.255] ±0.000 regressed | +0.762 [+0.425, +0.770] ±1.405 unchanged | +3.372 [+3.372, +4.195] ±1.260 improved | control guardrails met |
| pace-8 | W | 16 | LRU | −3.301 [−3.312, −3.291] ±0.016 regressed | −3.946 [−9.875, −2.015] ±8.363 inconclusive | −1.783 [−6.448, −0.159] ±5.960 inconclusive | inconclusive |
| pace-8 | M | 16 | LRU | −3.346 [−3.359, −3.335] ±0.003 regressed | +3.543 [+2.293, +4.209] ±1.137 improved | +3.212 [+0.604, +4.030] ±1.838 inconclusive | inconclusive |
| shield-4 | W | 1 | LRU | −3.255 [−3.255, −3.255] ±0.000 regressed | +1.968 [−1.157, +4.045] ±1.863 inconclusive | +2.532 [+0.671, +6.369] ±2.041 inconclusive | inconclusive |
| shield-4 | M | 1 | LRU | −3.255 [−3.255, −3.255] ±0.000 regressed | +0.388 [−0.118, +0.396] ±0.600 unchanged | +2.908 [+2.896, +3.688] ±0.000 improved | control guardrails met |
| shield-4 | W | 16 | LRU | −3.339 [−3.380, −3.306] ±0.022 regressed | −0.689 [−3.925, +1.340] ±1.382 inconclusive | −0.189 [−1.074, +1.139] ±0.931 inconclusive | inconclusive |
| shield-4 | M | 16 | LRU | −3.305 [−3.375, −3.256] ±0.005 regressed | +4.191 [+2.391, +4.920] ±1.053 improved | +3.349 [+1.929, +4.907] ±3.992 inconclusive | inconclusive |
| weigh-3 | W | 1 | LRU | −3.255 [−3.255, −3.255] ±0.000 regressed | −3.621 [−5.652, −0.105] ±6.512 inconclusive | +0.478 [−5.607, +1.734] ±12.102 inconclusive | inconclusive |
| weigh-3 | M | 1 | LRU | −3.255 [−3.255, −3.255] ±0.000 regressed | +0.404 [+0.280, +0.542] ±0.543 unchanged | +3.797 [+3.797, +3.797] ±0.425 improved | control guardrails met |
| weigh-3 | W | 16 | LRU | −3.374 [−3.484, −3.372] ±0.008 regressed | −3.023 [−3.556, +0.710] ±4.194 unchanged | −1.653 [−1.791, +0.593] ±3.692 unchanged | control guardrails met |
| weigh-3 | M | 16 | LRU | −3.310 [−3.351, −3.300] ±0.005 regressed | +4.743 [+3.365, +5.132] ±0.842 improved | +1.859 [−1.574, +2.419] ±1.330 inconclusive | inconclusive |

## Primary common panel

Weigh-3 across primary workloads. Treat D4 as diagnostic.

| Workload | Host | Depth | Reference | File bytes | A rate | A p99 | Local gate |
|---|---|---:|---|---|---|---|---|
| alone | W | 1 | LRU | −2.822 [−2.822, −2.822] ±0.000 regressed | −1.704 [−3.281, −1.411] ±7.075 inconclusive | −2.069 [−2.083, +0.000] ±8.750 inconclusive | inconclusive |
| alone | M | 1 | LRU | −2.822 [−2.822, −2.822] ±0.000 regressed | −0.222 [−2.577, −0.211] ±5.541 inconclusive | +1.920 [−0.392, +2.308] ±3.561 unchanged | inconclusive |
| alone | W | 16 | LRU | −3.012 [−3.021, −2.965] ±0.008 regressed | −5.808 [−7.659, −2.272] ±2.658 inconclusive | −2.715 [−4.712, −0.463] ±2.459 inconclusive | A guardrail missed |
| alone | M | 16 | LRU | −3.010 [−3.026, −2.913] ±0.011 regressed | +5.337 [+3.771, +8.061] ±2.144 improved | +5.444 [+4.495, +17.324] ±5.983 inconclusive | inconclusive |
| alternate | W | 1 | LRU | +37.680 [+37.680, +37.680] ±0.000 improved | +56.146 [+55.990, +56.284] ±0.863 improved | +12.921 [+11.864, +14.130] ±0.559 improved | control guardrails met |
| alternate | M | 1 | LRU | +37.680 [+37.680, +37.680] ±0.000 improved | +52.352 [+51.500, +52.452] ±2.432 improved | +6.903 [+6.101, +8.541] ±1.667 improved | control guardrails met |
| alternate | W | 16 | LRU | +37.580 [+37.450, +37.596] ±0.002 improved | +52.789 [+51.243, +54.422] ±0.801 improved | +15.951 [+14.793, +16.821] ±1.641 improved | control guardrails met |
| alternate | M | 16 | LRU | +37.867 [+37.861, +37.916] ±0.004 improved | +31.517 [+29.391, +33.412] ±3.808 improved | +11.987 [+9.706, +13.099] ±4.401 improved | control guardrails met |
| mixed | W | 1 | LRU | +19.903 [+19.903, +19.903] ±0.000 improved | +27.926 [+26.109, +28.934] ±1.940 improved | +14.948 [+12.088, +15.426] ±3.604 improved | byte target missed |
| mixed | M | 1 | LRU | +19.903 [+19.903, +19.903] ±0.000 improved | +25.474 [+25.012, +27.528] ±1.018 improved | +12.189 [+11.475, +14.433] ±2.468 improved | byte target missed |
| mixed | W | 4 | LRU | +19.852 [+19.838, +19.860] ±0.003 improved | +33.665 [+32.889, +34.564] ±5.173 inconclusive | +24.067 [+20.941, +24.480] ±6.046 inconclusive | byte target missed |
| mixed | M | 4 | LRU | +19.843 [+19.839, +19.846] ±0.003 improved | +24.143 [+17.391, +28.226] ±3.775 improved | +5.857 [+2.974, +15.919] ±7.536 inconclusive | byte target missed |
| mixed | W | 16 | LRU | +19.733 [+19.731, +19.753] ±0.003 improved | +33.053 [+32.195, +34.877] ±2.590 improved | +24.622 [+23.649, +27.325] ±1.160 improved | byte target missed |
| mixed | M | 16 | LRU | +19.830 [+19.809, +19.832] ±0.012 improved | +23.912 [+23.826, +25.611] ±1.352 improved | +10.900 [+10.550, +12.327] ±0.863 improved | byte target missed |
| overlap | W | 1 | LRU | +34.754 [+34.754, +34.754] ±0.000 improved | +46.410 [+45.422, +46.655] ±1.466 improved | +4.430 [+4.375, +5.063] ±1.250 improved | control guardrails met |
| overlap | M | 1 | LRU | +34.754 [+34.754, +34.754] ±0.000 improved | +46.522 [+46.264, +47.075] ±0.389 improved | +3.750 [+3.262, +4.143] ±0.420 improved | control guardrails met |
| overlap | W | 16 | LRU | +33.951 [+33.946, +34.751] ±0.003 improved | +40.407 [+40.176, +44.338] ±2.541 improved | +2.962 [+2.637, +4.121] ±3.675 inconclusive | inconclusive |
| overlap | M | 16 | LRU | +33.266 [+33.132, +33.681] ±0.006 improved | +29.275 [+29.137, +29.860] ±1.421 improved | +2.281 [+1.254, +2.551] ±3.836 unchanged | control guardrails met |
| partial | W | 1 | LRU | +21.066 [+21.066, +21.066] ±0.000 improved | +25.961 [+24.941, +29.163] ±1.711 improved | +8.671 [+7.407, +8.929] ±3.086 improved | control guardrails met |
| partial | M | 1 | LRU | +21.066 [+21.066, +21.066] ±0.000 improved | +23.906 [+22.578, +23.938] ±0.492 improved | +3.775 [+3.766, +4.170] ±0.010 improved | control guardrails met |
| partial | W | 16 | LRU | +22.427 [+22.353, +22.442] ±0.015 improved | +32.129 [+25.422, +37.002] ±4.339 improved | +15.592 [+12.922, +19.821] ±2.227 improved | control guardrails met |
| partial | M | 16 | LRU | +23.307 [+23.305, +23.388] ±0.014 improved | +13.938 [+12.490, +14.402] ±1.098 improved | +6.081 [+3.678, +6.603] ±6.647 inconclusive | inconclusive |
| range-2049 | W | 1 | LRU | +21.333 [+21.333, +21.333] ±0.000 improved | +26.035 [+25.421, +28.474] ±2.875 improved | +7.051 [+6.494, +10.588] ±7.738 inconclusive | inconclusive |
| range-2049 | M | 1 | LRU | +21.333 [+21.333, +21.333] ±0.000 improved | +24.710 [+24.168, +24.991] ±0.260 improved | +4.170 [+3.765, +4.959] ±0.412 improved | control guardrails met |
| range-2049 | W | 16 | LRU | +22.288 [+22.241, +22.427] ±0.013 improved | +32.660 [+30.285, +36.436] ±3.214 improved | +18.002 [+16.889, +19.916] ±2.495 improved | control guardrails met |
| range-2049 | M | 16 | LRU | +23.397 [+23.221, +23.406] ±0.004 improved | +13.331 [+11.230, +14.762] ±1.451 improved | +7.745 [+6.522, +12.518] ±5.254 inconclusive | inconclusive |
| range-2112 | W | 1 | LRU | +18.738 [+18.738, +18.738] ±0.000 improved | +22.194 [+20.971, +24.431] ±0.556 improved | +9.948 [+8.187, +10.795] ±1.714 improved | control guardrails met |
| range-2112 | M | 1 | LRU | +18.738 [+18.738, +18.738] ±0.000 improved | +21.285 [+20.897, +22.011] ±0.605 improved | +4.160 [+3.750, +4.170] ±0.420 improved | control guardrails met |
| range-2112 | W | 16 | LRU | +20.321 [+20.208, +20.425] ±0.026 improved | +25.074 [+9.565, +31.193] ±2.603 improved | +13.978 [+2.794, +15.012] ±3.266 inconclusive | inconclusive |
| range-2112 | M | 16 | LRU | +20.806 [+20.767, +20.815] ±0.016 improved | +13.827 [+11.337, +13.905] ±0.695 improved | +6.388 [+5.107, +6.797] ±3.454 improved | control guardrails met |
| range-2176 | W | 1 | CLOCK | +50.697 [+50.697, +50.697] ±0.000 improved | +85.890 [+82.379, +86.380] ±3.263 improved | +10.714 [+8.140, +10.778] ±3.488 improved | control guardrails met |
| range-2176 | M | 1 | CLOCK | +50.697 [+50.697, +50.697] ±0.000 improved | +81.826 [+78.815, +82.133] ±0.976 improved | +3.765 [+2.910, +3.766] ±1.245 improved | control guardrails met |
| range-2176 | W | 16 | CLOCK | +52.202 [+52.123, +52.234] ±0.012 improved | +86.862 [+77.914, +89.097] ±2.607 improved | +14.698 [+12.208, +16.158] ±0.881 improved | control guardrails met |
| range-2176 | M | 16 | CLOCK | +52.104 [+52.046, +52.192] ±0.010 improved | +35.476 [+32.496, +35.859] ±1.374 improved | −6.737 [−6.788, −3.387] ±2.312 regressed | A guardrail missed |
| repeat | W | 1 | LRU | +21.273 [+21.273, +21.273] ±0.000 improved | +25.638 [+21.923, +27.536] ±1.250 improved | +6.410 [+5.806, +8.861] ±1.156 improved | control guardrails met |
| repeat | M | 1 | LRU | +21.273 [+21.273, +21.273] ±0.000 improved | +26.215 [+23.715, +27.646] ±1.114 improved | +17.271 [+11.304, +29.898] ±4.669 improved | control guardrails met |
| repeat | W | 16 | LRU | +22.533 [+22.435, +22.616] ±0.015 improved | +34.614 [+30.514, +34.999] ±3.134 improved | +17.918 [+17.483, +18.223] ±2.928 improved | control guardrails met |
| repeat | M | 16 | LRU | +23.455 [+23.400, +23.506] ±0.017 improved | +10.312 [+9.712, +11.659] ±2.605 improved | +5.832 [+3.243, +7.383] ±7.812 inconclusive | inconclusive |
| shift-after | W | 1 | LRU | +13.753 [+13.753, +13.753] ±0.000 improved | +18.026 [+17.951, +19.021] ±0.289 improved | +8.025 [+7.362, +8.642] ±0.617 improved | control guardrails met |
| shift-after | M | 1 | LRU | +13.753 [+13.753, +13.753] ±0.000 improved | +17.318 [+17.083, +17.786] ±0.364 improved | +3.797 [+3.797, +4.223] ±0.834 improved | control guardrails met |
| shift-after | W | 16 | LRU | +13.954 [+13.926, +14.000] ±0.006 improved | +21.019 [+16.068, +23.628] ±1.402 improved | +15.761 [+15.138, +17.976] ±0.718 improved | control guardrails met |
| shift-after | M | 16 | LRU | +14.157 [+14.157, +14.175] ±0.010 improved | +22.532 [+22.474, +23.044] ±1.716 improved | +13.747 [+13.516, +14.350] ±0.750 improved | control guardrails met |
| shift-during | W | 1 | LRU | +9.003 [+9.003, +9.003] ±0.000 improved | +12.472 [+11.924, +12.883] ±0.475 improved | +5.625 [+5.000, +6.250] ±0.621 improved | control guardrails met |
| shift-during | M | 1 | LRU | +9.003 [+9.003, +9.003] ±0.000 improved | +11.919 [+11.699, +11.988] ±0.511 improved | +4.187 [+3.775, +4.580] ±0.410 improved | control guardrails met |
| shift-during | W | 16 | LRU | +9.551 [+9.490, +9.600] ±0.005 improved | +14.279 [+13.377, +14.876] ±2.534 improved | +13.192 [+12.912, +13.344] ±0.709 improved | control guardrails met |
| shift-during | M | 16 | LRU | +9.664 [+9.617, +9.685] ±0.004 improved | +21.366 [+21.340, +21.517] ±0.727 improved | +12.738 [+12.384, +12.838] ±0.982 improved | control guardrails met |
| uniform | W | 1 | CLOCK | −0.170 [−0.170, −0.170] ±0.000 regressed | +3.281 [+2.887, +4.169] ±0.836 improved | +3.046 [+2.030, +3.627] ±2.525 inconclusive | inconclusive |
| uniform | M | 1 | CLOCK | −0.170 [−0.170, −0.170] ±0.000 regressed | +2.826 [+2.514, +3.217] ±2.620 inconclusive | +4.210 [+3.274, +4.243] ±1.634 improved | inconclusive |
| uniform | W | 16 | CLOCK | −0.220 [−0.268, −0.203] ±0.002 regressed | +3.132 [+2.412, +3.132] ±3.306 unchanged | +6.339 [+6.076, +6.664] ±1.779 improved | control guardrails met |
| uniform | M | 16 | CLOCK | −0.186 [−0.196, −0.182] ±0.004 regressed | +32.744 [+32.543, +33.119] ±0.873 improved | +24.629 [+24.573, +24.784] ±1.098 improved | control guardrails met |
