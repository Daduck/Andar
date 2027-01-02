/* Disposable Linux fixture only. Inherited mapping, read only after stop.
 * No pointer to a page or peer is passed to the recorder. */
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>

#define WINDOW_WORDS (4096U * 16U)
static uint32 *window_log;
static Oid window_db, window_rel;
static int window_fault;
extern void andar_window_init(void);
extern void andar_window_event(PgAioHandle *, uint32, uint32, uint32);

void
andar_window_init(void)
{
    const char *setting = getenv("ANDAR_WINDOW");
    struct stat st;
    int fd;
    size_t size = WINDOW_WORDS * sizeof(uint32);

    if (setting == NULL)
        return;
    if (sscanf(setting, "%u/%u/%d", &window_db, &window_rel, &window_fault) != 3 ||
        !window_db || !window_rel || window_fault < 0 || window_fault > 2)
        _exit(97);
    fd = open("/var/lib/postgresql/window.bin", O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if (fd < 0 || fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != size)
        _exit(97);
    window_log = mmap(NULL, size, PROT_READ|PROT_WRITE, MAP_SHARED, fd, 0);
    if (window_log == MAP_FAILED || close(fd))
        _exit(97);
    memset(window_log, 0, size);
}

static bool
window_target(PgAioHandle *ioh)
{
    return window_log && ioh->target == PGAIO_TID_SMGR && ioh->op == PGAIO_OP_READV &&
        ioh->target_data.smgr.rlocator.dbOid == window_db &&
        ioh->target_data.smgr.rlocator.relNumber == window_rel &&
        ioh->target_data.smgr.rlocator.spcOid == DEFAULTTABLESPACE_OID &&
        ioh->target_data.smgr.forkNum == MAIN_FORKNUM;
}

void
andar_window_event(PgAioHandle *ioh, uint32 phase, uint32 offset, uint32 flags)
{
    uint32 i;
    uint32 *r;
    const PgAioTargetData *td = &ioh->target_data;

    if (!window_target(ioh))
        return;
    i = __atomic_add_fetch(window_log, 1, __ATOMIC_RELAXED);
    if (i >= 4096)
        return; /* final count rejects the whole journal */
    r = window_log + 16*i;
    r[0] = phase;
    r[1] = ioh->owner_procno;
    r[2] = MyProcNumber;
    r[3] = pgaio_io_get_id(ioh);
    r[4] = ioh->generation;
    r[5] = ioh->generation >> 32;
    r[6] = td->smgr.blockNum;
    r[7] = td->smgr.nblocks;
    r[8] = offset;
    r[9] = flags;
    if (phase == 4)
    {
        r[10] = ioh->distilled_result.status;
        r[11] = ioh->distilled_result.result;
    }
    r[12] = CritSectionCount;
    r[13] = window_db;
    r[14] = window_rel;
    r[15] = td->smgr.forkNum;
}

/* Once per isolated fault boot. Do not modify a page. */
static int
window_result(PgAioHandle *ioh, int result)
{
    if (!window_fault || !window_target(ioh) || result <= BLCKSZ ||
        __atomic_exchange_n(window_log+1, 1, __ATOMIC_RELAXED))
        return result;
    return window_fault == 1 ? BLCKSZ : -EIO;
}
