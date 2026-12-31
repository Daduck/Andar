/* Private single-backend, one outstanding IO, one sequential scan per plan. */
#define ANDAR_MAX_IO 4500

typedef struct AndarRow
{
    uint32 block;
    int length;
    int ahead;
    unsigned flags;
} AndarRow;

extern AndarRow andar_rows[ANDAR_MAX_IO];
extern AndarRow *andar_current;
extern int andar_issued, andar_done, andar_mode;

static inline void
andar_mark(unsigned bit)
{
    if (andar_current)
        andar_current->flags |= bit;
}

#ifdef ANDAR_OWNER
#include <sys/resource.h>

AndarRow andar_rows[ANDAR_MAX_IO];
AndarRow *andar_current;
int andar_issued, andar_done, andar_mode;

static void
andar_reset(void)
{
    const char *mode = getenv("ANDAR_WAIT");

    if (!mode || !mode[0] || mode[1] || !strchr("nhrs", mode[0]) ||
        ((mode[0] == 's') != (getenv("ANDAR_SLOW_WORKER") != NULL)))
        elog(ERROR, "invalid diagnostic mode");
    andar_mode = mode[0];
    andar_issued = andar_done = 0;
    andar_current = NULL;
}

static bool
andar_consume(ReadBuffersOperation *op)
{
    struct rusage before, after;
    bool calibration = andar_mode == 'r' || andar_mode == 's';
    bool waited;
    AndarRow *row;

    if (andar_current || andar_done >= andar_issued)
        elog(ERROR, "unpaired IO");
    row = &andar_rows[andar_done++];
    row->block = op->blocknum;
    row->length = op->nblocks;
    row->flags = (op->flags & READ_BUFFERS_SYNCHRONOUSLY) ? 2 : 0;
    if (andar_mode == 'r')
        pg_usleep(5000L);
    if (calibration && getrusage(RUSAGE_SELF, &before))
        elog(ERROR, "missing switch baseline");
    andar_current = row;
    waited = WaitReadBuffers(op);
    andar_current = NULL;
    if (waited)
        row->flags |= 1;
    if (calibration)
    {
        if (getrusage(RUSAGE_SELF, &after))
            elog(ERROR, "missing switch count");
        if (after.ru_nvcsw > before.ru_nvcsw)
            row->flags |= 64;
    }
    return waited;
}
#endif
