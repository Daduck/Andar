"""Patch a fresh PostgreSQL 19.0 source build for metadata-only window tests."""
from pathlib import Path
import hashlib
import sys


def patch(root):
    root = root/"src/backend"

    def read(name, digest):
        raw = (root/name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("unexpected source")
        return raw.decode()

    def change(text, before, after):
        if text.count(before) != 1:
            raise ValueError(before)
        return text.replace(before, after)

    aio = "storage/aio/aio.c"
    buf = "storage/buffer/bufmgr.c"
    pm = "postmaster/postmaster.c"
    a = read(aio, "95ae0fb7471e53d3845cfb595482e88315d511ef869d252e523a5b2c6a4d467e")
    b = read(buf, "aa148706a59425aa3186d4df482f959d42f6f55d2cf75daaece70aa4694f06fb")
    p = read(pm, "80bfdf291279562efeecb3521d6b8ceb357de248de45fc3260e84c346087e79a")
    anchor = "static inline void pgaio_io_update_state"
    code = Path(__file__).with_suffix(".h").read_text()
    a = change(a, anchor, '#include "catalog/pg_tablespace_d.h"\n'+code+"\n"+anchor)
    a = change(a, "\tpgaio_io_call_stage(ioh);",
               "\tandar_window_event(ioh, 1, 0, 0);\n\tpgaio_io_call_stage(ioh);")
    a = change(a, "\tioh->result = result;", "\tioh->result = window_result(ioh, result);")
    a = change(a, "\tpgaio_io_call_complete_shared(ioh);",
               "\tpgaio_io_call_complete_shared(ioh);\n\tandar_window_event(ioh, 4, 0, 0);")
    p = change(p, "\tInitProcessGlobals();",
               "\tInitProcessGlobals();\n\t{ extern void andar_window_init(void); andar_window_init(); }")
    b = change(b, "buffer_readv_complete_one(PgAioTargetData *td,",
               "buffer_readv_complete_one(PgAioHandle *ioh, PgAioTargetData *td,")
    b = change(b, "\t\tbuffer_readv_complete_one(td,",
               "\t\tbuffer_readv_complete_one(ioh, td,")
    anchor = "\t\t/* undo what we did above */"
    b = change(b, anchor, """        if (!is_temp)
        {
            uint64 state = pg_atomic_read_u64(&buf_hdr->state);
            uint32 bits = *buffer_invalid | (*failed_checksum << 1) |
                (*ignored_checksum << 2) | (*zeroed_buffer << 3);
            extern void andar_window_event(PgAioHandle *, uint32, uint32, uint32);

            if (!(state & BM_IO_IN_PROGRESS) || !(state & BM_TAG_VALID) ||
                (state & (BM_VALID | BM_DIRTY)) ||
                tag.blockNum != td->smgr.blockNum + buf_off ||
                tag.relNumber != td->smgr.rlocator.relNumber ||
                tag.dbOid != td->smgr.rlocator.dbOid ||
                tag.spcOid != td->smgr.rlocator.spcOid || tag.forkNum != td->smgr.forkNum)
                bits |= 16;
            andar_window_event(ioh, 2, buf_off, bits);
        }
"""+anchor)
    anchor = "\t\tTerminateBufferIO(buf_hdr, false, set_flag_bits, false, true);"
    b = change(b, anchor, anchor+"""
    if (!is_temp)
    {
        extern void andar_window_event(PgAioHandle *, uint32, uint32, uint32);
        andar_window_event(ioh, 3, buf_off, failed);
    }""")
    for path, data in ((aio, a), (buf, b), (pm, p)):
        (root/path).write_bytes(data.encode())


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
