"""D12: fetch the ARM SGP order (915 MHz wind profiler + Doppler-lidar wind profiles, Lamont C1) by anonymous FTP.

Order files are removed by ARM 15 days after the order date, so run soon. Resumable: a file whose local size
matches the server is skipped; downloads go to .part and are renamed when complete. One connection only.
Data: CC-BY 4.0. Credit line + DOIs 10.5439/1993735 (915RWPWINDCON) and 10.5439/1178582 (DLPROFWIND4NEWS).

usage: python -I -u scripts/global/fetch_d12_arm.py ORDER_PATH OUTDIR [ONLY]   e.g. /<arm_user>/<order_id> data/raw/arm_sgp
"""
import ftplib, os, sys, time
from pathlib import PurePosixPath

HOSTS = ("ftp.archive.arm.gov", "ftp2.archive.arm.gov")


def connect():
    for h in HOSTS:
        try:
            f = ftplib.FTP(h, timeout=120); f.login(); f.voidcmd("TYPE I"); return f  # binary, so SIZE works
        except (OSError, ftplib.Error) as e:
            print(f"connect {h} failed: {e!r}", flush=True)
    raise SystemExit("no ARM FTP host reachable")


def listing(f, path):
    """Order paths from the order's file_list.txt (ARM refuses MLSD inside the datastream folders)."""
    lines = []
    f.retrlines(f"RETR {path}/file_list.txt", lines.append)
    return [s.strip() for s in lines if s.strip().startswith(path + "/")]


def safe_name(order, p):
    rel = PurePosixPath(p).relative_to(order)
    assert ".." not in rel.parts and not rel.is_absolute(), p  # never write outside OUTDIR
    return os.path.join(*rel.parts)


def main():
    order, outdir = sys.argv[1].rstrip("/"), sys.argv[2]
    only = sys.argv[3] if len(sys.argv) > 3 else ""  # optional datastream filter, e.g. dlprofwind4news
    f = connect()
    files = [p for p in listing(f, order) if only in p]
    print(f"{len(files)} files in {order}", flush=True)
    f.voidcmd("TYPE I")
    done = got = fails = 0
    for p in files:
        dst = os.path.join(outdir, safe_name(order, p))
        for attempt in range(3):
            try:
                size = f.size(p); break
            except (OSError, EOFError, ftplib.Error) as e:
                print(f"size retry {p}: {e!r}", flush=True); time.sleep(10)
                try: f.quit()
                except Exception: pass
                f = connect()
        else:
            fails += 1; print(f"FAIL size {p}", flush=True); continue
        if os.path.exists(dst) and os.path.getsize(dst) == size:
            done += 1; continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + ".part"
        for attempt in range(3):
            try:
                with open(tmp, "wb") as fh:
                    f.retrbinary(f"RETR {p}", fh.write, blocksize=1 << 16)
                if os.path.getsize(tmp) != size:
                    raise IOError(f"size {os.path.getsize(tmp)} != {size}")
                os.replace(tmp, dst); got += 1; break
            except (OSError, EOFError, ftplib.Error) as e:
                print(f"retry {attempt + 1} {p}: {e!r}", flush=True)
                time.sleep(10)
                try: f.quit()
                except Exception: pass
                f = connect()
        else:
            fails += 1; print(f"FAIL {p}", flush=True)
            if os.path.exists(tmp): os.remove(tmp)
        if got and got % 200 == 0:
            print(f"{done + got}/{len(files)} files", flush=True)
    print(f"arm done: {got} new, {done} already had, {fails} failed", flush=True)


if __name__ == "__main__":
    main()
