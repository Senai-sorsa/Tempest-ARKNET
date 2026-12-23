"""Synthetic base -> fine-tune test. 44 levels, tropopause dipole, t5 scale mixture. World R = reanalysis, world O = balloon (lower levels: mean shift, spread x1.2; upper = R).
PASS RULE (set before the run): an arm is useful if, on both seeds, its lo-hi correlation closes at least half of the gap (truth - control arm) AND level CRPS excess
over the oracle is not more than 0.3 points worse than the control. Control for base arms: base; for fine-tune arms: ft_splice.
Base arms: base (recipe loss), base_func (+0.3 CRPS on layer means), base_modal (free linear Gaussian noise head on 6 smooth height modes, state-dependent), base_m16 (16 members, same rows).
Fine-tune arms (600 steps from the named base): ft_splice (independent base draw above 11 km, 4.5 km taper), ft_pair (above 11 km: distance to the frozen base member of the SAME noise),
ft_match (rank-matched draw of 8), ft_joint (true joint target: upper bound, not available in reality)."""
import torch, time, math, sys, copy
torch.set_num_threads(4); D=44; z=torch.linspace(0,18,D); up=z>=11; J=int(up.nonzero()[0])
g=torch.exp(-(z[:,None]-z[None])**2/(2*1.5**2)); s=torch.tanh((10.8-z)/1.2); C=.45*g+.5*torch.outer(s,s)+.05*torch.eye(D); C=C/torch.sqrt(torch.outer(C.diag(),C.diag())); Lc=torch.linalg.cholesky(C)
low=torch.sigmoid((9-z)/.7)
def draw(x,w="R"):
    n=len(x); chi=torch.distributions.Chi2(torch.tensor(5.)).sample((n,1)); e=torch.randn(n,D)@Lc.T*torch.sqrt(3/chi)*torch.exp(.3*x[:,2:3])
    m=.4*x[:,:1]*torch.sin(z/4)+.3*x[:,1:2]*s
    if w=="O": m=m+low*(.3*x[:,3:4]+.2); e=e*(1+.2*low)
    return m+e
dct=torch.stack([torch.cos(math.pi*(torch.arange(D)+.5)*k/D) for k in range(D)]); dct=dct/dct.norm(dim=1,keepdim=True)
bands=[(1,5),(5,10),(12.5,17)]; W=torch.stack([((z>=a)&(z<b)).float()/((z>=a)&(z<b)).sum() for a,b in bands]); W3=W
W=torch.cat([W,W[:1]+W[2:],W[1:2]+W[2:],W[:1]-W[2:],W[1:2]-W[2:],torch.ones(1,D)/D])
def crps(a,y):
    m=a.shape[1]; i=(torch.arange(1,m+1)*2-m-1).view(1,-1,1); return (a-y[:,None]).abs().mean(1)-(i*a.sort(1)[0]).sum(1)/(m*(m-1))
def es(a,y): m=a.shape[1]; d=torch.cdist(a,a); return ((a-y[:,None]).norm(dim=-1).mean(1)-d.sum((1,2))/(2*m*(m-1))).mean()/math.sqrt(a.shape[-1])
class Net(torch.nn.Module):
    def __init__(q,w=128,k=16,modal=0):
        super().__init__(); q.k=k; q.md=modal; q.i=torch.nn.Linear(6+k,w); q.b=torch.nn.ModuleList([torch.nn.Sequential(torch.nn.LayerNorm(w),torch.nn.Linear(w,w),torch.nn.SiLU(),torch.nn.Linear(w,w)) for _ in range(3)]); q.o=torch.nn.Linear(w,D)
        if modal: q.h=torch.nn.Sequential(torch.nn.Linear(6,w),torch.nn.SiLU(),torch.nn.Linear(w,modal*modal)); q.B=torch.nn.Parameter(dct[:modal].clone()*1.0)
    def noise(q,n,m):
        e=torch.randn(n,m,q.k); return torch.cat([e[...,:12],e[...,12:]*torch.sqrt(3/torch.distributions.Chi2(torch.tensor(5.)).sample((n,m,1)))],-1), torch.randn(n,m,max(q.md,1))
    def forward(q,x,m,N=None):
        e,r=N or q.noise(len(x),m); h=q.i(torch.cat([x[:,None].expand(-1,m,-1),e],-1))
        for b in q.b: h=h+b(h)
        o=q.o(h)
        if q.md: o=o+(r@q.h(x).view(-1,q.md,q.md))@q.B
        return o
with torch.no_grad(): t_=draw(torch.randn(20000,6)); sf=(t_@W.T).std(0); sd=(t_@dct.T).std(0)
def recipe(q,y): return crps(q,y).mean()+.1*es(q,y)+.5*crps(q.diff(dim=-1),y.diff(dim=-1)).mean()+.1*crps(q@dct.T/sd,y@dct.T/sd).mean()
def func(q,y): return .3*crps(q@W.T/sf,y@W.T/sf).mean()
def fit(f,steps,lr,step_loss,seed):
    torch.manual_seed(seed); opt=torch.optim.AdamW(f.parameters(),lr); sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,steps); em=copy.deepcopy(f)
    for i in range(steps):
        L=step_loss(f); opt.zero_grad(); L.backward(); opt.step(); sch.step()
        with torch.no_grad(): torch._foreach_lerp_(list(em.parameters()),list(f.parameters()),1-min(.99,(1+i)/(10+i)))
    return em
def base(seed,steps,fn=False,modal=0,m=4):
    torch.manual_seed(seed); f=Net(modal=modal)
    def L(f):
        x=torch.randn(512,6); y=draw(x); q=f(x,m); return recipe(q,y)+(func(q,y) if fn else 0)
    return fit(f,steps,1e-3,L,seed+10)
def splice(y,a): t=(1-(z-11)/4.5).clamp(0,1); return torch.where(up,a+t*(y[:,J-1:J]-a[:,J-1:J]),y)
def lay(q): return q@W3.T
def ft(b,arm,seed,steps=600):
    f=copy.deepcopy(b); ref=copy.deepcopy(b).eval()
    def L(f):
        x=torch.randn(512,6); y=draw(x,"O"); N=f.noise(512,4); q=f(x,4,N)
        if arm=="ft_joint": return recipe(q,y)
        with torch.no_grad(): r=ref(x,4,N) if arm=="ft_pair" else ref(x,8)
        if arm=="ft_pair":
            lo=q[...,:J]; yl=y[:,:J]; return crps(lo,yl).mean()*J/D+.1*es(lo,yl)+.5*crps(lo.diff(dim=-1),yl.diff(dim=-1)).mean()*J/D+1.0*(q[...,J:]-r[...,J:]).abs().mean()
        if arm=="ft_match":     # draw whose lower-layer rank equals the data's rank within the row's draws (lit_physics I1 idea)
            k=(lay(r)[...,1]<lay(y)[:,None,1]).sum(1).clamp(0,7); a=r[torch.arange(512),lay(r)[...,1].argsort(1)[torch.arange(512),k]]
        else: a=r[:,0]
        return recipe(q,splice(y,a))
    return fit(f,steps,4e-4,L,seed+20)
xt=torch.randn(4000,6)
def rep(nm,f,w,t0):
    with torch.no_grad():
        torch.manual_seed(99); y=draw(xt,w); o=torch.stack([draw(xt,w) for _ in range(24)],1); q=f(xt,24); r=lambda k:(crps(q@k,y@k).mean()/crps(o@k,y@k).mean()-1).item()*100
        A=lambda v:torch.corrcoef(lay(v-v.mean(1,keepdim=True)).reshape(-1,3).T); c,co=A(q),A(o); v=((q-q.mean(1,keepdim=True)).mean(-1)**2).mean()/((o-o.mean(1,keepdim=True)).mean(-1)**2).mean(); I=torch.eye(D)
        print(f"{nm:26} lo-hi {c[0,2]:+.2f} ({co[0,2]:+.2f}) mid-hi {c[1,2]:+.2f} ({co[1,2]:+.2f}) colvar {v:.2f} | CRPS excess % all {r(I):+.2f} low {r(I[:,~up]):+.2f} up {r(I[:,up]):+.2f} colmean {r(torch.ones(D,1)/D):+.2f} step {r((I[1:]-I[:-1]).T):+.2f}  {time.time()-t0:.0f}s",flush=True)
if __name__=="__main__":
    S=int(sys.argv[1]) if len(sys.argv)>1 else 2500
    for sd_ in (0,1):
        for nm,kw in (("base",{}),("base_func",dict(fn=True)),("base_modal",dict(modal=6)),("base_m16",dict(m=16))):
            t0=time.time(); b=base(sd_,S,**kw); rep(f"s{sd_} {nm}",b,"R",t0)
            if nm in ("base","base_func"):
                for a in ("ft_splice","ft_match","ft_pair","ft_joint"): t0=time.time(); rep(f"s{sd_} {nm}>{a}",ft(b,a,sd_),"O",t0)
