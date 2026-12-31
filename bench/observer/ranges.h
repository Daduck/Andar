static bool
andar_aio(PgAioHandle *ioh)
{
    return ioh->target == PGAIO_TID_SMGR && ioh->op == PGAIO_OP_READV &&
        andar_match(ioh->target_data.smgr.rlocator);
}

static void
andar_range(PgAioHandle *ioh, char phase)
{
    const PgAioTargetData *td = &ioh->target_data;
    bool end = phase == 'E';

    andar_event(phase, 'A', ioh->owner_procno, pgaio_io_get_id(ioh), ioh->generation,
                td->smgr.rlocator, td->smgr.forkNum, td->smgr.blockNum, td->smgr.nblocks,
                end ? ioh->distilled_result.status : 0,
                end ? ioh->distilled_result.result : 0, end ? ioh->result : 0);
}

/* Override the result of a successful fixture read only in a dedicated
 * fault trial. Never write to the file or change its returned bytes. */
static int
andar_fault(PgAioHandle *ioh, int result)
{
    const PgAioTargetData *td = &ioh->target_data;
    const char *fault;
    const char *block;
#ifdef ANDAR_FIXED_SETTINGS
    static int enabled = -1;

    if (enabled < 0)
        enabled = getenv("ANDAR_FAULT") != NULL;
    if (!enabled)
        return result;
#endif
    fault = getenv("ANDAR_FAULT");
    block = getenv("ANDAR_BLOCK");

    if (!fault || !block || result <= 0 || td->smgr.forkNum != MAIN_FORKNUM ||
        td->smgr.rlocator.relNumber != (Oid) atoi(getenv("ANDAR_HEAP")) ||
        td->smgr.blockNum != (BlockNumber) atoi(block))
        return result;
    andar_range(ioh, 'F');
    if (strcmp(fault, "partial") == 0 && result > BLCKSZ)
        return BLCKSZ;
    if (strcmp(fault, "error") == 0)
        return -EIO;
    if (strcmp(fault, "cancel") == 0)
        pg_usleep(400000L);
    return result;
}
