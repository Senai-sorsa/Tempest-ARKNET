cd /c/Users/Senai/Tempest-ARKNET
# I5 v2: ETOPO 2022 30 arc-second surface elevation (NOAA NCEI, public), for station-scale terrain roughness / position. Run with nohup bash <file> &
D=data/raw/etopo2022_30s; F=$D/ETOPO_2022_v1_30s_N90W180_surface.nc
curl -sSL --retry 5 --retry-delay 30 -C - -o $F.part https://www.ngdc.noaa.gov/thredds/fileServer/global/ETOPO2022/30s/30s_surface_elev_netcdf/ETOPO_2022_v1_30s_N90W180_surface.nc >> $D/download.log 2>&1 && mv $F.part $F && echo "ETOPO done $(date +%H:%M) $(stat -c %s $F)" >> data/kit/rebuild/chain_H.log || echo "ETOPO failed $(date +%H:%M)" >> data/kit/rebuild/chain_H.log
