#!/usr/bin/env python3
"""Oracle: CPython float() (its own correctly rounded parser, not glibc strtod).
Usage: tests/test.py [path/to/machin-fastfloat]"""
import math, os, random, struct, subprocess, sys, tempfile

BIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "machin-fastfloat")
os.chdir(tempfile.mkdtemp())
os.environ["ASAN_OPTIONS"] = "detect_leaks=0"
fails = 0

def bits(v):
    return "nan" if math.isnan(v) else struct.unpack("<q", struct.pack("<d", v))[0]

def run(data, *args):
    with open("in", "wb") as f:
        f.write(data)
    return subprocess.run([BIN, "in", *args], capture_output=True, text=True, timeout=60)

def check(name, ok, info=""):
    global fails
    if not ok:
        fails += 1
        print("FAIL", name, info)

def values(name, toks, end="\n"):
    p = run(("\n".join(toks) + end).encode(), "dump")
    got = p.stdout.split("\n")[: len(toks)]
    want = [bits(float(t)) for t in toks]
    norm = [("nan" if math.isnan(struct.unpack("<d", struct.pack("<q", int(g)))[0]) else int(g))
            for g in got if g.lstrip("-").isdigit()]
    bad = [t for t, a, b in zip(toks, norm, want) if a != b]
    check(name, p.returncode == 0 and len(norm) == len(want) and not bad,
          f"rc={p.returncode} wrong={len(bad)} e.g. {bad[:3]} {p.stderr[:100]}")

R = random.Random(1)
N = 20000
gens = {
    "lat6": lambda: f"{R.uniform(-180, 180):.6f}",
    "repr": lambda: repr(R.uniform(-1e6, 1e6)),
    "anybits": lambda: repr(struct.unpack("<d", R.getrandbits(64).to_bytes(8, "little"))[0]),
    "long": lambda: f"{R.choice(['', '-'])}{R.randrange(10**R.randint(1, 30))}.{R.randrange(10**R.randint(1, 30))}",
    "exp": lambda: f"{R.randrange(10**R.randint(1, 20))}{R.choice('eE')}{R.choice(['', '+', '-'])}{R.randrange(400)}",
    "edge53": lambda: f"{R.choice(['', '-'])}{2**53 + R.randint(-4, 4)}e{R.randint(-25, 25)}",
}
for name, g in gens.items():
    values(name, [g() for _ in range(N)])
special = ["0", "-0", "-0.0", "-0e5", "0e999999999999999999999", "1e400", "-1e400", "1e-400", "nan", "-nan",
           "inf", "-Infinity", "+1.5", ".5", "5.", "-.5e-3", "0." + "0" * 30 + "1", "1" + "0" * 700,
           "4.9406564584124654e-324", "2.2250738585072011e-308", "1.7976931348623159e308"]
values("special", special)
values("no trailing newline", special, end="")

# accept/reject must agree with float(); nothing may hang
alpha = "0123456789012345.+-eE,xnaif;:"
for i in range(3000):
    t = "".join(R.choice(alpha) for _ in range(R.randint(1, 8)))
    if "x" in t and "0x" in t.lower():
        continue  # hex: strtod accepts it, float() does not
    try:
        want = bits(float(t))
    except ValueError:
        want = None
    for tail in ("\n", ""):
        p = run(("1 " + t + tail).encode(), "dump")
        if want is None:
            check("reject", p.returncode == 1 and "not a number at byte 2" in p.stderr, repr(t))
        else:
            got = p.stdout.split("\n")[1]
            check("accept", p.returncode == 0 and (want == "nan" or int(got) == want), repr(t))
for bad in (b"x\n", b"nan(\n", b"1.5,2.5\n", b"-\n", b"1e\n", b"1\x002\n", b"\xff\n"):
    check("reject fixed", run(bad).returncode == 1, repr(bad))

# parallel (>1 MiB): integer values in fast and slow spellings, so sums are exact
for trial in range(12):
    vals, toks = [], []
    for _ in range(150000):
        v = R.randint(-999, 999)
        vals.append(v)
        toks.append(R.choice([f"{v}", f"{v}.000000", f"{v}e0", f"{v}." + "0" * R.randint(19, 60)]))
    data = R.choice(" \n\t").join(toks) + R.choice(["", "\n"])
    p = run(data.encode())
    check("parallel", p.stdout.startswith(f"count={len(vals)} sum={sum(vals)}"), p.stdout[:60] + p.stderr[:200])
# file ending exactly on a page boundary, last token unterminated
for size in (4096, 8192, 1 << 20, 1 << 21):
    body = ("1.5\n" * (size // 4))[:-4] + "2222"
    p = run(body.encode())
    check("page", p.returncode == 0 and p.stdout.startswith(f"count={size // 4} "), p.stdout + p.stderr[:200])
# bad token in the middle of a parallel run
p = run(b"1.5\n" * 200000 + b"oops\n" + b"2.5\n" * 200000)
check("parallel reject", p.returncode == 1 and "at byte 800000" in p.stderr, p.stderr)

print("failures:", fails)
sys.exit(1 if fails else 0)
