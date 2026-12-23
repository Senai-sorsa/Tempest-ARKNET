import sys, runpy
ref = sys.argv.pop(1)
sys.meta_path[:] = [f for f in sys.meta_path if "editable" not in type(f).__module__.lower() and "editable" not in repr(f).lower()]
sys.path[:] = [ref] + [p for p in sys.path if "Tempest-ARKNET" not in p.replace("\\", "/") or "site-packages" in p]
import tempest_arknet.api as a, tempest_weather as w
assert a.__file__.replace("\\", "/").startswith(ref.replace("\\", "/")), a.__file__
assert w.__file__.replace("\\", "/").startswith(ref.replace("\\", "/")), w.__file__
print("ref import ok:", a.__file__, file=sys.stderr)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
