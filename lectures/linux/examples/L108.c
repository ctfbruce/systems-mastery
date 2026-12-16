#define _GNU_SOURCE
#include "probe.h"
#include <errno.h>
#include <fcntl.h>
#include <sys/epoll.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

static void last_writer(void)
{
    int p[2], release[2];
    CHECK(pipe2(p, O_NONBLOCK) == 0 && pipe(release) == 0);
    int extra = dup(p[1]);
    CHECK(extra >= 0);
    pid_t child = fork();
    CHECK(child >= 0);
    if (child == 0) {
        close(p[0]);
        close(p[1]);
        close(release[1]);
        char b;
        ssize_t n = read(release[0], &b, 1);
        close(extra);
        _exit(n == 1 ? 0 : 1);
    }
    close(extra);
    close(release[0]);
    CHECK(write(p[1], "X", 1) == 1);
    close(p[1]);
    char c;
    CHECK(read(p[0], &c, 1) == 1 && c == 'X');
    CHECK(read(p[0], &c, 1) == -1 && errno == EAGAIN);
    CHECK(write(release[1], "!", 1) == 1);
    close(release[1]);
    int s;
    CHECK(waitpid(child, &s, 0) == child && WIFEXITED(s) && WEXITSTATUS(s) == 0);
    CHECK(read(p[0], &c, 1) == 0);
    close(p[0]);
    puts("pipe: X, EAGAIN, EOF");
}

static void packets(int type)
{
    int pair[2];
    CHECK(socketpair(AF_UNIX, type | SOCK_NONBLOCK, 0, pair) == 0);
    CHECK(write(pair[0], "AB", 2) == 2 && write(pair[0], "CD", 2) == 2);
    char b[8];
    ssize_t n = read(pair[1], b, sizeof b);
    CHECK(n > 0);
    printf("%s first read=%zd\n", type == SOCK_STREAM ? "stream" : "packet", n);
    if (type == SOCK_SEQPACKET) CHECK(n == 2);
    close(pair[0]);
    close(pair[1]);
}

static void leave_unread(uint32_t trigger)
{
    int pair[2];
    CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_NONBLOCK, 0, pair) == 0);
    CHECK(write(pair[0], "AB", 2) == 2);
    int ep = epoll_create1(EPOLL_CLOEXEC);
    CHECK(ep >= 0);
    struct epoll_event e = { .events = EPOLLIN | trigger, .data.fd = pair[1] };
    CHECK(epoll_ctl(ep, EPOLL_CTL_ADD, pair[1], &e) == 0);
    CHECK(epoll_wait(ep, &e, 1, 0) == 1);
    char c;
    CHECK(read(pair[1], &c, 1) == 1 && c == 'A');
    int again = epoll_wait(ep, &e, 1, 0);
    CHECK(again >= 0);
    CHECK(read(pair[1], &c, 1) == 1 && c == 'B');
    printf("%s second poll=%d remaining=%c\n", trigger ? "edge" : "level", again, c);
    close(ep);
    close(pair[0]);
    close(pair[1]);
}

int main(void)
{
    last_writer();
    packets(SOCK_STREAM);
    packets(SOCK_SEQPACKET);
    leave_unread(0);
    leave_unread(EPOLLET);
}
