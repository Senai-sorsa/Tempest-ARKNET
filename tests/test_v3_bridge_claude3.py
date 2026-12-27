"""claude3 availability (scripts/queue/bridge.py), its status line hook, and claude3's own proposals."""
import datetime as dt, importlib.util, json, os, subprocess, sys, time
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = importlib.util.spec_from_file_location("q_bridge_c3", os.path.join(ROOT, "scripts", "queue", "bridge.py")); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
HOOK = os.path.join(ROOT, "scripts", "queue", "claude3_statusline.py"); NOW = 1_800_000_000.


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIDGE_DIR", str(tmp_path / "bridge")); (tmp_path / "bridge").mkdir(); return tmp_path / "bridge"


def put(folder, **k):
    (folder / "claude3_status.json").write_text(json.dumps(k), encoding="utf-8")


def saved(folder):
    return json.loads((folder / "claude3_status.json").read_text(encoding="utf-8"))


def hook(text, cwd=None):
    r = subprocess.run([sys.executable, HOOK], input=text if isinstance(text, bytes) else json.dumps(text).encode(), capture_output=True, timeout=60, cwd=cwd)
    out = r.stdout.decode("ascii"); assert r.returncode == 0 and not r.stderr and out.strip() and len(out.splitlines()) == 1, (r.returncode, out, r.stderr); return out.strip()


def test_failover_and_automatic_handback(folder):
    put(folder, available=True, used_pct=40, resets_at=NOW + 3600, limit_type="five_hour", updated_at=NOW, source="statusline"); assert B.status_line(NOW).startswith("AVAILABLE")
    put(folder, available=True, used_pct=94.9, resets_at=NOW + 3600, limit_type="five_hour", updated_at=NOW, source="statusline"); assert B.status_line(NOW).startswith("AVAILABLE")
    for k in (dict(available=True, used_pct=95), dict(available=False, used_pct=100), dict(available=False, used_pct=None), dict(available=False, used_pct=10)):
        put(folder, **k, resets_at=NOW + 7500, limit_type="five_hour", updated_at=NOW, source="statusline")
        t = B.status_line(NOW); assert t.startswith("FALLBACK_TO_MAIN") and "2 h 06 min" in t and "five_hour" in t
        assert B.status_line(NOW + 7499).startswith("FALLBACK_TO_MAIN") and B.status_line(NOW + 7500).startswith("AVAILABLE")     # nothing was written in between


def test_missing_broken_or_odd_file(folder):
    assert B.status_line(NOW).startswith("AVAILABLE; use not known; no report yet")
    for t in ("", "{", "[]", "null", '{"windows": 3}', '{"windows": {"five_hour": null}}', '{"available": null, "used_pct": "x", "resets_at": {}}'):
        (folder / "claude3_status.json").write_text(t); assert B.status_line(NOW).startswith("AVAILABLE"), t
    put(folder, available=False, used_pct=100, resets_at=None, limit_type="five_hour", updated_at=NOW, source="headless")      # reset time not known: look again after half an hour
    assert B.status_line(NOW + 60).startswith("FALLBACK_TO_MAIN") and B.status_line(NOW + B.RECHECK).startswith("AVAILABLE")


def test_two_windows(folder):
    s = B.update_status(dict(five_hour=(99, NOW + 600), seven_day=(97, NOW + 90000)), "statusline", NOW)
    assert (s["available"], s["limit_type"], s["resets_at"]) == (False, "seven_day", NOW + 90000) and set(s) >= {"available", "used_pct", "resets_at", "limit_type", "updated_at", "source"}
    assert B.status_line(NOW + 700).startswith("FALLBACK_TO_MAIN") and B.status_line(NOW + 90001).startswith("AVAILABLE")
    B.update_status(dict(five_hour=(3, NOW + 18000), seven_day=(None, None)), "statusline", NOW + 700)          # a missing weekly figure does not lift the weekly limit
    assert saved(folder)["available"] is False and B.verdict(saved(folder), NOW + 700)[2] == "seven_day"
    B.update_status(dict(seven_day=(1, NOW + 600000)), "statusline", NOW + 90001); assert saved(folder)["available"] is True


def test_older_figures_do_not_win(folder):
    B.update_status(dict(five_hour=(98, NOW + 9000)), "statusline", NOW)
    B.update_status(dict(five_hour=(20, NOW - 5)), "statusline", NOW + 1); assert saved(folder)["used_pct"] == 98                # a second, idle session still shows the last window
    B.update_status(dict(five_hour=(98, NOW * 5)), "statusline", NOW + 9001); assert B.verdict(saved(folder), NOW + 9001 + B.RECHECK)[0]    # an impossible reset time cannot lock claude3 out
    B.update_status(dict(model_weekly=(100, NOW + 50000)), "headless", NOW + 20000); B.update_status(dict(five_hour=(5, NOW + 30000)), "statusline", NOW + 20001)
    assert B.verdict(saved(folder), NOW + 20002)[::2] == (False, "model_weekly") and B.verdict(saved(folder), NOW + 50000)[0]


def test_same_figures_are_written_once_a_minute(folder):
    f = dict(five_hour=(10, NOW + 9000)); B.update_status(f, "statusline", NOW); B.update_status(f, "statusline", NOW + 30); assert saved(folder)["updated_at"] == NOW
    B.update_status(f, "statusline", NOW + 61); assert saved(folder)["updated_at"] == NOW + 61 and os.listdir(folder) == ["claude3_status.json"]


def local(*a):
    return dt.datetime(*a).timestamp()


@pytest.mark.parametrize("text, kind, reset", [
    ("Claude AI usage limit reached|1800003600", "five_hour", 1800003600),
    ("5-hour limit reached \u2219 resets 3pm", "five_hour", local(2026, 12, 24, 15)),
    ("You've hit your session limit \u00b7 resets 3:30pm", "five_hour", local(2026, 12, 24, 15, 30)),
    ("You've hit your limit \u00b7 resets 1:10am (No/Such_Zone)", "five_hour", local(2026, 12, 24, 1, 10) ),
    ("You've hit your weekly limit \u00b7 resets Dec 28, 5pm", "seven_day", local(2026, 12, 28, 17)),
    ("Weekly limit reached \u2219 resets Jan 2 at 9am", "seven_day", local(2027, 1, 2, 9)),
    ("Opus weekly limit reached \u2219 resets Dec 28 at 5pm", "model_weekly", local(2026, 12, 28, 17)),
    ("Usage limit reached, resets in 2h 15m", "five_hour", local(2026, 12, 24, 13) + 8100),
    ('API Error: 429 {"type":"error","error":{"type":"rate_limit_error","message":"slow down"}}', "rate_limit", None),
    ("Error: You've hit your limit", "five_hour", None)])
def test_headless_messages(text, kind, reset):
    assert B.parse_limit("some first line\n" + text + "\n", local(2026, 12, 24, 13)) == (kind, reset)


def test_headless_command(folder, capsys):
    for t in ("Error: file not found", "", "the speed limit of the rocket is 300 m/s"):
        assert B.parse_limit(t, NOW) is None
    m = "You've hit your session limit \u00b7 resets in 2h"
    B.main(["claude3-limit", "--body", m, "--exit-code", "0"]); assert "nothing recorded" in capsys.readouterr().out and not os.path.exists(folder / "claude3_status.json")
    B.main(["claude3-limit", "--body", m]); assert capsys.readouterr().out.startswith("FALLBACK_TO_MAIN"); r = saved(folder); assert r["available"] is False and r["source"] == "headless"
    B.main(["claude3-status"]); assert capsys.readouterr().out.startswith("FALLBACK_TO_MAIN; back in 2 h 0")


def test_statusline_valid(folder, tmp_path):
    t = time.time(); five = dict(used_percentage=42.4, resets_at=int(t) + 7200); week = dict(used_percentage=12, resets_at=int(t) + 300000)
    o = hook(dict(model=dict(display_name="M"), rate_limits=dict(five_hour=five, seven_day=week)), cwd=tmp_path); r = saved(folder)
    assert "5h 42%" in o and "7d 12%" in o and "AVAILABLE" in o and r["available"] is True and r["used_pct"] == 42.4 and r["resets_at"] == five["resets_at"] and r["limit_type"] == "five_hour" and r["source"] == "statusline"
    o = hook(dict(rate_limits=dict(five_hour=dict(five, used_percentage=96)))); assert "PAUSED" in o and saved(folder)["available"] is False and B.status_line().startswith("FALLBACK_TO_MAIN")
    for bad in ({}, dict(rate_limits=None)):                # no figures: the limit stands
        assert "PAUSED" in hook(bad) and saved(folder)["available"] is False


@pytest.mark.parametrize("raw", [b"", b"not json", b"[]", b"null", b"\xff\xfe\x00", b'\xef\xbb\xbf{"rate_limits": {}}', dict(rate_limits=None), dict(rate_limits=[]), dict(rate_limits=dict(five_hour=None, seven_day=None)),
    dict(rate_limits=dict(five_hour=dict(used_percentage=None, resets_at=None))), dict(rate_limits=dict(five_hour=dict(used_percentage="many", resets_at="soon"))), dict(model=None), dict(model=dict(display_name="\u2605\nx"))])
def test_statusline_missing_or_null(raw, folder):
    hook(raw); assert not (folder / "claude3_status.json").exists() and B.status_line().startswith("AVAILABLE")


def test_statusline_partial_and_unwritable(folder, tmp_path, monkeypatch):
    hook(dict(rate_limits=dict(five_hour=dict(used_percentage=7)))); assert saved(folder)["used_pct"] == 7 and saved(folder)["resets_at"] is None
    f = tmp_path / "a_file"; f.write_text("x"); monkeypatch.setenv("BRIDGE_DIR", str(f)); assert hook(dict(rate_limits=dict(five_hour=dict(used_percentage=7)))) == "claude3 | usage not known"


def test_no_personal_path_in_the_scripts():
    for p in (HOOK, B.__file__):
        with open(p, encoding="utf-8") as f:
            t = f.read().lower()
        assert "users/" not in t and "users\\" not in t


def test_proposals(folder, capsys):
    B.main(["create", "--title", "q", "--body", "x"]); assert "outbox" in (folder / "inbox" / "task_001.md").read_text(encoding="utf-8")
    B.main(["propose", "--title", "find", "--body", "spec"]); B.main(["propose", "--title", "two", "--body", "spec"]); capsys.readouterr(); B.main(["list"]); o = capsys.readouterr().out
    assert "001  proposed  proactive_001: find" in o and "open packets 1, answers to read 0, proposals to read 2" in B.status_line()
    B.main(["archive", "proactive_1"]); assert os.listdir(folder / "archive") == ["proactive_001.md"] and B.propose("three", "x") == 3
    for bad in (["archive", "proactive_1"], ["archive", "x"], ["propose", "--title", "t", "--body", " "]):
        with pytest.raises(SystemExit):
            B.main(bad)
