#ifndef COURSE_ARCHIVE_H
#define COURSE_ARCHIVE_H

#include <stddef.h>

typedef struct archive Archive;
typedef enum { STORED, FULL, MISSING } Result;

/* Caller owns a successful result. A zero limit or allocation failure returns NULL. */
Archive *archive_new(size_t limit);
void archive_drop(Archive *a);

/* Copy value on success. A full archive is unchanged. */
Result archive_put(Archive *a, unsigned value);

/* Borrow until the next mutation or destruction. Missing entries return NULL. */
const unsigned *archive_view(const Archive *a, size_t index);

/* Copy one item into independent storage. Missing entries preserve *out. */
Result archive_copy(const Archive *a, size_t index, unsigned *out);

/* Move the only owning handle into an empty, distinct destination. */
void archive_move(Archive **dst, Archive **src);

#endif
