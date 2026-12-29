import random, sys
random.seed(42)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 4_000_000
out = sys.stdout
for _ in range(n):
    lat = random.uniform(-90, 90)
    lon = random.uniform(-180, 180)
    out.write(f"{lat:.6f} {lon:.6f}\n")
