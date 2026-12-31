# machin-fastfloat

Clean-room fast float parser written in [machin](https://github.com/javimosch/machin) (MFL), benchmarked against Blood's claim of **1.40× faster than fast_float** at parsing map coordinates with identical results.

```
./build.sh
machin-fastfloat coords.txt   # parse all floats, print count+sum
```

## Benchmark

On 8M map coordinates (6 decimals, 85 MB), one core, same work (xor and wrapping sum of the value bits), i5-13400T, median of 21: Blood 124 ms, fast_float (mmap, clang) 139 ms, machin-fastfloat 141 ms (`-O2`, as `build.sh`; a measurement harness with the same parser, the shipped program takes 146 ms and prints a plain sum). **Blood is 1.14x faster; we do not beat its 1.40x claim over fast_float.** On 8 logical CPUs machin takes 39 ms and a threaded fast_float 39 ms: a tie.

On Blood's own float corpora the long mantissas go to `strtod`, and machin is much slower:

| one core, ms | machin | Blood | fast_float (clang, mmap) |
|---|---:|---:|---:|
| `floats.txt` (2M values) | 162 | 45 | 40 |
| `floats_hard.txt` (500k values) | 116 | 35 | 43 |

On 8 logical CPUs: 52 ms vs 17 ms (threaded fast_float) on `floats.txt`, 40 ms vs 22 ms on `floats_hard.txt`. Blood has no parallel float program.

## How it works

1. mmap the input; workers scan byte ranges.
2. If the digits form an integer up to 2^53 and the decimal exponent is in [-22, 22], one IEEE multiply or divide gives the correctly rounded double.
3. Anything else is copied and parsed by glibc `strtod`.

## Caveats

- A token that is not a number stops the program with exit code 1 and its byte offset. Separators are space, tab, CR and LF.
- `nan`, `inf`, a leading `+` and hex floats are accepted, as `strtod` does.
- The printed sum depends on the worker count in its last digits.
- Tests: `tests/test.py ./machin-fastfloat` (oracle: CPython `float()`).
