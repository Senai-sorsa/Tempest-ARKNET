"""Download the climate driver indices (ONI, QBO u30/u50, warm water volume). Always refreshed: they update monthly.

    python -m tempest.ingest.fetch_indices [--out data/raw/indices]
"""
import argparse
import os

from tempest.ingest.fetch_igra import download

URLS = {
    "oni.txt": "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
    "qbo_u30.txt": "https://www.cpc.ncep.noaa.gov/data/indices/qbo.u30.index",
    "qbo_u50.txt": "https://www.cpc.ncep.noaa.gov/data/indices/qbo.u50.index",
    "wwv.txt": "https://www.pmel.noaa.gov/tao/wwv/data/wwv.dat",
    "gistemp.csv": "https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv",  # global mean temperature anomaly (GMST)
}
I17 = {  # opt-in (--i17): daily teleconnection + MJO indices for the 1-12 km wind information test; users cut at <= 2023
    "nao_daily.csv": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.nao.cdas.z500.19500101_current.csv",
    "pna_daily.csv": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.pna.cdas.z500.19500101_current.csv",
    "ao_daily.csv": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.cdas.z1000.19500101_current.csv",
    "aao_daily.csv": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.aao.cdas.z700.19790101_current.csv",
    "rmm.txt": "http://www.bom.gov.au/climate/mjo/graphics/rmm.74toRealtime.txt",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="data/raw/indices")
    ap.add_argument("--i17", action="store_true", help="fetch only the I17 daily NAO/PNA/AO/AAO + MJO RMM files")
    a = ap.parse_args()
    for name, url in (I17 if a.i17 else URLS).items():
        download(url, os.path.join(a.out, name), refresh=True)


if __name__ == "__main__":
    main()
