# Figure plan: model error vs experimental reproducibility (time-matched)

A general "is the model at the noise floor" diagnostic that doubles as the cross-cell-line
generalization result. Reports model quality against what is even *achievable* (experimental
reproducibility), not against zero, and shows that an unseen cell line is no harder than an
ordinary same-line repeat once time gap is controlled.

## What a point is

One point per architecture (recipe) that has >=2 measurements separated by a **comparable,
controlled time gap**. The gap is held to a common window (set by what the cell-line repeats
provide, on the order of the ARPE-19 batch separation), so every reproducibility estimate on
the plot is at the same time distance.

## Axes (same gRMSE ruler on both)

- **x = reproducibility gRMSE** — distance between two empirical measurements of the
  architecture at the matched time gap. The experimental noise floor: how well the data agrees
  with itself when re-run that far apart.
- **y = model gRMSE** — the **held-out** model's prediction error for that architecture (model
  never trained on the scored measurement). HEK: the leave-class-out generalization model
  (`models/generalization/`, the 63-condition cross-product). New line: the zero-shot HEK arm
  or the best few-shot arm from this sweep.

## Two point categories (color / marker)

- **within-line repeats** — same architecture, same cell line, different dates.
- **across-line repeats** — same architecture measured in two different cell lines.

Both taken at the matched time distance, so they sit on equal footing.

## Reference

`y = x` parity diagonal. On or below it, the model predicts as accurately as an experimental
repeat. Optional shaded band = floor spread.

## Questions it answers

1. **Is the model at the noise floor?** Do points fall on/below the diagonal — is the model as
   accurate as re-running the experiment?
2. **Is a new cell line a special barrier, or just another batch?** Once time is controlled, do
   within-line and across-line points overlap (similar x and y)? If so, cell identity costs no
   more than a same-line repeat. This is the core claim: the HEK core teaches transferable
   biology, so an unseen line is predicted within the same reproducibility floor.

## Why time-matched (the design rationale)

Reproducibility is a function of elapsed time, not a constant (time ~83% of the variance in the
factor analysis). Repeats done close together, like the two ARPE-19 batches ~10 days apart, get
an artificially tight floor; comparing the model to that floor would misread as "model worse on
ARPE". Restricting to repeats at a common time distance puts within-line and across-line
reproducibility on equal footing, makes the model-vs-floor comparison fair, and turns the
residual within-vs-across gap into a clean readout of the cell-line effect with time removed.

**Claim supported:** at matched time distance, predicting an unseen cell line is as accurate as
a same-line repeat, so cell identity is absorbed into ordinary, time-driven experiment-to-
experiment variation rather than being a distinct obstacle.

## Build plan

Data sources:
- **model gRMSE (y):** `results/grmse_long.csv` (this sweep) for the lines; the generalization
  cross-product eval (`$BIOCOMP_ROOT/Training/raw/generalization/eval_all/`) for held-out HEK.
- **reproducibility gRMSE (x):** pairwise data-data gRMSE between repeat measurements of an
  architecture, on the SAME ruler as the model gRMSE. Repeats come from the `repro/` selectors
  (HEK multi-batch, ARPE-19 batch1 vs v2) and architecture-matched cross-line pairs.
- **time gap:** from experiment dates encoded in the experiment names / DB.

Steps:
1. **Recompute floors at the matched gap first** (sanity gate): confirm ARPE-19's ~10-day
   within-line floor sits on the HEK ~10-day within-line floor. If they coincide, cell line ≈
   time at matched gap and the figure is justified.
2. Build the point set (architecture x repeat-pair), tag within/across line, filter to the
   matched time window.
3. Plot y (model) vs x (reproducibility) + parity diagonal; color by within/across line.
4. Companion view (optional): the Δt-colored diagonal over ALL gaps, annotating the crossing
   ("model as accurate as a repeat done ~N weeks apart").

Caveats to state in the paper: restricted to architectures with matched-gap repeats, so report
n per category; CHO contributes mainly across-line pairs (single batch), ARPE-19 + HEK core
carry the within-line points.
