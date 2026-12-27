"""Where does spending more fork paths stop paying?

At a fixed horizon the fork estimate is the true conditional mean plus Monte
Carlo noise of variance s^2/K, so the attainable R^2 should follow
    R2(K) = R2_inf * K / (K + c)
Fitting that gives the asymptote and the path count at which you reach most of it.
"""
import sys
import numpy as np
import pandas as pd

PASSIVE = ["imb", "spread", "depth_near", "actor_sz", "actor_dist"]
KS = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
H = 250


def r2_oos(cols, d, tr, te, y):
    X = d[cols].to_numpy(float)
    X = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1.0)
    A = np.c_[np.ones(len(tr)), X[tr]]
    coef, *_ = np.linalg.lstsq(A, y[tr], rcond=None)
    pred = np.c_[np.ones(len(te)), X[te]] @ coef
    ss_res = float(((y[te] - pred) ** 2).sum())
    ss_tot = float(((y[te] - y[te].mean()) ** 2).sum())
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0


def bits(r2):
    return -0.5 * np.log2(1.0 - min(max(r2, 0.0), 0.999999))


def main(path="paths.csv", out="paths_points.csv"):
    d = pd.read_csv(path)
    y = d["true_ite"].to_numpy(float)
    rng = np.random.default_rng(0)
    idx = rng.permutation(len(d))
    cut = int(len(d) * 0.6)
    tr, te = idx[:cut], idx[cut:]

    low = bits(r2_oos(PASSIVE + ["phi1"], d, tr, te, y))
    print(f"episodes {len(d)}   horizon {H}   low rung {low:.4f} bits\n")
    print(f"{'paths':>6} {'events':>8} {'bits':>8} {'gain':>9} {'marginal/doubling':>18}")

    rows, prev = [], None
    for K in KS:
        b = bits(r2_oos(PASSIVE + [f"p_k{K}_h{H}"], d, tr, te, y))
        g = b - low
        marg = "" if prev is None else f"{g - prev:+.4f}"
        print(f"{K:>6} {K*H:>8} {b:>8.4f} {g:>+9.4f} {marg:>18}")
        rows.append({"paths": K, "events": K * H, "bits": b, "gain": g})
        prev = g
    f = pd.DataFrame(rows)
    f.to_csv(out, index=False)

    # fit gain(K) = G_inf * K / (K + c) by least squares over a grid of c
    Kv = f["paths"].to_numpy(float)
    gv = f["gain"].to_numpy(float)
    best = None
    for c in np.exp(np.linspace(np.log(0.05), np.log(500), 4000)):
        basis = Kv / (Kv + c)
        G = float((basis * gv).sum() / (basis * basis).sum())
        resid = float((((G * basis) - gv) ** 2).sum())
        if best is None or resid < best[0]:
            best = (resid, G, c)
    _, G_inf, c = best
    print(f"\nfitted ceiling   {G_inf:+.4f} bits as paths -> infinity")
    print(f"half-saturation  c = {c:.1f} paths")
    for frac in (0.8, 0.9, 0.95):
        need = c * frac / (1 - frac)
        print(f"  {int(frac*100)}% of the ceiling at {need:6.1f} paths "
              f"({need*H:8.0f} events)")
    top = f.iloc[-1]
    print(f"\nmeasured at {int(top.paths)} paths: {top.gain:+.4f} bits "
          f"= {100*top.gain/G_inf:.0f}% of the fitted ceiling")


if __name__ == "__main__":
    main(*sys.argv[1:])
