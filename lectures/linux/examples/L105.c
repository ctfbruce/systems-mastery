#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>

int main(int argc, char **argv)
{
    int flush = argc > 1 && strcmp(argv[1], "flush") == 0;
    if (puts("A") == EOF) return 1;
    if (flush && fflush(stdout) == EOF) return 2;
    if (puts("B") == EOF || fflush(stdout) == EOF) return 3;
    if (write(STDOUT_FILENO, "C\n", 2) != 2) return 4;

    struct timespec a, b;
    if (clock_gettime(CLOCK_MONOTONIC, &a) < 0) return 5;
    if (syscall(SYS_clock_gettime, CLOCK_MONOTONIC, &b) < 0) return 6;
    int fd = openat(AT_FDCWD, "absent-dir/ticket", O_WRONLY | O_CREAT | O_EXCL, 0600);
    int err = errno;
    if (fd >= 0) {
        close(fd);
        return 7;
    }
    fprintf(stderr, "wrapper=%d errno=%d\n", fd, err);
    return err == ENOENT ? 0 : 8;
}
