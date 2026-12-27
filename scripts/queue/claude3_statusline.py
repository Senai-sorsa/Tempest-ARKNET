"""Status line of the claude3 session: reads Claude Code's JSON on stdin, records the usage windows in claude3_status.json, prints one line.

Only for claude3's own settings: the Main Queue Manager runs on another account, and its figures would overwrite claude3's.
Fields used, each of which may be missing or null: model.display_name, rate_limits.five_hour and rate_limits.seven_day (used_percentage, resets_at).
Without usable figures the file stays as it is. Never fails: any error still prints a line and exits 0."""
import json, os, sys, time


def field(d, *keys):
    for k in keys:
        d = d.get(k) if isinstance(d, dict) else None
    return d


def line(raw):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bridge as B
    try:
        d = json.loads(raw.decode("utf-8-sig", "replace"))
    except ValueError:
        d = {}
    now = time.time(); new = {k: (field(d, "rate_limits", k, "used_percentage"), field(d, "rate_limits", k, "resets_at")) for k in ("five_hour", "seven_day")}
    if any(B.number(u) is not None for u, _ in new.values()):
        B.update_status(new, "statusline", now)
    s = B.read_status(); ok, secs, _ = B.verdict(s, now); w = B.windows_of(s) if s else {}; out = []
    for k, name in (("five_hour", "5h"), ("seven_day", "7d")):
        u, t = (w[k]["used_pct"], w[k]["resets_at"]) if k in w else (None, None)
        out.append(f"{name} --" if u is None or t and t <= now else f"{name} {u:.0f}%" + (f" (resets {time.strftime('%a %H:%M', time.localtime(t))})" if t else ""))
    r = [x[1] for x in B.rows()]; name = field(d, "model", "display_name")
    return " | ".join([name if isinstance(name, str) and name else "claude3", *out, "AVAILABLE" if ok else f"PAUSED {B.left(secs)}", f"inbox {r.count('open')}"])


if __name__ == "__main__":
    try:
        text = line(sys.stdin.buffer.read())
    except BaseException:                                  # a status line must never break the session
        text = "claude3 | usage not known"
    try:
        print(" ".join(text.split()).encode("ascii", "replace").decode(), flush=True)
    finally:
        os._exit(0)
