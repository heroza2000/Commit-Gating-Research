# Commit Gating Research — the two-rung fidelity ladder test

Ozagho Innovations LLC. Started 27 December 2026.

This folder holds the first falsification test for the commit-gating architecture:
**does forking a candidate action into a high-fidelity simulation tell you
materially more about its effect than a cheap frozen-book estimate does?**

The design specification this serves lives in the Claude doc
*Intent inference at the commit boundary*.

---

## Result

**The high rung buys +0.100 bits over the low rung** (replicated at +0.101 on a
second seed). The decision rule set three bands before the test ran: under 0.05
bits kills the architecture, 0.05 to 0.2 means continue with a narrowed scope,
above 0.2 means run the full programme. **0.100 lands in the middle band** —
continue, drop the privacy and game-theoretic claims, calibrate, and publish the
fidelity–information frontier alone.

| Condition | Information about the true effect | Gain over the low rung |
|---|---|---|
| Passive features only | 0.472 bits | — |
| Plus low rung (frozen-book microprice) | 0.472 bits | 0.000 |
| Plus high rung (64 reactive paths) | 0.572 bits | **+0.100** |
| Same, second seed | 0.513 bits | **+0.101** |
| High rung, non-reactive fork model | 0.478 bits | +0.006 |
| High rung, over-reactive fork model | 0.514 bits | +0.042 |

Two findings matter more than the number.

**The ladder's value is entirely contingent on calibration.** A fork that assumes
non-reactive counterparties recovers 6% of the correct fork's value — below the
kill threshold, and no better than the useless low rung. Information is not a
function of fidelity, it is a function of *correct* fidelity.

**The fork cannot discriminate intent. At all.** Mutual information between the
hidden type and every feature set tested was zero to within noise across all six
runs. This is structural: both types submit orders drawn from the same
distribution, and the market reacts to the order, not to the intent behind it.
The belief-over-intent framing is dead; only the effect-estimation criterion
survives.

A third, smaller finding: the information gain barely reaches the decision.
Block-or-allow agreement went from 0.766 to 0.771 — half a percentage point for
all 0.10 bits.

**Caveat.** This is a stylised simulator with invented parameters, not ABIDES and
not calibrated to anything. The ranking of the rungs is probably robust. The
magnitudes are not.

---

## Files

| File | What it is |
|---|---|
| `sim.c` | The simulator: limit order book, reactive background traders, hidden-intent actor, both fork rungs, and ground truth from paired runs under common random numbers |
| `analyse.py` | Out-of-sample analysis: effect prediction in bits, intent discrimination, decision agreement |
| `run_all.sh` | Reproduces every number in the table above |
| `het.csv` | Main run, seed 12345 |
| `het2.csv` | Replication, seed 777 |
| `mis_0.0.csv` | Monotonicity test, fork assumes non-reactive counterparties |
| `mis_2.5.csv` | Monotonicity test, fork over-reacts |

## Building and running

```
gcc -O3 -march=native -o sim sim.c -lm
./sim 2000 64 1.0 -1 1500 250 50 12345 32 > het.csv
python3 analyse.py het.csv
```

Arguments, in order: episodes, fork sample paths, true reactivity beta, the
fork's assumed beta (`-1` means the fork knows the truth), warm-up events,
horizon, the event at which a spoofer cancels, seed, ground-truth replications.

On Windows, gcc is not installed by default. `scoop install gcc` is the shortest
path. `analyse.py` needs only numpy and pandas, so it runs under Anaconda as-is.

A run of 2,000 episodes takes about 19 seconds on two cores.

## Two traps worth remembering

**Terminal mid is the wrong effect measure.** The first version measured the mid
at the end of the horizon, which is a random-walk endpoint and so carries far
more variance than the displacement being measured. It produced +0.0017 bits and
looked like a clean kill. Time-averaging the mid over the horizon fixed it.

**Check the Monte Carlo error before believing a null.** At 16 fork paths the
high rung's standard deviation equalled its own Monte Carlo error, so it was
almost pure noise. The gap only became visible at 64 paths, with the ground truth
averaged over 32 replications and the state range widened enough that the action's
effect actually varies between episodes. With no heterogeneity there is nothing
for any estimator to predict, and every estimator looks equally bad.

## Open items

- Calibrate against real Nasdaq MBO data (Databento, new-account credit) and
  re-measure. The 0.10 bits has never met a real book.
- Rewrite the formulation in terms of effect estimation, with the hidden-intent
  variable removed.
- Measure the fidelity–information frontier properly: more than two rungs, with
  latency on the x-axis.
- Decide whether the decision-level gain (half a point) justifies the fork at all.

## Note on this folder

It sits under OneDrive, like the other research folders here, which has a history
of deleting tracked PNGs. Once figures exist, stage by path when committing.
Never `git add -A`.

## The binary in this folder

`sim-linux-x64` was built and verified in the Linux VM beside the desktop app, not
on Windows. It will not run in Positron. Build your own with gcc there; the
numbers are deterministic and reproduce bit for bit across machines.
