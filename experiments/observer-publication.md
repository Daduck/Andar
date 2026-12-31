# Publication changes on a disposable heap

This is an offline prerequisite for [7d](forwarding.md), independent
of the [forwarding decision](observer-forward.md). Never open an
active database directory. Use the pinned local PostgreSQL 19.0
control with no network, two CPUs, 512 MiB, 120 seconds, at most
1 MiB of journal and no timing. No PostgreSQL shadow hooks.

Hypothesis: neither a stable page address nor the return of a
previous SQL result proves that a pending response is still valid.
Use a one-page heap with 100 rows, integer keys 1 through 100 and
values seven times the key. Run a single writer. Close the cluster
after each step before exporting its main fork, with a manifest
of the physical path, size, row count and sum.

1. Publish the initial heap.
2. Increment the first value, then restore it in a separate step.
   Require the same address, different bytes and the expected SQL
   sum at each step.
3. Rewrite with VACUUM FULL. Require a changed file and unchanged sum.
4. Truncate. Require zero rows and zero bytes. Refill with the
   original logical rows. Require reuse of block zero of the new file.
5. Replay publication changes offline. Mark the old publication
   invalid at each boundary, including the empty heap. Republish
   the original export last. Present a pending reply for that very
   export across the entire cycle.

Check the complete SQL sequence and the hash of each closed export.
Require every current one-page response to match, every pending old
response to be rejected, no reads of the empty export and successful
rejection of the old response even after the original bytes return.
Keep outcomes separate from live coverage. The publication sequence
is known to the single writer and simulated on replay. This cannot
detect an unannounced concurrent writer.
