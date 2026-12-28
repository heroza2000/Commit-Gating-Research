# Commit Gating Research — the two-rung fidelity ladder test

Ozagho Innovations LLC. Started 27 December 2026.

This folder holds the first falsification test for the commit-gating architecture:
**does forking a candidate action into a high-fidelity simulation tell you
materially more about its effect than a cheap frozen-book estimate does?**

The design specification this serves lives in the Claude doc
*Intent inference at the commit boundary*.

---

## Filing status

**Two US provisional applications cover this work.** Both filed personally by
Hero Ozagho as sole inventor, small entity, $130 each under fee code 2005,
customer number 261056.

| | First | Second |
|---|---|---|
| Application number | **64/235,374** | **64/235,720** |
| Title | Latency-Bounded Speculative Evaluation for Admission of Proposed Actions at a Commit Boundary | Window-Matched Estimation and Joint Budget Allocation for Speculative Evaluation at a Commit Boundary |
| Docket | OZG-001 | OZG-002 |
| Filed | 27 Dec 2026, 2:36:24 PM ET | 28 Dec 2026, 3:12:41 AM ET |
| Confirmation | 1503 | 5928 |
| Patent Center | 86766555 | 86785814 |
| Deadline | **27 Dec 2027** | 28 Dec 2027 |

A single non-provisional can claim benefit of both. **Treat 27 December 2027 as
the deadline** and file once, before the earlier of the two lapses. No extensions
exist, and missing it forfeits both priority dates permanently.

### Why there are two

The first provisional's Claim 1 requires setting the branch horizon equal to the
effect window. On the evening of 27 December, re-reading the sweep showed that
the information peak belongs to the *readout* window and not to the simulated
horizon — so a competitor can simulate past W, read only the first W, never set
the horizon to W, and obtain the same estimate without practising Claim 1. The
second provisional claims the estimation rule directly and closes that gap. It
also claims the budget-floor rule, which the first filing does not reach.

The second filing deliberately omits the response-perturbation material of the
first filing's claims 7-8, which two prior-art reads rated high-exposure, and
corrects two errors carried in the first: the "factor of roughly twelve", which
the data does not produce, and the unqualified statement that extending
simulation degrades the estimate.

What the two provisionals claim between them: the allocation rules measured here
— readout matched to the decision's effect window, branch count from the fitted
saturation law, joint selection of both under a budget with a calibrated floor —
as a compute allocation method at a commit boundary.

What neither claims: the privacy orientation and the Stackelberg framing, both
dropped after the prior-art read. The intent-inference framing is dead for a
separate reason, measured here — see the result below.

Filed documents are in `patent/`. The USPTO file wrapper (ADS, specification,
acknowledgement receipt with SHA-512 digests, payment receipt) is the
authoritative record.

### Release conditions, now met

Publication was held because the EPO, CNIPA, JPO and KIPO apply absolute novelty —
publishing before filing would have destroyed foreign rights irrecoverably. The
US one-year grace period would have survived; the rest would not. With the filing
receipt in hand:

- the paper can go to SSRN
- this repository can be made public
- foreign access authorisation was granted in the ADS, so participating offices
  can retrieve the application if priority is ever claimed abroad

### Loose ends for the non-provisional

The first specification's Brief Description of the Drawings describes FIG. 1-4,
but no drawings were filed with it. Provisionals do not require them and the
substance is in the text. Add the figures to the non-provisional, drawn from the
filed text rather than from current understanding — anything drawn that the text
does not describe is new matter and loses the 2026 date. The second filing has
its two figures attached, so this applies only to the first.

The metareasoning literature is unsearched. Russell and Wefald's value of
computation (1991), Hansen and Zilberstein on anytime algorithms, and recent
deadline-aware allocation work are the nearest named field to this problem and
none of it has been read. Do that before the non-provisional is drafted; it may
change what is worth claiming.

### Still outstanding

- Attorney review of the specification before the non-provisional is drafted.
- Freedom-to-operate read on the issued permit-before-finalization patent, before
  any product work.
- Assignment to Ozagho Innovations LLC, recorded separately with the USPTO. Costs
  nothing today and keeps the LLC's finances out of any future entity-status
  certification.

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

This is not hypothetical. Both figures under `paper/figs/` were deleted from disk
within two hours of being committed on 27 December and had to be restored with
`git checkout -- paper/figs/`. Git is the backup here, OneDrive is not. Check
`git status` for unexpected ` D ` lines before trusting the working tree.

## The binary in this folder

`sim-linux-x64` was built and verified in the Linux VM beside the desktop app, not
on Windows. It will not run in Positron. Build your own with gcc there; the
numbers are deterministic and reproduce bit for bit across machines.

---

# The fidelity frontier (27 December)

Sweeping the fork over 24 rungs — paths x horizon — against a **fixed** 250-event
effect window. `frontier.c` covers horizons 1 to 250, `frontier2.c` horizons 25 to
1000. Both checkpoint one set of paths per episode, so every rung comes from the
same simulation rather than 24 separate runs.

## Fidelity is two-dimensional, and the ladder is not a ladder

**Horizon dominates paths by an order of magnitude.** One path simulated 100
events forward buys +0.019 bits. Sixty-four paths simulated 10 events forward buy
+0.003 bits for six times the compute.

**Information is not monotone in fidelity.** Every path count peaks at horizon
250 and declines after it:

| paths | h=25 | h=50 | h=100 | **h=250** | h=500 | h=1000 |
|---|---|---|---|---|---|---|
| 1  | -0.0113 | -0.0047 | 0.0194 | **0.0285** | 0.0246 | 0.0278 |
| 4  | 0.0034 | 0.0134 | 0.0522 | **0.0946** | 0.0718 | 0.0592 |
| 16 | 0.0078 | 0.0190 | 0.0710 | **0.1181** | 0.1004 | 0.0765 |
| 64 | 0.0085 | 0.0225 | 0.0774 | **0.1445** | 0.1171 | 0.0877 |

Simulating further than the quantity being predicted dilutes the estimate with
dynamics irrelevant to it. This refutes the concavity assumption the fidelity-ladder
claim rests on — the failure is a peak, not a plateau.

**The design rule: set the fork horizon to the decision's effect window, then
spend whatever budget is left on paths.**

**No knee below the budget tested.** Along the paths axis at the right horizon the
curve is still climbing at 64 paths, so the sweep does not yet say where to stop
spending. Next measurement, no new machinery needed.

## A third trap

In the first version of this sweep the ground truth followed the fork's horizon,
so lengthening the fork also changed what it was predicting. The peak was
invisible and the two sweeps were not comparable. Fixing the effect window at 250
events regardless of fork depth is what made the structure appear. The window is
now the last argument to both binaries and should stay fixed across any sweep.

## Running the sweep

```
gcc -O3 -march=native -o frontier  frontier.c  -lm
gcc -O3 -march=native -o frontier2 frontier2.c -lm
./frontier  2500 1.0 1500 50 12345 32 250 > frontier_fine.csv
./frontier2 1500 1.0 1500 50 12345 32 250 > frontier_long.csv
python3 frontier.py frontier_fine.csv frontier_fine_points.csv
```

Arguments: episodes, beta, warm-up, cancel-at, seed, ground-truth replications,
effect window. The grids are compile-time constants (`HS`, `KS`) near the top of
the sweep section.

---

# Where to stop spending, and what the number is worth (27 December)

## Paths saturate fast

Sweeping 1 to 512 paths at the optimal horizon (`frontier3.c`, `paths.py`). The
gain follows the Monte-Carlo form `G(K) = G_inf * K / (K + c)`, fitted ceiling
**+0.1007 bits**, half-saturation **c = 2.8 paths**.

| paths | events | gain | added by this doubling |
|---|---|---|---|
| 1 | 250 | +0.0187 | — |
| 2 | 500 | +0.0474 | +0.0287 |
| 4 | 1,000 | +0.0644 | +0.0170 |
| 8 | 2,000 | +0.0686 | +0.0042 |
| 16 | 4,000 | +0.0826 | +0.0140 |
| 32 | 8,000 | +0.0989 | +0.0163 |
| 64 | 16,000 | +0.1003 | +0.0013 |
| 128 | 32,000 | +0.0996 | -0.0006 |
| 256 | 64,000 | +0.0976 | -0.0020 |
| 512 | 128,000 | +0.0959 | -0.0018 |

Beyond 64 paths the curve is flat to within noise — the small declines are not
meaningful. From the fit: 80% of the ceiling at 11 paths, 90% at 25, 95% at 53.

**The fork budget is now a number: horizon = the decision's effect window,
25 paths, about 6,250 simulated events per decision. Spending eight times that
buys a further 5%.**

## The headline needs an interval, not a point

Three runs of the same 64 x 250 configuration returned 0.100, 0.127 and 0.145
bits. That spread is large beside a 0.05 threshold. Bootstrapping the held-out
set over 3,000 resamples (`ci.py`):

- point estimate **+0.100 bits**, 90% interval **[0.057, 0.142]**
- P(true gain below the 0.05 kill threshold) = **2.5%**
- P(true gain reaches the 0.20 full-plan band) = **0%**

The middle-band verdict holds with a stated error bar, and the second line closes
a question the decision rule left open: this was never going to reach the
full-plan band, so the narrowed scope was correct rather than merely cautious.

Quote the interval, not the point.

## Running these

```
gcc -O3 -march=native -o frontier3 frontier3.c -lm
./frontier3 2000 1.0 1500 50 12345 32 250 > paths.csv
python3 paths.py paths.csv paths_points.csv
python3 ci.py
```
