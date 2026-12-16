unsigned touched(uint64_t start, unsigned bytes, unsigned line) {
    return (unsigned)((start + bytes) / line - start / line + 1);
}
