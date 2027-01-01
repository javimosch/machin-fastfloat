#!/usr/bin/env python3
"""Large differential run against CPython float(), through `dump` mode.
Usage: tests/verify_big.py BIN [--millions N] [--seed S] [corpus files...]
Random doubles and digit strings, exact halfway points between adjacent doubles
(and their neighbours, also cut to 17..40 digits), every decimal exponent with
extreme mantissas, and every token of the corpus files given."""
import argparse, array, math, os, random, struct, subprocess, sys, tempfile
from decimal import Decimal, getcontext

getcontext().prec = 1200  # halfway points of subnormals have about 770 digits
ap = argparse.ArgumentParser()
ap.add_argument("bin")
ap.add_argument("--millions", type=float, default=1.0, help="tokens per random category")
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("corpora", nargs="*")
a = ap.parse_intermixed_args()
os.environ.setdefault("ASAN_OPTIONS", "detect_leaks=0")
os.environ.setdefault("UBSAN_OPTIONS", "halt_on_error=1:print_stacktrace=1")
R = random.Random(a.seed)
tmp = os.path.join(tempfile.mkdtemp(), "in")
total = bad_total = 0


def dbl(b):
    return struct.unpack("<d", b.to_bytes(8, "little"))[0]


def check(toks):
    """returns the tokens whose bits differ from float()"""
    with open(tmp, "w") as f:
        f.write("\n".join(toks) + "\n")
    p = subprocess.run([a.bin, tmp, "dump"], capture_output=True)
    out = p.stdout.split(b"\n")
    if p.returncode != 0 or p.stderr or len(out) < len(toks) + 1:
        sys.exit(f"run failed rc={p.returncode} {p.stderr[:2000]!r}")
    got = array.array("q", map(int, out[: len(toks)]))
    want = array.array("d", map(float, toks))
    wb = array.array("q", want.tobytes())
    return [t for t, g, w, v in zip(toks, got, wb, want)
            if g != w and not (math.isnan(v) and math.isnan(dbl(g % 2**64)))]


def run(name, gen, chunk=200000):
    global total, bad_total
    n, bad, batch = 0, [], []
    for t in gen:
        batch.append(t)
        if len(batch) == chunk:
            bad += check(batch); n += len(batch); batch = []
    if batch:
        bad += check(batch); n += len(batch)
    total += n
    bad_total += len(bad)
    print(f"{name:12s} {n:9d} wrong={len(bad)} {bad[:3]}", flush=True)


N = int(a.millions * 1e6)
sign = lambda: "-" if R.random() < 0.5 else ""
digits = lambda lo, hi: "".join(R.choices("0123456789", k=R.randint(lo, hi)))

run("anybits", (repr(dbl(R.getrandbits(64))) for _ in range(N)))
run("g17_19", (f"{dbl(R.getrandbits(64)):.{R.randint(16, 18)}e}" for _ in range(N)))
run("digits_exp", (f"{sign()}{digits(1, 22)}e{R.randint(-365, 330)}" for _ in range(N)))
run("long_dec", (f"{sign()}{digits(1, 25)}.{digits(1, 40)}" for _ in range(N)))
run("w19_exp", (f"{R.randrange(10**18, 10**19)}e{R.randint(-362, 310)}" for _ in range(N)))
run("subnormal", (f"{sign()}{R.randrange(1, 10**19)}e{R.randint(-345, -300)}" for _ in range(N)))
run("zeros", (f"{sign()}{'0' * R.randint(0, 30)}.{'0' * R.randint(0, 400)}{digits(1, 30)}e{R.randint(-50, 420)}"
              for _ in range(N // 5)))


def halfway(count):
    for i in range(count):
        kind = i % 5
        if kind == 0:
            b = R.randrange(0, 0x7FEFFFFFFFFFFFFF)
        elif kind == 1:  # subnormals and the smallest normals
            b = R.randrange(0, 1 << 54)
        elif kind == 2:  # around powers of two
            b = (R.randrange(1, 2047) << 52) + R.randint(-2, 1)
        elif kind == 3:  # midpoints with few digits: round-to-even range
            b = struct.unpack("<Q", struct.pack("<d", float(R.randrange(2**52, 2**63))))[0]
        else:
            x = R.randrange(2**53, 2**54) / 2 ** R.randint(0, 12)
            b = struct.unpack("<Q", struct.pack("<d", x))[0]
        m = (Decimal(dbl(b)) + Decimal(dbl(b + 1))) / 2
        _, d, e = m.as_tuple()
        d = "".join(map(str, d))
        yield f"{d}e{e}"
        yield f"{d}0000000001e{e - 10}"
        yield f"{int(d) - 1}9999999999e{e - 10}"
        for k in (17, 18, 19, 20, R.randint(21, 40)):
            if len(d) > k:
                c, ce = int(d[:k]), e + len(d) - k
                yield f"{c}e{ce}"
                yield f"{c + 1}e{ce}"


run("halfway", halfway(N // 5))

WS = [1, 2, 3, 5, 7, 9, 2**53 - 1, 2**53, 2**53 + 1, 2**53 + 3, 2**63 - 1, 2**63, 2**63 + 1,
      10**18, 10**19 - 1, 10**19, 10**19 + 1, 18446744073709551615, 18446744073709551616,
      9999999999999999999999]
run("every_exp", (f"{s}{w}e{q}" for q in range(-370, 330) for w in WS + [10**k for k in range(1, 18)]
                  for s in ("", "-")))
run("huge_exp", (f"{s}{d}e{e}" for s in ("", "-") for d in ("0", "1", "0.0001", "9" * 30)
                 for e in (99999, 100000, 100001, -99999, -100000, -100001, 10**20, -(10**20))))

for path in a.corpora:
    with open(path) as f:
        toks = f.read().split()
    run(os.path.basename(path), iter(toks), chunk=500000)

print(f"TOTAL {total} wrong={bad_total}")
sys.exit(1 if bad_total else 0)
