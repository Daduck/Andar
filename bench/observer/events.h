/* Compiled only into the disposable 7b diagnostic server. */
#include <unistd.h>

static bool
andar_match(RelFileLocator loc)
{
    const char *db = getenv("ANDAR_DB");
    const char *heap = getenv("ANDAR_HEAP");
    const char *idx = getenv("ANDAR_INDEX");

    return db && heap && idx && loc.spcOid == 1663 &&
        loc.dbOid == (Oid) atoi(db) &&
        (loc.relNumber == (Oid) atoi(heap) || loc.relNumber == (Oid) atoi(idx));
}

/* One append per event. No allocation, locks, timestamps or page contents. */
static void
andar_event(char phase, char kind, int owner, int slot, uint64 generation,
            RelFileLocator loc, int fork, unsigned int start, unsigned int length,
            int status, int done, int raw)
{
    int saved = errno;
    char line[256];
    int n = snprintf(line, sizeof(line),
        "ANDAR %c %c %d %d %llu %d %u %u %u %d %u %u %d %d %d\n",
        phase, kind, owner, slot, (unsigned long long) generation, MyProcPid,
        loc.spcOid, loc.dbOid, loc.relNumber, fork, start, length, status, done, raw);

    if (n <= 0 || n >= (int) sizeof(line) || write(STDERR_FILENO, line, n) != n)
        _exit(97);
    errno = saved;
}
