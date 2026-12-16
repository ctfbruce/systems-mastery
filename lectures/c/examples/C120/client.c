#include "archive.h"
#include <assert.h>

int main(void) {
    Archive *a = archive_new(2);
    assert(a && archive_new(0) == NULL);
    assert(!archive_view(a,0));
    unsigned out = 99;
    assert(archive_copy(a,0,&out) == MISSING && out == 99);
    assert(archive_put(a,0) == STORED);
    assert(archive_put(a,17) == STORED);
    assert(archive_put(a,9) == FULL);
    assert(*archive_view(a,0) == 0);
    assert(archive_copy(a,1,&out) == STORED && out == 17);
    Archive *b = NULL;
    archive_move(&b,&a);
    assert(!a && *archive_view(b,1) == 17);
    archive_drop(a);
    archive_drop(b);
    assert(out == 17);
}
