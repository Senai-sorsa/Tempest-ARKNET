"""Own-model means per variant and cell from results.jsonl (DEV n=1056 only), as % change against t1_base.
Reads recorded scores only. Prints relative numbers only. Rows with 2024 in the table name and GRAM variants are skipped."""
import json, sys, collections
P = "data/kit/rebuild/results.jsonl"
A = collections.defaultdict(dict); T = {}
seen = collections.defaultdict(set)
for x in open(P, encoding="utf8"):
    try: r = json.loads(x)
    except ValueError: continue
    if r.get("n") != 1056 or "base_mean" not in r or r.get("rel") is None or "2024" in str(r.get("table", "")): continue
    m = r["metric"]
    seen[(r["base"], m)].add(round(r["base_mean"], 5))
    for name, v in ((r["base"], r["base_mean"]), (r["variant"], r["base_mean"] * (1 + r["rel"]))):
        if "gram" in name.lower() or "m2clim" in name: continue
        A[name].setdefault(m, v); T.setdefault(name, r["time"][:10])

def table(ref, names, cells):
    print("%-44s %-10s" % ("model", "date"), *["%8s" % c[:16].replace("crps ", "").replace(" km", "").replace("vario", "va") for c in cells])
    for n in names:
        if n not in A: print(n, "absent"); continue
        print("%-44s %-10s" % (n[:44], T[n]), *["%8.2f" % (100 * (A[n][c] / A[ref][c] - 1)) if c in A[n] and c in A[ref] else "%8s" % "-" for c in cells])

if __name__ == "__main__":
    print("models", len(A)); bad = {k: v for k, v in seen.items() if len(v) > 1 and "gram" not in k[0]}
    print("bases with more than one mean:", len(bad), list(bad.items())[:12])
    print(sorted(((T[n], n, len(A[n])) for n in A))[:400] if "-l" in sys.argv else "")
