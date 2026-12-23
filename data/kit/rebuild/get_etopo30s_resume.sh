cd /c/Users/Senai/Tempest-ARKNET
# Resume of get_etopo30s.sh after curl (18) (server closed the transfer at 1.1 GB): curl --retry does not retry error 18, so loop -C - resumes; then check the file opens with the full grid. Run with nohup bash <file> &
D=data/raw/etopo2022_30s; F=$D/ETOPO_2022_v1_30s_N90W180_surface.nc; L=data/kit/rebuild/chain_H.log
U=https://www.ngdc.noaa.gov/thredds/fileServer/global/ETOPO2022/30s/30s_surface_elev_netcdf/ETOPO_2022_v1_30s_N90W180_surface.nc
ok=0
for n in $(seq 1 20); do
  curl -sSL --retry 5 --retry-delay 30 -C - -o $F.part $U >> $D/download.log 2>&1 && { ok=1; break; }
  echo "attempt $n ended $(date +%H:%M) size $(stat -c %s $F.part)" >> $D/download.log; sleep 30
done
[ $ok = 1 ] && .venv/Scripts/python -I -c "import h5py,sys; f=h5py.File(sys.argv[1],'r'); assert f['z'].shape==(21600,43200); f['z'][21599,43199]" $F.part >> $D/download.log 2>&1 && mv $F.part $F && echo "ETOPO2 done $(date +%H:%M) $(stat -c %s $F)" >> $L || echo "ETOPO2 failed $(date +%H:%M)" >> $L
