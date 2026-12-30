/* Disposable little-endian Linux diagnostic. See experiments/observer-binary.md. */
#include <fcntl.h>
#include <sys/mman.h>

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "Range record v1 requires a little-endian build"
#endif

static void
andar_event(char phase, char kind, int owner, int slot, uint64 generation,
            RelFileLocator loc, int fork, unsigned int start, unsigned int length,
            int status, int done, int raw)
{
    static int fd = -1;
    static uint32 *count;
    int saved = errno;
    uint32 record[16] = {
        0x3141U | ((uint32) phase << 16) | ((uint32) kind << 24),
        owner, slot, (uint32) generation, (uint32) (generation >> 32),
        MyProcPid, loc.spcOid, loc.dbOid, loc.relNumber, fork, start,
        length, status, done, raw, 0
    };

    if (fd < 0)
    {
        const char *path = getenv("ANDAR_CAPTURE");
        const char *counter = getenv("ANDAR_COUNTER");
        int shared;

        if (!path || !counter)
            _exit(97);
        fd = open(path, O_WRONLY | O_APPEND | O_CLOEXEC | O_NOFOLLOW);
        shared = open(counter, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0 || shared < 0)
            _exit(97);
        count = mmap(NULL, sizeof(*count), PROT_READ | PROT_WRITE,
                     MAP_SHARED, shared, 0);
        if (count == MAP_FAILED || close(shared) != 0)
            _exit(97);
    }

    /* Tickets track loss. Only append order defines observed order. */
    record[15] = __atomic_add_fetch(count, 1, __ATOMIC_RELAXED);
    if (!record[15] || write(fd, record, sizeof(record)) != sizeof(record))
        _exit(97);
    errno = saved;
}
