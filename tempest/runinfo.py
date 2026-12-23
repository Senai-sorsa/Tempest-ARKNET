"""Run records (V3 0wl): what produced every train / bench / pool / score output.

    with runinfo.record("train", out_path, inputs=(data, config), config=cfg, seed=cfg.get("seed")) as rec:
        ...                         # rec["result"] = {...} adds fields to the end record

Each run writes two JSON records (event "start" and "end", same "run" id) to three places: one `RUN {...}` line on stdout
(lands in the run's own log), `<out>.run.jsonl` next to the output, and the central append-only data/kit/runs.jsonl.
A record holds the git commit and dirty files, argv, input fingerprints, the resolved config and its sha256, seed,
library versions, duration and exit status. Paths are repo-relative or ~-relative; no host or user names are written.
Logging never changes outputs or RNG state, and a failure to write a record only prints a warning.
TEMPEST_IDEA=<id>[,<id>] (opt-in) tags the record with ids from docs/ideas/ideas.jsonl, so runs can be grouped by idea.
TEMPEST_RUNINFO=0 turns it off. Self-check: python -m tempest.runinfo
"""
import datetime, hashlib, json, os, subprocess, sys, time, uuid
from contextlib import contextmanager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CENTRAL = os.path.join(ROOT, "data", "kit", "runs.jsonl")
FULL_HASH_MAX = 512 * 2 ** 20     # files up to this size get a full sha256 (checkpoints, benches); larger ones a sampled one
_GIT = None


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def rel(p):
    """Repo-relative path if under the repo, else ~-relative, else unchanged (keeps user names out of the records)."""
    if not isinstance(p, str) or not p:
        return p
    a, home = os.path.abspath(p), os.path.expanduser("~")
    if a == ROOT or a.startswith(ROOT + os.sep):
        return os.path.relpath(a, ROOT).replace(os.sep, "/")
    if a.startswith(home + os.sep):
        return "~/" + os.path.relpath(a, home).replace(os.sep, "/")
    return p


def _arg(x):
    return rel(x) if os.path.exists(x) else x.replace(os.path.expanduser("~"), "~")


def git_state():
    """{commit, dirty, dirty_files}; cached per process. commit is None outside a git checkout (e.g. a cluster payload)."""
    global _GIT
    if _GIT is None:
        def g(*a):
            try:
                return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
            except Exception:
                return ""
        dirty = [ln[3:] for ln in g("status", "--porcelain", "--untracked-files=no").splitlines() if ln.strip()]   # no strip(): col 1 is a status flag
        _GIT = dict(commit=g("rev-parse", "--short=12", "HEAD").strip() or None, dirty=len(dirty), dirty_files=dirty[:20])
    return _GIT


def fingerprint(p):
    """{path, size, mtime, sha256, full}. Files over FULL_HASH_MAX hash 3 x 4 MB (start, middle, end) plus the size."""
    if not isinstance(p, str) or not os.path.isfile(p):
        return None
    st, h = os.stat(p), hashlib.sha256()
    full = st.st_size <= FULL_HASH_MAX
    with open(p, "rb") as f:
        if full:
            for b in iter(lambda: f.read(2 ** 22), b""):
                h.update(b)
        else:   # shortcut: sampled hash tells files apart, it does not prove two large files equal; use a full hash for pinning
            h.update(str(st.st_size).encode())
            for off in (0, st.st_size // 2, max(st.st_size - 2 ** 22, 0)):
                f.seek(off); h.update(f.read(2 ** 22))
    return dict(path=rel(p), size=st.st_size, mtime=datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
                sha256=h.hexdigest(), full=full)


def _versions():
    v = {"python": sys.version.split()[0]}
    for m in ("numpy", "torch", "onnxruntime", "pandas"):
        if m in sys.modules:
            v[m] = getattr(sys.modules[m], "__version__", "?")
    t = sys.modules.get("torch")
    try:
        if t is not None and t.cuda.is_available():
            v["gpu"] = t.cuda.get_device_name(0)
    except Exception:
        pass
    return v


def _write(r, out):
    line = json.dumps(r, default=str)
    print("RUN " + line, flush=True)
    for f in ([out + ".run.jsonl"] if isinstance(out, str) and out else []) + [CENTRAL]:
        try:
            os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
            with open(f, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError as e:
            print(f"runinfo: could not append to {rel(f)}: {e}", flush=True)


@contextmanager
def record(kind, out=None, inputs=(), config=None, seed=None, **extra):
    """kind e.g. 'train'; out = output file path (or None: central log only); inputs = paths to fingerprint."""
    if os.environ.get("TEMPEST_RUNINFO") == "0":
        yield {}
        return
    rid, t0 = uuid.uuid4().hex[:12], time.time()
    rec = dict(run=rid, event="start", kind=kind, out=rel(out), time=_now(), git=git_state(), argv=[_arg(x) for x in sys.argv],
               inputs=[fingerprint(p) or rel(p) for p in inputs if p], seed=seed, slurm_job=os.environ.get("SLURM_JOB_ID"), **extra)
    if os.environ.get("TEMPEST_IDEA"):
        rec["ideas"] = [i.strip() for i in os.environ["TEMPEST_IDEA"].split(",") if i.strip()]
    if config is not None:
        rec["config"] = config
        rec["config_sha256"] = hashlib.sha256(json.dumps(config, sort_keys=True, default=str).encode()).hexdigest()
    try:
        _write(rec, out)
    except Exception as e:   # a record must never stop a run
        print(f"runinfo: start record failed: {e}", flush=True)
    res, status = {}, "ok"
    try:
        yield res
    except SystemExit as e:
        if e.code not in (0, None):
            status = f"SystemExit: {e.code}"[:500]
        raise
    except BaseException as e:
        status = f"{type(e).__name__}: {e}"[:500]
        raise
    finally:
        try:
            _write(dict(run=rid, event="end", kind=kind, out=rel(out), time=_now(), seconds=round(time.time() - t0, 1), status=status,
                        output=fingerprint(out), versions=_versions(), **res), out)
        except Exception as e:
            print(f"runinfo: end record failed: {e}", flush=True)


if __name__ == "__main__":
    import tempfile
    d = tempfile.mkdtemp()
    out, CENTRAL = os.path.join(d, "x.npz"), os.path.join(d, "central.jsonl")
    os.environ["TEMPEST_IDEA"] = "studt-noise, wind-vec"
    with record("selftest", out, inputs=(__file__,), config={"lr": 4e-4}, seed=1) as r:
        open(out, "wb").write(b"abc"); r["verdict"] = "PASS"
    os.environ.pop("TEMPEST_IDEA")
    try:
        with record("selftest", out):
            raise ValueError("boom")
    except ValueError:
        pass
    rows = [json.loads(x) for x in open(out + ".run.jsonl", encoding="utf-8")]
    assert [x["event"] for x in rows] == ["start", "end", "start", "end"] and rows[0]["run"] == rows[1]["run"] != rows[2]["run"]
    assert rows[0]["ideas"] == ["studt-noise", "wind-vec"] and "ideas" not in rows[2]
    assert rows[1]["status"] == "ok" and rows[1]["verdict"] == "PASS" and rows[3]["status"] == "ValueError: boom"
    assert rows[1]["output"]["sha256"] == hashlib.sha256(b"abc").hexdigest() and rows[0]["inputs"][0]["full"]
    assert len(open(CENTRAL, encoding="utf-8").readlines()) == 4 and rel(__file__) == "tempest/runinfo.py"
    assert all(not f.startswith(("esults", "empest", "cripts")) for f in git_state()["dirty_files"]), git_state()
    print("runinfo selftest ok")
