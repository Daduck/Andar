// Linux only. Query the actual fixture inode, never a device or user path.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

int main(void) {
    struct stat s;
    struct statx x = {0};
    if (stat("fixture", &s) || !S_ISREG(s.st_mode)) return 1;
    int known = !statx(AT_FDCWD, "fixture", 0, STATX_DIOALIGN, &x)
                && (x.stx_mask & STATX_DIOALIGN);
    unsigned int mem = x.stx_dio_mem_align, off = x.stx_dio_offset_align;
    int rejected = 0;
    if (known && mem && off > 1 && !(4096 % mem) && !(4096 % off)) {
        int fd = open("fixture", O_RDONLY | O_DIRECT);
        if (fd >= 0) {
            _Alignas(4096) char buf[4096];
            rejected = pread(fd, buf, sizeof buf, 1) == -1 && errno == EINVAL;
            close(fd);
        }
    }
    printf("%u:%u %u %u %d\n", major(s.st_dev), minor(s.st_dev),
           mem, off, rejected ? O_DIRECT : 0);
    return 0;
}
