// Supply a regular file containing the seven bytes ABCDEFG.
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int checked(int value, const char *what)
{
    if (value == -1) {
        perror(what);
        exit(EXIT_FAILURE);
    }
    return value;
}

// Read our own descriptor metadata without moving any of the three offsets.
static long long pos(int fd)
{
    char path[64], line[256];
    snprintf(path, sizeof path, "/proc/self/fdinfo/%d", fd);
    FILE *info = fopen(path, "r");
    if (!info) {
        perror(path);
        exit(EXIT_FAILURE);
    }
    long long n;
    while (fgets(line, sizeof line, info)) {
        if (sscanf(line, "pos: %lld", &n) == 1) {
            checked(fclose(info), "close fdinfo");
            return n;
        }
    }
    fputs("fdinfo has no pos row\n", stderr);
    exit(EXIT_FAILURE);
}

static int take(int fd, off_t at)
{
    unsigned char byte;
    ssize_t n;
    do {
        n = at < 0 ? read(fd, &byte, 1) : pread(fd, &byte, 1, at);
    } while (n < 0 && errno == EINTR);
    checked((int)n, "read byte");
    if (n == 0) {
        fputs("unexpected EOF\n", stderr);
        exit(EXIT_FAILURE);
    }
    return byte;
}

static void flags(const char *name, int fd)
{
    int status = checked(fcntl(fd, F_GETFL), "F_GETFL");
    int descriptor = checked(fcntl(fd, F_GETFD), "F_GETFD");
    printf("%s  nonblock=%d  cloexec=%d\n", name,
           !!(status & O_NONBLOCK), !!(descriptor & FD_CLOEXEC));
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: %s path\n", argv[0]);
        return EXIT_FAILURE;
    }
    int a = checked(open(argv[1], O_RDONLY), "open a");
    int b = checked(dup(a), "dup");
    int c = checked(open(argv[1], O_RDONLY), "open c");
    const struct {
        const char *name;
        int fd;
        off_t at;
    } moves[] = {
        {"read a", a, -1}, {"read b", b, -1}, {"read c", c, -1},
        {"pread b @5", b, 5}, {"read a", a, -1}, {"read c", c, -1}
    };
    puts("operation  byte  positions a b c");
    for (size_t i = 0; i < sizeof moves / sizeof *moves; ++i) {
        int byte = take(moves[i].fd, moves[i].at);
        printf("%-10s   %c             %lld %lld %lld\n",
               moves[i].name, byte, pos(a), pos(b), pos(c));
    }

    int status = checked(fcntl(b, F_GETFL), "F_GETFL");
    int descriptor = checked(fcntl(b, F_GETFD), "F_GETFD");
    checked(fcntl(b, F_SETFL, status | O_NONBLOCK), "F_SETFL");
    checked(fcntl(b, F_SETFD, descriptor | FD_CLOEXEC), "F_SETFD");
    flags("a", a);
    flags("b", b);
    flags("c", c);

    int old_number = a;
    checked(close(a), "close a");
    checked(dup2(c, old_number), "reuse a's slot");
    int from_old = take(old_number, -1);
    int from_b = take(b, -1);
    printf("old slot reads %c, b reads %c\n", from_old, from_b);
    checked(close(old_number), "close replacement");
    checked(close(b), "close b");
    checked(close(c), "close c");
    return 0;
}
