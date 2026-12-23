p='l6_f1a_input.py'; s=open(p,encoding='utf-8').read()
i=s.index('# ln p at 18 km'); j=s.index('X0 = z["mB"]')
s=s[:i]+'''# ln p at 18 km: from ERA5's own 100 hPa height at the place, one hydrostatic step with the row's 17 km T
import eccodes as ec
H100 = np.zeros(n)
for y in range(2004, 2024):
    o = {}
    with open(f"data/raw/era5_ml_z/{y}.grib", "rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            if ec.codes_get(g, "level") == 100 and ec.codes_get(g, "hour") == 0: o[A0(np.array([ec.codes_get(g, "date")]))[0]] = ec.codes_get_values(g).reshape(91, 180)[3:88:3, ::5] / G0
            ec.codes_release(g)
    for d in np.unique(day[yr == y]): r = np.flatnonzero(day == d); H100[r] = at(o[d][:, :, None, None, None], r)[:, 0, 0, 0]
lnp18 = np.log(1e4) - (18000. - H100) * G0 / Rd / z["top"][:, 1].astype(float)
'''+s[j:]
s=s.replace('"K (18 km pressure is approximated here)"','"K"')
open(p,'w',encoding='utf-8').write(s)
