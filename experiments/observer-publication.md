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

## Result

At `09cb57d` the six closed exports passed. The sum went from
35,350 to 35,351 and back. The restored page still differed from
the initial page at 38 byte positions in the same file. The rewrite
changed the physical file. Truncation assigned a third file. The
refill used block zero there and reproduced the original sum.

Both the controller and ARM64 verifier reproduced five current
matches and six rejections. These include the reply held until the
original publication returned. No request was made for the empty
heap. The replay uses the bytes of a complete earlier response and
a known later epoch. It does not time the reply against a writer.
The export SHA-256 was
`1f48df54381779cc40fe45861bd9db3fbbfbb6ea37a96f271b2d4d410394ca85`.
The LF-terminated report SHA-256 was
`4ab901bfc161c52486427b27d6acc93c682439f085a7cb38a2823c3eba2bcd2f`.

On a clean checkout build the locked release examples `frozen` and
`shadow`. Run `python -m lab.publication runs/publication --capture`
on the isolated Docker controller with a fresh root. Omit `--capture`
to replay the resulting `output` and `receipt.json` offline.
