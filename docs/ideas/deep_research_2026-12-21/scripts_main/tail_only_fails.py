"""How many gate FAILs rest only on tail (tw) cells? Reads the RESULT lines of the score logs under data/kit/v3 (read only)."""
import re, ast, collections, pathlib
n = collections.Counter(); cells = collections.Counter(); rows = {}
for p in sorted(pathlib.Path("data/kit/v3").rglob("*.log")):
    if p.stat().st_size > 5e6: continue
    for m in re.finditer(r"^RESULT (\S+): worse (\[.*?\]), target better (\[.*?\])", p.read_text(encoding="utf-8", errors="replace"), re.M):
        w, b = ast.literal_eval(m[2]), ast.literal_eval(m[3]); rows[(m[1], m[2], m[3])] = (p.name, w, b)
for (a, *_), (f, w, b) in rows.items():
    if not w: n["not a FAIL"] += 1; continue
    k = "only tail" if all(x.startswith("tw") for x in w) else "tail and other" if any(x.startswith("tw") for x in w) else "no tail"
    n["FAIL " + k] += 1
    if k == "only tail": cells.update(re.sub(r" [+-][\d.]+%$", "", x) for x in w); print(f"{a:44s} {'TARGET BETTER' if b else '':14s}", w, b)
print(dict(n)); print(cells.most_common())
