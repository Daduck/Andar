# 7b follow-up · Reuse below shared buffers

This is a post-study diagnostic using the four existing journals. The
first review found 710 execution reads and 1,066 shared hits over eight
measured scans per member. The observer failed timing qualification.
There is no SQL rerun or live adapter in this follow-up.

Hypothesis: after PostgreSQL filters out its own hits, the remaining
ordered heap completions have little reuse at 1 MiB. A 4 MiB cache
should retain the full 222-page heap. Compare the same Rust LRU to the
uncached list of completed heap pages, independently checked with a
Python LRU. Count hits and misses only. A hit is an opportunity to
avoid one request for a page in this replay. It says nothing about
device bytes, batched reads, elapsed time or service across databases.

Use every observed timed member (five per cell). Reset at each restart.
Use the nine scans in completion order including the first to warm the
cache. Exclude planning, the final answer check, prefetch and fault
trials. Require an initial permutation of all 222 heap pages with zero
hits. Check the full hit history twice and subtract the initial misses
from the totals. Report all five post-warmup counts at each capacity.
Do not collapse different traces into one cache. Reject a mismatch with
the recorded execution reads, original generation or byte oracle.
Limit to one offline process at a time, 15 minutes total and 128 MiB
scratch per cell. Do not select a default or authorize forwarding.
