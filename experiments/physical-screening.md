# 4e | serial replay and platform accounting

[Protocol](physical-study.md) · [Run instructions](physical-run.md)

Two native locked builds at `34944307ec42ea177b253db3df2c9825e1ddf8a7`
repeated all 330 predictions twice. The ARM64 operator supplied the
result digests and resource probe output. Repeated output bytes were
identical locally. The logical digest matched across machines. The two
raw digests differed. Adding 16 bytes to only the charged and overhead
fields of each cached Windows row reproduced the complete macOS digest.
The 66 uncached rows were unchanged. No outcome, requested capacity,
effective slot count or admission counter was removed from the logical
comparison. These are canonical JSON digests produced by lab.physical.

| Digest | SHA-256 |
|---|---|
| Windows raw | `f6137cb4825cdecf4a641bad7fe91635cd7433c39689429c13cf7e2f2b7b22a1` |
| macOS raw | `702aae1ed7fa1d680b4b7e91e42c92666d6385937c9fd5fe12b1085ea6c24b4a` |
| Logical | `2d90bb3e6d586c7b1df01d9d6e2f4446918862199255905a69b63089b3c11ba6` |

## Native resource probes

| Nested size in bytes | Windows x86-64 | macOS ARM64 |
|---|---:|---:|
| Reader | 464 | 480 |
| Snapshot | 24 | 24 |
| Pool | 440 | 456 |
| Locked state | 432 | 440 |
| State | 424 | 424 |
| Condition variable | 4 | 16 |
| Cache | 408 | 408 |
| Flight | 8,224 | 8,224 |
| Charge per slot | 8,241 | 8,241 |

The difference is in the pool. Mutex-protected state adds eight bytes
and the condition variable adds twelve. Alignment leaves four fewer
bytes of padding in the containing pool. Nested sizes must not be added
again. These are observations for this toolchain and these builds.

The native high-water mark went from 6,037,504 to 39,706,624 bytes
on the desktop and from 1,916,928 to 35,487,744 bytes on the laptop.
Both retained the peak after release and reported increasing CPU time.
A separate live child sample exceeded 32 MiB on both. The probes cover
resource accounting. They do not measure storage device traffic.

## Why the relative result changes

At 32 MiB the candidate's total misses **rose** from 19,077 to 20,226
between 2,112 and 2,176 pages. LRU B misses rose from 2,112 to 28,833.
CLOCK B misses went from 16,772 to 17,338. LRU still wins the control
at 2,160 pages by total misses. CLOCK wins at 2,176. The large relative
improvement comes from the control losing reuse. There is no comparable
jump in the candidate's absolute efficiency. At 24 MiB the candidate
loses B hits progressively across that interval. At 16 MiB almost all
of B already misses on repeat.

Repeat at 32 MiB illustrates the trade. Q2 missed on all 32,768 B
requests. The candidate recovered 28,831 B hits and incurred 4,125
more A misses. LRU retained more B hits than the candidate but lost
more on A. Mixed at 32 MiB saves 19.74% against LRU and costs 213
more A misses than Q2. A alone regresses against LRU at the same cap.

## Complete development grid

Each pair of counts is A / B misses after warmup. Uncached reads are
100,000 / 32,768 except for alone and uniform at 100,000 / 0. Simulated
source traffic equals total misses times 8,192 bytes. S denotes
second-4096-8. Percentages use the lower serial miss total of LRU
and CLOCK per row. Positive means fewer misses. Ranges refer to B.
The relative schedules use the effective LRU capacity at each cap.

### 16 MiB

LRU slots 2,019. Candidate slots 2,011.

| Input | Pages | LRU | CLOCK | Q2 | S | Change |
|---|---:|---:|---:|---:|---:|---:|
| alone | — | 27,478 / 0 | 30,236 / 0 | 18,281 / 0 | 17,405 / 0 | +36.66% |
| mixed | — | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 24,377 / 32,768 | +24.72% |
| shift-after | — | 43,622 / 32,768 | 46,035 / 32,768 | 26,325 / 32,768 | 26,806 / 32,768 | +22.01% |
| shift-during | — | 43,413 / 32,768 | 45,846 / 32,768 | 32,501 / 32,768 | 26,430 / 32,768 | +22.29% |
| uniform | — | 93,989 / 0 | 93,980 / 0 | 93,875 / 0 | 93,944 / 0 | +0.04% |
| below | 1514 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 37,391 / 23,407 | +19.90% |
| at | 2019 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,962 / 32,266 | +11.43% |
| range-2047 | 2047 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,836 / 32,295 | +11.56% |
| alternate | 2048 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 26,831 / 32,768 | +21.48% |
| overlap | 2048 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,569 / 31,622 | +12.80% |
| partial | 2048 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,974 / 32,291 | +11.38% |
| repeat | 2048 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,929 / 32,397 | +11.30% |
| range-2049 | 2049 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,863 / 32,310 | +11.51% |
| range-2064 | 2064 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,917 / 32,415 | +11.30% |
| range-2080 | 2080 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,956 / 32,355 | +11.32% |
| range-2096 | 2096 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,856 / 32,394 | +11.40% |
| range-2112 | 2112 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,805 / 32,446 | +11.40% |
| range-2128 | 2128 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,906 / 32,457 | +11.25% |
| range-2144 | 2144 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,759 / 32,508 | +11.38% |
| range-2160 | 2160 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,902 / 32,499 | +11.20% |
| range-2176 | 2176 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,807 / 32,546 | +11.27% |
| above | 2523 | 43,138 / 32,768 | 45,626 / 32,768 | 19,702 / 32,768 | 34,360 / 32,747 | +11.59% |

### 24 MiB

LRU slots 3,037. Candidate slots 3,029.

| Input | Pages | LRU | CLOCK | Q2 | S | Change |
|---|---:|---:|---:|---:|---:|---:|
| alone | — | 10,812 / 0 | 13,033 / 0 | 9,790 / 0 | 9,819 / 0 | +9.18% |
| mixed | — | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 10,817 / 32,768 | +27.36% |
| shift-after | — | 28,231 / 32,768 | 31,252 / 32,768 | 14,888 / 32,768 | 14,559 / 32,768 | +22.41% |
| shift-during | — | 27,761 / 32,768 | 30,774 / 32,768 | 20,937 / 32,768 | 14,939 / 32,768 | +21.18% |
| uniform | — | 90,863 / 0 | 90,843 / 0 | 90,839 / 0 | 90,739 / 0 | +0.11% |
| range-2047 | 2047 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,484 / 12,683 | +33.05% |
| alternate | 2048 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 14,691 / 30,771 | +24.23% |
| overlap | 2048 | 26,067 / 24,576 | 28,356 / 24,576 | 9,910 / 32,768 | 21,912 / 26,344 | +4.71% |
| partial | 2048 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,393 / 12,746 | +33.10% |
| repeat | 2048 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,509 / 12,619 | +33.12% |
| range-2049 | 2049 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,453 / 12,746 | +33.00% |
| range-2064 | 2064 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,331 / 13,351 | +32.19% |
| range-2080 | 2080 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,189 / 13,737 | +31.79% |
| range-2096 | 2096 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 27,100 / 14,391 | +30.85% |
| range-2112 | 2112 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 26,818 / 14,941 | +30.40% |
| range-2128 | 2128 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 26,786 / 15,344 | +29.78% |
| range-2144 | 2144 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 26,682 / 15,869 | +29.08% |
| range-2160 | 2160 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 26,531 / 16,324 | +28.57% |
| range-2176 | 2176 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 26,335 / 16,779 | +28.14% |
| below | 2277 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 25,732 / 19,495 | +24.62% |
| at | 3037 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 21,946 / 30,352 | +12.83% |
| above | 3796 | 27,230 / 32,768 | 30,363 / 32,768 | 9,910 / 32,768 | 20,915 / 32,355 | +11.21% |

### 32 MiB

LRU slots 4,055. Candidate slots 4,047.

| Input | Pages | LRU | CLOCK | Q2 | S | Change |
|---|---:|---:|---:|---:|---:|---:|
| alone | — | 9,419 / 0 | 10,460 / 0 | 9,410 / 0 | 9,692 / 0 | -2.90% |
| mixed | — | 20,441 / 32,768 | 24,079 / 32,768 | 9,726 / 32,768 | 9,939 / 32,768 | +19.74% |
| shift-after | — | 21,820 / 32,768 | 25,295 / 32,768 | 12,412 / 32,768 | 13,686 / 32,768 | +14.90% |
| shift-during | — | 21,292 / 32,768 | 24,713 / 32,768 | 16,378 / 32,768 | 14,326 / 32,768 | +12.89% |
| uniform | — | 87,845 / 0 | 87,821 / 0 | 87,722 / 0 | 87,672 / 0 | +0.17% |
| range-2047 | 2047 | 18,865 / 2,047 | 20,560 / 12,282 | 9,726 / 32,768 | 13,837 / 3,935 | +15.02% |
| alternate | 2048 | 20,441 / 32,768 | 24,079 / 32,768 | 9,726 / 32,768 | 13,684 / 23,812 | +29.53% |
| overlap | 2048 | 18,901 / 24,576 | 21,387 / 24,576 | 9,780 / 17,408 | 15,646 / 15,690 | +27.93% |
| partial | 2048 | 18,877 / 2,048 | 20,557 / 12,288 | 9,726 / 32,768 | 13,936 / 3,939 | +14.58% |
| repeat | 2048 | 18,877 / 2,048 | 20,563 / 12,288 | 9,726 / 32,768 | 13,851 / 3,937 | +14.99% |
| range-2049 | 2049 | 18,894 / 2,049 | 20,556 / 12,278 | 9,726 / 32,768 | 13,981 / 3,940 | +14.43% |
| range-2064 | 2064 | 19,126 / 2,064 | 20,465 / 12,128 | 9,726 / 32,768 | 14,115 / 3,960 | +14.70% |
| range-2080 | 2080 | 19,344 / 2,080 | 20,788 / 13,699 | 9,726 / 32,768 | 14,412 / 4,000 | +14.06% |
| range-2096 | 2096 | 19,557 / 2,096 | 20,768 / 13,902 | 9,726 / 32,768 | 14,678 / 4,028 | +13.61% |
| range-2112 | 2112 | 19,793 / 2,112 | 21,547 / 16,772 | 9,726 / 32,768 | 15,020 / 4,057 | +12.91% |
| range-2128 | 2128 | 20,013 / 2,310 | 21,575 / 16,944 | 9,726 / 32,768 | 15,240 / 4,092 | +13.40% |
| range-2144 | 2144 | 20,201 / 6,173 | 21,611 / 17,084 | 9,726 / 32,768 | 15,516 / 4,132 | +25.50% |
| range-2160 | 2160 | 20,366 / 17,195 | 21,593 / 17,215 | 9,726 / 32,768 | 15,817 / 4,159 | +46.82% |
| range-2176 | 2176 | 20,432 / 28,833 | 21,581 / 17,338 | 9,726 / 32,768 | 16,031 / 4,195 | +48.03% |
| below | 3041 | 20,441 / 32,768 | 24,079 / 32,768 | 9,726 / 32,768 | 19,375 / 16,502 | +32.57% |
| at | 4055 | 20,441 / 32,768 | 24,079 / 32,768 | 9,726 / 32,768 | 16,178 / 27,660 | +17.61% |
| above | 5068 | 20,441 / 32,768 | 24,079 / 32,768 | 9,726 / 32,768 | 13,545 / 29,979 | +18.20% |
