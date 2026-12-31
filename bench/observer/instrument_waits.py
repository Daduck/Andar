"""Patch only a private, disposable PostgreSQL 19.0 build for single-stream IO diagnostics."""
import hashlib
from pathlib import Path
import sys

root = Path(sys.argv[1])/"src/backend"


def source(name, digest):
    raw = (root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(name)
    return raw.decode()


def replace(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(anchor)
    return text.replace(anchor, replacement)


stream = source("storage/aio/read_stream.c", "bd49a3041ab22aaf9c57f8ea6801ae53bb0267d7d5dfe1af70b9cd3cdd375f63")
worker = source("storage/aio/method_worker.c", "ef39f6d64a6e640ddc49c4aa988aee4b91cb81b13258486e2b8750bb11f1dce3")
buf = source("storage/buffer/bufmgr.c", "aa148706a59425aa3186d4df482f959d42f6f55d2cf75daaece70aa4694f06fb")
cv = source("storage/lmgr/condition_variable.c", "837d19e38fe6ae5fb41a474eabdd04d94434ea0f93bf73235253312cc6d995fa")
events = source("storage/ipc/waiteventset.c", "2e427ca29695749c2c13d6908e2e9ba7f1cd9d86cf0682cc5ead81d516ef741e")
explain = source("commands/explain.c", "8b115b1c194a4b54ae630209a741e293b1df49a9052f10b2de9ca092a48998e3")

header = Path(__file__).with_name("wait_trace.h").read_text()
(root.parent/"include/andar_wait.h").write_text(header)
stream = replace(stream, "\tstream->stats = stats;", """\tstream->stats = stats;
    if (stats)
    {
        andar_reset();
    }""")
stream = replace(stream, "\tstats->io_count++;", """    if (in_progress != 1 || andar_issued >= ANDAR_MAX_IO)
        elog(ERROR, "unexpected IO sequence");
    andar_rows[andar_issued++].ahead = stream->pinned_buffers - nblocks;
    stats->io_count++;""")
stream = replace(stream, "\t\tneeded_wait = WaitReadBuffers(&stream->ios[io_index].op);",
                 """        if (stream->stats)
            needed_wait = andar_consume(&stream->ios[io_index].op);
        else
            needed_wait = WaitReadBuffers(&stream->ios[io_index].op);""")
stream = replace(stream, "\t/* Prepare for the next call. */\n\tread_stream_look_ahead(stream);",
                 """    if (!stream->stats || (andar_mode != 'h' && andar_mode != 'd') || stream->pinned_buffers == 0)
        read_stream_look_ahead(stream);""")
stream = replace(stream, "typedef struct InProgressIO", '#define ANDAR_OWNER\n#include "andar_wait.h"\n\ntypedef struct InProgressIO')
worker = replace(worker, "\t\t\tpgaio_io_perform_synchronously(ioh);", """            {
                static int slow = -1;
                if (slow == -1)
                    slow = getenv("ANDAR_SLOW_WORKER") != NULL;
                if (slow)
                    pg_usleep(5000L);
            }
            pgaio_io_perform_synchronously(ioh);""")
buf = replace(buf, "\t\t\t\tpgaio_wref_wait(&operation->io_wref);", """                andar_mark(4);
                pgaio_wref_wait(&operation->io_wref);""")
cv = replace(cv, "\t\t(void) WaitLatch(MyLatch, wait_events, cur_timeout, wait_event_info);",
             """        if (wait_event_info == WAIT_EVENT_AIO_IO_COMPLETION)
            andar_mark(8);
        (void) WaitLatch(MyLatch, wait_events, cur_timeout, wait_event_info);""")
cv = replace(cv, "\t\t\tdone = true;\n\t\t\tproclist_push_tail", """            if (wait_event_info == WAIT_EVENT_AIO_IO_COMPLETION)
                andar_mark(32);
            done = true;
            proclist_push_tail""")
events = replace(events, "\t\trc = WaitEventSetWaitBlock(set, cur_timeout,", """        if (wait_event_info == WAIT_EVENT_AIO_IO_COMPLETION)
            andar_mark(16);
        rc = WaitEventSetWaitBlock(set, cur_timeout,""")
explain = replace(explain, '\t\t\tExplainPropertyUInteger("I/O Count", NULL,', r'''            {
                StringInfoData detail;

                if (andar_issued != stats->io_count || andar_done != andar_issued)
                    elog(ERROR, "missing IO records");
                initStringInfo(&detail);
                for (int i = 0; i < andar_done; i++)
                {
                    AndarRow *r = &andar_rows[i];
                    appendStringInfo(&detail, "%u:%d:%d:%u ", r->block, r->length, r->ahead, r->flags);
                }
                ExplainPropertyText("Andar IO", detail.data, es);
                ExplainPropertyInteger("Andar mode", NULL, andar_mode, es);
                pfree(detail.data);
            }
            ExplainPropertyUInteger("I/O Count", NULL,''')
for name, data in [("storage/aio/read_stream.c", stream), ("storage/aio/method_worker.c", worker),
                   ("storage/buffer/bufmgr.c", buf), ("storage/lmgr/condition_variable.c", cv),
                   ("storage/ipc/waiteventset.c", events), ("commands/explain.c", explain)]:
    if name not in ("storage/aio/read_stream.c", "storage/aio/method_worker.c"):
        data = replace(data, '#include "postgres.h"', '#include "postgres.h"\n#include "andar_wait.h"')
    if name.endswith("condition_variable.c"):
        data = replace(data, '#include "storage/spin.h"', '#include "storage/spin.h"\n#include "utils/wait_event.h"')
    (root/name).write_text(data)
