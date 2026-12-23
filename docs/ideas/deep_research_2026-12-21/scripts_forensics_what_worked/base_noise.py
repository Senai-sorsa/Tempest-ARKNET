"""Is the lost u 12-18 km gain real? ERA5-base models (no balloon fine-tune), % vs t43_am_daily."""
import os; os.chdir(r".")
import curve
names=[n for n in curve.A if any(n.startswith(p) for p in("t46c","t43","i9","i5_base","i5b_base","i5e_base","i5d_base","i5f_base","t42","i5e_w768"))]
curve.table("t43_am_daily",sorted(names,key=lambda n:curve.T[n]),["crps u 12-18 km","crps v 12-18 km","crps T 12-18 km","vario u","vario v","tw spd>q90 12-18 km"])
