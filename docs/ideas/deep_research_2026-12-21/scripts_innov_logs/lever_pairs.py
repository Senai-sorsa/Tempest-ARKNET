"""Which non-default training levers never met in one config? Baseline = most common value per key over the V3 configs (gx*/gxs*). Seeds and paths left out. Meeting in a config does not say it was scored."""
import tomllib, glob, os, collections, itertools
C = {}
for f in glob.glob("configs/rebuild/gx*.toml"):
    d = tomllib.load(open(f, "rb")); C[os.path.basename(f)[:-5]] = {k: v for a, b in d.items() for k, v in (b.items() if isinstance(b, dict) else [(a, b)]) if isinstance(v, (int, float, bool, str))}
keys = {k for c in C.values() for k in c}; skip = ("seed", "out", "init", "path", "name", "data", "bank", "resume", "log")
keys = [k for k in keys if not any(s in k for s in skip)]; val = {k: [str(c.get(k, "-")) for c in C.values()] for k in keys}
base = {k: collections.Counter(v).most_common(1)[0][0] for k, v in val.items()}; on = {k: {n for n, c in C.items() if str(c.get(k, "-")) != base[k]} for k in keys}
use = sorted((k for k in keys if len(on[k]) >= 3), key=lambda k: -len(on[k])); print(len(C), "configs; levers off their usual value in >= 3:", ", ".join(f"{k} {len(on[k])}" for k in use))
P = list(itertools.combinations(use, 2)); no = [(a, b) for a, b in P if not on[a] & on[b]]; print(len(P), "pairs,", len(no), "never together")
for k in use: print(k, "| never with:", ", ".join(b if a == k else a for a, b in no if k in (a, b)))
