bool echo(struct tape *t, size_t first, size_t count) {
    if (first > t->len || count > t->len - first) return false;
    if (count > SIZE_MAX / sizeof *t->data - t->len) return false;
    size_t end = t->len + count;
    if (end > t->cap) {
        uint32_t *p = resize_samples(t->data, end * sizeof *p);
        if (!p) return false;
        t->data = p;
        t->cap = end;
    }
    for (size_t i = 0; i < count; ++i)
        t->data[t->len + i] = t->data[first + count - 1 - i];
    t->len = end;
    return true;
}
