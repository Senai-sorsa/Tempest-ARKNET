"""One locked, atomic write that marks the PC2 brief's COLLISION / PRUNE_LOW_CEILING jobs with the dispatcher's own `cancel` key (reversible: remove the key).
    python data/kit/v3/agent_bridge/outbox/pc2/prune_pc2.py LIST.jsonl [--apply]
Only jobs whose state is still `queued`; the list must match exactly. pytest_end is re-pointed from a pruned job to a kept one, else it would wait for ever."""
import json, os, shutil, sys
sys.path.insert(0, os.path.join(os.getcwd(), "scripts", "queue"))
import dispatch as D

BACK = "scripts/queue/queue.jsonl.bak_pre_pc2"; MOVE = {"pytest_end": ("q7_nd64_s200_bench", "q7_lso_c1c2_pool")}
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
why = {r["id"]: f"PC2 brief {r['verdict']} ({r['plan_row']}): " + " ".join(r["reason"].split()) for r in rows if r["verdict"] in ("COLLISION", "PRUNE_LOW_CEILING")}
p = D.paths()
with D.manifest_lock(p):
    text = D.read(p["manifest"]); jobs, bad = D.load(p["manifest"]); st = D.read_json(p["state"], {}).get("jobs", {}); by = {j["id"]: j for j in jobs}
    status = lambda i: st.get(i, {}).get("status", "queued")
    assert not bad, bad
    assert set(why) <= set(by), sorted(set(why) - set(by))
    late = {i: status(i) for i in why if status(i) != "queued" or by[i].get("cancel")}; todo = {i: w for i, w in why.items() if i not in late}
    out, moved = [], []
    for line in text.splitlines():
        d = json.loads(line) if line.strip() and not line.lstrip().startswith("#") else None
        if d and d["id"] in todo:
            line = json.dumps({**d, "cancel": todo[d["id"]]}, ensure_ascii=False)
        elif d and d["id"] in MOVE:
            a, b = MOVE[d["id"]]; assert a in d["depends_on"] and b in by and b not in todo and status(d["id"]) == "queued"
            d["depends_on"] = [k for k in d["depends_on"] if k != a] + [b] * (b not in d["depends_on"]); line = json.dumps(d, ensure_ascii=False); moved.append((d["id"], d["depends_on"]))
        out.append(line)
    orphan = [j["id"] for j in jobs if j["id"] not in todo and status(j["id"]) == "queued" and not j.get("cancel") and set(j.get("depends_on") or []) & set(todo) and j["id"] not in MOVE]
    print(f"to cancel {len(todo)}, skipped {late}, moved {moved}, kept jobs left without input {orphan}"); assert not orphan
    if "--apply" in sys.argv:
        assert not os.path.exists(BACK), BACK
        shutil.copy2(p["manifest"], BACK); D.write_atomic(p["manifest"], "\n".join(out) + "\n"); print("written; backup", BACK)
