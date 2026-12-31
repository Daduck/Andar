/* Private Linux probe only. Read records only after pg_ctl has stopped. */
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#ifdef ANDAR_MARKER
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
typedef uint32_t uint32;
#endif

#define ANDAR_LIMIT (1U << 19)
#define ANDAR_BYTES (ANDAR_LIMIT * 64U)

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "Mapped capture requires little-endian records"
#endif

static uint32 *
andar_map(const char *variable, size_t size)
{
    const char *path = getenv(variable);
    int fd;
    struct stat info;
    void *p;

    if (!path)
        _exit(97);
    fd = open(path, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0 || fstat(fd, &info) || !S_ISREG(info.st_mode) ||
        info.st_size != (off_t) size)
        _exit(97);
    p = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (p == MAP_FAILED || close(fd))
        _exit(97);
    return p;
}

static void
andar_store(const uint32 record[15])
{
    static uint32 *records;
    static uint32 *counter;
    uint32 ticket;
    uint32 *dest;

    if (!counter)
    {
        records = andar_map("ANDAR_CAPTURE", ANDAR_BYTES);
        counter = andar_map("ANDAR_COUNTER", sizeof(uint32));
    }
    ticket = __atomic_add_fetch(counter, 1, __ATOMIC_RELAXED);
    if (!ticket || ticket > ANDAR_LIMIT)
        _exit(97);
    dest = records + (ticket - 1) * 16;
    memcpy(dest, record, 60);
    __atomic_store_n(dest + 15, ticket, __ATOMIC_RELEASE);
}

#ifdef ANDAR_MARKER
int
main(int argc, char **argv)
{
    uint32 record[15] = {0x324dU};
    if (argc != 2 || !*argv[1] || strlen(argv[1]) > 24)
        return 2;
    memcpy(record + 1, argv[1], strlen(argv[1]));
    andar_store(record);
    return 0;
}
#else
static void
andar_event(char phase, char kind, int owner, int slot, uint64 generation,
            RelFileLocator loc, int fork, unsigned int start, unsigned int length,
            int status, int done, int raw)
{
    int saved = errno;
    uint32 record[15] = {
        0x3241U | ((uint32) phase << 16) | ((uint32) kind << 24),
        owner, slot, (uint32) generation, (uint32) (generation >> 32),
        MyProcPid, loc.spcOid, loc.dbOid, loc.relNumber, fork, start,
        length, status, done, raw
    };

    andar_store(record);
    errno = saved;
}
#endif
