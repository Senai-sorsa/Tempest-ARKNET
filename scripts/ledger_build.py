"""Results ledger (L2-L4, 2026-12-21): one row per (base, variant) comparison, built from what already exists.

Sources:
- data/kit/rebuild/results.jsonl (every scored cell; the latest row per metric wins).
- Every data/kit/**/score_*.log (the official gate verdict: the RESULT/DONE lines from v3_e_score).
- configs/rebuild/*.toml (the config diff vs the base, and the header note with plan ids).
- docs/plans/MASTER_PLAN.md §7 rows (ids whose row names the variant).

Output: data/kit/ledger.jsonl (gitignored, rebuilt from scratch on every run, so safe to re-run).
Only relative numbers (rel, CI) are kept, never base_mean, so a ledger row cannot carry an absolute Earth-GRAM value.

Kinds:
- seed: only `seed` differs.
- arch / data / training: by the lever keys that differ (bookkeeping keys ignored).
- multi: more than 4 lever keys differ (vs a far ancestor); not a one-lever test.
- post: the variant has no config of its own. It is a model with a post step (mean-swap, lapse map, SimSchaake, ...).
- ref: the base is a reference (Earth-GRAM, station climatology); the row is a standing check, not a change.
- other: no config for the base, or nothing differs.
Locked test-year tables (CMP_y2024/25, CONFIRMATION runs) are skipped.

  python scripts/ledger_build.py            # build
  python scripts/ledger_build.py --selftest
"""
import json, re, sys, tomllib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "data/kit/rebuild/results.jsonl"
OUT = ROOT / "data/kit/ledger.jsonl"
RUNS = ROOT / "data/kit/runs.jsonl"   # tempest/runinfo.py; start records carry `ideas` when TEMPEST_IDEA was set
CFG = ROOT / "configs/rebuild"
MP = ROOT / "docs/plans/MASTER_PLAN.md"

ARCH = re.compile(r"^(width|depth|members|noise|.*head|.*layer|.*block)")
DATA = re.compile(r"(data|input|feature|year|station|bank)")
BOOK = {"eval_every", "keep_last", "patience", "val_rows", "train_only"}   # bookkeeping keys: not a lever
MULTI = 4   # more than this many lever keys differ -> "multi" (not a one-lever test)
SPRINT = re.compile(r"\b(s1\.\d+\w*|s2\.\d+\w*|g\.\d+\w*|GX\d+\w*)")
MPID = re.compile(r"(?:MASTER_PLAN|row)\s+(0[0-9a-z]{2})\b")
TITLE = re.compile(r"^### (?:V3 E: )?(.+?) vs (\S+) - ")
RESULT = re.compile(r"^RESULT (\S+): worse \[(.*)\], target better \[(.*)\]")
DONE = re.compile(r"^DONE (\S+) (PASS|FAIL|TIE)")
# locked test-year tables (2024-26 scores, one-shot confirmations): never enter the ledger. "Earth-GRAM 2024b" is a GRAM version, not a year.
LOCKED = re.compile(r"CMP_y202[4-9]|CONFIRMATION|TEST 202|holdout", re.I)
REF = re.compile(r"^(dev_gram\w*|station_clim|gram\w*|era5\w*|clim\w*)$", re.I)


def strip_tag(name):
    return name[3:] if name.startswith("b5_") else name


def config_for(name, names):
    """(config name or None, is_post). Exact match, else the longest config name that is a prefix of the variant (= a post step on it)."""
    n = strip_tag(name)
    if n in names:
        return n, False
    pre = [c for c in names if n.startswith(c + "_")]
    return (max(pre, key=len), True) if pre else (None, False)


def load_cfg(name, cache={}):
    if name not in cache:
        p = CFG / f"{name}.toml"
        txt = p.read_text(encoding="utf-8")
        head = next((l[1:].strip() for l in txt.splitlines() if l.startswith("#")), "")
        try:
            cache[name] = (tomllib.loads(txt), head)
        except tomllib.TOMLDecodeError:
            cache[name] = ({}, head)
    return cache[name]


def diff(a, b):
    return {k: [a.get(k), b.get(k)] for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}


def kind_of(d, post, have_base):
    if post:
        return "post"
    if not have_base or not d:
        return "other"
    keys = set(d) - BOOK
    if keys == {"seed"}:
        return "seed"
    keys.discard("seed")
    if not keys:
        return "other"
    if len(keys) > MULTI:
        return "multi"
    if any(ARCH.match(k) for k in keys):
        return "arch"
    if any(DATA.search(k) for k in keys):
        return "data"
    return "training"


def parse_logs():
    """{(base, arm): gate dict} from every score log (the newest file wins)."""
    gates = {}
    for p in sorted((ROOT / "data/kit").rglob("score_*.log"), key=lambda p: p.stat().st_mtime):
        base = None
        res = {}
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if (m := TITLE.match(line)) and base is None:
                base = m.group(2)
            elif m := RESULT.match(line):
                res[m.group(1)] = dict(worse=_items(m.group(2)), better=_items(m.group(3)))
            elif (m := DONE.match(line)) and base:
                gates[(base, m.group(1))] = dict(verdict=m.group(2), log=str(p.relative_to(ROOT)).replace("\\", "/"),
                                                 **res.get(m.group(1), {}))
    return gates


def _items(s):
    return [x.strip().strip("'\"") for x in s.split("', '")] if s.strip() else []


def plan_rows():
    rows = []
    for line in MP.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^\| (0[0-9a-z]{2}) \|", line):
            rows.append((m.group(1), line))
    return rows


def run_ideas(path=RUNS):
    """{output or arm name: idea ids} from run records started with TEMPEST_IDEA."""
    by = defaultdict(set)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("ideas"):
                for n in list(r.get("arms") or []) + ([Path(r["out"]).stem] if r.get("out") else []):
                    by[n] |= set(r["ideas"])
    return by


def build(res_path=RES, out_path=OUT, runs_path=RUNS):
    cells = defaultdict(dict)   # (base, variant) -> metric -> row (latest)
    meta = {}
    gate_rows = {}
    with open(res_path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if LOCKED.search(r.get("table", "")):
                continue
            k = (r.get("base"), r.get("variant"))
            if r.get("metric") == "GATE":
                gate_rows[k] = r
                continue
            if r.get("rel") is None or "verdict" not in r:   # value-only rows (miss rates) have no paired rel
                continue
            old = cells[k].get(r["metric"])
            if old is None or r["time"] >= old["time"]:
                cells[k][r["metric"]] = r
            m = meta.setdefault(k, dict(first=r["time"], last=r["time"], n=r.get("n"), exp=r.get("exp"), git=None))
            m["first"] = min(m["first"], r["time"])
            if r["time"] >= m["last"]:
                m.update(last=r["time"], n=r.get("n"), exp=r.get("exp"), git=r.get("git") or m["git"])
    names = {p.stem for p in CFG.glob("*.toml")}
    logs = parse_logs()
    prow = plan_rows()
    rid = run_ideas(runs_path)
    out = []
    for (base, var), cm in cells.items():
        vc, post = config_for(var, names)
        bc, _ = config_for(base, names)
        d, note = {}, ""
        if vc:
            vcfg, note = load_cfg(vc)
            if bc:
                d = diff(load_cfg(bc)[0], vcfg)
        if REF.match(base or ""):
            k = "ref"
        elif vc:
            k = kind_of(d, post, bc is not None)
        else:
            k = "post" if bc or var.startswith(f"{base}_") else "other"
        g = gate_rows.get((base, var))
        gate = (dict(verdict=g["verdict"], worse=g.get("worse", []), better=g.get("better", []), gate=g.get("gate"))
                if g else logs.get((base, var)) or logs.get((strip_tag(base), strip_tag(var))))
        stem = re.sub(r"_s\d+$", "", strip_tag(var))
        ids = sorted({i for i, t in prow if strip_tag(var) in t or (len(stem) > 5 and stem in t)} | set(MPID.findall(note)))
        vs = [c["verdict"] for c in cm.values()]
        out.append(dict(
            base=base, variant=var, n=meta[(base, var)]["n"], exp=meta[(base, var)]["exp"],
            first=meta[(base, var)]["first"], last=meta[(base, var)]["last"], git=meta[(base, var)]["git"],
            kind=k, config=vc, base_config=bc, config_diff=d,
            plan_ids=ids, ideas=sorted(rid.get(var, set()) | rid.get(strip_tag(var), set()) | rid.get(vc or "", set())), sprint_ids=sorted(set(SPRINT.findall(note))), note=note[:240],
            n_better=vs.count("better"), n_worse=vs.count("worse"), n_tie=len(vs) - vs.count("better") - vs.count("worse"),
            gate=gate,
            cells={m: [round(c["rel"], 5), round(c["rel_lo"], 5), round(c["rel_hi"], 5), c["verdict"]]
                   for m, c in sorted(cm.items()) if c.get("rel") is not None}))
    out.sort(key=lambda r: r["last"])
    tmp = Path(str(out_path) + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    tmp.replace(out_path)
    return out


def selftest():
    import tempfile
    assert strip_tag("b5_gx") == "gx"
    names = {"gxs_a_s100", "gxs_a"}
    assert config_for("b5_gxs_a_s100", names) == ("gxs_a_s100", False)
    assert config_for("gxs_a_s100_msw3a", names) == ("gxs_a_s100", True)
    assert config_for("zzz", names) == (None, False)
    assert kind_of({"seed": [1, 2]}, False, True) == "seed"
    assert kind_of({"width": [1, 2], "lr": [1, 2]}, False, True) == "arch"
    assert kind_of({"lr": [1, 2]}, False, True) == "training"
    assert kind_of({"ignore_inputs": [[], ["lat"]]}, False, True) == "data"
    assert kind_of({"derived_weight": [0, 1]}, False, True) == "training"
    assert kind_of({k: [0, 1] for k in "abcdef"}, False, True) == "multi"
    assert kind_of({"seed": [1, 2], "eval_every": [1, 2]}, False, True) == "seed"
    assert kind_of({}, True, True) == "post"
    assert _items("'crps T 0-1 km +1.0%', 'tw spd>q90 0-1 km +1.2%'") == ["crps T 0-1 km +1.0%", "tw spd>q90 0-1 km +1.2%"]
    assert _items("") == []
    m = TITLE.match("### V3 E: a, b vs base1 - DEV 2022-23  (n = 1056)")
    assert m and m.group(2) == "base1"
    with tempfile.TemporaryDirectory() as t:
        rp, op = Path(t) / "r.jsonl", Path(t) / "l.jsonl"
        rows = [dict(time="2026-01-01T00:00:00", base="b", variant="v", n=10, metric="crps u 0-1 km", rel=0.01, rel_lo=0.0, rel_hi=0.02, verdict="tie"),
                dict(time="2026-01-02T00:00:00", base="b", variant="v", n=10, metric="crps u 0-1 km", rel=-0.02, rel_lo=-0.03, rel_hi=-0.01, verdict="better", git="abc"),
                dict(time="2026-01-02T00:00:00", base="b", variant="v", n=10, metric="GATE", verdict="PASS", worse=[], better=["x"], gate="all")]
        rp.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        runs = Path(t) / "runs.jsonl"
        runs.write_text(json.dumps(dict(event="start", kind="train", out="models/rebuild/v.pt", ideas=["student-t"])) + "\n"
                        + json.dumps(dict(event="start", kind="score", arms=["w"], ideas=["x"])) + "\n", encoding="utf-8")
        assert run_ideas(runs) == {"v": {"student-t"}, "w": {"x"}}
        out = build(rp, op, runs)
        assert out[0]["ideas"] == ["student-t"]
        assert len(out) == 1 and out[0]["cells"]["crps u 0-1 km"][3] == "better" and out[0]["n_better"] == 1
        assert LOCKED.search("CMP_y2025 vs V2") and not LOCKED.search("arms vs Earth-GRAM 2024b-MERRA-2 (base) - DEV 2022-23")
        assert out[0]["gate"]["verdict"] == "PASS" and out[0]["git"] == "abc" and "base_mean" not in json.dumps(out[0])
        assert json.loads(op.read_text(encoding="utf-8").splitlines()[0])["variant"] == "v"
    print("ledger_build selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        out = build()
        ks = defaultdict(int)
        for r in out:
            ks[r["kind"]] += 1
        print(f"ledger: {len(out)} pairs -> {OUT.relative_to(ROOT)}; kinds {dict(ks)}; "
              f"with gate {sum(r['gate'] is not None for r in out)}; with plan id {sum(bool(r['plan_ids']) for r in out)}")
