"""Queue dispatcher (scripts/queue/dispatch.py) and agent bridge, with real child processes in a temporary QDIR and made-up machine readings."""
import gc, importlib.util, json, os, re, subprocess, sys, time
import pytest

if os.name != "nt":
    pytest.skip("the dispatcher is for the Windows PC", allow_module_level=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def module(name):
    s = importlib.util.spec_from_file_location("q_" + name, os.path.join(ROOT, "scripts", "queue", name + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


D, B = module("dispatch"), module("bridge")
OK = 'echo "{}" > "$OUT.json"'


@pytest.fixture
def q(tmp_path, monkeypatch):
    for k, v in dict(QDIR=tmp_path, QUEUE=tmp_path / "queue.jsonl", DISPATCH_FAKE_HW=tmp_path / "hw.json", POLL_S=".2", GATE_S="0").items():
        monkeypatch.setenv(k, str(v))
    (tmp_path / "hw.json").write_text("{}"); started = []

    class Q:
        dir = tmp_path

        def job(self, i, lane="cpu_light", cmd=OK, priority="1_TIER0", **k):
            front = k.pop("front", False); return D.add([dict(id=i, lane=lane, cmd=cmd, priority=priority, out=str(tmp_path / "o" / i), **k)], front)

        def dispatcher(self):
            started.append(D.Dispatcher()); return started[-1]

        def until(self, d, f, secs=40):
            t = time.time()
            while not f():
                assert time.time() - t < secs, {i: (s["status"], s.get("note"), s.get("tail")) for i, s in d.st["jobs"].items()}
                d.step(); time.sleep(.05)

        def hw(self, **k):
            (tmp_path / "hw.json").write_text(json.dumps(k))

        def chain(self):
            return (tmp_path / "chain.log").read_text()

    yield Q()
    for d in started:
        for p in list(d.live.values()):
            D.kill_tree(p)


def names(d, status):
    return {i for i, s in d.st["jobs"].items() if s["status"] == status}


def wait_file(q, n):
    """job body that ends when the test makes file n"""
    return f'while [ ! -e "{(q.dir / n).as_posix()}" ]; do sleep .1; done; {OK}'


def gone(pid):
    try:
        return D.Proc(pid).poll() is not None
    except ProcessLookupError:
        return True


def test_a_lanes_run_together_with_their_env(q):
    env = 'echo "$CUDA_VISIBLE_DEVICES $OMP_NUM_THREADS $MKL_NUM_THREADS $E_RNG_PER_ARM $E_WORSE_ALL $PYTHONPATH $PYTHONIOENCODING"; '
    q.job("g", "gpu", env + wait_file(q, "go"), threads=12, env={"OMP_NUM_THREADS": "14"}); q.job("c1", cmd=env + wait_file(q, "go")); q.job("c2", cmd=wait_file(q, "go")); q.job("c3")
    d = q.dispatcher(); q.until(d, lambda: names(d, "running") == {"g", "c1", "c2"})
    q.job("h", "cpu_heavy", threads=8); d.step(); assert names(d, "running") == {"g", "c1", "c2"}                       # c3: two light slots are full; h: 6 + 4 + 4 + 8 > 16 threads
    assert "threads 14" in d.waits["h"]["why"]
    (q.dir / "go").touch(); q.until(d, lambda: len(names(d, "done")) == 5)
    assert (q.dir / "o" / "g.log").read_text().split() == ["0", "6", "6", "1", "1", ".", "utf-8"]
    assert (q.dir / "o" / "c1.log").read_text().split() == ["-1", "4", "4", "1", "1", ".", "utf-8"]
    assert "g start" in q.chain() and "\ng done" in q.chain()


def test_b_now_goes_before_backlog(q):
    q.job("first", "gpu", wait_file(q, "go")); q.job("late", "gpu", priority="99_BACKLOG"); q.job("arch", "gpu", priority="9_INTEGRATE")
    d = q.dispatcher(); q.until(d, lambda: names(d, "running") == {"first"})
    q.job("urgent", "gpu", priority="0_NOW"); q.job("urgent0", "gpu", priority="0_NOW", front=True)
    (q.dir / "go").touch(); q.until(d, lambda: len(names(d, "done")) == 5)
    assert sorted(d.st["jobs"], key=lambda i: d.st["jobs"][i]["start"]) == ["first", "urgent0", "urgent", "arch", "late"]


def test_c_depends_on(q):
    q.job("child", priority="0_NOW", depends_on=["parent"]); q.job("parent", "gpu", wait_file(q, "go"), priority="99_BACKLOG"); q.job("other", priority="99_BACKLOG")
    d = q.dispatcher(); q.until(d, lambda: "other" in names(d, "done"))
    assert d.status("child") is None and d.waits["child"]["why"] == "waits for parent"
    (q.dir / "go").touch(); q.until(d, lambda: "child" in names(d, "done"))
    assert d.st["jobs"]["child"]["start"] >= d.st["jobs"]["parent"]["end"]


def test_d_crash_is_put_aside(q):
    q.job("bad", "gpu", "echo boom; exit 3"); q.job("silent", "gpu", "echo nothing written"); q.job("broken", "gpu", 'echo "{" > "$OUT.json"')
    q.job("needs", "gpu", depends_on=["bad"]); q.job("free", "gpu", 'echo x > "$OUT.pt"', artifact=str(q.dir / "o" / "free.pt"))
    d = q.dispatcher(); q.until(d, lambda: "free" in names(d, "done")); d.step(); j = d.st["jobs"]
    assert names(d, "crashed") == {"bad", "silent", "broken"} and j["bad"]["tail"] == ["boom"] and j["bad"]["rc"] == 3
    assert "no out.json" in j["silent"]["note"] and "readable" in j["broken"]["note"]
    assert d.waits["needs"]["why"] == "blocked: bad crashed" and "bad STOP crashed" in q.chain() and "bad done" not in q.chain()
    assert "boom" in (q.dir / "queue_digest.md").read_text() and json.loads((q.dir / "o" / "free.json").read_text())["bytes"] == 2


def test_e_barrier_drains_retries_once(q):
    q.job("g", "gpu", wait_file(q, "go")); q.job("c", cmd=wait_file(q, "go"))
    env = 'echo "threads=$OMP_NUM_THREADS$MKL_NUM_THREADS$OPENBLAS_NUM_THREADS$NUMEXPR_NUM_THREADS e=$E_WORSE_ALL"; '
    q.job("suite", "pytest_barrier", env + f'f="{(q.dir / "once").as_posix()}"; [ -e "$f" ] && echo "9 passed" && exit 0; touch "$f"; echo "FAILED tests/x.py::t"; exit 1', priority="2_WAVE05")
    q.job("suite2", "pytest_barrier", "exit 1", priority="3_SEC_C1C2"); q.job("after", "cpu_heavy", priority="9_INTEGRATE")
    d = q.dispatcher(); q.until(d, lambda: names(d, "running") == {"g", "c"})
    for _ in range(5):
        d.step()
    assert names(d, "running") == {"g", "c"} and "drains" in d.waits["suite"]["why"]        # "after" is not started: its lane is free, but the barrier comes first
    (q.dir / "go").touch(); alone = []

    def over():
        r = names(d, "running"); alone.append(len(r) == 1 if r & {"suite", "suite2"} else True); return "after" in names(d, "done")
    q.until(d, over); j = d.st["jobs"]; assert all(alone)
    assert j["suite"]["status"] == "done" and "FLAKY" in j["suite"]["note"] and json.loads((q.dir / "o" / "suite.json").read_text())["flaky"] is True
    assert (q.dir / "o" / "suite.log").read_text().startswith("threads= e=\n") and j["suite2"]["status"] == "crashed" and j["suite2"]["attempt"] == 2
    assert j["suite"]["start"] >= max(j["g"]["end"], j["c"]["end"])


def test_barrier_passes_a_job_that_never_gets_its_ram(q):
    q.job("big", "cpu_heavy", ram_gb=500); q.job("suite", "pytest_barrier", "echo ok", priority="2_WAVE05"); q.job("late", priority="9_INTEGRATE")
    d = q.dispatcher(); q.until(d, lambda: "late" in names(d, "done")); d.step(); assert d.status("suite") is None       # the idle lanes go on meanwhile
    d.waits["big"]["since"] -= 3600; q.until(d, lambda: "suite" in names(d, "done")); assert d.status("big") is None


def test_f_timeout_kills_the_tree(q):
    py = sys.executable.replace("\\", "/"); pids = (q.dir / "pids").as_posix()
    child = f"import os,subprocess,sys,time; open('{pids}','a').write(str(os.getpid())+' '); len(sys.argv)<2 and subprocess.Popen([sys.executable,sys.argv[0],'2']); time.sleep(120)"
    (q.dir / "pids.py").write_text(child)
    q.job("slow", "gpu", f'"{py}" "{pids}.py"; {OK}', max_hours=6 / 3600); q.job("next", "gpu")
    d = q.dispatcher(); q.until(d, lambda: "next" in names(d, "done"))
    s = d.st["jobs"]["slow"]; two = [int(x) for x in (q.dir / "pids").read_text().split()]
    assert s["status"] == "timed_out" and "killed" in s["note"] and len(two) == 2
    assert all(gone(x) for x in two + [s["pid"]]) and not (q.dir / "o" / "slow.json").exists()


SCORE = """### V3 E: armX vs baseX - DEV 2022-23  (n = 1056)
             metric  baseX armX
      crps u 0-1 km          2.594         -0.3% tie
            vario u        121.031      -0.6% better
     crps T 5-12 km          1.936       +0.7% worse
          minT_5_18          1.972         +0.6% tie
DONE armX FAIL
SHADOW thresholds scored balloons (official): single-seed veto FAIL | 3-seed mean TIE
"""


def test_g_digest(q, monkeypatch):
    cards = q.dir / "cards"; cards.mkdir(); monkeypatch.setattr(D, "CARDS", str(cards))
    card = lambda ri, w: dict(part_a=dict(ri=dict(bands={"3-6": {"lt0.25": dict(m=ri, o=.006, r=1)}}), surface_10m=dict(wind_crps=w), links={"v0-1 T0-1": {"25-55": dict(m=.06, o=.4, r=.1)}}))
    for n, c in dict(armX=card(.01, 1.6), baseX=card(.036, 1.52)).items():
        (cards / f"{n}.json").write_text(json.dumps(c))
    (cards / f"{D.REF_CARD}.json").write_text(json.dumps(dict(seeds={"ri|bands|3-6|lt0.25|m": dict(mean=.036, sd=.001), "surface_10m|wind_crps": dict(mean=1.52, sd=.01)})))
    (cards / "served_b.json").write_text(json.dumps(dict(part_b=dict(surface=dict(day_cycle_ratio=dict(wind_10m=.012, T_2m=.66), lowest_30m=dict(wind_2_over_10=1.)), upper=dict(join_ratio={"18 km T": .79})))))
    (q.dir / "s.log").write_text(SCORE)
    judge = dict(verdict="FAIL: (b)", years=[2019, 2020, 2021], share_10m=dict(served=[9.1, 9., 9.2]), q={"wind": {"a/ref": [-7.4, -8.0, -6.1], "a/none": [-40., -41., -39.]}, "shear": {"a/ref": [2., .1, 4.]}, "T": {"a/ref": [.2, -.3, .6]}})
    (q.dir / "j.txt").write_text(json.dumps(judge))
    q.job("score", cmd=f'cat "{(q.dir / "s.log").as_posix()}"; {OK}', plan_row="mr.99"); q.job("judge", cmd=f'cp "{(q.dir / "j.txt").as_posix()}" "$OUT.json"', cells="a/ref"); q.job("bad", cmd="seq 1 40; exit 1")
    q.job("queued", "gpu", ram_gb=500)
    d = q.dispatcher(); q.until(d, lambda: len(names(d, "done") | names(d, "crashed")) == 3); d.step(); t, shown = D.write_digest(D.paths(), d.jobs, d.st)
    for x in ("GPU 30 C", "RAM free 64.0 GB", "C: free 500 GB", "RAM free 64.0 GB < 500", "- gpu 0/1: idle | queued 1", "verdict (single-seed veto) armX FAIL", "veto FAIL | 3-seed mean TIE",
              "LOOK AGAIN: single cell (crps T 5-12 km); narrow (worst +0.7%); single-seed veto and seed mean disagree", "top improved: vario u -0.6%", "top regressed: crps T 5-12 km +0.7% (worse, no CI in log)",
              "wind / a/ref -7.4% [-8.0, -6.1]", "shear / a/ref +2.0% [+0.1, +4.0]", "noisy CI (1 of 1", "shadow armX vs baseX", "Ri<.25 3-6 km 0.036->0.01 (obs 0.006) better 26 sd",
              "10 m wind CRPS 1.52->1.6 worse 8 sd", "v-T 0-1 km 0.06->0.06 (obs 0.4) same", "day cycle wind 0.01 (want 1)", "row mr.99"):
        assert x in t, (x, t)
    assert "a/none" not in t and "2020" not in t and "served +9.1" not in t and "\n26\n" in t and "\n25\n" not in t and len(t.splitlines()) < 60 and set(shown) == {"score", "judge", "bad"}


def test_raw_first_result_shows_raw_then_blended(tmp_path):
    """rule of 2026-12-24: the raw model decides; blended cells and blend_w stand beside it and never count as results"""
    d = dict(signal="raw: climatology blend off", verdict="PASS (raw model): u", cells={"crps u 0-1 km": [-1.2, -2.0, -.4], "crps T 0-1 km": [.3, -.5, 1.0]}, mean_of_15=dict(mean=-.45, lo=-.9, hi=-.1),
             blended=dict(cells={"crps u 0-1 km": [2.2, 1.0, 3.0], "crps T 0-1 km": [9.0, 8.0, 10.0]}, mean_of_15=dict(mean=5.6, lo=5.0, hi=6.0),
                          blend_w=dict(base={"u 0-1 km": .5}, arm={"u 0-1 km": .25}), blend_w_mean=dict(base=.5, arm=.25)))
    o = tmp_path / "r"; (tmp_path / "r.json").write_text(json.dumps(d)); (tmp_path / "r.log").write_text("### V3 E: B vs A - x\n    B vs A: PASS raw; u\nDONE B PASS\n")
    s = dict(job=dict(id="r", out=str(o)), status="done"); r = D.parse(s); L = D.summary(s)
    assert {c.name for c in r["cells"]} == {"cells / crps u 0-1 km", "cells / crps T 0-1 km"} and all(abs(c.m) < 2 for c in r["cells"])
    raw = next(i for i, x in enumerate(L) if x.startswith("RAW, blend off (decides): cells: 1 better, 0 worse, 1 tie")); mix = next(i for i, x in enumerate(L) if x.startswith("blended (diagnostic only)"))
    assert L[0] == "verdict (raw model) B PASS: u" and raw < mix and "raw -0.45% | blended +5.60%; 0 better, 2 worse, 0 tie | blend_w 0.500->0.250" in L[mix] and "u 0-1 0.50->0.25" in L[mix + 1]
    assert not any("LOOK AGAIN" in x for x in L)
    d.update(served=dict(cells={"crps u 0-1 km": [7.0, 6.0, 8.0]}, mean_of_15=dict(mean=.03, lo=-.4, hi=.5)), advisory=["new shadow fault: SH-3|SH 1-5"]); (tmp_path / "r.json").write_text(json.dumps(d)); r = D.parse(s); L = D.summary(s)
    assert len(r["cells"]) == 2 and any(x.startswith("full served stack (diagnostic only): mean of 15 cells +0.03%") for x in L) and any(x.startswith("FLAG, advisory") and "SH 1-5" in x for x in L)
    d.pop("served"); d.pop("advisory"); d.pop("signal"); (tmp_path / "r.json").write_text(json.dumps(d))          # other judges: nothing is relabelled or left out
    r = D.parse(s); assert not r["raw"] and len(r["cells"]) == 4 and not any("RAW" in x or "diagnostic" in x for x in D.summary(s))


def test_digest_stays_short_and_ack(q, capsys):
    d = q.dispatcher(); d.st["jobs"] = {f"x{i}": dict(job=D.check(dict(id=f"x{i}", lane="gpu", priority="1_TIER0", cmd="x", out=str(q.dir / f"x{i}"))), status="crashed", start=0., end=float(i + 1), note="n", tail=["t"] * 15) for i in range(200)}
    d.save(); seen = 0
    for _ in range(5):
        D.main(["digest", "--ack"]); out = capsys.readouterr().out; assert len(out.splitlines()) < 151 and len((q.dir / "queue_digest.md").read_text().splitlines()) < 150
        seen += int(out.split("acknowledged: ")[1])
    assert seen == 200 and "last ack: 0 (" in D.write_digest(D.paths())[0]


def test_gates_hold_and_release(q):
    q.job("g", "gpu"); q.job("big", "cpu_heavy", ram_gb=22); q.job("small"); q.hw(gpu=80, ram=10)
    d = q.dispatcher(); q.until(d, lambda: "small" in names(d, "done")); d.step()
    assert "GPU 80 C >= 80" in d.waits["g"]["why"] and "< 22" in d.waits["big"]["why"] and len(re.findall("^g waits", q.chain(), re.M)) == 1
    q.job("s2"); n = len(d.st["jobs"])
    for k in (dict(ac=False), dict(disk=15.), dict(zone=91.), dict(ram=3.), dict(gpu=None, ram=None)):
        q.hw(**k); d.step(); assert len(d.st["jobs"]) == n, k
    q.hw(); q.until(d, lambda: len(names(d, "done")) == 4)


def test_new_jobs_count_against_ram_and_light_jobs_leave_room_for_the_gpu(q):
    q.hw(ram=12); q.job("a", cmd=wait_file(q, "go"), ram_gb=6); q.job("b", ram_gb=8); d = q.dispatcher(); q.until(d, lambda: "a" in names(d, "running")); d.step()
    assert "for jobs just started" in d.waits["b"]["why"]
    q.hw(gpu=85); q.job("g", "gpu"); q.job("h", "cpu_heavy", threads=8); d.step(); assert "kept for the GPU job" in d.waits["h"]["why"]
    (q.dir / "go").touch(); q.hw(); q.until(d, lambda: len(names(d, "done")) == 4)


def test_manifest_is_checked_and_survives_bad_lines(q):
    q.job("a"); q.job("z", priority="99_BACKLOG"); q.job("i", priority="9_INTEGRATE")
    for k in (dict(i="a"), dict(i="b", lane="tpu"), dict(i="b", priority="high"), dict(i="b", cmd=" "), dict(i="b", idea_id="no-such-idea-zz"), dict(i="b", depends_on=["b"]), dict(i="b/c"), dict(i="b", env={"TEMPEST_FINAL_GLOBAL": "1"})):
        with pytest.raises(SystemExit):
            q.job(**k)
    with open(q.dir / "queue.jsonl", "a") as f:
        f.write('{"id": "half", "lane": "gp\n# a comment\n' + json.dumps(dict(id="a", lane="gpu", priority="0_NOW", cmd="x", out="y")) + "\n")
    jobs, bad = D.load(D.paths()["manifest"]); assert [j["id"] for j in jobs] == ["a", "i", "z"] and len(bad) == 2
    d = q.dispatcher(); q.until(d, lambda: len(names(d, "done")) == 3)


def test_adds_at_the_same_time_lose_nothing(q):
    code = "import runpy,sys; m=runpy.run_path(sys.argv[1]); [m['add']([dict(id=f'{sys.argv[2]}_{i}',lane='gpu',priority='1_TIER0',cmd='x',out=f'{sys.argv[2]}_{i}')]) for i in range(15)]"
    ps = [subprocess.Popen([sys.executable, "-c", code, D.__file__, n]) for n in "abcd"]
    while any(p.poll() is None for p in ps):
        assert not D.load(D.paths()["manifest"])[1]
    jobs, bad = D.load(D.paths()["manifest"]); assert len(jobs) == 60 and not bad and all(p.returncode == 0 for p in ps)


@pytest.mark.parametrize("cmd", ["sleep 77; echo x", "(sleep 77 | cat); echo", "bash -c 'sleep 77; echo y'; echo z", "nohup sleep 77 & sleep 77", "sleep 77"])
@pytest.mark.parametrize("restarted", [False, True])
def test_kill_reaches_children_that_git_bash_detaches(q, cmd, restarted):
    q.job("a", cmd=cmd); d = q.dispatcher(); d.step(); time.sleep(1.5); p = d.live["a"]; assert p.members() >= 2
    if restarted:
        d.live.clear(); p = None; gc.collect(); d = q.dispatcher(); p = d.live["a"]; assert p.members() >= 2
    assert D.kill_tree(p) and p.members() == 0


def test_left_over_children_end_with_the_job(q):
    q.job("a", cmd=f"sleep 77 & {OK}"); d = q.dispatcher(); d.step(); p = d.live["a"]; q.until(d, lambda: "a" in names(d, "done")); assert p.members() == 0


def test_result_is_never_overwritten(q):
    o = q.dir / "o"; o.mkdir(); (o / "a.json").write_text('{"old": 1}'); (o / "m.pt").write_text("old"); (o / "b.log").write_text("old log")
    q.job("a", cmd='echo "{}" > "$OUT.json"'); q.job("m", cmd='echo new > "$OUT.pt"', artifact=str(o / "m.pt")); q.job("b")
    d = q.dispatcher(); q.until(d, lambda: "b" in names(d, "done"))
    assert d.status("a") == "skipped" and (o / "a.json").read_text() == '{"old": 1}' and d.status("m") == "crashed" and (o / "m.pt").read_text() == "old"
    assert [f.read_text() for f in o.glob("b.log.old_*")] == ["old log"]


def test_restart_watches_running_jobs(q):
    q.job("a", "gpu", wait_file(q, "go")); q.job("c", cmd="sleep 100"); d = q.dispatcher(); q.until(d, lambda: names(d, "running") == {"a", "c"})
    D.kill_tree(d.live["c"]); d.live.clear(); gc.collect(); e = q.dispatcher()         # as after a dead dispatcher
    assert names(e, "running") == {"a"} and e.status("c") == "queued" and e.st["jobs"]["c"]["interrupted"] == 1
    (q.dir / "go").touch(); q.until(e, lambda: e.status("a") == "done"); assert e.st["jobs"]["a"]["rc"] == 0


def test_half_written_artifact_after_a_reboot_is_not_a_result(q):
    pt = q.dir / "o" / "t.pt"; q.job("t", "gpu", f'echo new > "{pt.as_posix()}"', artifact=str(pt)); d = q.dispatcher(); d.step(); q.until(d, lambda: "t" in names(d, "done"))
    (q.dir / "o" / "t.json").rename(q.dir / "o" / "t.gone"); pt.write_text("half"); d.st["jobs"]["t"].update(status="running", pid=1, born=1); d.save()
    e = q.dispatcher(); assert e.status("t") == "queued" and not pt.exists()
    q.until(e, lambda: e.status("t") == "done"); assert pt.read_text() == "new\n" and [f.read_text() for f in pt.parent.glob("t.pt.old_*")] == ["half"]


def test_detached_loop(q):
    run = lambda *a: subprocess.run([sys.executable, D.__file__, *a], capture_output=True, text=True, timeout=90)
    r = run("start"); pid = int((q.dir / "dispatch.pid").read_text())
    try:
        assert "started" in r.stdout, r; assert "already runs" in run("start").stdout and "runs, pid" in run("status").stdout
        time.sleep(1); q.job("late"); t = time.time()                                  # the queue was empty: the loop is on standby
        while not (q.dir / "o" / "late.json").exists():
            assert time.time() - t < 30; time.sleep(.1)
        q.job("long", cmd="sleep 100"); t = time.time()
        while "long start" not in q.chain():
            assert time.time() - t < 30; time.sleep(.1)
    finally:
        r = run("stop", "--now")
    assert "dispatcher stopped" in r.stdout and gone(pid) and "not running" in run("stop").stdout
    s = json.loads((q.dir / "dispatch_state.json").read_text())["jobs"]; assert s["late"]["status"] == "done" and s["long"]["status"] == "queued" and gone(s["long"]["pid"])


WHY = "seeds 100 and 200: u CRPS +4.1 % [+3.2, +5.0], the rule asks -.5 %"


def test_cancel_takes_a_waiting_job_out(q):
    q.job("first", "gpu", wait_file(q, "go")); q.job("dead", "gpu"); q.job("child", "gpu", depends_on=["dead"]); q.job("live", "gpu")
    d = q.dispatcher(); q.until(d, lambda: names(d, "running") == {"first"}); before = (q.dir / "queue.jsonl").read_text(encoding="utf-8").splitlines()
    assert D.cancel("dead", WHY) == (["dead"], ["child"])                                    # what needs it is named, not silently dropped
    after = (q.dir / "queue.jsonl").read_text(encoding="utf-8").splitlines()
    assert [a == b for a, b in zip(before, after)] == [True, False, True, True] and len(after) == 4
    (q.dir / "go").touch(); q.until(d, lambda: "live" in names(d, "done")); d.step()
    assert names(d, "cancelled") == {"dead"} and not list((q.dir / "o").glob("dead*")) and d.waits["child"]["why"] == "blocked: dead cancelled"
    assert f"dead CANCELLED: {WHY}" in q.chain() and WHY in (q.dir / "queue_digest.md").read_text(encoding="utf-8")
    again = q.dispatcher(); again.step(); assert again.status("dead") == "cancelled" and q.chain().count("dead CANCELLED") == 1


def test_cancel_refuses_what_it_must_not_touch(q):
    q.job("done"); q.job("run", cmd=wait_file(q, "go")); d = q.dispatcher(); q.until(d, lambda: "done" in names(d, "done") and "run" in names(d, "running"))
    q.job("wait", depends_on=["run"]); text = (q.dir / "queue.jsonl").read_bytes()
    for i, why, says in (("done", WHY, "done"), ("run", WHY, "running"), ("nobody", WHY, "no job"), ("wait", "it will not work anyway", "numbers"), ("wait", "", "numbers")):
        with pytest.raises(SystemExit, match=says):
            D.cancel(i, why)
    assert (q.dir / "queue.jsonl").read_bytes() == text
    D.cancel("wait", WHY)
    with pytest.raises(SystemExit, match="already"):
        D.cancel("wait", WHY)
    (q.dir / "go").touch(); q.until(d, lambda: "run" in names(d, "done"))


def test_cancel_command_without_the_loop(q):
    q.job("a"); q.job("b", depends_on=["a"]); q.job("c", depends_on=["b"]); q.job("keep")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "queue", "dispatch.py"), "cancel", "a", "--reason", WHY, "--with-dependents"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = q.dispatcher(); assert names(d, "cancelled") == {"a", "b", "c"} and not (q.dir / "o").exists()                  # nothing was started
    assert "needs a, cancelled" in d.st["jobs"]["c"]["note"] and WHY in (q.dir / "queue_digest.md").read_text(encoding="utf-8")
    q.until(d, lambda: "keep" in names(d, "done")); assert names(d, "cancelled") == {"a", "b", "c"}


def test_job_env_has_no_session_values(monkeypatch):
    for k in ("CLAUDE_CODE_MESSAGING_TOKEN", "ANTHROPIC_API_KEY", "E_SHADOW", "TEMPEST_FINAL_GLOBAL", "OMP_NUM_THREADS"):
        monkeypatch.setenv(k, "leak")
    for lane in D.LANES:
        assert "leak" not in D.child_env(D.check(dict(id="a", lane=lane, priority="0_NOW", cmd="x", out="o"))).values()


def test_bridge(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BRIDGE_DIR", str(tmp_path)); B.main(["create", "--title", "why", "--body", "Why did it fail?", "--files", "a.log"]); B.main(["create", "--title", "two", "--body", "x"])
    t = (tmp_path / "inbox" / "task_001.md").read_text(encoding="utf-8"); assert "Why did it fail?" in t and "`a.log`" in t and "Read only" in t
    B.main(["complete", "1", "--body", "because"]); capsys.readouterr(); B.main(["list"]); o = capsys.readouterr().out
    assert "001  answered  task_001: why" in o and "002  open" in o
    for bad in (["complete", "1", "--body", "again"], ["complete", "9", "--body", "x"], ["archive", "9"], ["complete", "2", "--body", " "]):
        with pytest.raises(SystemExit):
            B.main(bad)
    B.main(["archive", "1"]); assert sorted(os.listdir(tmp_path / "archive")) == ["task_001.md", "task_001_answer.md"]
    assert B.create("three", "x") == 3 and [r[1] for r in B.rows(True)] == ["archived", "open", "open"]
