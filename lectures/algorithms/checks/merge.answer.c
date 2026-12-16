int merge(struct reading a[], int n, int split) {
    struct reading out[128];
    int left = 0, right = split, pairs = 0;
    for (int i = 0; i < n; ++i) {
        if (right == n || (left < split && a[left].tick <= a[right].tick)) {
            out[i] = a[left++];
        } else {
            pairs += split - left;
            out[i] = a[right++];
        }
    }
    for (int i = 0; i < n; ++i) a[i] = out[i];
    return pairs;
}
