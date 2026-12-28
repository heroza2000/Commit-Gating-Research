"""Two analyses that need no new simulation.

(1) Readout control. In frontier_long.csv every branch was advanced the full
    1000 events; run_ckpt emits a running mean at each checkpoint. So column
    p_kK_hH = "simulate 1000 events, average the first H". Comparing H within
    a fixed K therefore holds SIMULATION DEPTH AND COMPUTE EXACTLY CONSTANT and
    varies only the averaging window of the readout.

(2) Iso-budget frontier. Best (K,H) at each notional budget B = K*H.
"""
import numpy as np, pandas as pd

PASSIVE = ["imb", "spread", "depth_near", "actor_sz", "actor_dist"]
KS = [1, 4, 16, 64]
HS = [25, 50, 100, 250, 500, 1000]
W  = 250

def r2_oos(cols, d, tr, te, y):
    X = d[cols].to_numpy(float)
    X = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1.0)
    A = np.c_[np.ones(len(tr)), X[tr]]
    coef, *_ = np.linalg.lstsq(A, y[tr], rcond=None)
    pred = np.c_[np.ones(len(te)), X[te]] @ coef
    ssr = float(((y[te] - pred) ** 2).sum()); sst = float(((y[te] - y[te].mean()) ** 2).sum())
    return 1.0 - ssr / sst if sst > 0 else 0.0

def bits(r2): return -0.5 * np.log2(1.0 - min(max(r2, 0.0), 0.999999))

d = pd.read_csv("frontier_long.csv")
y = d["true_ite"].to_numpy(float)
idx = np.random.default_rng(0).permutation(len(d)); cut = int(len(d) * 0.6)
tr, te = idx[:cut], idx[cut:]
low = bits(r2_oos(PASSIVE + ["phi1"], d, tr, te, y))

g = {}
for K in KS:
    for H in HS:
        g[(K, H)] = bits(r2_oos(PASSIVE + [f"p_k{K}_h{H}"], d, tr, te, y)) - low

print("(1) READOUT WINDOW, SIMULATION DEPTH HELD AT 1000 EVENTS PER BRANCH")
print("    every number below cost the same compute: K branches x 1000 events\n")
print(f"{'branches':>9}" + "".join(f"{'avg '+str(h):>10}" for h in HS))
for K in KS:
    print(f"{K:>9}" + "".join(f"{g[(K,h)]:>+10.4f}" for h in HS))

print(f"\n    at 64 branches: averaging the first {W} gives {g[(64,W)]:+.4f} bits,")
print(f"    averaging all 1000 of the SAME paths gives {g[(64,1000)]:+.4f} bits")
print(f"    -> {100*(1-g[(64,1000)]/g[(64,W)]):.0f}% of the information is destroyed by the")
print("       readout, not by the simulation. The deeper branch still contained it.")

print("\n(2) ISO-BUDGET FRONTIER  (B = K x H, the notional cost of stopping at H)")
rows = [{"K": K, "H": H, "B": K * H, "gain": g[(K, H)]} for K in KS for H in HS]
f = pd.DataFrame(rows)
print(f"\n{'budget':>8} {'best H':>7} {'best K':>7} {'gain':>9}   runners-up")
for B in sorted(f.B.unique()):
    s = f[f.B == B].sort_values("gain", ascending=False)
    b = s.iloc[0]
    others = ", ".join(f"H{int(r.H)}xK{int(r.K)}={r.gain:+.4f}" for _, r in s.iloc[1:].iterrows())
    print(f"{B:>8} {int(b.H):>7} {int(b.K):>7} {b.gain:>+9.4f}   {others}")

print("\n(3) DEPTH vs BREADTH AT MATCHED COMPUTE")
for B in sorted(f.B.unique()):
    s = f[f.B == B]
    if len(s) < 2: continue
    deep, broad = s.loc[s.H.idxmax()], s.loc[s.H.idxmin()]
    if broad.gain > 1e-6:
        print(f"  B={B:>6}: H{int(deep.H)}xK{int(deep.K)}={deep.gain:+.4f} vs "
              f"H{int(broad.H)}xK{int(broad.K)}={broad.gain:+.4f}  ratio {deep.gain/broad.gain:5.1f}x")
