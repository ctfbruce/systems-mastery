unsigned touched(uint64_t start, unsigned bytes, unsigned line) {
    if (bytes == 0) return 0;
    uint64_t last = start + (bytes - 1);
    return (unsigned)(last / line - start / line + 1);
}
