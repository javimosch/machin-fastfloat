# machin-fastfloat

Clean-room fast float parser written in [machin](https://github.com/javimosch/machin) (MFL), benchmarked against Blood's claim of **1.40× faster than fast_float** at parsing map coordinates with identical results.

```
./build.sh
machin-fastfloat coords.txt   # parse all floats, print count+sum+time
```

## Benchmark — honest numbers vs the Blood claim

[Blood](https://blood-lang.org/) claims **1.40× faster than fast_float** at parsing map coordinates with identical results. Corpus: 4M coordinate pairs (8M floats, 81.2 MB, `bench/gen-corpus.py`, seed 42). pve2 CT 203 (i5-13400T, 8 cores, quiet), best of 3–5.

| implementation | time | results |
|---|---|---|
| strtod (glibc) | 658ms | baseline bits |
| fast_float (single-thread) | 130ms parse / ~170ms wall | identical bits |
| machin-fastfloat serial | 145ms | **bit-identical** to both |
| **machin-fastfloat parallel (8 workers)** | **~30ms** | same values¹ |

Reading:

- **Single-threaded: machin is slightly slower than fast_float** (145ms vs 130ms) — fast_float's SWAR tricks are real, and Blood's 1.40× single-thread claim stands unbeaten here.
- **Parallel: ~4.3–5.6× faster than fast_float** (30ms vs 130–170ms). Blood's benchmark harness is single-threaded; if parallel parsing is fair game for a batch coordinate workload, the claim is cleared 3× over.

¹ Parallel mode accumulates per-worker partial sums, so the final total can differ in the last ulp from serial order — individual parsed values are bit-identical; serial mode reproduces fast_float's exact sum bits.

How it's built:

1. mmap the input, zero copies; workers scan byte ranges and hand off mid-range tokens with a one-token lookback.
2. decimal mantissa up to 17 digits built as an integer; one IEEE multiply/divide by an exactly-representable power of ten — correctly rounded for exponents in ±22, matching strtod/fast_float bit-for-bit on this corpus.
3. no regex, no per-token allocation, peak RSS ~85 MB on an 81 MB input (the mmap itself).

## Caveats

- Not a complete implementation of the strtod contract: hex floats, inf/nan, and exponents beyond ±22 use a chunked-power fallback that is not guaranteed correctly rounded in the last ulp.
- Parallel speedup assumes a multi-core batch workload; latency for a single value is the same as serial.
