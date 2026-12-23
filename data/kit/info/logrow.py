"""Append one result to the three logs: MASTER_PLAN §7 row (newest first, above the current top row), REBUILD section, To-do line.
argv: json file with keys id, row (full markdown row), title, body, todo."""
import io, json, re, sys
d = json.load(io.open(sys.argv[1], encoding="utf-8"))
p = "docs/plans/MASTER_PLAN.md"; s = io.open(p, encoding="utf-8").read()
m = re.search(r"^\| 0l\w \|", s, re.M)          # current newest row
assert m and f"| {d['id']} |" not in s
s = s[:m.start()] + d["row"].rstrip("\n") + "\n" + s[m.start():]
io.open(p, "w", encoding="utf-8", newline="").write(s)
p = "docs/results/REBUILD_LOCAL_EXPERIMENTS.md"; s = io.open(p, encoding="utf-8").read()
io.open(p, "w", encoding="utf-8", newline="").write(s.rstrip("\n") + f"\n\n## {d['id']} {d['title']} (2026-12-11)\n\n{d['body'].strip()}\n")
p = "To-do-Concise.md"; s = io.open(p, encoding="utf-8").read()
k = s.index("[x] **0l4:**")
io.open(p, "w", encoding="utf-8", newline="").write(s[:k] + f"[x] **{d['id']}:** {d['todo']}\n\n" + s[k:])
print("logged", d["id"])
