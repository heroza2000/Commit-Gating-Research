import sys
import numpy as np
import pandas as pd

PASSIVE = ["imb", "spread", "depth_near", "actor_sz", "actor_dist"]


def fit_ols(Xtr, ytr, Xte, yte):
    """Return out-of-sample R^2 of a linear model with intercept."""
    A = np.c_[np.ones(len(Xtr)), Xtr]
    coef, *_ = np.linalg.lstsq(A, ytr, rcond=None)
    pred = np.c_[np.ones(len(Xte)), Xte] @ coef
    ss_res = float(((yte - pred) ** 2).sum())
    ss_tot = float(((yte - yte.mean()) ** 2).sum())
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0


def bits_about_continuous(r2):
    """Gaussian mutual information in bits implied by an R^2."""
    r2 = min(max(r2, 0.0), 0.999999)
    return -0.5 * np.log2(1.0 - r2)


def fit_logistic(Xtr, ytr, Xte, yte, iters=200, ridge=1e-3):
    """Plain IRLS logistic regression; returns out-of-sample log-loss in bits."""
    Xtr = np.c_[np.ones(len(Xtr)), Xtr]
    Xte = np.c_[np.ones(len(Xte)), Xte]
    w = np.zeros(Xtr.shape[1])
    for _ in range(iters):
        z = Xtr @ w
        p = 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
        W = np.clip(p * (1 - p), 1e-8, None)
        grad = Xtr.T @ (ytr - p) - ridge * w
        H = (Xtr * W[:, None]).T @ Xtr + ridge * np.eye(Xtr.shape[1])
        step = np.linalg.solve(H, grad)
        w += step
        if np.max(np.abs(step)) < 1e-9:
            break
    z = Xte @ w
    p = np.clip(1.0 / (1.0 + np.exp(-np.clip(z, -30, 30))), 1e-9, 1 - 1e-9)
    ll = yte * np.log2(p) + (1 - yte) * np.log2(1 - p)
    return -float(ll.mean())


def standardise(cols, d):
    X = d[cols].to_numpy(dtype=float)
    return (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1.0)


def main(path):
    d = pd.read_csv(path)
    n = len(d)
    rng = np.random.default_rng(0)
    idx = rng.permutation(n)
    cut = int(n * 0.6)
    tr, te = idx[:cut], idx[cut:]

    y = d["true_ite"].to_numpy(dtype=float)
    theta = d["theta"].to_numpy(dtype=float)

    print(f"episodes: {n}   phi1 sd: {d.phi1.std():.3f}   phi3 sd: {d.phi3.std():.3f}")
    print(f"true effect: mean {y.mean():.2f}  sd {y.std():.2f} (half-ticks)\n")

    sets = {
        "passive only (phi=0)": PASSIVE,
        "passive + low rung ": PASSIVE + ["phi1"],
        "passive + high rung": PASSIVE + ["phi3"],
        "passive + both rungs": PASSIVE + ["phi1", "phi3"],
    }

    print("--- predicting the action's TRUE causal effect ---")
    print(f"{'feature set':<22} {'out-of-sample R2':>17} {'bits':>8}")
    res = {}
    for name, cols in sets.items():
        X = standardise(cols, d)
        r2 = fit_ols(X[tr], y[tr], X[te], y[te])
        b = bits_about_continuous(r2)
        res[name] = b
        print(f"{name:<22} {r2:>17.4f} {b:>8.4f}")

    gap = res["passive + high rung"] - res["passive + low rung "]
    print(f"\n  high rung minus low rung: {gap:+.4f} bits   (kill threshold 0.05)")

    print("\n--- discriminating the hidden INTENT ---")
    print(f"{'feature set':<22} {'log-loss (bits)':>17} {'I(theta;X) bits':>17}")
    for name, cols in sets.items():
        X = standardise(cols, d)
        ll = fit_logistic(X[tr], theta[tr], X[te], theta[te])
        print(f"{name:<22} {ll:>17.4f} {1.0 - ll:>17.4f}")

    print("\n--- decision disagreement ---")
    thr = np.quantile(y, 0.75)
    for name, col in (("low rung", "phi1"), ("high rung", "phi3")):
        X = standardise(PASSIVE + [col], d)
        A = np.c_[np.ones(cut), X[tr]]
        coef, *_ = np.linalg.lstsq(A, y[tr], rcond=None)
        pred = np.c_[np.ones(len(te)), X[te]] @ coef
        block = pred > thr
        truth = y[te] > thr
        print(f"  {name:<10} block-rate {block.mean():.3f}   "
              f"agreement with truth {np.mean(block == truth):.3f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main.csv")
