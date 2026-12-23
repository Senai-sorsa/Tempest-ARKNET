"""Is one plain kernel enough at 19-34 km as well? share * exp(-(chord/L)^p - (hours/tau)^q), the same for all heights, against the learned place-dependent fields of c4 (kernels4.npz).
Same balloon pairs, base marginals (sd3), fit years and judge years as c4. Prints per variable and height: CRPS of the difference plain vs c4 / vs same / vs independent (100-1000 km), sizes per bin.
Rule set before the run: plain is good enough for a first opt-in if it loses <= 2 % CRPS to c4 at every variable and height and every size (100-4000 km, 12-120 h) lies in .80-1.25.
Usage: k1_plain_low.py [K] [base]"""
import os
HDIR = os.path.dirname(os.path.abspath(__file__)); SRC = open(os.path.join(HDIR, "c4_wave_kernels.py"), encoding="utf8").read()
PART1 = SRC[:SRC.index("net = Net(); opt")]; PART2 = SRC[SRC.index("J = prep(rows("):SRC.index("with torch.no_grad(): rho = torch.cat")]
exec(compile(PART1.replace("os.path.abspath(__file__)", "HDIR + '/x'"), "c4a", "exec"))
class Plain(torch.nn.Module):
    def __init__(s): super().__init__(); s.a = torch.nn.Parameter(torch.tensor([1.5, 7.2, 0., 4., 0.]))
    def rho(s, Fa, Fb, D, dl, L, dn):
        c = (12742 * torch.sin((D / 12742).clamp(max=1.5708))).clamp(min=1e-2); x = s.a
        return (torch.sigmoid(x[0]) * torch.exp(-(c / x[1].exp())**(2 * torch.sigmoid(x[2])) - (L.clamp(min=1e-3) / x[3].exp())**(2 * torch.sigmoid(x[4]))))[:, None].expand(-1, len(lv))
pl = Plain(); opt = torch.optim.Adam(pl.parameters(), .05); tr = torch.nonzero(~va)[:, 0]
for i in range(400): j = tr[torch.randint(len(tr), (8192,))]; l = (nll(pl, [x[j] for x in X]) * bw[j]).mean(); opt.zero_grad(); l.backward(); opt.step()
x = pl.a.detach(); par = [float(torch.sigmoid(x[0])), float(x[1].exp()), float(2 * torch.sigmoid(x[2])), float(x[3].exp()), float(2 * torch.sigmoid(x[4]))]; print("plain kernel: share, km, power, hours, power", np.round(par, 3)); np.savez(os.path.join(HDIR, "kernel_plain_low.npz"), par=par)
net = Net(); kz = np.load(os.path.join(HDIR, "kernels4.npz")); net.load_state_dict({k: T(kz[k.replace(".", "_")]) for k in net.state_dict()})
exec(compile(PART2, "c4b", "exec"))
with torch.no_grad(): R2 = {n_: torch.cat([m_.rho(*[x[j] for x in Y[:6]]) for j in torch.arange(len(q)).split(8192)]).numpy() for n_, m_ in (("net", net), ("plain", pl))}
t = SRC[SRC.index("W = np.random"):SRC.index('z = J["r"]["z"]')]; exec(compile(t, "c4c", "exec")); bad = []
for i, v in enumerate("uvT"):
    for h, j0 in ((20, 1), (24, 5), (30, 11)):
        c_ = i * 12 + j0; dy = J["dy"][:, c_]; sa, sb = J["r"]["sd"][J["a"], lv[c_]], J["r"]["sd"][J["b"], lv[c_]]; S = {k: np.sqrt(np.maximum(sa**2 + sb**2 - 2 * r * sa * sb, 1e-4)) for k, r in dict(same=1., indep=0., net=R2["net"][:, c_], plain=R2["plain"][:, c_]).items()}; F = {k: crps(x, dy) for k, x in S.items()}
        sz = {k: [np.sqrt((S[k][q == b]**2).mean() / (dy[q == b]**2).mean()) if (q == b).sum() > 200 else np.nan for b in range(NB)] for k in ("plain", "net")}; bad += [f"{v}{h} {names[b]}:{x:.2f}" for b, x in enumerate(sz["plain"]) if names[b] not in ("0-100", "4000-7000", "216h", "240h") and not .8 <= x <= 1.25 and np.isfinite(x)]
        print(f"== {v} {h} km | plain vs net {ci(F['plain'], F['net'], near)} | vs same {ci(F['plain'], F['same'], near)} | vs indep {ci(F['plain'], F['indep'], near)}\n   size plain", " ".join(f"{n_}:{x:.2f}" for n_, x in zip(names, sz["plain"])))
print("plain sizes outside .80-1.25:", len(bad), bad)
