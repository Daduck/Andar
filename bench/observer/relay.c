/* Linux-only diagnostic. The database never waits for this reader or its peer. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define LIMIT (1U << 19)
#define BATCH 256U
typedef uint32_t Slot[16];
typedef unsigned long long Ns;
static Ns seen[LIMIT];

static void require(int ok)
{
    if (!ok)
        exit(97);
}

static Ns now(clockid_t clock)
{
    struct timespec ts;
    require(clock_gettime(clock, &ts) == 0);
    return ts.tv_sec * 1000000000ULL + ts.tv_nsec;
}

static void *view(const char *variable, size_t size)
{
    const char *path = getenv(variable);
    struct stat s;
    require(path != NULL);
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    require(fd >= 0 && !fstat(fd, &s) && S_ISREG(s.st_mode) && s.st_size == (off_t) size);
    void *p = mmap(NULL, size, PROT_READ, MAP_SHARED, fd, 0);
    require(p != MAP_FAILED && !close(fd));
    return p;
}

static unsigned load(const uint32_t *p)
{
    return __atomic_load_n(p, __ATOMIC_ACQUIRE);
}

static void peer(int fd, const char *mode)
{
    Slot packet[BATCH];
    if (!strcmp(mode, "refuse"))
        _exit(10);
    for (;;) {
        ssize_t n = recv(fd, packet, sizeof(packet), MSG_TRUNC);
        if (!n)
            _exit(0);
        require(n > 0 && (size_t)n <= sizeof(packet));
        if (!strcmp(mode, "exit"))
            _exit(11);
        if (!strcmp(mode, "corrupt"))
            packet[0][0] ^= 1;
        if (!strcmp(mode, "delay")) {
            usleep(30000);
            mode = "normal";
        }
        require(send(fd, packet, n, MSG_NOSIGNAL) == n);
    }
}

int main(int argc, char **argv)
{
    require(argc == 4);
    const char *mode = argv[1];
    require(!strcmp(mode, "normal") || !strcmp(mode, "delay") || !strcmp(mode, "refuse") ||
            !strcmp(mode, "exit") || !strcmp(mode, "corrupt"));
    const Slot *slots = view("ANDAR_CAPTURE", sizeof(Slot) * LIMIT);
    const uint32_t *counter = view("ANDAR_COUNTER", sizeof(uint32_t));
    int pair[2];
    require(socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0, pair) == 0);
    pid_t pid = fork();
    require(pid >= 0);
    if (!pid) {
        close(pair[0]);
        peer(pair[1], mode);
    }
    close(pair[1]);
    int fd = pair[0];
    struct timeval deadline = {1, 0};
    require(!setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &deadline, sizeof(deadline)));
    require(!setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &deadline, sizeof(deadline)));
    int ready = open(argv[2], O_WRONLY | O_CREAT | O_EXCL, 0600);
    require(ready >= 0 && !close(ready));

    unsigned sent = 0, noticed = 0;
    int finishing = 0;
    Ns start = now(CLOCK_MONOTONIC);
    while (1) {
        Ns t = now(CLOCK_MONOTONIC);
        require(t-start < 90000000000ULL);
        if (!finishing && access(argv[3], F_OK) == 0) {
            finishing = 1;
            printf("finish %u\n", sent);
        }
        unsigned high = load(counter);
        require(noticed <= high && high <= LIMIT);
        while (noticed < high)
            seen[noticed++] = t;
        if (finishing && sent == high)
            break;

        if (!finishing && sent < high && high-sent < BATCH) {
            Ns age = t-seen[sent];
            if (age < 1000000ULL) {
                usleep((1000000ULL-age+999)/1000);
                continue;
            }
        }
        unsigned end = sent;
        while (end < high && end-sent < BATCH && load(&slots[end][15]) == end+1)
            end++;
        if (end == sent) {
            require(!finishing);
            usleep(500);
            continue;
        }
        Slot packet[BATCH], echo[BATCH];
        size_t bytes = (end-sent)*sizeof(Slot);
        Ns copy = now(CLOCK_MONOTONIC);
        memcpy(packet, slots+sent, bytes);
        Ns send_at = now(CLOCK_MONOTONIC);
        if (send(fd, packet, bytes, MSG_NOSIGNAL) != (ssize_t)bytes ||
            recv(fd, echo, sizeof(echo), MSG_TRUNC) != (ssize_t)bytes) {
            int status;
            close(fd);
            require(waitpid(pid, &status, 0) == pid && WIFEXITED(status));
            return WEXITSTATUS(status) == 10 ? 10 : WEXITSTATUS(status) == 11 ? 11 : 97;
        }
        Ns ack = now(CLOCK_MONOTONIC);
        if (memcmp(slots+sent, echo, bytes) != 0) {
            close(fd);
            require(waitpid(pid, NULL, 0) == pid);
            return 12;
        }
        printf("batch %u %u %u %llu %llu %llu\n",
               high, end, load(counter), send_at-copy, ack-send_at, ack-seen[sent]);
        sent = end;
    }
    close(fd);
    int status;
    struct rusage usage;
    require(wait4(pid, &status, 0, &usage) == pid && WIFEXITED(status) && !WEXITSTATUS(status));
    Ns peer_us = (usage.ru_utime.tv_sec + usage.ru_stime.tv_sec)*1000000ULL
        + usage.ru_utime.tv_usec + usage.ru_stime.tv_usec;
    printf("cpu %llu %llu\n", now(CLOCK_PROCESS_CPUTIME_ID), peer_us);
    return fflush(stdout) == 0 ? 0 : 97;
}
