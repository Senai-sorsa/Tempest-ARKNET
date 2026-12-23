import os; os.chdir(r".")
from curve import table
n="t46c_wind_half t59a_balloon_ft t59d_balloon_uv t59j_balloon_uv_wbank07 t59p_balloon_wbank_t17s500 t59p_uvrh i9_base i9_ft sb4_ee i7i_sb4short sb11c_anchor12k_kl sb11f_anchor12k_taper sb11h_anchor12k_taper6k sb11k_anchor12k_taper4500 sb11n_anchor11k_taper4500 sb11n_anchor11k_taper4500_s100 i5_base i5_ft i5b_ft i5c_ft i5d_base i5d_ft i5e_base i5e_ft i5f_ft i5i_ft ra78h_tz1k gx_i17c s2_gx19b_i17c gx22b_cc10 gx22c_ccd10 gx22d_ccd03 gx22h_ssruv gx22k_tfade3 gx22le_s100".split()
table("t43_am_daily",n,["crps u 5-12 km","crps u 12-18 km","crps v 5-12 km","crps v 12-18 km","crps T 5-12 km","crps T 12-18 km","vario u","vario v","vario T","minT_5_18","jetmax_5_16","tw spd>q90 12-18 km"])
