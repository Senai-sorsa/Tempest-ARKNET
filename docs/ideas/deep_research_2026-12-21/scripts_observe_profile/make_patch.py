"""Builds the patched COPY of tempest/output/stack_atmosphere.py in work/tempest/output/ and observe_profile.patch. The repo module is only read. Refuses to overwrite: give a new tag."""
import difflib, os, sys
S = "docs/ideas/deep_research_2026-12-21/scripts_observe_profile/"; P = "tempest/output/stack_atmosphere.py"; tag = sys.argv[1] if len(sys.argv) > 1 else ""
a = open(P, encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in a else "\n"; a = a.replace("\r\n", "\n")
new = open(S + "observe_profile_code.py", encoding="utf-8").read().split("# --- cut ---\n")[1]
def sub(t, old, rep): assert t.count(old) == 1, (t.count(old), old); return t.replace(old, rep)
b = sub(a, "\n\nclass StackAtmosphere:\n", "\n\n" + new.strip("\n") + "\n\n\nclass StackAtmosphere:\n")
b = sub(b, 'turning=True, observe=None):', 'turning=True, observe=None, observe_profile=None):')
b = sub(b, 'turning); None (default) leaves the numbers unchanged."""', '''turning); None (default) leaves the numbers unchanged.
        observe_profile (opt-in, unproven on this bundle): per case None, one sounding dict or a list of them -> update_on_soundings()
        (applied before observe, the newer reading); None (default) leaves the numbers unchanged."""''')
b = sub(b, "        if observe is not None:\n            out = observe_pad(", '''        if observe_profile is not None:
            out = update_on_soundings(out, observe_profile, c, self.cfg.get("heights_m", HEIGHTS))
        if observe is not None:
            out = observe_pad(''')
d = "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + P, "b/" + P))
w = S + "work" + tag + "/tempest/output/"; os.makedirs(w, exist_ok=True)
for f, t in ((w + "stack_atmosphere.py", b), (S + "observe_profile" + tag + ".patch", d)):
    with open(f, "x", encoding="utf-8", newline="") as h: h.write(t.replace("\n", nl))
print("patch lines", d.count("\n"), "| line ends", repr(nl))
