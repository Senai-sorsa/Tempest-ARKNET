"""Short view of a score_nets output: 19-30 km pooled change per variable and group."""
import re, sys
for l in open(sys.argv[1]):
    l = l.rstrip()
    if l.startswith(('===', '--')):
        print(l[:40]); continue
    if not l.strip(): continue
    parts = l.split('|')
    out = []
    for p in parts:
        v = re.search(r'\b([uvT]) 19-22', p); w = re.search(r'19-30:(\S+)', p); b = re.search(r'bias (\S+)', p)
        out.append(f"{v and v.group(1)} {w and w.group(1)} ({b and b.group(1)})")
    print('  ', l[:12], ' | '.join(out))
