/* A failed lab assumption must stay visible even with -DNDEBUG. */
#ifndef LINUX_LESSON_PROBE_H
#define LINUX_LESSON_PROBE_H
#include <stdio.h>
#include <stdlib.h>

#define CHECK(expression) do {                                           \
    if (!(expression)) {                                                 \
        fprintf(stderr, "%s:%d failed: %s\n", __FILE__, __LINE__,         \
                #expression);                                            \
        exit(EXIT_FAILURE);                                              \
    }                                                                    \
} while (0)

#endif
