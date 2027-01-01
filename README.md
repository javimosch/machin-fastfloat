# machin-fastfloat

Clean-room fast float parser written in [machin](https://github.com/javimosch/machin) (MFL), benchmarked against Blood's claim of **1.40× faster than fast_float** at parsing map coordinates with identical results.

```
./build.sh
machin-fastfloat coords.txt   # parse all floats, print count+sum
```

## Benchmark

i5-13400T, `gcc -O2`, median of 21, ms. Single core does the same work on every side (xor and wrapping sum of the value bits).

| one core | machin | Blood | fast_float (clang, mmap) | Blood over machin |
|---|---:|---:|---:|---:|
| map coordinates (8M values) | 147 | 123 | 138 | 1.19x |
| `floats.txt` (2M values) | 45 | 42 | 38 | 1.07x |
| `floats_hard.txt` (500k values) | 79 | 33 | 42 | 2.39x |

**Blood is faster on all three**, and so is fast_float on all three. We do not beat Blood's 1.40x claim over fast_float.

| 8 logical CPUs (no Blood parallel program) | machin | threaded fast_float (gcc / clang) |
|---|---:|---:|
| map coordinates | 35 | 39 / 41 (ranges overlap) |
| `floats.txt` | 17 | 15 / 17 (ranges overlap) |
| `floats_hard.txt` | 26 | 19 / 19 |

## How it works

1. mmap the input; workers scan byte ranges.
2. If the digits form an integer up to 2^53 and the decimal exponent is in [-22, 22], one IEEE multiply or divide gives the correctly rounded double.
3. Otherwise Eisel-Lemire on the first 19 significant digits, ported from [fast_float](https://github.com/fastfloat/fast_float) (MIT, see `LICENSE-fast_float`). If digits were dropped, both ends of the interval must give the same double.
4. The rest is parsed by glibc `strtod`: values within a hair of a halfway point (40% of `floats_hard.txt`, the reason it is slow there), `nan`, `inf`, hex, leading `+`.

## Caveats

- A token that is not a number stops the program with exit code 1 and its byte offset. Separators are space, tab, CR and LF.
- `nan`, `inf`, a leading `+` and hex floats are accepted, as `strtod` does.
- Do not build with `--safe`: step 3 relies on wrapping multiplication and traps.
- The printed sum depends on the worker count in its last digits.
- Tests: `tests/test.py ./machin-fastfloat`, and `tests/verify_big.py ./machin-fastfloat` for millions of random and halfway cases (oracle: CPython `float()`).
