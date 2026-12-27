import numpy as np, pandas as pd, sys
PASSIVE=["imb","spread","depth_near","actor_sz","actor_dist"]
def fit(cols,d,tr,X=None):
    X=d[cols].to_numpy(float); X=(X-X.mean(0))/np.where(X.std(0)>0,X.std(0),1.0); return X
def gain_on(d,te_idx,coef_lo,coef_hi,Xlo,Xhi,y):
    plo=np.c_[np.ones(len(te_idx)),Xlo[te_idx]]@coef_lo
    phi=np.c_[np.ones(len(te_idx)),Xhi[te_idx]]@coef_hi
    yt=y[te_idx]; sst=((yt-yt.mean())**2).sum()
    r2=lambda p:1-((yt-p)**2).sum()/sst
    b=lambda r:-0.5*np.log2(1-min(max(r,0),0.999999))
    return b(r2(phi))-b(r2(plo))
for f,col in (("paths.csv","p_k64_h250"),):
    d=pd.read_csv(f); y=d["true_ite"].to_numpy(float)
    rng=np.random.default_rng(0); idx=rng.permutation(len(d)); cut=int(len(d)*.6); tr,te=idx[:cut],idx[cut:]
    Xlo=fit(PASSIVE+["phi1"],d,tr); Xhi=fit(PASSIVE+[col],d,tr)
    clo=np.linalg.lstsq(np.c_[np.ones(cut),Xlo[tr]],y[tr],rcond=None)[0]
    chi=np.linalg.lstsq(np.c_[np.ones(cut),Xhi[tr]],y[tr],rcond=None)[0]
    pt=gain_on(d,te,clo,chi,Xlo,Xhi,y)
    bs=np.array([gain_on(d,rng.choice(te,len(te),replace=True),clo,chi,Xlo,Xhi,y) for _ in range(3000)])
    lo,hi=np.percentile(bs,[5,95])
    print(f"{f}  {col}")
    print(f"  point estimate   {pt:+.4f} bits")
    print(f"  90% bootstrap CI [{lo:+.4f}, {hi:+.4f}]   width {hi-lo:.4f}")
    print(f"  P(gain < 0.05 kill threshold) = {(bs<0.05).mean():.3f}")
    print(f"  P(gain > 0.20 full-plan band) = {(bs>0.20).mean():.3f}")
