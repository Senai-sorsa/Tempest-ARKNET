"""scripts/queue/bridge.py check-blueprint and kill-idea, against the playbook's own template and example and the real graveyard."""
import importlib.util, json, os, re, subprocess, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BRIDGE = os.path.join(ROOT, "scripts", "queue", "bridge.py")
s = importlib.util.spec_from_file_location("q_bridge_bp", BRIDGE); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
REAL = os.path.join(ROOT, "docs", "ideas", "slop_graveyard.jsonl")
BOOK = open(os.path.join(ROOT, "docs", "plans", "INNOVATION_PLAYBOOK.md"), encoding="utf-8").read()
BLANK, GOOD = re.findall(r"^```text\n(.*?)^```", BOOK, re.S | re.M)
KEYS = [(f, k) for f, ks in B.FIELDS.items() for k in ks]


@pytest.fixture(autouse=True)
def grave(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIDGE_DIR", str(tmp_path / "bridge")); monkeypatch.setenv("GRAVEYARD", str(tmp_path / "g.jsonl")); return tmp_path / "g.jsonl"


def with_key(key, value):
    """the good blueprint with one key (and its further lines) replaced; value None takes the key out"""
    new, n = re.subn(rf"^{key}: .*(?:\n  .*)*", lambda m: "" if value is None else f"{key}: {value}", GOOD, flags=re.M); assert n == 1, key; return new


def run(*a, text=None, **env):
    return subprocess.run([sys.executable, BRIDGE, *a], input=text, capture_output=True, encoding="utf-8", env={**os.environ, **env}, timeout=60)


def bury(id="bad-idea", **k):
    return B.kill_idea(id, **{**dict(code="KILL_SLOP", reason="no derivation"), **k})


def lines(p):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]


def test_example_passes_and_blank_template_fails_everywhere():
    assert B.check_blueprint(GOOD) == []
    assert set(B.check_blueprint(BLANK)) == {f"{f}.{k}: missing or empty" for f, k in KEYS}
    assert B.check_blueprint("") == [f"{f}: heading missing" for f in B.FIELDS] and len(B.FIELDS) == 8


@pytest.mark.parametrize("field,key", KEYS)
def test_every_key_is_needed(field, key):
    for v in (None, "", "TBD", "n/a", "yes", "...", "<FILL something>", "see TODO in the code"):
        assert f"{field}.{key}: missing or empty" in B.check_blueprint(with_key(key, v)), v


@pytest.mark.parametrize("field", list(B.FIELDS))
def test_every_heading_is_needed(field):
    assert f"{field}: heading missing" in B.check_blueprint(re.sub(rf"^## \d\. {field}\n", "## Notes\n", GOOD, flags=re.M))


@pytest.mark.parametrize("key,value,word", [
    ("bundle_mb", "75", "below 75 MB"), ("bundle_mb", "80.1 after quantising", "below 75 MB"), ("bundle_mb", "small", "starts with a number"),
    ("latency_ms", "251", "250 ms"), ("latency_ms", "fast enough", "starts with a number"),
    ("hours", "1", "below 1 hour"), ("hours", "6 on the GPU", "below 1 hour"),
    ("data", "balloons 2022-23", "2019-21 only"), ("data", "balloons 2019-21 and 2023", "2019-21 only"), ("data", "all balloons", "2019-21 only"),
    ("pass", "clearly better", "with a number"), ("gap", "winds are poor", "measured numbers"),
    ("move", "ASSUMPTION_DELETER and EQUATION_IMPORTER", "exactly one"), ("move", "brainstorm", "exactly one"),
    ("equation", "a novel neural operator", "no equation"), ("fixes", "HIDES the narrow spread by inflation", "start with FIXES"), ("fixes", "it helps", "start with FIXES"),
    ("target", "iss.999", "unknown issue iss.999"), ("id", "Two Words", "lower-case slug"),
    ("insertion", "in the loss module", "file:line"), ("insertion", "tempest/no_such.py:3", "no file"), ("insertion", "../x.py:3", "no file"),
    ("insertion", "tempest/generator/train.py:999999", "lines"), ("insertion", "tempest/generator/train.py:20-10", "lines"),
    ("why", "see C:" + r"\Users" + r"\someone\notes", "home path"), ("why", "ask some.one" + "@" + "example.org", "e-mail")])
def test_limits(key, value, word):
    bad = B.check_blueprint(with_key(key, value)); assert len(bad) == 1 and word in bad[0], bad


def test_values_at_the_edge_pass():
    for k, v in (("bundle_mb", "74.9"), ("latency_ms", "250"), ("hours", "< 1"), ("hours", ".5"), ("target", "u at 12-18 km, tropics, spd > q90")):
        assert B.check_blueprint(with_key(k, v)) == [], (k, v)


def test_other_ways_to_write_it():
    t = re.sub(r"^(\w+): ", r"- **\1:** ", GOOD, flags=re.M); assert "- **move:** " in t and B.check_blueprint(t) == []
    assert B.check_blueprint(GOOD.replace("shapes:", "```python\n# id_and_title\n```\nshapes:") + "\n## Cause\nid: free text\n") == []
    with pytest.raises(SystemExit, match="appears twice"):
        B.check_blueprint(GOOD + GOOD)


def test_a_buried_id_cannot_come_back():
    bury("signed-area-score-example", code="KILL_MATH_OR_LEAK")
    assert B.check_blueprint(GOOD) == ["id_and_title.id: signed-area-score-example lies in the graveyard (KILL_MATH_OR_LEAK)"]


def test_check_from_the_command_line(tmp_path, grave):
    f = tmp_path / "b.md"; f.write_text(GOOD, encoding="utf-8"); r = run("check-blueprint", str(f)); assert r.returncode == 0 and "COMPLETE: 8 of 8" in r.stdout, r.stderr
    r = run("check-blueprint", "-", text=BLANK); assert r.returncode == 1 and f"INCOMPLETE, {len(KEYS)} to repair" in r.stderr
    r = run("check-blueprint", str(tmp_path / "none.md")); assert r.returncode == 1 and "cannot read" in r.stderr and "Traceback" not in r.stderr
    r = run("check-blueprint", "-", text=GOOD, GRAVEYARD=REAL); assert r.returncode == 0 and "bt4v1-goursat-signature" in r.stdout      # the critic is shown the nearest dead ideas
    assert not grave.exists() and not (tmp_path / "bridge").exists()                      # claude3 may run it: nothing was written


def test_kill_idea_appends_one_line(grave):
    assert bury("a-1", salvage="the guard", reopen="new data") == 1; first = grave.read_bytes()
    r = run("kill-idea", "--id", "b-2", "--code", "KILL_UNTESTABLE", "--reason", "no fast screen: Größe", "--salvage", "a table"); assert r.returncode == 0 and "2 in the graveyard" in r.stdout, r.stderr
    raw = grave.read_bytes(); assert raw.startswith(first) and raw.endswith(b"\n") and b"\r" not in raw; a, b = lines(grave)
    assert list(a) == ["id", "title", "code", "kind", "evidence", "reason", "salvage", "reopen_if", "source", "date"]
    assert (a["salvage"], a["reopen_if"], a["title"]) == ("the guard", "new data", "a-1") and (b["code"], b["reason"], b["kind"]) == ("KILL_UNTESTABLE", "no fast screen: Größe", "KILLED_ON_PAPER")


@pytest.mark.parametrize("k", [dict(id="bad-idea"), dict(id="Bad Id"), dict(code="KILL_IT"), dict(kind="DEAD"), dict(evidence="hearsay"), dict(reason=" "), dict(reason="TBD"),
                               dict(salvage="in /home" + "/someone/x"), dict(source="some.one" + "@" + "example.org")])
def test_kill_idea_refuses(grave, k):
    bury(); before = grave.read_bytes()
    with pytest.raises(SystemExit, match="bridge: "):
        bury(**{"id": "other", **k})
    assert grave.read_bytes() == before


def test_odd_files(grave):
    bury("a-1"); grave.write_bytes(grave.read_bytes().rstrip(b"\n")); assert bury("a-2") == 2 and [g["id"] for g in lines(grave)] == ["a-1", "a-2"]     # last newline was lost
    broken = grave.read_bytes() + b'{"id": "half\n'; grave.write_bytes(broken)
    with pytest.raises(SystemExit, match="broken line"):
        bury("a-3")
    assert grave.read_bytes() == broken


def test_kills_at_the_same_time_lose_nothing(grave):
    ps = [subprocess.Popen([sys.executable, BRIDGE, "kill-idea", "--id", f"p-{i}", "--code", "KILL_SLOP", "--reason", "no derivation"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for i in range(6)]
    for p in ps:
        e = p.communicate(timeout=60)[1]; assert p.returncode == 0, e
    assert sorted(g["id"] for g in lines(grave)) == [f"p-{i}" for i in range(6)] and [f.name for f in grave.parent.glob("g.jsonl*")] == ["g.jsonl"]


def test_the_real_graveyard():
    G = B.jsonl(REAL); assert len(G) >= 46 and len({g["id"] for g in G}) == len(G)
    for g in G:
        assert g["code"] in B.CODES and g["kind"] in B.KINDS and g["evidence"] in B.EVIDENCE and re.fullmatch(r"20\d\d-\d\d-\d\d", g["date"]), g["id"]
        assert all(g[k].strip() for k in ("title", "reason", "salvage", "reopen_if", "source")) and not B.PRIVATE.search(json.dumps(g)), g["id"]


def test_docs_point_to_the_playbook():
    read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read(); loop = os.path.join(ROOT, ".claude", "loop.md")
    for t in (read(".claude", "loop.md"), read("docs", "plans", "CLAUDE3_RESEARCH_BRIEF.md")):
        assert all(w in t for w in ("docs/plans/INNOVATION_PLAYBOOK.md", "check-blueprint", "docs/ideas/slop_graveyard.jsonl"))
    assert os.path.getsize(loop) < 8000 and all(c in BOOK for c in B.CODES + B.MOVES + tuple(B.FIELDS))
