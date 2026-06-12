#!/usr/bin/env python3
"""What predicts same-circuit irreproducibility: time gap vs cell line (vs calibration)?

The variance ladder (repro_analysis.py) gives medians per rung. This asks the sharper
question behind it: across *every* pair of measurements of the *same* circuit, which factor
best predicts how far the two disagree — the time between them, or whether they are the same
or a different cell line?

ONE pair table, one ruler (latent surface gRMSE, identical to repro_analysis). Each row is a
pair of distinct measurements of one kernel circuit, tagged with:
  gap_days        calendar days between the two experiments (0 for two wells of one batch)
  same_line       both measurements the same cell line?
  same_cal        both measurements the same calibration id (from the parquet path)?
  complexity      simple (<=2 input) / complex (3 input)
Sources pooled: ARPE-19 v1/v2 (+technical duplicate) and CHO from repro/all.yaml (the 2026,
shared-calibration panel) + every HEK biological-replicate run of the same circuit (curated
groups) spanning days-to-years and different calibrations. So time gap is sampled within a
line (HEK), and cell line is sampled at a matched short gap + shared calibration (2026).

Honest confound (stated, not hidden): in this DB long gap == different calibration (no
multi-year same-calibration repeat exists), so the "time" axis bundles calibration/protocol
drift. We isolate what we can: the time slope is read WITHIN same-line pairs; the cell-line
effect is read at MATCHED short gap + shared calibration; the joint OLS corroborates with the
collinearity flagged.

  BIOCOMP_SQLITE_DB_PATH=.../biocomp_celltype.sqlite python factor_analysis.py
"""

import os
import re
from datetime import date
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import mannwhitneyu, spearmanr

PJ = Path(__file__).resolve().parents[4]
os.environ.setdefault(
    "BIOCOMP_SQLITE_DB_PATH", str(PJ / "out/celltype_repro/biocomp_celltype.sqlite")
)
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
MODEL = str(PJ / "models/generalization/SMLcLblLbrN.bestmodel.pickle")

GRID_METRICS = dict(
    hypercube_res=64,
    hypercube_min=0.0,
    hypercube_max=0.7,
    radius=0.1,
    sigma_in_radius=3.0,
    min_points=20,
    k=256,
    subsample_n=64000,
    subsample_knn_k=64,
    subsample_density_quantile=0.025,
)

from biocomptools.jeanplot_panels.pipelines import load_paper_dataset, load_replicate_runs  # noqa: E402
from biocomptools.modelmodel import BiocompModel  # noqa: E402
from biocomptools.toollib.kernel_floor import lattice_grid_rmse  # noqa: E402

CAL_RE = re.compile(r"/calibrated/([^/]+)/")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
COMPLEX = {
    "CascadeCasECsy4",
    "CascadeCasEPgu",
    "DRv2_T2",
    "DRBLTRv1_3",
    "3Rv1_1",
    "BPBLTRv1_7",
    "BPBLTRv1_10",
    "BPv3_3",
    "BPv5_1",
}
# kernel circuit -> canonical HEK recipe_name (same map as hek_between_experiment.py)
KERNEL = {
    "CasE_out_1_1": "2024-04-16_CasE_Csy4_Pgu_ratiosp_CasE_out_1_1",
    "Csy4_out_1_1": "2024-04-16_CasE_Csy4_Pgu_ratiosp_Csy4_out_1_1",
    "Pgu_out_1_1": "2024-04-16_CasE_Csy4_Pgu_ratiosp_Pgu_out_1_1",
    "CascadeCasECsy4": "2023-10-01_Cascades_CCv4_CascadeCasECsy4",
    "CascadeCasEPgu": "2023-10-10_Cascades_CCv4_2_CascadeCasEPgu",
    "DRv2_T2": "2023-10-31_ConstraintsV2_4_DRv2_T2",
    "DRBLTRv1_3": "2024-04-09_BPv7_recombCIR_DRBLTRv1_3",
    "3Rv1_1": "2023-11-17_PguConstraints1_BP_DR_3Rv1_1",
    "BPBLTRv1_7": "2024-08-09_BPBRTL_BPBLTRv1_7",
    "BPBLTRv1_10": "2024-08-09_BPBRTL_BPBLTRv1_10",
    "BPv3_3": "2023-11-17_PguConstraints1_BP_DR_BPv3_3",
    "BPv5_1": "2024-02-18_BPv4_BPv5_BPv5_1",
}
NONHEK = ("ARPE", "CHO", "iPS")


def cal_of(df):
    m = CAL_RE.search(df.get("file", "") if isinstance(df, dict) else "")
    return m.group(1) if m else None


def date_of(name):
    m = DATE_RE.match(name)
    return date(*map(int, m.groups())) if m else None


def is_hek(xp):
    return not any(t in xp for t in NONHEK)


model = BiocompModel.resolve(path=MODEL)
R = model.rescaler
print(f"model {model.signature}")


def fwd(a):
    return np.asarray(R.fwd(np.asarray(a, dtype=np.float32)), dtype=np.float32)


def proteins(pd_):
    return tuple(pd_.metadata["built_network"].get_inverted_input_proteins())


def surface(pd_, circ, line, exp, batch):
    """one measured surface as a dict of (gRMSE inputs + factor tags)."""
    pr = proteins(pd_)
    x = np.asarray(pd_.x, dtype=np.float32)[:, np.argsort(pr)]
    return dict(
        circ=circ,
        line=line,
        exp=exp,
        batch=batch,
        cal=cal_of(pd_.metadata["datafile"]),
        day=date_of(exp),
        proteins=tuple(sorted(pr)),
        x=fwd(x),
        y=fwd(pd_.y),
        complexity="complex" if circ in COMPLEX else "simple",
        n_inputs=int(pd_.metadata["built_network"].nb_inputs),
    )


def g(sa, sb):
    if sa["proteins"] != sb["proteins"]:
        return None
    return float(lattice_grid_rmse(sa["x"], sa["y"], sb["x"], sb["y"], GRID_METRICS))


# ---- collect every measured surface of every kernel circuit ----------------------------------
by_circ = {c: [] for c in KERNEL}

print("loading 2026 panel (ARPE v1/v2 + CHO) ...")
D = load_paper_dataset(str(PJ / "data/cell_types/repro/all.yaml"))
for d in D:
    nm, fs = d.metadata["network_name"], d.metadata["file_stem"]
    circ = re.sub(r"-2$", "", fs)
    if circ not in by_circ or is_hek(nm):  # HEK twins come from the replicate groups below
        continue
    if nm.startswith("2026-05-25_ARPE19"):
        line, exp, batch = "ARPE19", "2026-05-25_ARPE19", "b1"
    elif nm.startswith("2026-06-04_ARPE19v2"):
        line, exp = "ARPE19", "2026-06-04_ARPE19v2"
        batch = "v2b" if fs.endswith("-2") else "v2a"
    elif nm.startswith("2026-05-25_CHO"):
        line, exp, batch = "CHO", "2026-05-25_CHO", "b1"
    else:
        continue
    by_circ[circ].append(surface(d, circ, line, exp, batch))

print("loading HEK biological-replicate runs ...")
groups = yaml.safe_load((PJ / "data/replicates/groups_metadata.yaml").read_text())["groups"]


def group_for(recipe_name):
    for grp in groups.values():
        for run in grp.get("runs", []) or []:
            rn = run.get("recipe_name", "")
            if rn and recipe_name.startswith(rn):
                return grp
    return None


for circ, rn in KERNEL.items():
    grp = group_for(rn)
    if grp is None:
        continue
    for run in grp["runs"]:
        if not is_hek(run["xp"]):
            continue
        try:
            ds = load_replicate_runs([run])
        except Exception as e:
            print(f"  [skip] {run.get('recipe_name')}: {str(e)[:50]}")
            continue
        if ds:
            by_circ[circ].append(surface(ds[0], circ, "HEK", run["xp"], "hek"))

# ---- form every same-circuit pair ------------------------------------------------------------
rows = []
for circ, surfs in by_circ.items():
    for sa, sb in combinations(surfs, 2):
        if sa["exp"] == sb["exp"] and sa["batch"] == sb["batch"]:
            continue  # same well/batch identity is not a repeat (split-half covers sampling)
        v = g(sa, sb)
        if v is None or not np.isfinite(v):
            continue
        gap = abs((sa["day"] - sb["day"]).days) if (sa["day"] and sb["day"]) else None
        same_line = sa["line"] == sb["line"]
        rows.append(
            dict(
                circ=circ,
                complexity=sa["complexity"],
                n_inputs=sa["n_inputs"],
                line_a=sa["line"],
                line_b=sb["line"],
                line_pair="-".join(sorted((sa["line"], sb["line"]))),
                same_line=same_line,
                diff_line=not same_line,
                same_cal=sa["cal"] == sb["cal"],
                gap_days=gap,
                value=v,
            )
        )

P = pd.DataFrame(rows)
P.to_csv(OUT / "factor_pairs.csv", index=False)
print(f"\n{len(P)} same-circuit pairs  ({P.circ.nunique()} circuits)  -> out/factor_pairs.csv")


def desc(s):
    s = np.asarray(s, dtype=float)
    return f"median {np.median(s):.3f}  [{s.min():.3f}-{s.max():.3f}]  (n={len(s)})"


# ============================================================================================
print("\n" + "=" * 92)
print("FACTOR ANALYSIS — what predicts same-circuit gRMSE (irreproducibility)?")
print("=" * 92)

# --- cell A: cells of the 2x2 (same/diff line) x (gap) ----------------------------------------
print("\n[1] median gRMSE by cell  (the raw 2x2 + calibration split)")
GAPB = [(-1, 31, "<=1 mo"), (31, 200, "1-7 mo"), (200, 100000, ">7 mo")]


def gapbin(d):
    if d is None:
        return "?"
    for lo, hi, lab in GAPB:
        if lo < d <= hi:
            return lab
    return "?"


P["gapbin"] = P["gap_days"].map(gapbin)
tab = P.pivot_table(
    index="gapbin", columns="same_line", values="value", aggfunc=["median", "count"]
)
print(tab.to_string())

print("\n[2] CLEAN cell-line effect — matched short gap (<=1mo) AND shared calibration:")
m = P[(P.gap_days <= 31) & P.same_cal]
within = m[m.same_line]["value"]
between = m[~m.same_line]["value"]
print(f"   within-line  (ARPE technical+batch):  {desc(within)}")
print(f"   between-line (ARPE<->CHO, 2026):      {desc(between)}")
if len(within) and len(between):
    u, p = mannwhitneyu(between, within, alternative="greater")
    print(
        f"   between/within median ratio = {np.median(between) / np.median(within):.2f}x"
        f"   Mann-Whitney one-sided p={p:.2g}"
    )

print("\n[3] CLEAN time effect — WITHIN same-line pairs only (line held constant):")
sl = P[P.same_line & P.gap_days.notna()]
rho, p = spearmanr(sl["gap_days"], sl["value"])
print(f"   Spearman(gap_days, gRMSE | same line) rho={rho:.2f}  p={p:.2g}  (n={len(sl)})")
for lo, hi, lab in GAPB:
    s = sl[(sl.gap_days > lo) & (sl.gap_days <= hi)]["value"]
    if len(s):
        print(f"     same-line {lab:7s}: {desc(s)}")
slh = sl[sl.line_pair == "HEK-HEK"]
rho_h, p_h = spearmanr(slh["gap_days"], slh["value"])
print(f"   (HEK-only same-line: rho={rho_h:.2f} p={p_h:.2g} n={len(slh)})")


# --- joint OLS with relative importance -------------------------------------------------------
def ols_r2(X, y):
    X1 = np.column_stack([np.ones(len(y)), X]) if X.size else np.ones((len(y), 1))
    beta, *_ = np.linalg.lstsq(X1, y, rcond=None)
    yh = X1 @ beta
    ss_res = float(((y - yh) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return beta, 1 - ss_res / ss_tot if ss_tot else 0.0


def lmg(cols, Xall, y):
    """LMG relative importance: each predictor's R^2 gain averaged over all orderings."""
    from itertools import permutations

    k = len(cols)
    contrib = {c: [] for c in cols}
    for perm in permutations(range(k)):
        prev = 0.0
        used = []
        for idx in perm:
            used.append(idx)
            _, r2 = ols_r2(Xall[:, used], y)
            contrib[cols[idx]].append(r2 - prev)
            prev = r2
    return {c: float(np.mean(v)) for c, v in contrib.items()}


print("\n[4] JOINT OLS  gRMSE ~ log10(gap) + diff_line + complexity   (standardized predictors)")
F = P[P.gap_days.notna()].copy()
F["log_gap"] = np.log10(F["gap_days"].clip(lower=1) + 1)
preds = {
    "log_gap": np.asarray(F["log_gap"], float),
    "diff_line": np.asarray(F["diff_line"], float),
    "complex": np.asarray(F["complexity"] == "complex", float),
}
y = np.asarray(F["value"], float)
cols = list(preds)
Xall = np.column_stack([(v - v.mean()) / v.std() for v in preds.values()])
beta, r2 = ols_r2(Xall, y)
print(f"   model R^2 = {r2:.3f}   (n={len(y)} pairs)")
for c, b in zip(cols, beta[1:]):
    uni = ols_r2(((preds[c] - preds[c].mean()) / preds[c].std())[:, None], y)[1]
    print(f"     {c:10s} std-beta={b:+.4f}   univariate R^2={uni:.3f}")
imp = lmg(cols, Xall, y)
tot = sum(imp.values()) or 1.0
print("   relative importance (LMG, share of explained variance):")
for c in sorted(imp, key=lambda k: -imp[k]):
    print(f"     {c:10s} {imp[c]:.3f}  ({100 * imp[c] / tot:4.1f}%)")

print("\n[5] within-circuit demeaned OLS (removes per-circuit baseline; isolates gap vs line):")
Fd = F.copy()
Fd["yc"] = Fd["value"] - Fd.groupby("circ")["value"].transform("mean")
yc = np.asarray(Fd["yc"], float)
Xc = np.column_stack(
    [
        np.asarray(Fd["log_gap"] - Fd.groupby("circ")["log_gap"].transform("mean"), float),
        np.asarray(
            Fd["diff_line"].astype(float) - Fd.groupby("circ")["diff_line"].transform("mean"),
            float,
        ),
    ]
)
beta_c, r2c = ols_r2(Xc, yc)
impc = lmg(["log_gap", "diff_line"], Xc, yc)
totc = sum(impc.values()) or 1.0
print(
    f"   within-circuit R^2={r2c:.3f}   std-betas: "
    f"log_gap={beta_c[1]:+.4f} diff_line={beta_c[2]:+.4f}"
)
for c in sorted(impc, key=lambda k: -impc[k]):
    print(f"     {c:10s} {impc[c]:.3f}  ({100 * impc[c] / totc:4.1f}% of explained)")
print("\nDONE_FACTORS")
