"""V3 s1.62: Grace payload list + checks (wrapped by v3_grace_payload.sh). Locally builds the file list; on Grace re-checks it.
  python scripts/global/v3_check_payload.py list [ITEM ...] [--out DIR]   dry-run unless --out (DIR must not exist)
  python scripts/global/v3_check_payload.py check DIR/payload.json         on Grace: sizes, sha256, max year
  python scripts/global/v3_check_payload.py parity FP32.log BF16.log        s1.65: the Grace smoke rule (v3_grace_smoke.slurm)
  python scripts/global/v3_check_payload.py --test
ITEMs are repo-relative files or folders (default: the GX22le pair + its data + the F1a fp16 cache). Added automatically:
an overlay npz's base_npz (same file name next to it, as train._base_path finds it on Grace) and every data/ or models/
path a .toml item names (e.g. depart_bank). Refused: any path or npz year above 2023, locked / token / cookie files,
dl_gruan, .git, .venv, archive. --out writes files.txt (rsync --files-from), payload.json (size, sha256, max year) and
code.tar.gz (git archive HEAD: the committed tree, not the working copy).
s1.64 freeze: payload.json also lists the sbatch templates with their default variables, each config's seeds / members /
steps, the expected output files and the s1.63 parity numbers (V3_GRACE_PARITY_s1_63.txt). The user reviews it before upload."""
import argparse, hashlib, json, ntpath, os, re, subprocess, sys, tomllib
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAX_YEAR = 2023
DEFAULT = ["configs/rebuild/gx22le_s100.toml", "configs/rebuild/gx22le_s200.toml",
           "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz", "data/kit/v3/f1a/cache_f16_s1_31"]
JOBS = ["scripts/global/v3_grace_gx22le.slurm", "scripts/global/v3_grace_f1a.slurm", "scripts/global/v3_grace_smoke.slurm"]
PARITY = {"ref": "docs/plans/V3_GRACE_PARITY_s1_63.txt", "rule": "4-member mean at step 50 within 1 %",
          "gpu_step50": {"train": 1.4496, "val": 1.1291}, "cpu_step50": {"train": 1.4529, "val": 1.1284}}
BAD = re.compile(r"(202[4-9]|locked_|nexrad_nvw_t3|gruan_cookie|token|\.cdsapirc|dl_gruan|(^|/)\.git/|(^|/)\.venv/|(^|/)archive/)", re.I)


def norm(p):
    return os.path.relpath(os.path.abspath(os.path.join(ROOT, p)), ROOT).replace("\\", "/")


def npz_year(path):
    """max year in an npz (year / years / row_time / time_utc member), per-year cache files by name; None if none."""
    z = np.load(path, allow_pickle=False)
    ys = []
    for k in ("year", "years"):
        if k in z.files and z[k].size:
            ys.append(int(np.max(z[k])))
    for k in ("row_time", "time_utc"):
        if k in z.files and z[k].size and not ys:
            ys.append(int(np.max(np.asarray(z[k], "datetime64[Y]").astype(int) + 1970)))
    m = re.fullmatch(r"(\d{4})\.npz", os.path.basename(path))
    if m:
        ys.append(int(m.group(1)))
    return max(ys) if ys else None


def expand(items):
    """-> sorted repo-relative files, with overlay bases and config-named data files added."""
    out, todo = set(), [norm(i) for i in items]
    while todo:
        p = todo.pop()
        a = os.path.join(ROOT, p)
        if os.path.isdir(a):
            todo += [norm(os.path.join(p, f)) for f in os.listdir(a)]
            continue
        if not os.path.isfile(a):
            raise SystemExit(f"missing {p}")
        if p in out:
            continue
        out.add(p)
        if p.endswith(".npz"):
            z = np.load(a, allow_pickle=False)
            if "base_npz" in z.files:
                st = str(z["base_npz"])
                alt = norm(os.path.join(os.path.dirname(p), ntpath.basename(st)))
                if not os.path.isfile(os.path.join(ROOT, alt)):
                    raise SystemExit(f"{p}: base {st} is not next to the overlay ({alt}); train._base_path would fail on Grace")
                todo.append(alt)
        if p.endswith(".toml"):
            def walk(v):
                if isinstance(v, dict):
                    for x in v.values():
                        yield from walk(x)
                elif isinstance(v, list):
                    for x in v:
                        yield from walk(x)
                elif isinstance(v, str) and v.startswith(("data/", "models/")) and os.path.exists(os.path.join(ROOT, v)):
                    yield v
            todo += [norm(v) for v in walk(tomllib.load(open(a, "rb")))]
    return sorted(out)


def check_files(files, sha=False):
    rows, bad = {}, []
    for p in files:
        if BAD.search(p):
            bad.append(f"{p}: forbidden path")
            continue
        a = os.path.join(ROOT, p)
        r = {"size": os.path.getsize(a)}
        if p.endswith(".npz"):
            r["max_year"] = npz_year(a)
            r["overlay"] = "base_npz" in np.load(a, allow_pickle=False).files
            if r["max_year"] is not None and r["max_year"] > MAX_YEAR:
                bad.append(f"{p}: year {r['max_year']} > {MAX_YEAR}")
        if sha:
            h = hashlib.sha256()
            with open(a, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    h.update(b)
            r["sha256"] = h.hexdigest()
        rows[p] = r
    return rows, bad


def freeze(files):
    """s1.64: sbatch defaults, config seeds and expected outputs for the frozen payload."""
    jobs = {}
    for j in JOBS:
        txt = open(os.path.join(ROOT, j), encoding="utf-8").read()
        jobs[j] = {"defaults": dict(re.findall(r"^(\w+)=\$\{\1:-(.*)\}$", txt, re.M)),
                   "sbatch": re.findall(r"^#SBATCH (.+?)\s*$", txt, re.M)}
    cfgs, outs = {}, []
    for f in files:
        if f.endswith(".toml"):
            c = tomllib.load(open(os.path.join(ROOT, f), "rb"))
            seed, mem = int(c.get("seed", 0)), int(c.get("members", 1))
            cfgs[f] = {"seed": seed, "members": mem, "member_seeds": list(range(seed, seed + mem)), "steps": c.get("steps")}
            outs.append(f"runs/v3_grace/{os.path.splitext(os.path.basename(f))[0]}.pt")
    dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.split("\n")
    return {"jobs": jobs, "configs": cfgs, "expected_outputs": outs + ["data/kit/v3/f1a/<TAG>.json (f1a_train.py)"],
            "parity": PARITY, "dirty_tracked": [l[3:] for l in dirty if l.strip()]}


def crlf_members(tgz):
    """Shell / slurm / python files in the tarball that contain a carriage return (they break bash and sbatch on Grace)."""
    import tarfile
    with tarfile.open(tgz) as t:
        return [m.name for m in t.getmembers() if m.isfile() and m.name.endswith((".sh", ".slurm", ".py")) and b"\r" in t.extractfile(m).read()]


def cmd_list(items, out):
    files = expand(items or DEFAULT)
    rows, bad = check_files(files, sha=bool(out))
    for p, r in rows.items():
        yr = f"  (max year {r['max_year']})" if r.get("max_year") else "  (overlay: years from its base)" if r.get("overlay") else "  (npz with no year field: check its build note)" if p.endswith(".npz") else ""
        print(f"{r['size'] / 2**20:10.1f} MB  {p}{yr}")
    tot = sum(r["size"] for r in rows.values())
    print(f"{len(rows)} files, {tot / 2**30:.2f} GB total")
    if bad:
        raise SystemExit("REFUSED:\n  " + "\n  ".join(bad))
    if out:
        if os.path.exists(out):
            raise SystemExit(f"{out} exists: never overwritten")
        os.makedirs(out)
        head = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        tgz = os.path.abspath(os.path.join(out, "code.tar.gz"))
        # autocrlf off: git archive applies the checkout eol (CRLF on Windows) and sbatch refuses DOS line breaks
        subprocess.run(["git", "-C", ROOT, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=tar.gz", "-o", tgz, head], check=True)
        if crlf_members(tgz):
            raise SystemExit(f"code.tar.gz has CRLF scripts: {crlf_members(tgz)[:5]}")
        open(os.path.join(out, "files.txt"), "w", newline="\n").write("\n".join(rows) + "\n")
        json.dump({"commit": head, "max_year": MAX_YEAR, "files": rows, **freeze(rows)}, open(os.path.join(out, "payload.json"), "w"), indent=1)
        print(f"wrote {out}/files.txt, payload.json, code.tar.gz (commit {head[:10]})")
    else:
        print("dry-run: nothing written")


def cmd_check(js):
    d = json.load(open(js))
    rows, bad = check_files(list(d["files"]), sha=True)
    for p, r in rows.items():
        want = d["files"][p]
        if r["size"] != want["size"] or r.get("sha256") != want.get("sha256"):
            bad.append(f"{p}: size / sha256 differs from {js}")
    if bad:
        raise SystemExit("CHECK FAILED:\n  " + "\n  ".join(bad))
    print(f"payload ok: {len(rows)} files match {js} (commit {d['commit'][:10]}), max year <= {MAX_YEAR}")


def step_means(log, step):
    """4-member mean (train, val) at `step` from train.py lines 'member k  step N  train X  val Y'; None if a member is missing."""
    rows = [(float(t), float(v)) for n, t, v in re.findall(r"^member \d+\s+step\s+(\d+)\s+train ([\d.]+)\s+val ([\d.]+)",
                                                           open(log, encoding="utf-8", errors="replace").read(), re.M) if int(n) == step]
    return tuple(float(np.mean(c)) for c in zip(*rows)) if len(rows) == 4 else None


def cmd_parity(fp32_log, bf16_log, tol=0.01, amp_tol=1e-3):
    """Handoff section 5: step-50 4-member means of both runs within 1 % of the RTX 5070 reference; bf16 within 1e-3 of fp32."""
    ref, bad, got = PARITY["gpu_step50"], [], {}
    for name, log in (("fp32", fp32_log), ("bf16", bf16_log)):
        m, m1 = step_means(log, 50), step_means(log, 1)
        if m is None:
            bad.append(f"{name}: no 4-member step-50 lines in {log}")
            continue
        got[name] = m
        print(f"{name}: step 1 train/val {m1[0]:.4f}/{m1[1]:.4f} (reported only)  step 50 {m[0]:.4f}/{m[1]:.4f}" if m1 else f"{name}: step 50 {m[0]:.4f}/{m[1]:.4f}")
        for k, x in zip(("train", "val"), m):
            if abs(x / ref[k] - 1) > tol:
                bad.append(f"{name} step-50 {k} {x:.4f} is {100 * (x / ref[k] - 1):+.2f} % from {ref[k]} (limit {100 * tol:.0f} %)")
    if len(got) == 2 and max(abs(a - b) for a, b in zip(got["fp32"], got["bf16"])) > amp_tol:
        bad.append(f"bf16 vs fp32 differ by more than {amp_tol}: run g.04 with AMP=--no-amp (fp32) and note the cost")
    if bad:
        raise SystemExit("PARITY FAIL:\n  " + "\n  ".join(bad))
    print(f"PARITY PASS: step-50 means within {100 * tol:.0f} % of {ref['train']}/{ref['val']}, bf16 within {amp_tol} of fp32")


def selftest():
    import tempfile
    assert BAD.search("data/raw/locked_2024_26/x") and BAD.search("data/raw/gruan_cookie.txt") and BAD.search("a/.git/config")
    assert BAD.search("data/kit/x_2025.npz") and not BAD.search("data/kit/v3/f1a/cache_f16_s1_31/2021.npz")
    with tempfile.TemporaryDirectory(dir=os.path.join(ROOT, "data") if os.path.isdir(os.path.join(ROOT, "data")) else None) as t:
        rel = norm(t)
        np.savez(os.path.join(t, "base.npz"), year=np.array([2001, 2023]), cond=np.zeros((2, 1)))
        np.savez(os.path.join(t, "ov.npz"), base_npz=np.array(r"C:\far\away\base.npz"), cond=np.ones((2, 1)))
        np.savez(os.path.join(t, "late.npz"), row_time=np.array(["2022-01-01", "2024-06-01"], "datetime64[ns]"))
        open(os.path.join(t, "c.toml"), "w").write(f'bank = "{rel}/ov.npz"\nx = 1\n')
        f = expand([f"{rel}/c.toml"])
        assert f == sorted([f"{rel}/c.toml", f"{rel}/ov.npz", f"{rel}/base.npz"]), f
        rows, bad = check_files(f, sha=True)
        assert not bad and rows[f"{rel}/base.npz"]["max_year"] == 2023 and len(rows[f"{rel}/ov.npz"]["sha256"]) == 64
        js = os.path.join(t, "payload.json")
        json.dump({"commit": "0" * 40, "files": rows}, open(js, "w"))
        cmd_check(js)                                     # unchanged files pass
        np.savez(os.path.join(t, "base.npz"), year=np.array([2001, 2022]), cond=np.zeros((2, 1)))
        try:
            cmd_check(js)
            raise AssertionError("a changed file passed check")
        except SystemExit as e:
            assert "differs" in str(e)
        fz = freeze(f)
        assert fz["configs"][f"{rel}/c.toml"] == {"seed": 0, "members": 1, "member_seeds": [0], "steps": None}
        g = fz["jobs"]["scripts/global/v3_grace_gx22le.slurm"]
        assert g["defaults"]["CFG1"] == "configs/rebuild/gx22le_s200.toml" and g["defaults"]["CKPT"] == "500" and "--array=0-1" in g["sbatch"]
        assert fz["jobs"]["scripts/global/v3_grace_f1a.slurm"]["defaults"]["CACHE"] == "data/kit/v3/f1a/cache_f16_s1_31"
        _, bad = check_files([f"{rel}/late.npz"])
        assert bad and "2024" in bad[0]
        os.makedirs(os.path.join(t, "cache")); np.savez(os.path.join(t, "cache", "2024.npz"), x=np.zeros(1))
        assert npz_year(os.path.join(t, "cache", "2024.npz")) == 2024
        def log(name, tr, va):
            f = os.path.join(t, name)
            open(f, "w").write("".join(f"member {k}  step     50  train {tr + d:.4f}  val {va - d:.4f}  lr 0\n" for k, d in zip(range(1, 5), (-.002, .002, -.001, .001))))
            return f
        cmd_parity(log("a.log", 1.4496, 1.1291), log("b.log", 1.4500, 1.1290))
        assert step_means(log("c.log", 1.0, 1.0), 50) == (1.0, 1.0) and step_means(log("d.log", 1.0, 1.0), 1) is None
        for tr, va, why in ((1.48, 1.1291, "train"), (1.4496, 1.1291 * 1.008, "bf16 vs fp32")):
            try:
                cmd_parity(log("a.log", 1.4496, 1.1291), log("e.log", tr, va))
                raise AssertionError("a bad smoke passed parity")
            except SystemExit as e:
                assert why in str(e), e
        import io, tarfile
        for body, want in ((b"#!/bin/bash\necho ok\n", []), (b"#!/bin/bash\r\necho ok\r\n", ["j.slurm"])):
            with tarfile.open(os.path.join(t, "c.tar.gz"), "w:gz") as z:
                ti = tarfile.TarInfo("j.slurm"); ti.size = len(body); z.addfile(ti, io.BytesIO(body))
            assert crlf_members(os.path.join(t, "c.tar.gz")) == want
    print("v3_check_payload selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["list", "check", "parity"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test or a.cmd is None:
        return selftest()
    if a.cmd == "list":
        cmd_list(a.args, a.out)
    elif a.cmd == "parity":
        if len(a.args) != 2:
            sys.exit("parity needs FP32.log BF16.log")
        cmd_parity(*a.args)
    else:
        if len(a.args) != 1:
            sys.exit("check needs one payload.json")
        cmd_check(a.args[0])


if __name__ == "__main__":
    main()
