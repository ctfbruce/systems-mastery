#define _GNU_SOURCE
#include "probe.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static char take(int fd)
{
    char c;
    CHECK(read(fd, &c, 1) == 1);
    return c;
}

static int helper(const char *fd_number)
{
    int fd = atoi(fd_number);  /* Only called with our own decimal string. */
    printf("after exec pid=%ld env=%s byte=%c\n", (long)getpid(),
           getenv("STAMP"), take(fd));
    return 127;
}

int main(int argc, char **argv)
{
    if (argc == 3 && !strcmp(argv[1], "inside")) return helper(argv[2]);
    CHECK(argc == 2);
    int f = open("letters", O_RDONLY);
    CHECK(f >= 0);
    int report[2];
    CHECK(pipe2(report, O_CLOEXEC) == 0);
    int value = 10;
    char number[32];
    snprintf(number, sizeof number, "%d", f);
    char *args[] = {"ticket", "inside", number, NULL};
    char *env[] = {"STAMP=blue", NULL};
    const char *path = !strcmp(argv[1], "missing") ? "./absent/worker" : "/proc/self/exe";
    printf("parent pid=%ld byte=%c\n", (long)getpid(), take(f));
    CHECK(fflush(stdout) == 0);

    pid_t child = fork();
    CHECK(child >= 0);
    if (!child) {
        close(report[0]);
        value += 7;
        dprintf(1, "before exec pid=%ld private=%d byte=%c\n",
                (long)getpid(), value, take(f));
        execve(path, args, env);
        int problem = errno;
        ssize_t n;
        do n = write(report[1], &problem, sizeof problem);
        while (n == -1 && errno == EINTR);
        _exit(n == sizeof problem ? 127 : 126);
    }

    close(report[1]);
    value += 1;
    int problem = 0;
    size_t received = 0;
    while (received < sizeof problem) {
        ssize_t n = read(report[0], (char *)&problem + received,
                         sizeof problem - received);
        if (n < 0 && errno == EINTR) continue;
        CHECK(n >= 0);
        if (n == 0) break;
        received += (size_t)n;
    }
    CHECK(received == 0 || received == sizeof problem);
    close(report[0]);
    siginfo_t info = {0};
    CHECK(waitid(P_PID, child, &info, WEXITED | WNOWAIT) == 0);
    CHECK(info.si_pid == child);
    char status_path[64];
    snprintf(status_path, sizeof status_path, "/proc/%ld/status", (long)child);
    FILE *status = fopen(status_path, "r");
    CHECK(status);
    char line[256];
    while (fgets(line, sizeof line, status))
        if (!strncmp(line, "State:", 6)) fputs(line, stdout);
    fclose(status);

    int w;
    CHECK(waitpid(child, &w, 0) == child);
    CHECK(WIFEXITED(w));
    printf("exec_errno=%d exit=%d private=%d byte=%c\n",
           problem, WEXITSTATUS(w), value, take(f));
    CHECK(waitpid(child, &w, WNOHANG) == -1 && errno == ECHILD);
    close(f);
    return 0;
}
