import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "lines.linewidth": 1.0,
    "savefig.dpi": 400,
})

GREYS = {1: "0.72", 4: "0.55", 16: "0.34", 64: "0.0"}
MARKS = {1: "v", 4: "s", 16: "^", 64: "o"}

# NOTE on file names: figure numbers in the paper are 1 = readout, 2 = budget,
# 3 = saturation. The saturation file keeps its original name fig2_saturation.png.

# ---- Figure 1: information against the readout window ---------------------
# Every branch in frontier_long ran the full 1000 events; run_ckpt emits a
# running mean at each checkpoint, so "horizon" here is the averaging window
# and compute is constant across the whole figure.
d = pd.read_csv("../frontier_long_points.csv")
fig, ax = plt.subplots(figsize=(3.4, 2.5))
for K in sorted(d.paths.unique()):
    s = d[d.paths == K].sort_values("horizon")
    ax.plot(s.horizon, s.gain, color=GREYS[K], marker=MARKS[K], markersize=3,
            label=f"$K={K}$")
ax.axvline(250, color="0.45", linestyle="--", linewidth=0.7)
ax.axhline(0, color="0.8", linewidth=0.5)
ax.annotate("effect window $W$", xy=(250, -0.012), xytext=(272, -0.012),
            fontsize=7, color="0.3", va="center")
ax.set_xscale("log")
ax.set_xticks([25, 50, 100, 250, 500, 1000])
ax.set_xticklabels(["25", "50", "100", "250", "500", "1000"])
ax.set_xlabel("readout window (events averaged, depth fixed at 1000)")
ax.set_ylabel("information gained (bits)")
ax.legend(frameon=False, loc="upper left", handlelength=1.6)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.3)
fig.savefig("figs/fig1_horizon.png", bbox_inches="tight")
plt.close(fig)

# ---- Figure 2: the frontier under a fixed budget --------------------------
HS = [25, 50, 100, 250, 500, 1000]
SHADE = {25: "0.78", 50: "0.66", 100: "0.52", 250: "0.0", 500: "0.38", 1000: "0.60"}
STYLE = {25: ":", 50: ":", 100: "--", 250: "-", 500: "--", 1000: ":"}
fig, ax = plt.subplots(figsize=(3.4, 2.5))
for H in HS:
    t = d[d.horizon == H].sort_values("events")
    ax.plot(t.events, t.gain, color=SHADE[H], linestyle=STYLE[H],
            marker="o", markersize=2.6,
            linewidth=1.3 if H == 250 else 0.9,
            label=f"$H={H}$" + (" $=W$" if H == 250 else ""))
ax.axhline(0, color="0.85", linewidth=0.5)
ax.set_xscale("log")
ax.set_xlabel("budget $B = KH$ (simulated events)")
ax.set_ylabel("information gained (bits)")
ax.legend(frameon=False, loc="upper left", handlelength=1.9, ncol=2,
          columnspacing=1.0)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.3)
fig.savefig("figs/fig2_budget.png", bbox_inches="tight")
plt.close(fig)

# ---- Figure 3: saturation along the branch-count axis ---------------------
p = pd.read_csv("../paths_points.csv")
K = p.paths.to_numpy(float)
g = p.gain.to_numpy(float)
best = None
for c in np.exp(np.linspace(np.log(0.05), np.log(500), 4000)):
    b = K / (K + c)
    G = float((b * g).sum() / (b * b).sum())
    r = float((((G * b) - g) ** 2).sum())
    if best is None or r < best[0]:
        best = (r, G, c)
_, G_inf, c = best

fig, ax = plt.subplots(figsize=(3.4, 2.5))
kk = np.exp(np.linspace(np.log(1), np.log(512), 300))
ax.plot(kk, G_inf * kk / (kk + c), color="0.45", linewidth=0.9,
        label=rf"fit: $G_\infty\,K/(K+c)$")
ax.plot(K, g, "o", color="0", markersize=3.2, label="measured")
ax.axhline(G_inf, color="0.45", linestyle=":", linewidth=0.7)
ax.annotate(rf"$G_\infty={G_inf:.3f}$", xy=(1.3, G_inf - 0.009), fontsize=7,
            color="0.3")
for frac, lab in ((0.9, "90%"),):
    need = c * frac / (1 - frac)
    ax.plot([need], [G_inf * frac], marker="|", color="0", markersize=7)
    ax.annotate(f"{lab} at $K={need:.0f}$", xy=(need * 1.15, G_inf * frac - 0.014),
                fontsize=7, color="0.2")
ax.set_xscale("log")
ax.set_xticks([1, 4, 16, 64, 256])
ax.set_xticklabels(["1", "4", "16", "64", "256"])
ax.set_xlabel("branch count $K$ (at $H=W$)")
ax.set_ylabel("information gained (bits)")
ax.legend(frameon=False, loc="lower right", handlelength=1.6)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.3)
fig.savefig("figs/fig2_saturation.png", bbox_inches="tight")
plt.close(fig)

print(f"G_inf={G_inf:.4f}  c={c:.2f}  K90={c*0.9/0.1:.1f}")
print("figures written")
