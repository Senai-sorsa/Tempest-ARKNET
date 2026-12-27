"""V3 s1.199 v3 (last round): law folders with one shared u-v member order per anchor (corridor_pattern opts.json
share_uv). data/kit/v3/s1199v3/base_s = data/kit/v3/s1199 + share_uv; a_s = data/kit/v3/s1199v2/a + share_uv.
The law files are copied unchanged; existing folders are never overwritten.
usage: v3_s1199v3_laws.py
"""
import json
import os
import shutil

OUT = "data/kit/v3/s1199v3"
SRC = {"base_s": "data/kit/v3/s1199", "a_s": "data/kit/v3/s1199v2/a"}


def main():
    for name, src in SRC.items():
        d = os.path.join(OUT, name)
        if os.path.exists(os.path.join(d, "opts.json")):
            print("exists", d); continue
        os.makedirs(d, exist_ok=True)
        for f in ("n1_law.npz", "m3_law.npz"):
            shutil.copyfile(os.path.join(src, f), os.path.join(d, f))
        with open(os.path.join(d, "opts.json.tmp"), "w", encoding="utf-8") as f:
            json.dump({"share_uv": True, "from": src}, f)
        os.replace(os.path.join(d, "opts.json.tmp"), os.path.join(d, "opts.json"))
        print("made", d)


if __name__ == "__main__":
    main()
