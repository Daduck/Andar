# 0007 · Private pull transport and evidence boundary

**Status** · Implementation decision for the E3 pilot. Physical replication
[passed](../../experiments/physical-pilot.md) under [0004](0004-experiment-workers.md).

Use a dedicated coordinator root with the E1 SQLite journal and a separate
private HTTPS port. Bind only the explicitly selected loopback or RFC 1918
IPv4 address. Use a short-lived self-signed server certificate with an IP
SAN, pinned by a private invitation or [public fingerprint exchange](0010-physical-replication.md). Use system OpenSSL
for provisioning and Python TLS for transport. Exchange the single-use
invitation for an independent random worker credential. Store digests on
the coordinator. Revoke locally. Restrict files to the operating account.
No inbound port on workers, hosted services or automatic network changes.
Use this only among trusted operators on an isolated network. The Python
server is unsuitable for internet exposure.

A lease owns a whole bounded E1 definition. This keeps calibration,
noise and all comparisons on one machine. Use separate aliases for
independent repetitions. Workers allow exact local definitions, verify
their own clean build and run only built-in actions. Pin the source, lock,
evaluator and input bytes across hosts and the executable per enrollment.
A worker can decline work at any time. It cannot change a reference or
request execution on peers. No source, installation steps or shell text
travel with a lease.

Reserve the complete definition before dispatch. Debit lost leases at the
full reservation and retain a physical group fence until the local deadline
even after lease loss. A different group can retry earlier. Account retained
disk conservatively across retries. A result becomes visible only after
the coordinator reconstructs the schedule, bindings and scores from evidence
in one transaction. Recompute deterministic simulation locally. File timings
depend on trusted machines, checks of counters and independent replication.
There is no remote attestation. Keep the original artifacts at each worker.

A shared writeable directory complicates locking and disconnect recovery.
An external message queue adds deployment, credentials and backup costs.
SSH tunnels are possible operationally but still require application-level
enrollment and lease semantics. This design trades throughput and detailed
live telemetry for a small review surface. One writer and a private
append-only history are sufficient for this pilot. Stop the service and
retain the journals to roll back. E1 has no transport dependency.
