"""Private CPU sampling of a checkpoint on DEV cases of 2022-23 (or b5) with the bench's own cmd_model; output only to argv[1]. Not a gate run. usage: OUTDIR TAG PT NAME"""
import sys,os,argparse; sys.path[:0]=[os.getcwd(),"scripts/global"]
import pandas as pd, rebuild_bench as B
out,tag,pt,nm=sys.argv[1:5]; c=pd.read_csv(B.case_files(tag)[0]); c=c[c.year<=2023].reset_index(drop=True); assert c.year.max()<=2023 and c.year.min()>=2019
p=f"{out}/{tag}_le2023.csv"; c.to_csv(p,index=False); B.case_files=lambda t:(p,None); B.OUT=out
B.cmd_model(argparse.Namespace(tag=tag,model_out=f"{tag}_{nm}",bundle=os.path.join(B.ROOT,"models","global","bundle_v3"),ztrop="data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz",pt=pt,site_elev_input=False,ix_fill0=False,qmc=False,raw=True,obs=None,obs_file=None,obs_sigma=None,obs_year=2022))
