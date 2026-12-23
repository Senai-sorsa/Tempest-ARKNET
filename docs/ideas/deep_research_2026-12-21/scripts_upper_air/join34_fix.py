"""join34.py with the three-class copula of copula_state.py in the strat_ext layer (a look, DEV). Runs the code of both scripts unchanged; only ext() is replaced. Also saves the candidate matrices. Usage: join34_fix.py a"""
import os, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D]; run = sys.argv[1]; sys.argv = ["x", "0"]
src = open(os.path.join(D, "copula_state.py"), encoding="utf-8").read(); exec(src[:src.index("u = np.unique(")])
CP = fitset(np.arange(len(d["st"])))["sd3"]; np.savez(os.path.join(D, "copula_sd3.npz"), edges=CP[1], chol=np.stack(CP[2])); print("class edges of mean log sd:", CP[1].round(3))
drawC = draw; EC = E
j = open(os.path.join(D, "join34.py"), encoding="utf-8").read().replace("from ua import *", "from ua import *\next = lambda c, top, seed: drawC(c.lat.to_numpy(), c.lon.to_numpy(), c.t.to_numpy(), c.elev_.to_numpy(), top, CP, seed)")
sys.argv = ["x", run]; exec(j)
