// Baseline: parse "lat lon" lines with fast_float (and optionally strtod).
// Usage: bench_fastfloat <file> [strtod]
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <chrono>
#include "fast_float/fast_float.h"
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb");
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    char* buf = (char*)malloc(sz + 1);
    fread(buf, 1, sz, f);
    buf[sz] = 0;
    fclose(f);
    bool use_strtod = argc > 2;
    auto t0 = std::chrono::steady_clock::now();
    double sum = 0;
    long count = 0;
    const char* p = buf;
    const char* end = buf + sz;
    while (p < end) {
        double v;
        if (use_strtod) {
            v = strtod(p, (char**)&p);
        } else {
            auto r = fast_float::from_chars(p, end, v);
            p = r.ptr;
        }
        sum += v;
        count++;
        while (p < end && (*p == ' ' || *p == '\n')) p++;
    }
    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    printf("parse: %.0fms  count=%ld  sum=%.6f  bits=%llu  (%.1f MB/s of %.1f MB)\n",
           ms, count, sum, *(unsigned long long*)&sum, sz / 1048576.0 / (ms / 1000.0), sz / 1048576.0);
    return 0;
}
