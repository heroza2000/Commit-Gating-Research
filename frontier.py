"""Fidelity-information frontier: information about the action's true effect
plotted against the simulated-event cost of obtaining it."""
import sys
import numpy as np
import pandas as pd

PASSIVE = ["imb", "spread", "depth_near", "actor_sz", "actor_dist"]
HS = [1, 2, 5, 10, 25, 50, 100, 250]
KS = [1, 2, 4, 8, 16, 64]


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


def main(path="frontier.csv", out="frontier_points.csv"):
    d = pd.read_csv(path)
    y = d["true_ite"].to_numpy(float)
    rng = np.random.default_rng(0)
    idx = rng.permutation(len(d))
    cut = int(len(d) * 0.6)
    tr, te = idx[:cut], idx[cut:]

    base = bits(r2_oos(PASSIVE, d, tr, te, y))
    low = bits(r2_oos(PASSIVE + ["phi1"], d, tr, te, y))
    print(f"episodes {len(d)}")
    print(f"passive only          {base:.4f} bits   (cost 0)")
    print(f"low rung, frozen book {low:.4f} bits   (cost ~0)\n")

    rows = []
    print(f"{'paths':>6} {'horizon':>8} {'events':>8} {'bits':>8} {'gain':>8}")
    for K in KS:
        for H in HS:
            col = f"p_k{K}_h{H}"
            b = bits(r2_oos(PASSIVE + [col], d, tr, te, y))
            rows.append({"paths": K, "horizon": H, "events": K * H,
                         "bits": b, "gain": b - low})
            print(f"{K:>6} {H:>8} {K*H:>8} {b:>8.4f} {b-low:>+8.4f}")

    f = pd.DataFrame(rows).sort_values("events")
    f.to_csv(out, index=False)

    # the efficient frontier: best information available at or below each cost
    f["best"] = f["bits"].cummax()
    front = f[f["bits"] == f["best"]].drop_duplicates("bits", keep="first")
    print("\n--- efficient frontier (cheapest rung achieving each level) ---")
    print(f"{'events':>8} {'paths':>6} {'horizon':>8} {'bits':>8} {'gain':>8}")
    for _, r in front.iterrows():
        print(f"{int(r.events):>8} {int(r.paths):>6} {int(r.horizon):>8} "
              f"{r.bits:>8.4f} {r.gain:>+8.4f}")

    top = f.loc[f["bits"].idxmax()]
    knee = front[front["gain"] >= 0.9 * top["gain"]].iloc[0]
    print(f"\nceiling      {top.bits:.4f} bits at {int(top.events)} events "
          f"({int(top.paths)} paths x {int(top.horizon)})")
    print(f"90% of it at {knee.bits:.4f} bits at {int(knee.events)} events "
          f"({int(knee.paths)} paths x {int(knee.horizon)}) "
          f"= {top.events/knee.events:.0f}x cheaper")

    mono = f.sort_values("events")["bits"].to_numpy()
    drops = int((np.diff(mono) < -1e-3).sum())
    print(f"\nmonotone in cost: {'no' if drops else 'yes'} "
          f"({drops} decreases of more than 0.001 bits along the cost axis)")


if __name__ == "__main__":
    main(*sys.argv[1:])
