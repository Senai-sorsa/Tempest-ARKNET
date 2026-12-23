"""Synthetic: does the recipe's score learn a tropopause dipole, and does a CRPS on a few layer means fix it, also when the main target is spliced?
44 levels, t(5) scale mixture, heteroscedastic, low signal. m = 4, fair CRPS + 0.1 ES/sqrt(D) + 0.5 step CRPS + 0.1 DCT CRPS, as the recipe."""
import torch, time, math, sys
torch.set_num_threads(4); D=44; z=torch.linspace(0,18,D); up=z>=11
g=torch.exp(-(z[:,None]-z[None])**2/(2*1.5**2)); s=torch.tanh((10.8-z)/1.2); C=.45*g+.5*torch.outer(s,s)+.05*torch.eye(D); C=C/torch.sqrt(torch.outer(C.diag(),C.diag())); Lc=torch.linalg.cholesky(C)
def draw(x,G):
    n=len(x); chi=torch.distributions.Chi2(torch.tensor(5.)).sample((n,1)); e=torch.randn(n,D)@Lc.T
    return .4*x[:,:1]*torch.sin(z/4)+.3*x[:,1:2]*s+torch.exp(.3*x[:,2:3])*e*torch.sqrt(3/chi)
dct=torch.stack([torch.cos(math.pi*(torch.arange(D)+.5)*k/D) for k in range(D)]); dct=dct/dct.norm(dim=1,keepdim=True)
bands=[(1,5),(5,10),(12.5,17)]; W=torch.stack([((z>=a)&(z<b)).float()/((z>=a)&(z<b)).sum() for a,b in bands]); W=torch.cat([W,W[:1]+W[2:],W[1:2]+W[2:],W[:1]-W[2:],W[1:2]-W[2:],torch.ones(1,D)/D])
def crps(a,y):
    m=a.shape[1]; i=(torch.arange(1,m+1)*2-m-1).view(1,-1,1); return (a-y[:,None]).abs().mean(1)-(i*a.sort(1)[0]).sum(1)/(m*(m-1))
def es(a,y): m=a.shape[1]; d=torch.cdist(a,a); return ((a-y[:,None]).norm(dim=-1).mean(1)-d.sum((1,2))/(2*m*(m-1))).mean()/math.sqrt(D)
class Net(torch.nn.Module):
    def __init__(q,w=128,k=16): super().__init__(); q.k=k; q.i=torch.nn.Linear(6+k,w); q.b=torch.nn.ModuleList([torch.nn.Sequential(torch.nn.LayerNorm(w),torch.nn.Linear(w,w),torch.nn.SiLU(),torch.nn.Linear(w,w)) for _ in range(3)]); q.o=torch.nn.Linear(w,D)
    def forward(q,x,m):
        e=torch.randn(len(x),m,q.k); e=torch.cat([e[...,:12],e[...,12:]*torch.sqrt(3/torch.distributions.Chi2(torch.tensor(5.)).sample((len(x),m,1)))],-1); h=q.i(torch.cat([x[:,None].expand(-1,m,-1),e],-1))
        for b in q.b: h=h+b(h)
        return q.o(h)
xt=torch.randn(3000,6)
def run(arm,seed,steps=1500):
    torch.manual_seed(seed); f=Net(); opt=torch.optim.AdamW(f.parameters(),1e-3); sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,steps); sf=(draw(torch.randn(20000,6),0)@W.T).std(0); sd=(draw(torch.randn(20000,6),0)@dct.T).std(0)
    for _ in range(steps):
        x=torch.randn(512,6); y0=draw(x,0); y=y0
        if "splice" in arm: a=draw(x,0); w=(1-(z-11)/4.5).clamp(0,1); j=int(up.nonzero()[0]); y=torch.where(up,a+w*(y0[:,j-1:j]-a[:,j-1:j]),y0)
        q=f(x,4); L=crps(q,y).mean()+.1*es(q,y)+.5*crps(q.diff(dim=-1),y.diff(dim=-1)).mean()+.1*crps(q@dct.T/sd,y@dct.T/sd).mean()
        if "func" in arm: L=L+.3*crps(q@W.T/sf,y0@W.T/sf).mean()
        opt.zero_grad(); L.backward(); opt.step(); sch.step()
    with torch.no_grad():
        torch.manual_seed(99); y=draw(xt,0); o=torch.stack([draw(xt,0) for _ in range(24)],1); q=f(xt,24); r=lambda k: (crps(q@k,y@k).mean()/crps(o@k,y@k).mean()-1).item()*100
        d=(q-q.mean(1,keepdim=True)); d=d@W[:3].T; c=torch.corrcoef(d.reshape(-1,3).T); do=(o-o.mean(1,keepdim=True)); co=torch.corrcoef((do@W[:3].T).reshape(-1,3).T)
        v=((q-q.mean(1,keepdim=True)).mean(-1)**2).mean()/(do.mean(-1)**2).mean()
        return [c[0,2].item(),co[0,2].item(),c[1,2].item(),co[1,2].item(),v.item(),r(torch.eye(D)),r(torch.ones(D,1)/D),r(torch.eye(D)[:,up])]
print("arm seed | corr lo-hi (true) mid-hi (true) | column var model/true | CRPS excess over oracle %: levels, column mean, levels > 11 km")
for arm in ("recipe","recipe+func","splice","splice+func"):
    for sd_ in (0,1): t0=time.time(); r=run(arm,sd_); print(f"{arm:12} {sd_} | {r[0]:+.2f} ({r[1]:+.2f}) {r[2]:+.2f} ({r[3]:+.2f}) | {r[4]:.2f} | {r[5]:+.2f} {r[6]:+.2f} {r[7]:+.2f}  {time.time()-t0:.0f}s",flush=True)
