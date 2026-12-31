"""Insert narrow lab-only callbacks into an exact, unpacked 19.0 source tree."""
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).parent
ROOT = Path(sys.argv[1])/"src/backend/storage"


def insert(source, before, extra, *, after=False):
    if source.count(before) != 1:
        raise ValueError("unexpected source anchor")
    return source.replace(before, before+extra if after else extra+before)


def load(name, sha):
    raw = (ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError("unrecognized PostgreSQL source")
    return raw.decode()


smgr = load("smgr/smgr.c", "fdc06ead7eb9e413f420cc12c016fa4052a6e56cea52504616683c96dbd4418c")
aio = load("aio/aio.c", "95ae0fb7471e53d3845cfb595482e88315d511ef869d252e523a5b2c6a4d467e")
common = (HERE/"events.h").read_text()
if sys.argv[2:] == ["--fixed"]:
    common = ("#define ANDAR_FIXED_SETTINGS 1\n"+common[:common.index("/* One append")]
              +(HERE/"mapped.h").read_text())
elif sys.argv[2:] in (["--binary"], ["--mapped"]):
    common = common[:common.index("/* One append")] + (HERE/(sys.argv[2][2:]+".h")).read_text()
elif sys.argv[2:]:
    raise ValueError("unexpected capture mode")
aio = insert(aio, "static inline void pgaio_io_update_state", common+(HERE/"ranges.h").read_text()+"\n")
aio = insert(aio, "\tpgaio_io_call_stage(ioh);",
             '\tif (andar_aio(ioh)) andar_range(ioh, \'B\');\n')
aio = insert(aio, "\tioh->result = result;",
             "\tif (andar_aio(ioh)) result = andar_fault(ioh, result);\n")
aio = insert(aio, "\tpgaio_io_call_complete_shared(ioh);",
             '\n\tif (andar_aio(ioh)) andar_range(ioh, \'E\');', after=True)

smgr = insert(smgr, "static const f_smgr smgrsw[]", common+"\nstatic uint64 andar_serial;\n")
for operation, kind in (("smgrreadv", "S"), ("smgrprefetch", "P")):
    pos = smgr.index("\n"+operation+"(")
    start = smgr.index("\tHOLD_INTERRUPTS();", pos)
    end = smgr.index("\tRESUME_INTERRUPTS();", start)
    args = f"'{kind}', MyProcPid, -1, ticket, loc, forknum, blocknum, nblocks"
    done = "ret ? 1 : 0, 0, 0" if kind == "P" else "1, nblocks, nblocks * BLCKSZ"
    smgr = (smgr[:start] + f"""    RelFileLocator loc = reln->smgr_rlocator.locator;
    uint64 ticket = ++andar_serial;
    bool watched = andar_match(loc);
    if (watched) andar_event('B', {args}, 0, 0, 0);
""" + smgr[start:end] + f"    if (watched) andar_event('E', {args}, {done});\n" + smgr[end:])

for name, data in (("aio/aio.c", aio), ("smgr/smgr.c", smgr)):
    (ROOT/name).write_text(data)
