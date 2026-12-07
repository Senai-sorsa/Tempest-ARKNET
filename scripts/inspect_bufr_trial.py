"""Read-only check of one NCEI global upper-air BUFR month (Upperair-BUFR_dYYYYMM_*.tar.gz) before any bulk pull.

    python -I scripts/inspect_bufr_trial.py data/raw/dl_bufr_trial/Upperair-BUFR_d202106_c20210711.tar.gz \
        [--holdout configs/global_holdout.toml] [--igra-list data/raw/igra_list/igra2-station-list.txt] [--max-msgs 3000]

Nothing is extracted to disk: the tar is streamed in memory. Step 1 (no decoder needed) prints the tar layout.
Step 2 (needs `pip install eccodes` + a working ecCodes library) decodes up to --max-msgs messages and reports, per station,
how many levels a sounding has (IGRA standard ~ 20-100; true high-res = hundreds to thousands) and flags any station
within radius_deg of a locked holdout place. Run with -I so nothing inside the download folder can be imported.
"""
import argparse
import gzip
import io
import math
import tarfile
import tomllib
from collections import Counter, defaultdict


def bufr_messages(blob):
    """Yield each BUFR message (edition 3/4: total length in bytes 4-6) found in a byte string."""
    i = blob.find(b"BUFR")
    while i != -1 and i + 8 <= len(blob):
        n = int.from_bytes(blob[i + 4:i + 7], "big")
        if n < 8 or i + n > len(blob):
            i = blob.find(b"BUFR", i + 4)
            continue
        if blob[i + n - 4:i + n] == b"7777":
            yield blob[i:i + n]
            i = blob.find(b"BUFR", i + n)
        else:
            i = blob.find(b"BUFR", i + 4)


def unwrap(name, data):
    """Yield (name, bytes) leaves, opening nested gzip/tar members in memory."""
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
        name = name.removesuffix(".gz")
    if tarfile.is_tarfile(io.BytesIO(data)) and b"BUFR" not in data[:512]:
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            for m in t:
                if m.isfile():
                    yield from unwrap(f"{name}/{m.name}", t.extractfile(m).read())
    else:
        yield name, data


def gc_deg(la1, lo1, la2, lo2):
    p1, p2, dl = math.radians(la1), math.radians(la2), math.radians(lo2 - lo1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def holdout_places(toml_path, igra_list):
    h = tomllib.load(open(toml_path, "rb"))
    pts = [(s["name"], s["lat"], s["lon"]) for s in h.get("site", [])]
    ids = set(h.get("igra", []))
    for line in open(igra_list, encoding="utf-8", errors="replace"):
        if line[:11] in ids:
            pts.append((line[:11], float(line[12:20]), float(line[21:30])))
    return pts, float(h["radius_deg"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tar")
    ap.add_argument("--holdout", default="configs/global_holdout.toml")
    ap.add_argument("--igra-list", default="data/raw/igra_list/igra2-station-list.txt")
    ap.add_argument("--max-msgs", type=int, default=3000)
    a = ap.parse_args()

    # Step 1: layout
    sizes, exts, msgs, leaves = [], Counter(), [], 0
    with tarfile.open(a.tar, "r:*") as t:
        for m in t:
            if not m.isfile():
                continue
            for name, data in unwrap(m.name, t.extractfile(m).read()):
                leaves += 1
                sizes.append(len(data))
                exts[name.rsplit(".", 1)[-1] if "." in name.rsplit("/", 1)[-1] else "(none)"] += 1
                if leaves <= 5:
                    print(f"  sample file: {name} ({len(data)} B)")
                if len(msgs) < a.max_msgs:
                    msgs.extend(bufr_messages(data))
    print(f"STEP 1: {leaves} files, {sum(sizes)/1e9:.2f} GB unpacked, extensions {dict(exts)}, "
          f"{len(msgs)} BUFR messages kept for step 2")
    if not msgs:
        raise SystemExit("no BUFR messages found - layout not as expected, stop here and report the sample names above")

    # Step 2: decode
    try:
        import eccodes as ec
    except Exception as e:  # noqa: BLE001 - missing package or missing C library
        raise SystemExit(f"STEP 2 skipped: eccodes not usable here ({type(e).__name__}: {e}). Run step 2 on the cluster.")
    held, radius = holdout_places(a.holdout, a.igra_list)
    levels = defaultdict(list)
    where, bad = {}, 0
    for raw in msgs[:a.max_msgs]:
        h = ec.codes_new_from_message(raw)
        try:
            ec.codes_set(h, "unpack", 1)
            sid = f"{ec.codes_get(h, 'blockNumber'):02d}{ec.codes_get(h, 'stationNumber'):03d}"
            n = ec.codes_get_size(h, "pressure")
            levels[sid].append(n)
            where[sid] = (ec.codes_get(h, "latitude"), ec.codes_get(h, "longitude"))
        except Exception:  # noqa: BLE001 - non-sounding or malformed messages are counted, not fatal
            bad += 1
        finally:
            ec.codes_release(h)
    hr = {s for s, v in levels.items() if max(v) >= 300}
    print(f"STEP 2: {len(levels)} stations decoded, {bad} messages skipped; {len(hr)} stations with >= 300 levels (high-res)")
    for s in sorted(levels, key=lambda s: -max(levels[s]))[:15]:
        print(f"  WMO {s}  lat/lon {where[s][0]:.2f},{where[s][1]:.2f}  levels max {max(levels[s])}  n={len(levels[s])}")
    near = [(s, n) for s, (la, lo) in where.items() for n, hla, hlo in held if gc_deg(la, lo, hla, hlo) <= radius]
    print(f"HOLDOUT: {len(near)} decoded stations within {radius} deg of a locked place -> must be dropped: {near}")


if __name__ == "__main__":
    main()
