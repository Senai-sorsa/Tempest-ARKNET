from curve import A, table
crps=[f"crps {v} {z} km" for v in "uvT" for z in ("0-1","1-5","5-12","12-18")]
other=sorted(k for k in A["t43_am_daily"] if not k.startswith("crps"))
A1="t1_base t6a_depart10_p07 t19_p07_8k t19_comb_8k t29_comb t31_comb_tlow t32_comb_blocks t34_vortex t34b_vortex_l1 t38_vortex_daily t43_am_daily t46c_wind_half t59a_balloon_ft t59j_balloon_uv_wbank07 t59p_balloon_wbank_t17s500 t59p_uvrh i5_ft i9_ft i5d_ft i5e_ft i5f_ft sb11n_anchor11k_taper4500 ra40_sqrt ra78h_tz1k ra78h_tz1k_s100 gx19b_ple16 gx_i17c s2_gx19b_i17c s2_gx19b_i17c_s100 gx22h_ssruv gx22k_tfade3 gx22k_tfade3_s100 gx22le_s100 gx22le_s200 e0_mini h3a_analog_k100".split()
table("t1_base",A1,crps)
print(other); table("t43_am_daily",A1[9:],other[:12]); table("t43_am_daily",A1[9:],other[12:])
