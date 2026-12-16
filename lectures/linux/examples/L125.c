/* Walk a small tree you own. Names in this fixture are simple ASCII. */
#define _GNU_SOURCE
#include "probe.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static int walk(int owned, unsigned depth)
{
    DIR *dir = fdopendir(owned);
    if (!dir) {
        perror("fdopendir");
        close(owned);
        return 1;
    }
    int failed = 0;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) {
            if (errno) {
                perror("readdir");
                failed = 1;
            }
            break;
        }
        const char *name = entry->d_name;
        if (!strcmp(name, ".") || !strcmp(name, "..")) continue;
        int object = openat(dirfd(dir), name, O_PATH | O_NOFOLLOW | O_CLOEXEC);
        if (object < 0) {
            perror(name);
            failed = 1;
            continue;
        }
        struct stat st;
        CHECK(fstat(object, &st) == 0);
        char path[80], line[160];
        snprintf(path, sizeof path, "/proc/self/fdinfo/%d", object);
        FILE *info = fopen(path, "r");
        CHECK(info);
        int mount = -1;
        while (fgets(line, sizeof line, info))
            if (sscanf(line, "mnt_id: %d", &mount) == 1) break;
        fclose(info);
        printf("%*s%s dev=%ju inode=%ju mount=%d%s\n", (int)(depth*2), "",
               name, (uintmax_t)st.st_dev, (uintmax_t)st.st_ino, mount,
               S_ISLNK(st.st_mode) ? " link" : "");
        if (S_ISDIR(st.st_mode)) {
            int next = openat(object, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
            if (next < 0) {
                perror(name);
                failed = 1;
            } else if (depth >= 12) {
                fprintf(stderr, "depth bound reached at %s\n", name);
                close(next);
                failed = 1;
            } else {
                failed |= walk(next, depth+1);
            }
        }
        close(object);
    }
    CHECK(closedir(dir) == 0);
    return failed;
}

int main(int argc, char **argv)
{
    if (argc != 2 || !*argv[1] || strchr(argv[1], '/') ||
        !strcmp(argv[1], ".") || !strcmp(argv[1], "..")) return 2;
    int root = open(argv[1], O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (root < 0) {
        perror(argv[1]);
        return 1;
    }
    return walk(root, 0);
}
