/* Disposable systemd guest fixture. Run only via the lab unit. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

/* Equivalent declaration in <systemd/sd-daemon.h>. */
extern int sd_notify(int unset_environment, const char *state);

static int fail(const char *operation)
{
    perror(operation);
    return 1;
}

int main(int argc, char **argv)
{
    char cwd[4096], c;
    if (argc != 2 || !getcwd(cwd, sizeof cwd)) return 2;
    fprintf(stderr, "pid=%ld uid=%ld gid=%ld cwd=%s requested=%s\n",
            (long)getpid(), (long)getuid(), (long)getgid(), cwd, argv[1]);
    int config = open("config", O_RDONLY);
    if (config == -1) return fail("config");
    close(config);
    if (atoi(argv[1]) != 0) return 42;
    fprintf(stderr, "waiting for gate\n");
    int gate = open("gate", O_RDONLY);
    if (gate == -1) return fail("gate");
    if (read(gate, &c, 1) != 1 || c != '+') return 3;
    close(gate);

    sigset_t stop;
    if (sigemptyset(&stop) || sigaddset(&stop, SIGTERM) ||
        sigprocmask(SIG_BLOCK, &stop, NULL)) return fail("signal mask");
    pid_t child = fork();
    if (child == -1) return fail("fork");
    int sig;
    if (!child) _exit(sigwait(&stop, &sig) == 0 ? 0 : 4);

    int marker = open("ready", O_CREAT | O_WRONLY | O_EXCL, 0600);
    if (marker >= 0) close(marker);
    int announce = marker < 0 ? -1 : sd_notify(0, "READY=1");
    fprintf(stderr, "marker=%d notify=%d child=%ld\n",
            marker >= 0, announce, (long)child);
    int result = announce < 0 || sigwait(&stop, &sig) != 0;
    if (kill(child, SIGTERM) && errno != ESRCH) result = 1;
    int s;
    if (waitpid(child, &s, 0) != child || !WIFEXITED(s) || WEXITSTATUS(s))
        result = 1;
    if (marker >= 0 && unlink("ready")) result = 1;
    fprintf(stderr, "shutdown result=%d\n", result);
    return result;
}
