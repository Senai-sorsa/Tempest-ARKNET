"""w4 (lapse limit drawn from balloons) on the fair 2019-21 base of w5 (recipe's own T steps applied). Same rule as w4. Usage: <bank> <work.npz> [k]"""
import sys, os; F_ = os.path.dirname(os.path.abspath(__file__)); bank, work = sys.argv[1:3]; extra = sys.argv[3:]
s = open(os.path.join(F_, "w4_soft_cap.py"), encoding="utf8").read(); o = 'exec(a + b.split("for a in arms.split")[0])'; assert o in s
s = s.replace(o, "exec((a + b.split('for a in arms.split')[0]).replace('np.load(R + \"b5_lr4nf4k_msw3a.npz\")', 'np.load(work)'))"); sys.argv = [sys.argv[0], "b5", bank, *extra]; exec(s)
