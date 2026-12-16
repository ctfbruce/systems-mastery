/* For an isolated throwaway initramfs only. */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void)
{
    if (getpid() != 1) {
        dprintf(1, "helper pid=%ld parent=%ld\n", (long)getpid(), (long)getppid());
        return 17;
    }
    struct utsname u;
    if (uname(&u) == 0) dprintf(1, "init pid=1 kernel=%s\n", u.release);
    pid_t p = fork();
    if (p < 0) perror("fork");
    if (p == 0) {
        execl("/helper", "helper", (char *)NULL);
        perror("exec helper");
        _exit(127);
    }
    int status;
    if (p > 0 && waitpid(p, &status, 0) == p && WIFEXITED(status))
        dprintf(1, "collected helper=%ld status=%d\n", (long)p, WEXITSTATUS(status));
    else
        dprintf(1, "unexpected helper result\n");
    for (;;) pause();
}
