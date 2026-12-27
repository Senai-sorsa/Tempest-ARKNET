"""Priority, multi-lane, detached job dispatcher for one Windows PC. Standard library only. The old enqueue.sh / keep.sh stay as they are;
do not run both queues at once: they do not see each other's jobs.

usage (repo root, .venv/Scripts/python scripts/queue/dispatch.py ...):
  add --id X --lane gpu --priority 1_TIER0 --out STEM --cmd 'BASH STRING' [--idea-id I] [--plan-row R] [--threads N] [--ram-gb G]
      [--max-hours H] [--depends-on A,B] [--env K=V ...] [--order N | --front] [--artifact FILE] [--cells REGEX] [--logs F,G] [--cards A,B]
  add --json '{...}'       the same as one JSON object (or --json - to read one or more lines from stdin; all or none are added)
  status                   lanes, machine, queue
  digest [--ack]           write and print queue_digest.md; --ack marks every job shown in it as read
  start | stop [--now]     detached background loop | stop it: running jobs finish first (--now: kill them, they are queued again at the next start)
  cancel ID --reason "..." [--with-dependents]
                           take a job that has not started out of the plan (works with the loop on or off). The reason must hold the numbers that
                           show the dead end; it goes to chain.log and queue_digest.md. Extreme cases only: a cancelled job closes no idea.
  selftest                 tests/test_v3_dispatch.py

Manifest scripts/queue/queue.jsonl: one JSON job per line, read again on every pass, so it can be edited while the loop runs. A bad line is
reported and passed over. Order: number in front of `priority` (0_NOW ... 99_BACKLOG), then `order`, then the place in the file.
A job: `cmd` is one bash string run from the repo root with $OUT set; it must write $OUT.json. stdout goes to $OUT.log. A job whose $OUT.json is
there already is skipped. `artifact`: for commands that make another file (a .pt); the dispatcher then writes $OUT.json when the file has
appeared and the exit code is 0, and never starts the job if the file is there already.
Digest helpers: `cells` = regex for the comparisons that count in a judge JSON with several arms ("storm_c/dr31"); `logs` = other logs to read
(score_X.log); `cards` = arms whose shadow cards to show.
Lanes: gpu (1), cpu_heavy (1), cpu_light (2, 4 threads each), pytest_barrier (alone, uncapped threads, one retry). At most 16 threads in all.
State: $QDIR/dispatch_state.json (only the loop writes it). A job that crashed or timed out is not run again: add it under a new id and a new out.
env: QDIR (default data/kit/v3/gxs), QUEUE (manifest), POLL_S, GATE_S, DISPATCH_FAKE_HW (a JSON file with readings, tests only)."""
import argparse, collections, contextlib, ctypes, json, math, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LANES = {"gpu": 1, "cpu_heavy": 1, "cpu_light": 2, "pytest_barrier": 1}
THREADS = {"gpu": 6, "cpu_heavy": 8, "cpu_light": 4, "pytest_barrier": 0}
MAX_THREADS, GPU_C, ZONE_C, DISK_GB, RAM_GB, RAM_SETTLE_S, STUCK_S = 16, 80, 90, 16, 4, 180, 1800
PRIORITIES = ("0_NOW", "1_TIER0", "2_WAVE05", "3_SEC_C1C2", "4_SEC_SCORE", "5_SEC_C3", "6_SEC_C568", "7_SEC_UPPER", "8_SEC_ARCH", "9_INTEGRATE", "99_BACKLOG")
OVER = ("done", "skipped", "crashed", "timed_out", "cancelled")
CAPS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
PYTEST = '"$DISPATCH_PY" -W ignore -m pytest -q --no-header -p no:cacheprovider'
CARDS = os.path.join("data", "kit", "v3", "cards")
REF_CARD = "seeds_lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap"      # GX25b, three seeds: reference and seed-to-seed sd
WIN = os.name == "nt"
NO_WINDOW, NEW_GROUP, BELOW_NORMAL, DETACHED, BREAKAWAY, SUSPENDED = 0x08000000, 0x200, 0x4000, 0x8, 0x01000000, 0x4


# ---------- files ----------
def paths():
    q = os.environ.get("QDIR") or os.path.join(ROOT, "data", "kit", "v3", "gxs")
    return dict(q=q, manifest=os.environ.get("QUEUE") or os.path.join(ROOT, "scripts", "queue", "queue.jsonl"),
                **{k: os.path.join(q, v) for k, v in dict(state="dispatch_state.json", ack="dispatch_ack.json", lock="dispatch.lock", pid="dispatch.pid",
                                                          stop="dispatch.stop", log="dispatch.log", chain="chain.log", digest="queue_digest.md").items()})


def full(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def replace(a, b):
    """os.replace; Windows refuses while another process has the target open, so try again for a while"""
    for i in range(50):
        try:
            return os.replace(a, b)
        except PermissionError:
            if i == 49:
                raise
            time.sleep(.05)


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    replace(tmp, path)


def read(path, default=""):
    for i in range(20):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                return f.read()
        except FileNotFoundError:
            return default
        except PermissionError:
            time.sleep(.05)
    raise PermissionError(path)


def read_json(path, default):
    t = read(path)
    return json.loads(t) if t.strip() else default


def append(path, line):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def try_lock(path):
    """an open locked file, or None if another process holds it; Windows frees the lock when the process ends, however it ends"""
    import msvcrt
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = open(path, "a+b")
    try:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
    except OSError:
        f.close(); return None


@contextlib.contextmanager
def manifest_lock(p):
    t0 = time.time()
    while (f := try_lock(os.path.join(p["q"], "queue.lock"))) is None:
        if time.time() - t0 > 30:
            sys.exit("dispatch: another process has been writing the manifest for 30 s")
        time.sleep(.05)
    try:
        yield
    finally:
        f.close()


# ---------- manifest ----------
def check(j):
    """a clean copy of one job, or ValueError"""
    if not isinstance(j, dict):
        raise ValueError("not a JSON object")
    j = dict(j)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", str(j.get("id", ""))):
        raise ValueError("id: letters, digits, _ . - only")
    lane = j.get("lane")
    if lane not in LANES:
        raise ValueError(f"lane must be one of {', '.join(LANES)}")
    if not re.match(r"\d+(_|$)", str(j.get("priority", ""))):
        raise ValueError("priority must start with a number, e.g. 1_TIER0")
    if lane == "pytest_barrier":
        j["cmd"] = j.get("cmd") or PYTEST
    for k in ("cmd", "out"):
        if not isinstance(j.get(k), str) or not j[k].strip():
            raise ValueError(f"{k} is missing")
    if j["out"].endswith(".json"):
        raise ValueError("out is a stem, without .json")
    for k, d in dict(order=0, threads=THREADS[lane], ram_gb=RAM_GB, max_hours=1 if lane == "pytest_barrier" else 6).items():
        v = j.get(k); v = d if v is None else v
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or (k != "order" and v < 0):
            raise ValueError(f"{k} must be a number")
        j[k] = v
    if j["max_hours"] <= 0:
        raise ValueError("max_hours must be above 0")
    j["threads"] = 0 if lane == "pytest_barrier" else int(max(1, j["threads"]))
    if lane == "gpu":
        j["threads"] = min(j["threads"], 6)
    if lane == "cpu_light":
        j["threads"] = min(j["threads"], 4)
    if j["threads"] > MAX_THREADS:
        raise ValueError(f"threads above {MAX_THREADS}")
    for k in ("depends_on", "logs", "cards"):
        v = j.get(k) or []
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise ValueError(f"{k} must be a list of strings")
        j[k] = v
    if j["id"] in j["depends_on"]:
        raise ValueError("depends on itself")
    e = j.get("env") or {}
    if not isinstance(e, dict):
        raise ValueError("env must be an object")
    j["env"] = {str(k): str(v) for k, v in e.items()}
    if re.search("TEMPEST_FINAL_GLOBAL|--confirm-test", " ".join([j["cmd"], *j["env"]])):
        raise ValueError("the final test is locked: not from a queue")
    if j.get("cells"):
        re.compile(j["cells"])
    return j


def load(path):
    """(jobs in run order, notes about bad lines)"""
    jobs, bad, ids, outs = [], [], set(), set()
    for n, line in enumerate(read(path).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            j = check(json.loads(line)); o = os.path.normcase(os.path.abspath(full(j["out"])))
            if j["id"] in ids or o in outs:
                raise ValueError(f"id {j['id']} or its out is used by an earlier line")
            ids.add(j["id"]); outs.add(o); j["_n"] = n; jobs.append(j)
        except (ValueError, TypeError, re.error) as e:
            bad.append(f"line {n}: {str(e)[:120]}")
    return sorted(jobs, key=rank), bad


def rank(j):
    return int(re.match(r"\d+", j["priority"])[0]), j["order"], j["_n"]


def add(new, front=False):
    """put jobs into the manifest, all or none; without an order each goes to the end of its section (front: to its start)"""
    p = paths(); ideas = read(os.path.join(ROOT, "docs", "ideas", "ideas.jsonl")); notes = []
    with manifest_lock(p):
        text = read(p["manifest"]); jobs, _ = load(p["manifest"]); state = read_json(p["state"], {}).get("jobs", {}); lines = []
        for j in new:
            try:
                c = check(j)
            except (ValueError, re.error) as e:
                sys.exit(f"add: {e}")
            if c["priority"] not in PRIORITIES:
                sys.exit(f"add: unknown priority {c['priority']} (one of {', '.join(PRIORITIES)})")
            if c["id"] in state or any(c["id"] == x["id"] for x in jobs):
                sys.exit(f"add: id {c['id']} is used already")
            if any(os.path.normcase(os.path.abspath(full(c["out"]))) == os.path.normcase(os.path.abspath(full(x["out"]))) for x in jobs):
                sys.exit(f"add: out {c['out']} is used already")
            for i in filter(None, str(c.get("idea_id") or "").split(",")):
                if f'"id": "{i}"' not in ideas:
                    sys.exit(f"add: unknown idea id {i} (add it to docs/ideas/ideas.jsonl first)")
            known = {x["id"] for x in jobs} | {x["id"] for x in new} | set(state)
            notes += [f"{c['id']}: depends on {d}, which is not in the queue yet" for d in c["depends_on"] if d not in known]
            notes += [f"{c['id']}: no {k}" for k in ("idea_id", "plan_row") if not c.get(k) and c["lane"] != "pytest_barrier"]
            if c["lane"] == "cpu_heavy" and c["threads"] > MAX_THREADS - 6:
                notes.append(f"{c['id']}: {c['threads']} threads do not fit beside a GPU job (6), so it waits until the GPU lane is empty")
            if j.get("order") is None:
                same = [x["order"] for x in jobs if rank(x)[0] == rank({**c, "_n": 0})[0]]
                c["order"] = (min(same) - 10 if front else max(same) + 10) if same else 10
            c["_n"] = 10 ** 9 + len(lines); jobs.append(c)
            keep = {k: v for k, v in c.items() if k != "_n" and v not in (None, [], {})}
            head = ["id", "idea_id", "plan_row", "priority", "order", "lane", "threads", "ram_gb", "max_hours", "depends_on", "out", "cmd", "env"]
            lines.append(json.dumps({**{k: keep.get(k, [] if k == "depends_on" else {} if k == "env" else "") for k in head}, **keep}, ensure_ascii=False))
        write_atomic(p["manifest"], (text.rstrip("\n") + "\n" if text.strip() else "") + "\n".join(lines) + "\n")
    return [json.loads(x)["id"] for x in lines], notes


def dependents(jobs, ids):
    """every job that needs one of these, directly or through others"""
    got = set(ids)
    while True:
        more = {j["id"] for j in jobs if j["id"] not in got and got & set(j["depends_on"])}
        if not more:
            return [j["id"] for j in jobs if j["id"] in got and j["id"] not in ids]
        got |= more


def cancel(i, reason, with_dependents=False):
    """Take a job that has not started out of the plan. The manifest line gets `cancel` (one atomic replace, all or none); the dispatcher reads it
    on its next pass, so a job that starts at the same moment simply runs on. Returns the ids that were marked and those left without their input."""
    p = paths(); reason = " ".join(reason.split())
    if len(reason) < 15 or not re.search(r"\d", reason):
        sys.exit("cancel: --reason needs the numbers that show the dead end, e.g. \"seeds 100+200: u CRPS +4.1 % [+3.2, +5.0], rule asks -.5 %\"")
    with manifest_lock(p):
        text = read(p["manifest"]); jobs, _ = load(p["manifest"]); st = read_json(p["state"], {}).get("jobs", {}); has = lambda k: st.get(k, {}).get("status", "queued")
        if not any(j["id"] == i for j in jobs):
            sys.exit(f"cancel: no job {i} in the queue")
        if has(i) != "queued":
            sys.exit(f"cancel: {i} is {has(i)}; only a job that has not started can be cancelled")
        if any(j["id"] == i and j.get("cancel") for j in jobs):
            sys.exit(f"cancel: {i} is cancelled already")
        dep = [k for k in dependents(jobs, [i]) if has(k) == "queued" and not next(j for j in jobs if j["id"] == k).get("cancel")]
        why = {i: reason, **({k: f"needs {i}, cancelled: {reason}" for k in dep} if with_dependents else {})}; out = []
        for line in text.splitlines():
            try:
                d = json.loads(line) if line.strip() and not line.lstrip().startswith("#") else None
            except ValueError:
                d = None
            out.append(json.dumps({**d, "cancel": why[d["id"]]}, ensure_ascii=False) if isinstance(d, dict) and d.get("id") in why else line)
        write_atomic(p["manifest"], "\n".join(out) + "\n")
    return list(why), [] if with_dependents else dep


# ---------- machine ----------
class _Mem(ctypes.Structure):
    _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in "total free pt pf vt vf ve".split()]


class _Power(ctypes.Structure):
    _fields_ = [(k, ctypes.c_ubyte) for k in ("ac", "flag", "pct", "saver")] + [("t", ctypes.c_ulong), ("ft", ctypes.c_ulong)]


class _Val(ctypes.Structure):
    _fields_ = [("st", ctypes.c_ulong), ("d", ctypes.c_double)]


class _Item(ctypes.Structure):
    _fields_ = [("n", ctypes.c_wchar_p), ("v", _Val)]


def zone_c():
    """hottest ACPI thermal zone in deg C, or None if Windows does not give it"""
    try:
        pdh = ctypes.WinDLL("pdh"); q, c, r = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.byref
        if pdh.PdhOpenQueryW(None, None, r(q)):
            return None
        try:
            if pdh.PdhAddEnglishCounterW(q, r"\Thermal Zone Information(*)\Temperature", None, r(c)) or pdh.PdhCollectQueryData(q):
                return None
            n, k = ctypes.c_ulong(0), ctypes.c_ulong(0); pdh.PdhGetFormattedCounterArrayW(c, 0x200, r(n), r(k), None)
            b = ctypes.create_string_buffer(max(n.value, 1))
            if pdh.PdhGetFormattedCounterArrayW(c, 0x200, r(n), r(k), b):
                return None
            it = ctypes.cast(b, ctypes.POINTER(_Item)); t = [it[i].v.d - 273.15 for i in range(k.value) if it[i].v.st in (0, 1)]
            return max([x for x in t if x > 0], default=None)
        finally:
            pdh.PdhCloseQuery(q)
    except (OSError, AttributeError):
        return None


def gpu_c():
    try:
        s = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gpu_temp.py"), "--max", str(GPU_C)], capture_output=True, text=True,
                           timeout=30, creationflags=NO_WINDOW).stdout
        return int(re.search(r"GPU (\d+) C", s)[1])
    except (OSError, subprocess.SubprocessError, TypeError):
        return None


def machine():
    """readings; None = not readable"""
    fake = os.environ.get("DISPATCH_FAKE_HW")
    if fake:
        if not os.environ.get("QDIR"):
            sys.exit("dispatch: DISPATCH_FAKE_HW is for tests in a separate QDIR")
        return {**dict(ram=64., disk=500., gpu=30, zone=30., ac=True), **read_json(fake, {})}
    k = ctypes.windll.kernel32; m = _Mem(); m.n = ctypes.sizeof(m); ok = k.GlobalMemoryStatusEx(ctypes.byref(m)); w = _Power(); pw = k.GetSystemPowerStatus(ctypes.byref(w))
    try:
        disk = shutil.disk_usage("C:/").free / 1e9
    except OSError:
        disk = None
    return dict(ram=m.free / 2 ** 30 if ok else None, disk=disk, gpu=gpu_c(), zone=zone_c(), ac=None if not pw or w.ac == 255 else w.ac == 1)


def common_gate(hw):
    """reasons that hold every lane"""
    if hw["ac"] is False:
        return "on battery"
    if hw["disk"] is None or hw["disk"] < DISK_GB:
        return f"C: free {num(hw['disk'])} GB < {DISK_GB}"
    if hw["zone"] is not None and hw["zone"] >= ZONE_C:
        return f"thermal zone {hw['zone']:.0f} C >= {ZONE_C}"


def num(x, f=".1f"):
    return "?" if x is None else format(x, f)


# ---------- processes ----------
def git_bash():
    """Git Bash; a bare `bash` can be the WSL one in WindowsApps or System32"""
    c = [os.environ.get("GIT_BASH", "")] + [os.path.join(os.environ.get(v, ""), "Git", "bin", "bash.exe") for v in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA")]
    g = shutil.which("git")
    if g:
        c.append(os.path.join(os.path.dirname(os.path.dirname(g)), "bin", "bash.exe"))
    for b in c:
        if b and os.path.isfile(b):
            return b
    raise FileNotFoundError("Git Bash not found: set GIT_BASH")


class Proc:
    """A process seen through a Windows handle: works for children of an earlier dispatcher too. `job` is the Windows job object that holds it
    and everything it starts: Git Bash cuts the parent link of its children, so taskkill /T alone leaves some of them running."""
    def __init__(self, pid, born=None):
        k = self.k = ctypes.WinDLL("kernel32"); k.OpenProcess.restype = ctypes.c_void_p; self.pid = pid
        k.CreateJobObjectW.restype = k.OpenJobObjectW.restype = k.GetCurrentProcess.restype = ctypes.c_void_p
        self.job = None; self.h = ctypes.c_void_p(k.OpenProcess(0x101000, False, pid)); self.born = None
        if self.h:
            t = [ctypes.c_ulonglong() for _ in range(4)]; k.GetProcessTimes(self.h, *map(ctypes.byref, t)); self.born = t[0].value
        if not self.h or (born is not None and born != self.born):
            raise ProcessLookupError(pid)
        self.name = f"tempest_queue_{pid}_{self.born}"; self.job = ctypes.c_void_p(k.OpenJobObjectW(0x1F001F, False, self.name))

    def __del__(self):
        for h in (getattr(self, "h", None), getattr(self, "job", None)):
            if h:
                self.k.CloseHandle(h)

    def hold(self, handle):
        """put a process that was started suspended into a job object, then let it run"""
        k = self.k; handle = ctypes.c_void_p(int(handle)); self.job = ctypes.c_void_p(k.CreateJobObjectW(None, self.name)); copy = ctypes.c_void_p()
        ok = self.job and k.AssignProcessToJobObject(self.job, handle)
        # a handle inside the process itself keeps the name alive, so that a restarted dispatcher finds the job object
        ok = ok and k.DuplicateHandle(ctypes.c_void_p(k.GetCurrentProcess()), self.job, handle, ctypes.byref(copy), 0, False, 2)
        return bool(ok) and ctypes.WinDLL("ntdll").NtResumeProcess(handle) == 0

    def members(self):
        b = (ctypes.c_ulong * 12)()                        # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION: 4 x 8 bytes, then 4 counts
        return b[10] if self.job and self.k.QueryInformationJobObject(self.job, 1, b, 48, None) else 0

    def poll(self):
        if self.k.WaitForSingleObject(self.h, 0) == 0x102:
            return None
        c = ctypes.c_ulong(); self.k.GetExitCodeProcess(self.h, ctypes.byref(c)); return c.value


def kill_tree(pr):
    """pr is always a process that this queue started (its handle is open, so the pid cannot have been given to another)"""
    if pr.poll() is None:
        subprocess.run(["taskkill", "/PID", str(pr.pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW)
    if pr.job:
        pr.k.TerminateJobObject(pr.job, 1)
    for _ in range(100):
        if pr.poll() is not None and not pr.members():
            return True
        time.sleep(.1)
    return False


def child_env(j):
    """clean environment: nothing of the shell that ran `start` may change a result, and no session secrets reach a job"""
    drop = ("CLAUDE", "ANTHROPIC", "E_", "Q_", "DISPATCH_", "TEMPEST_", "PYTEST_")
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(drop) and k.upper() not in CAPS + ("CUDA_VISIBLE_DEVICES", "QDIR", "QUEUE", "OUT")}
    e.update(PYTHONPATH=".", PYTHONIOENCODING="utf-8", OUT=j["out"].replace("\\", "/"), DISPATCH_PY=sys.executable.replace("\\", "/"))
    if j["lane"] == "pytest_barrier":                      # normal thread env: the golden training tests depend on it
        e.update(PYTHONUTF8="1", TEMPEST_RUNINFO="0")
    else:
        e.update({k: str(j["threads"]) for k in CAPS}, CUDA_VISIBLE_DEVICES="0" if j["lane"] == "gpu" else "-1", E_RNG_PER_ARM="1", E_WORSE_ALL="1")
        if j.get("idea_id"):
            e["TEMPEST_IDEA"] = str(j["idea_id"])
    own = dict(j["env"])
    for k in CAPS:                                         # a job may lower its thread caps, not raise them
        if k in own and k in e and not (own[k].isdigit() and 0 < int(own[k]) <= j["threads"]):
            own.pop(k)
    if j["lane"].startswith("cpu"):
        own.pop("CUDA_VISIBLE_DEVICES", None)
    e.update(own)
    return e


def aside(path):
    """never overwrite a log"""
    if os.path.exists(path):
        replace(path, f"{path}.old_{time.strftime('%m%d_%H%M%S')}_{time.time_ns() % 10 ** 6:06d}")


def tail(path, n, width=220):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - 60000)); t = f.read().decode("utf-8", "replace")
    except OSError:
        return []
    return [x.split("\r")[-1][:width] for x in t.rstrip().splitlines()[-n:]]


def stamp(t=None):
    return time.strftime("%m-%d %H:%M", time.localtime(t))


# ---------- the loop ----------
class Dispatcher:
    def __init__(self):
        self.p = paths(); self.st = read_json(self.p["state"], {"jobs": {}}); self.st.setdefault("jobs", {}); self.live = {}; self.waits = {}
        self.jobs, self.bad = [], []; self.gate_next = {}; self.poll_s = float(os.environ.get("POLL_S", 10)); self.gate_s = float(os.environ.get("GATE_S", 90))
        self.adopt()

    # state
    def save(self):
        self.st["bad_lines"] = self.bad; self.st["waits"] = self.waits; self.st["beat"] = time.time()
        write_atomic(self.p["state"], json.dumps(self.st, indent=1, ensure_ascii=False))

    def log(self, s, chain=False):
        append(self.p["log"], f"{time.strftime('%m-%d %H:%M:%S')} {s}")
        if chain:
            append(self.p["chain"], f"{s} {stamp()}")

    def status(self, i):
        return self.st["jobs"].get(i, {}).get("status")

    def running(self, lane=None):
        return [s for s in self.st["jobs"].values() if s["status"] == "running" and lane in (None, s["job"]["lane"])]

    def adopt(self):
        """after a restart: watch jobs that still run; judge or queue again the others"""
        for s in self.running():
            i = s["job"]["id"]
            try:
                self.live[i] = Proc(s["pid"], s["born"]); self.log(f"{i} still runs (pid {s['pid']}), watched again")
            except ProcessLookupError:
                # out.json must be there itself: an artifact alone can be half-written
                if s["job"]["lane"] != "pytest_barrier" and os.path.exists(full(s["job"]["out"]) + ".json") and self.result(s["job"]) == "":
                    self.finish(s, 0)
                else:
                    self.again(s, "the dispatcher and the job were gone (reboot?)")
        self.save()

    def again(self, s, why):
        s["interrupted"] = s.get("interrupted", 0) + 1
        if s["interrupted"] > 2:
            return self.close(s, "crashed", f"interrupted {s['interrupted']} times: {why}")
        for f in (s["job"]["out"] + ".json", s["job"].get("artifact")):
            if f:
                aside(full(f))                             # half-written by the cut-off run (neither was there when it started)
        s["status"] = "queued"; self.log(f"{s['job']['id']} queued again: {why}", chain=True)

    # start and finish
    def result(self, j):
        """'' if the job left a good result, else what is wrong"""
        o = full(j["out"]) + ".json"; a = j.get("artifact")
        if not os.path.exists(o) and a and os.path.exists(full(a)):
            write_atomic(o, json.dumps(dict(artifact=a, bytes=os.path.getsize(full(a)), written_by="dispatch.py")))
        if not os.path.exists(o):
            return "no out.json" + (f" and no {a}" if a else "")
        try:
            json.loads(read(o)); return ""
        except ValueError:
            return "out.json is not readable JSON"

    def launch(self, j):
        i, o = j["id"], full(j["out"]); old = self.st["jobs"].get(i, {}); os.makedirs(os.path.dirname(o), exist_ok=True)
        s = dict(job={k: v for k, v in j.items() if k != "_n"}, status="running", start=time.time(), attempt=old.get("attempt", 1), interrupted=old.get("interrupted", 0), first_fail=old.get("first_fail", []))
        self.st["jobs"][i] = s
        if j.get("artifact") and os.path.exists(full(j["artifact"])):
            return self.close(s, "crashed", f"{j['artifact']} is there already without {j['out']}.json: not overwritten, look at it")
        try:
            log = o + ".log"; aside(log)
            with open(log, "wb") as f:
                c = subprocess.Popen([git_bash(), "-c", j["cmd"]], cwd=ROOT, env=child_env(j), stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                     creationflags=BELOW_NORMAL | NEW_GROUP | NO_WINDOW | SUSPENDED)
            pr = Proc(c.pid); pr.popen = c                 # c keeps its own handle, so the pid stays ours
            if not pr.hold(c._handle):
                c.kill(); raise OSError("no Windows job object, so a timeout could not stop it")
        except (OSError, ValueError) as e:
            return self.close(s, "crashed", f"could not start: {e}")
        s.update(pid=c.pid, born=pr.born); self.live[i] = pr; self.waits.pop(i, None)
        self.save(); self.log(f"{i} start (lane {j['lane']}, {j['priority']}) out={j['out']}" + (f" idea={j['idea_id']}" if j.get("idea_id") else ""), chain=True)

    def finish(self, s, rc):
        j = s["job"]; s["rc"] = rc
        if j["lane"] == "pytest_barrier":
            last = (tail(full(j["out"]) + ".log", 1) or [""])[0]
            if rc and s["attempt"] == 1:
                s.update(first_fail=[x for x in tail(full(j["out"]) + ".log", 40) if x.startswith(("FAILED", "ERROR"))][:10] or [last], attempt=2, status="queued")
                self.log(f"{j['id']} pytest failed (rc={rc}: {last[:120]}), one retry", chain=True); return
            if not rc:
                flaky = s["attempt"] == 2
                write_atomic(full(j["out"]) + ".json", json.dumps(dict(verdict="PASS", flaky=flaky, last_line=last, first_fail=s.get("first_fail", []))))
                s["note"] = "FLAKY: failed once, passed on the retry: " + "; ".join(s["first_fail"])[:300] if flaky else ""
        bad = f"exit code {rc}" if rc else self.result(j)
        self.close(s, "crashed" if bad else "done", bad or s.get("note", ""))

    def close(self, s, status, note=""):
        i = s["job"]["id"]; s.update(status=status, end=time.time(), note=note); self.live.pop(i, None)
        if status == "cancelled":
            self.log(f"{i} CANCELLED: {note}", chain=True)
        elif status in ("crashed", "timed_out"):
            s["tail"] = tail(full(s["job"]["out"]) + ".log", 15)
            self.log(f"{i} STOP {status}: {note} secs={s['end'] - s['start']:.0f} log={s['job']['out']}.log", chain=True)
        else:
            try:
                v = summary(s, brief=True)
            except Exception as e:                         # a strange result file must not stop the queue
                v = f"(result not parsed: {type(e).__name__})"
            self.log(f"{i} rc={s.get('rc', '-')} secs={s['end'] - s['start']:.0f} {v} {note}"[:400].rstrip(), chain=True); self.log(f"{i} done", chain=True)
        self.save()
        try:
            write_digest(self.p, self.jobs, self.st)
        except Exception as e:
            self.log(f"digest failed: {type(e).__name__}: {e}")

    def reap(self):
        for s in self.running():
            i = s["job"]["id"]; rc = self.live[i].poll()
            if rc is not None:
                left = self.live[i].members()
                if left:                                   # background children would use threads and RAM that nobody counts
                    kill_tree(self.live[i]); self.log(f"{i} ended with {left} processes left behind, killed")
                self.finish(s, rc); self.live.pop(i, None)
            elif time.time() - s["start"] > s["job"]["max_hours"] * 3600:
                ok = kill_tree(self.live[i]); self.close(s, "timed_out", f"over {s['job']['max_hours']} h, " + ("process tree killed" if ok else "KILL FAILED: look at pid " + str(s["pid"])))

    # choice of the next job
    def blocked(self, j):
        for d in j["depends_on"]:
            x = self.status(d)
            if x not in ("done", "skipped"):
                return f"blocked: {d} {x}" if x in OVER else f"waits for {d}" + ("" if x or any(d == k["id"] for k in self.jobs) else " (not in the queue)")

    def job_gate(self, j, hw, reserve):
        """what holds this one job"""
        lane = j["lane"]; ram = hw["ram"]
        if lane == "gpu" and (hw["gpu"] is None or hw["gpu"] >= GPU_C):
            return "GPU temperature not readable" if hw["gpu"] is None else f"GPU {hw['gpu']} C >= {GPU_C}"
        used = sum(s["job"]["threads"] for s in self.running())
        if lane != "pytest_barrier" and used + j["threads"] + (0 if lane == "gpu" else reserve) > MAX_THREADS:
            return f"threads {used} in use + {j['threads']}" + (f" + {reserve} kept for the GPU job" if reserve and lane != "gpu" else "") + f" > {MAX_THREADS}"
        if ram is None:
            return "free RAM not readable"
        fresh = sum(s["job"]["ram_gb"] for s in self.running() if time.time() - s["start"] < RAM_SETTLE_S)      # started, but not yet filled
        need = max(RAM_GB, j["ram_gb"])
        if ram - fresh < need:
            return f"RAM free {ram:.1f} GB" + (f" - {fresh:g} for jobs just started" if fresh else "") + f" < {need:g}"

    def hold(self, i, why, gate=False):
        w = self.waits.get(i, {}); w = w if w.get("gate") == gate else {}; kind = re.sub(r"[\d.]+", "#", why)
        if gate and w.get("kind") != kind:
            self.log(f"{i} waits: {why}", chain=True)
        elif gate and time.time() - w.get("logged", 0) > 1800:
            self.log(f"{i} still waits: {why}")
        else:
            self.waits[i] = {**w, "why": why, "kind": kind, "gate": gate, "since": w.get("since", time.time())}; return
        self.waits[i] = dict(why=why, kind=kind, gate=gate, since=w.get("since", time.time()), logged=time.time())

    def schedule(self):
        queued = [j for j in self.jobs if self.status(j["id"]) in (None, "queued")]; now = time.time()
        for i in set(self.waits) - {j["id"] for j in queued}:
            self.waits.pop(i)
        ready = []
        for j in queued:
            if self.status(j["id"]) is None and os.path.exists(full(j["out"]) + ".json"):
                t = time.time(); s = self.st["jobs"][j["id"]] = dict(job={k: v for k, v in j.items() if k != "_n"}, start=t, attempt=1)
                self.close(s, "skipped", f"{j['out']}.json exists")
                continue
            why = self.blocked(j)
            if why:
                self.hold(j["id"], why)
            else:
                ready.append(j)
        if self.running("pytest_barrier"):
            return
        # First the jobs before the first barrier. When none of them is left the barrier has its turn, and nothing behind it starts until it
        # has run. A job held by its own gate for over 30 min (say, RAM that never gets free) does not keep the barrier back.
        self.open = {l for l in LANES if now >= self.gate_next.get(l, 0)}; self.hw = None
        n = next((k for k, j in enumerate(ready) if j["lane"] == "pytest_barrier"), None)
        if n is not None:
            bar, before = ready[n], ready[:n]; self.fill(before, ready, now)
            stuck = lambda j: self.waits.get(j["id"], {}).get("gate") and now - self.waits[j["id"]]["since"] > STUCK_S
            if all(self.status(j["id"]) not in (None, "queued") or stuck(j) for j in before):
                if self.running():
                    return self.hold(bar["id"], "drains the lanes: " + ", ".join(s["job"]["id"] for s in self.running()))
                return self.fill([bar], ready, now)
        self.fill([j for j in ready if j["lane"] != "pytest_barrier"], ready, now)

    def fill(self, some, ready, now):
        """start what fits, lane by lane, the GPU first"""
        for lane, slots in LANES.items():
            mine = [j for j in some if j["lane"] == lane and self.status(j["id"]) in (None, "queued")]
            while mine and lane in self.open and len(self.running(lane)) < slots:
                self.hw = self.hw or machine(); why = common_gate(self.hw)
                gpu = [j["threads"] for j in ready if j["lane"] == "gpu" and self.status(j["id"]) in (None, "queued")]
                reserve = gpu[0] if gpu and not self.running("gpu") else 0
                for j in mine:                             # a job too big for the free RAM or threads does not hold the smaller ones behind it
                    w = why or self.job_gate(j, self.hw, reserve)
                    if not w:
                        break
                    self.hold(j["id"], w, gate=True)
                else:
                    self.gate_next[lane] = now + self.gate_s; break
                mine.remove(j); self.launch(j)

    def take_cancels(self):
        """jobs that `cancel` marked in the manifest: not started = closed here; started = they run on"""
        for j in [j for j in self.jobs if j.get("cancel")]:
            i = j["id"]; s = self.st["jobs"].get(i)
            if self.status(i) in (None, "queued"):
                s = self.st["jobs"][i] = dict(start=time.time(), attempt=1, **{k: v for k, v in (s or {}).items() if k not in ("start", "attempt")}); s["job"] = {k: v for k, v in j.items() if k != "_n"}
                self.waits.pop(i, None); self.close(s, "cancelled", j["cancel"])
            elif s["status"] != "cancelled" and not s.get("late_cancel"):
                s["late_cancel"] = True; self.log(f"{i} cancel came too late: it is {s['status']}", chain=True)

    def step(self):
        self.reap()
        try:
            m = os.stat(self.p["manifest"]); m = (m.st_mtime_ns, m.st_size)
        except FileNotFoundError:
            m = None
        if m != getattr(self, "mtime", 0):
            self.jobs, bad = load(self.p["manifest"]); self.mtime = m; self.gate_next = {}
            if bad != self.bad:
                self.bad = bad; self.log("manifest: " + ("; ".join(bad) or "all lines good"))
        self.take_cancels(); self.schedule(); self.save()

    def run(self):
        """until a stop file appears"""
        self.log(f"dispatcher start pid {os.getpid()}", chain=True); awake = None; errors = 0
        while True:
            stop = read(self.p["stop"]).strip()
            if stop:
                self.reap()
                if stop == "now":
                    for s in self.running():
                        kill_tree(self.live.pop(s["job"]["id"])); s["interrupted"] = s.get("interrupted", 0) - 1; self.again(s, "stopped by stop --now")
                if not self.running():
                    self.save(); replace(self.p["stop"], self.p["stop"] + ".last"); self.log("dispatcher stop", chain=True); return
            else:
                try:
                    self.step(); errors = 0
                except Exception as e:                     # stay alive; the next pass reads everything again
                    errors += 1; self.mtime = 0
                    if errors in (1, 10, 100, 1000):
                        import traceback
                        self.log(f"pass failed ({errors} in a row): " + traceback.format_exc()[-1500:], chain=False); append(self.p["chain"], f"dispatcher error {type(e).__name__}, see dispatch.log {stamp()}")
            busy = bool(self.running())
            if busy != awake:                              # no sleep mode while a job runs
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if busy else 0x80000000); awake = busy
            time.sleep(self.poll_s if busy or stop else max(self.poll_s, min(30, self.poll_s * 3)))


# ---------- reading results ----------
ROW = re.compile(r"^\s*(\S.*?)\s+(-?[\d.]+(?:e[+-]?\d+)?)((?:\s+[+-][\d.]+%\s+(?:tie|better|worse))+)\s*$")
Cell = collections.namedtuple("Cell", "name m lo hi word")                 # % change, positive = worse


def log_cells(text):
    """rows of v3_e_score.py; these logs hold no intervals"""
    out, arms = [], []
    for line in text.splitlines():
        h = line.split()
        if h[:1] == ["metric"]:
            arms = h[2:]
        r = ROW.match(line)
        if r:
            v = re.findall(r"([+-][\d.]+)%\s+(tie|better|worse)", r[3])
            for k, (m, w) in enumerate(v):
                out.append(Cell(r[1] + (f" [{arms[k][:40]}]" if len(v) > 1 and len(arms) == len(v) else ""), float(m), None, None, w))
    return out


def json_cells(d, pattern=None):
    """every [mean, low, high] of a judge file, in % (shares, ratios and cover rates are not % changes: left out)"""
    out = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if not re.search("share|ratio|cover", str(k)):
                    walk(v, path + (str(k),))
        elif isinstance(x, list):
            if len(x) == 3 and all(isinstance(t, (int, float)) and not isinstance(t, bool) for t in x):
                m, lo, hi = x
                if any(isinstance(t, float) for t in x) and all(map(math.isfinite, x)) and lo <= m <= hi:
                    n = " / ".join(p for p in path if p not in ("results", "q", "quantities"))
                    if not pattern or re.search(pattern, n):
                        out.append(Cell(n, m, lo, hi, "worse" if lo > 0 else "better" if hi < 0 else "tie"))
            else:
                for i, v in enumerate(x):
                    walk(v, path + (str(i),))
    walk(d, ())
    return out


def show(c):
    return f"{c.name[-90:]} {c.m:+.1f}% " + (f"[{c.lo:+.1f}, {c.hi:+.1f}]" if c.lo is not None else f"({c.word}, no CI in log)")


def json_verdict(d):
    if not isinstance(d, dict):
        return ""
    v = d.get("verdict")
    if isinstance(v, dict):
        v = json.dumps(v)
    if v is None and isinstance(d.get("pass"), bool):
        v = ("PASS" if d["pass"] else "FAIL") + (f": {'; '.join(map(str, d['why'])) if isinstance(d.get('why'), list) else d['why']}" if d.get("why") else "")
    return str(v or "")


def parse(s):
    j = s["job"]; o = full(j["out"]); text = "\n".join([read(o + ".log")] + [read(full(x)) for x in j.get("logs", [])])
    try:
        d = json.loads(read(o + ".json") or "null")
    except ValueError:
        d = None
    official = re.findall(r"^DONE (\S+) (PASS|FAIL|TIE)", text, re.M); dual = re.findall(r"^SHADOW thresholds (.+?): single-seed veto (\w+) \| (\d+)-seed mean (\w+)", text, re.M)
    v = json_verdict(d)
    if not v and not official:
        v = next((x.split("verdict", 1)[1].strip(" :") for x in reversed(text.splitlines()) if "verdict" in x and not x.startswith(("SHADOW", "RUN"))), "")
    side = d.get("blended") if isinstance(d, dict) and str(d.get("signal", "")).startswith("raw") else None      # raw-first files: the blended cells never count as results
    if isinstance(side, dict):
        extra = dict(served=d.get("served"), advisory=d.get("advisory")); d = {k: v for k, v in d.items() if k not in ("blended", "served")}
    else:
        side, extra = None, {}
    jc = json_cells(d, j.get("cells")); cells = jc or log_cells(text)
    arms = [a for a, _ in official] or re.findall(r"^    (\S+) vs \S+: (?:PASS|FAIL|TIE) ", text, re.M)
    base = re.search(r"^### V3 E: .* vs (\S+) - ", text, re.M)
    return dict(raw=side is not None, blended=side, **extra, raw_mean=(d.get("mean_of_15") or {}).get("mean") if side is not None else None, verdict=v, official=official, dual=dual, cells=cells, arms=list(dict.fromkeys(j.get("cards", []) + arms)), base=base and base[1],
                frozen=re.findall(r"^SHADOW frozen (\S+) (\S+) (PASS|FAIL|TIE):", text, re.M), mixed=len({c.name.rsplit(" / ", 1)[-1] for c in jc if "/" in c.name.rsplit(" / ", 1)[-1]}))


def blended_lines(r):
    """the diagnostic beside a raw-first result: the same cells after the climatology blend, and the fitted weights (0 = the raw model needs no help)"""
    b = r["blended"]; c = json_cells(b.get("cells")); w = b.get("blend_w") or {}; x, y = w.get("base") or {}, w.get("arm") or {}; m = b.get("blend_w_mean") or {}; q = (b.get("mean_of_15") or {}).get("mean")
    out = ["blended (diagnostic only): " + (f"mean of 15 cells raw {r['raw_mean']:+.2f}% | blended {q:+.2f}%; " if None not in (r["raw_mean"], q) else "")
           + ", ".join(f"{sum(k.word == n for k in c)} {n}" for n in ("better", "worse", "tie"))]
    if None not in (m.get("base"), m.get("arm")):
        out[0] += f" | blend_w {m['base']:.3f}->{m['arm']:.3f}"
    both = [k for k in x if k in y]
    if both:
        out.append("blend_w base->arm (0 = raw needs no help): " + ", ".join(f"{k.replace(' km', '')} {x[k]:.2f}->{y[k]:.2f}" for k in both))
    s = r.get("served") or {}; m = (s.get("mean_of_15") or {}).get("mean")
    if m is not None:
        out.append(f"full served stack (diagnostic only): mean of 15 cells {m:+.2f}%")
    for x in r.get("advisory") or ():
        out.append(f"FLAG, advisory below 3 seeds, no veto: {x}")
    return out


def close_miss(r):
    """why a FAIL deserves a second look, or ''"""
    fail = r["verdict"].upper().startswith(("FAIL", '{"PASS": FALSE')) or any(v == "FAIL" for _, v in r["official"]) or any("FAIL" in (a, b) for _, a, _, b in r["dual"])
    if not fail:
        return ""
    worse = [c for c in r["cells"] if c.word == "worse" and c.m > .5]; n = []
    if len(worse) == 1:
        n.append(f"single cell ({worse[0].name[-60:]})")
    elif not worse and r["cells"]:
        n.append("no cell clearly worse by more than 0.5 %: the FAIL comes from another rule, read why")
    if worse and max(c.m for c in worse) < 1.5:
        n.append(f"narrow (worst {max(c.m for c in worse):+.1f}%)")
    noisy = [c for c in worse if c.lo is not None and c.lo < .25 * c.m]
    if worse and len(noisy) * 2 >= len(worse):
        n.append(f"noisy CI ({len(noisy)} of {len(worse)} worse cells have a low end near 0)")
    if any(a != b for _, a, _, b in r["dual"]):
        n.append("single-seed veto and seed mean disagree")
    return "; ".join(n)


def flat(d, p=""):
    return {k2: v2 for k, v in d.items() for k2, v2 in (flat(v, f"{p}{k}|") if isinstance(v, dict) else {f"{p}{k}": v}).items()}


DIAG = (("physics", (("Ri<.25 3-6 km", "ri|bands|3-6|lt0.25"), ("steep layers", "steep|200-1000 m > 10.5"), ("p18 err/spread", "pressure|p18/p1|error_over_spread"))),
        ("coherence", (("v-T 0-1 km", "links|v0-1 T0-1|25-55"), ("T low-high", "links|T low-high 1-5/12-18|25-55"), ("u 13-16 km", "likeness|13-16|u"))),
        ("0-30 m", (("10 m wind CRPS", "surface_10m|wind_crps"), ("10 m T CRPS", "surface_10m|T_crps"), ("calm share", "surface_10m|calm_lt2"))),
        ("flight", (("landing 3 km energy m", "flight|landing|3 km|energy_m"), ("10 km", "flight|landing|10 km|energy_m"), ("10 km err/spread", "flight|landing|10 km|error_over_spread"), ("rail 0-30 m wind CRPS", "flight|rail_0_30m|wind_crps"),
                    ("peak shear 0-3 km", "flight|peak_shear|0-3 km|mean_per_s"), ("Max-Q load", "flight|max_q|q_alpha_0.5-3km|mean"))))


def newest_card(name, folder):
    c = [f for f in (os.listdir(folder) if os.path.isdir(folder) else []) if re.fullmatch(re.escape(name) + r"(_r\d+)?\.json", f)]
    return read_json(os.path.join(folder, max(c, key=lambda f: os.path.getmtime(os.path.join(folder, f)))), None) if c else None


def shadow_lines(arm, base, folder=None):
    """the arm's diagnostics against its base (or GX25b, mean of three seeds), with the seed-to-seed sd as the yardstick"""
    folder = folder or full(CARDS); a = newest_card(arm, folder); ref = (newest_card(REF_CARD, folder) or {}).get("seeds", {})
    if not a or "part_a" not in a:
        return [f"shadow card: none for {arm[:60]} (scripts/global/v3_shadow_card.py makes it)"]
    b = newest_card(base, folder) if base else None; B = flat(b["part_a"]) if b and "part_a" in b else None; A = flat(a["part_a"]); out = []
    for group, keys in DIAG:
        q = []
        for lab, k in keys:
            m = k if k in A else k + "|m"; x = A.get(m); y = B.get(m) if B else ref.get(m, {}).get("mean"); sd = ref.get(m, {}).get("sd"); o = A.get(k + "|o")
            if x is None or y is None:
                continue
            miss = (lambda v: abs(v - o)) if o is not None else (lambda v: abs(v - 1)) if k.endswith("error_over_spread") else (lambda v: v)
            word = "same" if x == y or (sd and abs(x - y) < 2 * sd) else "better" if miss(x) < miss(y) else "worse"
            q.append(f"{lab} {y:.3g}->{x:.3g}" + (f" (obs {o:.3g})" if o is not None else "") + f" {word}" + (f" {abs(x - y) / sd:.0f} sd" if sd and word != "same" else ""))
        if q:
            out.append(f"{group}: " + ", ".join(q))
    return [f"shadow {arm[:60]} vs {(base if B else 'GX25b seed mean')[:60]}:"] + ["  " + x for x in out]


def served_line(folder=None):
    """day cycle, joins and lowest 30 m belong to the served tool, not to an arm"""
    folder = folder or full(CARDS); c = [os.path.join(folder, f) for f in (os.listdir(folder) if os.path.isdir(folder) else []) if f.startswith("served_") and "_smoke" not in f and f.endswith(".json")]
    c.sort(key=os.path.getmtime)
    if not c:
        return "served tool card: none"
    f = [flat(read_json(x, {}).get("part_b", {})) for x in c[-2:]]; q = []
    for lab, k, want in (("day cycle wind", "surface|day_cycle_ratio|wind_10m", 1), ("day cycle T", "surface|day_cycle_ratio|T_2m", 1), ("2/10 m wind", "surface|lowest_30m|wind_2_over_10", None),
                         ("30/10 m wind", "surface|lowest_30m|wind_30_over_10", None), ("join 18 km T", "upper|join_ratio|18 km T", 1), ("join 34 km T", "upper|join_ratio|34 km T", 1), ("join 76 km u", "upper|join_ratio|76 km u", 1)):
        x = f[-1].get(k); y = f[0].get(k) if len(f) > 1 else None
        if isinstance(x, (int, float)):
            q.append(f"{lab} " + (f"{y:.2f}->" if isinstance(y, (int, float)) and abs(y - x) > .005 else "") + f"{x:.2f}" + (" (want 1)" if want else ""))
    return f"served tool card {os.path.basename(c[-1])[:-5]}: " + ", ".join(q)


def summary(s, brief=False):
    r = parse(s); v = []
    if r["official"]:
        v.append(f"verdict ({'raw model' if r['raw'] else 'single-seed veto'}) " + ", ".join(f"{a} {x}" for a, x in r["official"]) + (": " + r["verdict"].split(": ", 1)[-1] if r["raw"] else ""))
    elif r["verdict"]:
        v.append("verdict " + r["verdict"])
    if brief:
        return " ".join(v)[:250]
    out = []
    if s.get("note"):
        out.append(s["note"])
    out += [x[:330] for x in v]
    for thr, a, n, b in r["dual"]:
        out.append(f"veto {a} | {n}-seed mean {b} (tail thresholds {thr})")
    if r["frozen"]:
        out.append("frozen 2019-21 thresholds: " + ", ".join(f"{a} {x}" for _, a, x in r["frozen"])[:200])
    miss = close_miss(r)
    if miss:
        out.append("LOOK AGAIN: " + miss)
    c = r["cells"]
    if c:
        if r["mixed"] > 1 and not s["job"].get("cells"):
            out.append(f"note: {r['mixed']} different comparisons are mixed below; set `cells` in the job to pick one")
        up = sorted((x for x in c if x.m < 0), key=lambda x: x.m)[:3]; down = sorted((x for x in c if x.m > 0), key=lambda x: -x.m)[:3]
        out.append(("RAW, blend off (decides): " if r["raw"] else "") + f"cells: {sum(x.word == 'better' for x in c)} better, {sum(x.word == 'worse' for x in c)} worse, {sum(x.word == 'tie' for x in c)} tie")
        out.append("top improved: " + ("; ".join(map(show, up)) or "none")); out.append("top regressed: " + ("; ".join(map(show, down)) or "none"))
    if r["raw"]:
        out += blended_lines(r)
    for a in r["arms"][:2]:
        out += shadow_lines(a, r["base"])
    return out


# ---------- digest ----------
def lane_lines(jobs, st):
    run = [s for s in st["jobs"].values() if s["status"] == "running"]; out = []; waits = st.get("waits", {})
    for lane, n in LANES.items():
        r = [s for s in run if s["job"]["lane"] == lane]; q = [j for j in jobs if j["lane"] == lane and st["jobs"].get(j["id"], {}).get("status") in (None, "queued")]
        w = next((j["id"] for j in q if j["id"] in waits), None)
        out.append(f"- {lane} {len(r)}/{n}: " + (", ".join(f"{s['job']['id']} {(time.time() - s['start']) / 3600:.1f} of max {s['job']['max_hours']:g} h" for s in r) or "idle")
                   + f" | queued {len(q)}" + (f", next {q[0]['id']} ({q[0]['priority']})" if q else "") + (f" | {w}: {waits[w]['why'][:110]}, for {(time.time() - waits[w]['since']) / 3600:.1f} h" if w else ""))
    return out


def machine_line(hw):
    return f"GPU {num(hw['gpu'], 'd')} C | thermal zone {num(hw['zone'], '.0f')} C | RAM free {num(hw['ram'])} GB | C: free {num(hw['disk'], '.0f')} GB | " + {True: "AC power", False: "ON BATTERY", None: "power ?"}[hw["ac"]]


def alive(p):
    f = try_lock(p["lock"])
    if f:
        f.close()
    return f is None


def digest(p, jobs, st, limit=140):
    """(text, ids shown)"""
    acked = set(read_json(p["ack"], {"ids": []})["ids"]); new = [s for i, s in st["jobs"].items() if s["status"] in OVER and i not in acked]
    new.sort(key=lambda s: (s["status"] not in ("crashed", "timed_out"), -s["end"])); beat = st.get("beat")
    L = [f"# Queue digest {stamp()}", "", f"dispatcher {'runs' if alive(p) else 'is NOT running'}" + (f", last pass {stamp(beat)}" if beat else "") + f" | {machine_line(machine())}", *lane_lines(jobs, st)]
    if st.get("bad_lines"):
        L.append("- BAD manifest lines: " + "; ".join(st["bad_lines"])[:300])
    L += ["- " + served_line()[:330], "", f"## Finished since the last ack: {len(new)} (" + ", ".join(f"{sum(s['status'] == k for s in new)} {k}" for k in OVER) + ")"]
    shown, rest = [], []
    for s in new:
        j = s["job"]; head = f"### {j['id']}: {s['status'].upper()}  {j['lane']} {j['priority']} row {j.get('plan_row') or '-'} idea {j.get('idea_id') or '-'}, {(s['end'] - s['start']) / 60:.0f} min, {stamp(s['end'])}"
        try:
            body = ["- " + s["note"][:300]] if s["status"] in ("skipped", "cancelled") else ["- " + s["note"][:300], "```", *(s.get("tail") or ["(empty log)"]), "```"] if s["status"] in ("crashed", "timed_out") else ["- " + x if not x.startswith(" ") else "  " + x for x in summary(s)]
        except Exception as e:
            body = [f"- result not parsed ({type(e).__name__}: {e}): read {j['out']}.log"[:300]]
        if rest or len(L) + len(body) + 2 > limit - min(len(new) - len(shown), 25):
            rest.append(s); continue
        L += ["", head[:300], *[x[:420] for x in body]]; shown.append(j["id"])
    if rest:
        room = max(1, limit + 5 - len(L)); L += ["", "Short (no room above, ack does not cover the ones left out):"]
        for s in rest[:room]:
            L.append(f"- {s['job']['id']}: {s['status']}, {s['job']['out']}.log"[:200]); shown.append(s["job"]["id"])
        if len(rest) > room:
            L.append(f"- and {len(rest) - room} more: they come after the next ack")
    return "\n".join(L) + "\n", shown


def write_digest(p, jobs=None, st=None):
    if st is None:
        jobs, bad = load(p["manifest"]); st = read_json(p["state"], {"jobs": {}}); st["bad_lines"] = bad
    t, shown = digest(p, jobs, st); write_atomic(p["digest"], t)
    return t, shown


# ---------- commands ----------
def start():
    p = paths()
    if alive(p):
        return print(f"dispatcher already runs (pid {read(p['pid']).strip()})")
    if os.path.exists(p["stop"]):
        replace(p["stop"], p["stop"] + ".last")
    old = read(p["pid"]).strip() if os.path.exists(p["pid"]) else ""
    git_bash(); os.makedirs(p["q"], exist_ok=True); a = [sys.executable, "-u", os.path.abspath(__file__), "_loop"]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}
    with open(os.path.join(p["q"], "dispatch.out"), "ab") as f:
        k = dict(cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=f, close_fds=True); note = ""
        try:
            subprocess.Popen(a, creationflags=DETACHED | NEW_GROUP | BREAKAWAY, **k)
        except OSError:
            subprocess.Popen(a, creationflags=DETACHED | NEW_GROUP, **k); note = " (inside this session's job object: it may end with the session)"
    for _ in range(100):
        if os.path.exists(p["pid"]) and read(p["pid"]).strip() != old and alive(p):     # the lock comes a moment before the pid file
            return print(f"dispatcher started, pid {read(p['pid']).strip()}, log {p['log']}{note}")
        time.sleep(.1)
    sys.exit(f"dispatcher did not start: see {os.path.join(p['q'], 'dispatch.out')}")


def loop():
    p = paths(); lock = None
    for _ in range(20):                                    # `status` or `start` may hold the lock for a moment
        lock = lock or try_lock(p["lock"]); time.sleep(0 if lock else .05)
    if not lock:
        sys.exit("dispatch: another dispatcher runs")
    write_atomic(p["pid"], str(os.getpid())); Dispatcher().run()


def stop(now=False):
    p = paths()
    if not alive(p):
        return print("dispatcher is not running")
    write_atomic(p["stop"], "now" if now else "drain")
    for _ in range(60 if now else 5):
        if not alive(p):
            return print("dispatcher stopped")
        time.sleep(1)
    print("stop asked: no new job starts; it ends when the running jobs are over" if not now else "stop --now asked, but it still runs: see dispatch.log")


def cancel_command(i, reason, with_dependents):
    p = paths(); ids, left = cancel(i, reason, with_dependents); lock = try_lock(p["lock"])
    if lock:                                               # no dispatcher runs: do its part here, under its lock; no job is started
        d = Dispatcher(); d.jobs, d.bad = load(p["manifest"]); d.take_cancels(); d.save(); lock.close()
    else:
        for _ in range(90):                                # an idle dispatcher looks every 30 s
            if all(read_json(p["state"], {"jobs": {}})["jobs"].get(k, {}).get("status") not in (None, "queued") for k in ids):
                break
            time.sleep(.5)
    st = read_json(p["state"], {"jobs": {}})["jobs"]
    for k in ids:
        x = st.get(k, {}).get("status", "queued"); print(f"{k}: " + ("cancelled" if x == "cancelled" else f"marked, but the dispatcher has not confirmed it yet ({x}): see dispatch.log"))
    if left:
        print(f"note: {len(left)} jobs need it and stay blocked: {', '.join(left[:12])}{' ...' if len(left) > 12 else ''} (--with-dependents cancels them too)")
    write_digest(p)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest="c", required=True)
    q = s.add_parser("add"); q.add_argument("--json"); q.add_argument("--front", action="store_true"); q.add_argument("--env", action="append", default=[], metavar="K=V")
    for k in ("id", "idea-id", "plan-row", "priority", "lane", "out", "cmd", "artifact", "cells", "depends-on", "logs", "cards"):
        q.add_argument("--" + k)
    for k in ("order", "threads", "ram-gb", "max-hours"):
        q.add_argument("--" + k, type=float)
    s.add_parser("status"); q = s.add_parser("digest"); q.add_argument("--ack", action="store_true"); s.add_parser("start"); q = s.add_parser("stop"); q.add_argument("--now", action="store_true")
    q = s.add_parser("cancel"); q.add_argument("id"); q.add_argument("--reason", required=True); q.add_argument("--with-dependents", action="store_true")
    s.add_parser("selftest"); s.add_parser("_loop"); x = a.parse_args(argv); p = paths()
    if x.c == "add":
        if x.json:
            t = sys.stdin.read() if x.json == "-" else x.json
            try:
                new = [json.loads(l) for l in t.splitlines() if l.strip()] if x.json == "-" else [json.loads(t)]
            except ValueError as e:
                sys.exit(f"add: {e}")
        else:
            j = {k: v for k, v in vars(x).items() if k not in ("c", "json", "front", "env") and v is not None}
            for k in ("depends_on", "logs", "cards"):
                if k in j:
                    j[k] = [v for v in j[k].split(",") if v]
            if any("=" not in e for e in x.env):
                sys.exit("add: --env needs K=V")
            new = [{**j, "env": dict(e.split("=", 1) for e in x.env)}]
        ids, notes = add(new, x.front); print("added " + ", ".join(ids) + "".join(f"\n  note: {n}" for n in notes))
    elif x.c == "status":
        jobs, bad = load(p["manifest"]); st = read_json(p["state"], {"jobs": {}}); print(f"dispatcher {'runs, pid ' + read(p['pid']).strip() if alive(p) else 'is not running'}\n{machine_line(machine())}"); print("\n".join(lane_lines(jobs, st)))
        for j in jobs:
            r = st["jobs"].get(j["id"], {}); w = st.get("waits", {}).get(j["id"], {}).get("why", "") if r.get("status") in (None, "queued") else r.get("note", "")
            print(f"  {j['priority']:<11} {j['order']:>5g} {j['lane']:<14} {j['id']:<28} {r.get('status', 'queued'):<9} {w[:100]}")
        for b in bad:
            print("  BAD " + b)
    elif x.c == "digest":
        t, shown = write_digest(p); print(t, end="")
        if x.ack:
            old = read_json(p["ack"], {"ids": []})["ids"]; write_atomic(p["ack"], json.dumps(dict(ids=list(dict.fromkeys(old + shown)), at=time.time()))); print(f"acknowledged: {len(shown)}")
    elif x.c == "start":
        start()
    elif x.c == "stop":
        stop(x.now)
    elif x.c == "cancel":
        cancel_command(x.id, x.reason, x.with_dependents)
    elif x.c == "_loop":
        loop()
    elif x.c == "selftest":
        sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", os.path.join("tests", "test_v3_dispatch.py")], cwd=ROOT))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
