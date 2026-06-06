#!/usr/bin/env python3
"""Bulk-vs-single-cell normalization diagnostic for the cross-cell-line claim.

Question (Jean, weekend audit): is the observed cross-line similarity REAL biology, or an
artefact of the calibration+analysis pipeline washing out genuine pop-level differences?

Design — measure how distinguishable the lines are at each pipeline stage, on a common
statistical-distance ruler (energy distance), with a HEK->HEK batch pair as the intra-line floor:

  A. CONTROLS (bulk pop-level signatures, RAW .fcs): single-colour + ALL + untransfected (CNTL)
     + FSC/SSC. This is the pipeline INPUT. If lines differ a LOT here, the pipeline is demonstrably
     able to see real pop-level differences (a sensitivity / positive control).

  B. OUTPUT LADDER (single cell): the green reporter at three stages —
       raw  (FITC_A, uncalibrated)        instrument units; dominated by the overlapping
                                          untransfected mode -> distance ~0 (a FLOOR artefact, not similarity)
       cal  (MNEONGREEN MEFL)             absolute scale; lines now distinguishable (calibration does NOT
                                          wash out differences, it exposes them -> not a calibration artefact)
       cond (MNEONGREEN | per-TU dosage)  conditioning on dosage removes the transfection/pop-level
                                          baggage; the residual is the circuit's actual computation.
     So the alignment is produced by single-cell DOSAGE CONDITIONING, not by calibration.

  Intra-line floor: HEK->HEK pairs at 10d / 6wk / 1yr (same circuits, two batches). The 1yr REPEATS
  pair is the time-matched floor (inter-line HEK panels predate CHO/ARPE by years). A split-half null
  gives the estimator's zero floor. Inter-line: HEK vs CHO/ARPE (recipe-identical panel circuits);
  iPSC enters the controls comparison only (its circuit names differ).

The claim survives iff: bulk(controls) inter-line >> intra-line (pipeline IS sensitive to real pop-level
differences), AND cond(output) inter-line ~ intra-line repeat variance (computation conserved within
batch variance), AND the split-half null ~ 0 (the residual distances are real, not finite-sample noise).

Run (local py311):  python bulk_vs_singlecell.py            # full
                    python bulk_vs_singlecell.py --quick    # 3 circuits, fast sanity pass
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial.distance import cdist
from scipy.stats import wasserstein_distance

sys.path.insert(0, str(Path("/Users/jeandisset/Code/Weiss/biocompiler/calibrie")))
from calibrie.utils import load_fcs_to_df  # noqa: E402

ROOT = Path(os.environ["BIOCOMP_ROOT"]) / "Experiments"
OUT = Path(__file__).parent / "out" / "bulk_vs_singlecell"
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(0)

# ---- config -----------------------------------------------------------------------------------
GROUPS = {  # label -> (line, experiment dir)
    "HEK·BPBRTL": ("HEK", "2024-08-09_BPBRTL"),
    "HEK·GRANT1": ("HEK", "2026-02-17_GRANT"),
    "HEK·GRANT2": ("HEK", "2026-03-28_grant2_m"),
    "CHO": ("CHO", "2026-05-25_CHO"),
    "ARPE19": ("ARPE", "2026-05-25_ARPE19"),
    "iPSC": ("iPSC", "2026-04-19_iPS11 neuromorphic"),
}
LINE_COL = {"HEK": "#3a3a3a", "CHO": "#c44e52", "ARPE": "#e08a3c", "iPSC": "#8452a3"}

FLU2DET = {"EBFP2": "PACIFIC_BLUE_A", "mKO2": "PE_A", "mMaroon1": "APC_A", "mNeonGreen": "FITC_A"}
SIZE_DET = ["FSC_A", "SSC_A"]
OUT_DET = "FITC_A"  # green reporter, raw
OUT_CAL = "MNEONGREEN"  # green reporter, calibrated
IN_CAL = ["EBFP2", "MKO2", "MMAROON1"]  # candidate per-TU dosage channels (calibrated)

# canonical control name -> per-experiment aliases
CTRL_ALIAS = {
    "CNTL": ["CNTL"],
    "EBFP2": ["EBFP2"],
    "mKO2": ["mKO2"],
    "mMaroon1": ["mMaroon1"],
    "green": ["mneongreen", "mNeonGreen"],
    "ALL": ["ALL", "ALL_MOGB"],
}

# matched panel circuits for the output ladder: each has 1 HEK calibrated batch + CHO + ARPE
INTER_CIRCUITS = [
    "CasE_out_1_1",
    "Csy4_out_1_1",
    "Pgu_out_1_1",
    "BPBLTRv1_7",
    "BPBLTRv1_10",
    "BPv5_1",
    "BPv3_3",
    "CascadeCasECsy4",
    "CascadeCasEPgu",
    "DRv2_T2",
    "DRBLTRv1_3",
    "3Rv1_1",
]
# HEK->HEK intra-line pairs: SAME circuits, two batches, at three time gaps. The 1yr REPEATS pair
# (bandpass/3R/cascade family, matched complexity) is the longest same-circuit green-output floor
# available; it partly closes the time-gap confound (inter-line HEK panels were measured years
# before CHO/ARPE). Circuit names are matched after stripping the -r/-r2 replicate suffix.
INTRA_PAIRS = [
    ("10d", "2024-12-01_uORFs", "2024-12-11_uORFs"),
    ("6wk", "2026-02-17_GRANT", "2026-03-28_grant2_m"),
    ("1yr", "2024-12-23_REPEATSv1-r_BGRM", "2025-12-19_REPEATSv2bgrm"),
]
INTRA_GAP_COL = {"10d": "#9aa0a6", "6wk": "#5b6168", "1yr": "#26292e"}
MAX_INTRA_CIRC = 6  # cap matched circuits per pair to bound runtime

NSUB = 2000  # cells per group for an energy-distance estimate
LN10 = np.log(10.0)


# ---- io ---------------------------------------------------------------------------------------
def _loadj(p):
    t = Path(p).read_text()
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)  # block comments
    t = re.sub(r"//[^\n]*", "", t)  # line comments
    t = re.sub(r",(\s*[}\]])", r"\1", t)  # trailing commas
    return json.loads(t)


_FILEMAP: dict[str, dict[str, str]] = {}


def filemap(exp):
    if exp not in _FILEMAP:
        ejs = list((ROOT / exp).glob("experiment*.json5"))
        m = {}
        for ej in ejs:
            for s in _loadj(ej)["samples"]:
                m.setdefault(s["name"], s["file"])
        _FILEMAP[exp] = m
    return _FILEMAP[exp]


def caldir(exp):
    ds = sorted((ROOT / exp).glob("data/calibrated/*/"))
    fin = [d for d in ds if "final" in d.name.lower()]
    return (fin or ds)[0] if ds else None


def gate_raw(df):
    """Identical light singlet/live gate for every line (so gating can't homogenize)."""
    m = np.ones(len(df), bool)
    for c in ("FSC_A", "SSC_A"):
        lo, hi = np.quantile(df[c], [0.01, 0.99])
        m &= (df[c] > max(lo, 1.0)) & (df[c] < hi)
    if "FSC_H" in df.columns:  # singlet: FSC_H ~ FSC_A
        r = df["FSC_H"] / np.clip(df["FSC_A"], 1, None)
        m &= (r > np.quantile(r[m], 0.02)) & (r < np.quantile(r[m], 0.98))
    return df[m]


def raw_sample(exp, name, gate=True):
    fm = filemap(exp)
    if name not in fm:
        return None
    df = load_fcs_to_df(ROOT / exp / "data" / "raw_data" / fm[name])
    return gate_raw(df) if gate else df


def cal_circuit(exp, circ):
    d = caldir(exp)
    p = d / f"{circ}.parquet" if d else None
    return pd.read_parquet(p) if (p and p.exists()) else None


def _green_circuits(exp):
    """{normalized-name -> actual circuit name} for calibrated circuits with a green (MNEONGREEN) output."""
    import pyarrow.parquet as pqf

    d = caldir(exp)
    out = {}
    for p in sorted(d.glob("*.parquet")) if d else []:
        if OUT_CAL in pqf.ParquetFile(p).schema.names:
            out[re.sub(r"-r\d*$", "", p.name[:-8])] = p.name[:-8]
    return out


def match_green(a, b, cap):
    """matched (nameA, nameB) green-output circuit pairs across two batches (suffix-normalized)."""
    ga, gb = _green_circuits(a), _green_circuits(b)
    return [(ga[k], gb[k]) for k in sorted(set(ga) & set(gb))[:cap]]


# circuit -> HEK experiment that has a calibrated parquet (for the inter-line ladder)
def hek_cal_exp(circ):
    cellline_exps = {e for ln, e in GROUPS.values() if ln != "HEK"}
    for pq in sorted(ROOT.glob(f"*/data/calibrated/*/{circ}.parquet")):
        exp = str(pq).split("/Experiments/")[1].split("/")[0]
        if exp in cellline_exps or exp.startswith(("2026-05-25", "2026-04-19")):
            continue  # never source the HEK reference from a cell-line experiment
        return exp
    return None


# ---- transforms + distances -------------------------------------------------------------------
def dec(x, cof):
    """asinh decades: ~log10 for |x|>>cof, linear near 0, sign-safe."""
    return np.arcsinh(np.asarray(x, float) / cof) / LN10


def winsor(a, lo=0.0005, hi=0.9995):
    """clip to robust quantiles WITHOUT changing length (per-channel NaN drop would desync columns)."""
    a = np.asarray(a, float).copy()
    ql, qh = np.quantile(a[np.isfinite(a)], [lo, hi])
    a = np.clip(a, ql, qh)  # NaN stays NaN, ±inf -> bounds
    a[~np.isfinite(a)] = 0.5 * (ql + qh)
    return a


def sub(a, n=NSUB):
    a = np.asarray(a)
    if len(a) <= n:
        return a
    return a[RNG.choice(len(a), n, replace=False)]


def edist(X, Y):
    """energy distance statistic 2E|X-Y| - E|X-X'| - E|Y-Y'| (>=0); X,Y: (n,d)."""
    X = np.atleast_2d(X.T).T if X.ndim == 1 else X
    Y = np.atleast_2d(Y.T).T if Y.ndim == 1 else Y
    X, Y = sub(X), sub(Y)
    return float(2 * cdist(X, Y).mean() - cdist(X, X).mean() - cdist(Y, Y).mean())


def std_edist(Xt, Yt):
    """standardized energy distance: z-score each dim by pooled SD -> effect size (pooled-SD units)."""
    Xt = Xt.reshape(-1, 1) if Xt.ndim == 1 else Xt
    Yt = Yt.reshape(-1, 1) if Yt.ndim == 1 else Yt
    s = np.concatenate([Xt, Yt]).std(0)
    s = np.where(s < 1e-9, 1.0, s)
    return edist(Xt / s, Yt / s)


# ---- analysis A: control bulk signatures (raw) ------------------------------------------------
def control_arrays(label, ctrl):
    """transformed (decades) array for a control: fluo channels + size, gated raw."""
    line, exp = GROUPS[label]
    alias = next((a for a in CTRL_ALIAS[ctrl] if a in filemap(exp)), None)
    df = raw_sample(exp, alias) if alias else None
    if df is None:
        return None
    chans = list(FLU2DET.values()) + SIZE_DET
    cols = {}
    for ch in chans:
        if ch in df.columns:
            cols[ch] = dec(winsor(df[ch].to_numpy()), 150.0)
    n = min(len(v) for v in cols.values())
    return np.column_stack([cols[c][:n] for c in chans if c in cols]), [
        c for c in chans if c in cols
    ]


def analysis_controls():
    print("\n=== A. CONTROL bulk signatures (raw, gated) ===")
    data = {}  # (label, ctrl) -> (arr, chans)
    for label in GROUPS:
        for ctrl in CTRL_ALIAS:
            a = control_arrays(label, ctrl)
            if a:
                data[(label, ctrl)] = a
    # energy distance HEK·BPBRTL (ref) vs each line, per control; intra = HEK GRANT pair
    ref = "HEK·BPBRTL"
    rows = []
    for ctrl in CTRL_ALIAS:
        if (ref, ctrl) not in data:
            continue
        Xr, ch = data[(ref, ctrl)]
        for label in GROUPS:
            if label == ref or (label, ctrl) not in data:
                continue
            Xo, cho = data[(label, ctrl)]
            common = [c for c in ch if c in cho]
            ir = [ch.index(c) for c in common]
            io = [cho.index(c) for c in common]
            d = std_edist(Xr[:, ir], Xo[:, io])
            kind = "intra(HEK→HEK)" if GROUPS[label][0] == "HEK" else f"inter({GROUPS[label][0]})"
            rows.append(dict(ctrl=ctrl, vs=label, kind=kind, line=GROUPS[label][0], d=d))
    df = pd.DataFrame(rows)
    print(df.pivot_table(index="ctrl", columns="vs", values="d").round(2).to_string())

    # per-channel W1 in decades vs HEK ref, for ALL control (the joint transfection signature)
    print("\nper-channel W1 (decades) vs HEK·BPBRTL, on the ALL control:")
    wrows = []
    Xr, ch = data[(ref, "ALL")]
    for label in GROUPS:
        if label == ref or (label, "ALL") not in data:
            continue
        Xo, cho = data[(label, "ALL")]
        rec = {"vs": label}
        for c in FLU2DET.values():
            if c in ch and c in cho:
                rec[c] = round(
                    wasserstein_distance(sub(Xr[:, ch.index(c)]), sub(Xo[:, cho.index(c)])), 3
                )
        wrows.append(rec)
        print(" ", rec)

    _plot_controls(data, df)
    return df, wrows


def _plot_controls(data, distdf):
    nice = {v: k for k, v in FLU2DET.items()} | {"FSC_A": "FSC (size)", "SSC_A": "SSC (granul.)"}
    # 1) distributions of CNTL (autofluo) + size + ALL per line
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    panels = [
        ("CNTL", "FITC_A"),
        ("CNTL", "PACIFIC_BLUE_A"),
        ("CNTL", "APC_A"),
        ("CNTL", "FSC_A"),
        ("CNTL", "SSC_A"),
        ("ALL", "FITC_A"),
    ]
    for ax, (ctrl, ch) in zip(axes.ravel(), panels):
        for label in GROUPS:
            if (label, ctrl) not in data:
                continue
            arr, c = data[(label, ctrl)]
            if ch not in c:
                continue
            v = arr[:, c.index(ch)]
            ax.hist(
                v,
                bins=70,
                density=True,
                histtype="step",
                lw=1.6,
                color=LINE_COL[GROUPS[label][0]],
                alpha=0.85,
                label=label if ax is axes.ravel()[0] else None,
            )
        ax.set_title(f"{ctrl}: {nice.get(ch, ch)}", fontsize=10)
        ax.set_xlabel("decades")
        ax.set_yticks([])
    axes.ravel()[0].legend(fontsize=7, frameon=False)
    fig.suptitle(
        "Control populations differ strongly between lines (raw, identical gating)",
        fontsize=12,
        weight="bold",
    )
    fig.tight_layout()
    fig.savefig(OUT / "A1_control_distributions.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 2) energy distance bars: inter vs intra, per control
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ctrls = [c for c in CTRL_ALIAS if c in distdf.ctrl.values]
    x = np.arange(len(ctrls))
    vss = [v for v in GROUPS if v != "HEK·BPBRTL"]
    w = 0.8 / len(vss)
    for i, vs in enumerate(vss):
        d = distdf[distdf.vs == vs].set_index("ctrl")["d"]
        ax.bar(
            x + i * w,
            [d.get(c, 0) for c in ctrls],
            w,
            color=LINE_COL[GROUPS[vs][0]],
            alpha=0.7 if GROUPS[vs][0] == "HEK" else 0.9,
            label=vs,
            edgecolor="white",
            lw=0.4,
        )
    ax.set_xticks(x + 0.4 - w / 2)
    ax.set_xticklabels(ctrls)
    ax.set_ylabel("standardized energy distance\n(pooled-SD units)")
    ax.set_title(
        "Bulk pop-level divergence vs HEK: inter-line ≫ HEK→HEK batch", fontsize=11, weight="bold"
    )
    ax.legend(fontsize=7, frameon=False, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "A2_control_energy_distance.png", dpi=140, bbox_inches="tight")
    plt.close(fig)


# ---- analysis B: output ladder raw -> cal -> conditioned --------------------------------------
def _active_inputs(cal, cntl_cal):
    """which IN_CAL channels are driven above the line's autofluo floor in this circuit."""
    act = []
    for c in IN_CAL:
        if c not in cal.columns:
            continue
        v = dec(winsor(cal[c].to_numpy()), 200.0)
        floor = (
            np.quantile(dec(winsor(cntl_cal[c].to_numpy()), 200.0), 0.99)
            if c in cntl_cal
            else -np.inf
        )
        if np.quantile(v, 0.90) - floor > 0.3:
            act.append(c)
    return act


def cond_edist(calA, calB, cntlA, cntlB, Q=4, kmin=50):
    """dosage-conditioned standardized energy distance on the green output.
    conditions on the dosage channels present AND active in BOTH groups."""
    common = [c for c in IN_CAL if c in calA.columns and c in calB.columns]
    actv = set(_active_inputs(calA, cntlA)) | set(_active_inputs(calB, cntlB))
    ins = [c for c in common if c in actv]
    yA = dec(winsor(calA[OUT_CAL].to_numpy()), 200.0)
    yB = dec(winsor(calB[OUT_CAL].to_numpy()), 200.0)
    if not ins:
        return std_edist(yA, yB), 0
    XA = np.column_stack([dec(winsor(calA[c].to_numpy()), 200.0) for c in ins])
    XB = np.column_stack([dec(winsor(calB[c].to_numpy()), 200.0) for c in ins])
    edges = [
        np.quantile(np.concatenate([XA[:, j], XB[:, j]]), np.linspace(0, 1, Q + 1)[1:-1])
        for j in range(len(ins))
    ]
    keyA = np.column_stack([np.digitize(XA[:, j], edges[j]) for j in range(len(ins))])
    keyB = np.column_stack([np.digitize(XB[:, j], edges[j]) for j in range(len(ins))])
    binsA = defaultdict(list)
    binsB = defaultdict(list)
    for i, k in enumerate(map(tuple, keyA)):
        binsA[k].append(i)
    for i, k in enumerate(map(tuple, keyB)):
        binsB[k].append(i)
    num = den = 0.0
    nb = 0
    s = np.concatenate([yA, yB]).std() or 1.0
    for k in set(binsA) & set(binsB):
        ia, ib = binsA[k], binsB[k]
        if len(ia) < kmin or len(ib) < kmin:
            continue
        d = edist(yA[ia] / s, yB[ib] / s)
        wgt = min(len(ia), len(ib))
        num += wgt * d
        den += wgt
        nb += 1
    return (num / den if den else std_edist(yA, yB)), nb


def analysis_ladder(circuits):
    print("\n=== B. OUTPUT ladder: raw -> calibrated -> conditioned ===")
    cntl_cal = {}  # exp -> calibrated CNTL (for autofluo floor); use CNTL raw->no, need cal. fallback: skip floor
    rows = []

    def cntl_for(exp):
        if exp not in cntl_cal:
            cntl_cal[exp] = cal_circuit(exp, "CNTL")  # may be None -> floor ignored
        return cntl_cal[exp] if cntl_cal[exp] is not None else pd.DataFrame()

    # inter-line: HEK(circuit's own batch) vs CHO, ARPE
    for circ in circuits:
        hek = hek_cal_exp(circ)
        if not hek:
            print(f"  [skip] {circ}: no HEK calibrated batch")
            continue
        rawH = raw_sample(hek, circ)
        calH = cal_circuit(hek, circ)
        if (
            rawH is None
            or calH is None
            or OUT_CAL not in calH.columns
            or OUT_DET not in rawH.columns
        ):
            continue
        for line, exp in [("CHO", "2026-05-25_CHO"), ("ARPE", "2026-05-25_ARPE19")]:
            rawO = raw_sample(exp, circ)
            calO = cal_circuit(exp, circ)
            if rawO is None or calO is None:
                continue
            d_raw = std_edist(
                dec(winsor(rawH[OUT_DET].to_numpy()), 150.0),
                dec(winsor(rawO[OUT_DET].to_numpy()), 150.0),
            )
            d_cal = std_edist(
                dec(winsor(calH[OUT_CAL].to_numpy()), 200.0),
                dec(winsor(calO[OUT_CAL].to_numpy()), 200.0),
            )
            d_cond, nb = cond_edist(calH, calO, cntl_for(hek), cntl_for(exp))
            cm = {c for c in IN_CAL if c in calH.columns} == {
                c for c in IN_CAL if c in calO.columns
            }
            rows.append(
                dict(
                    circuit=circ,
                    pair=f"HEK→{line}",
                    line=line,
                    kind="inter",
                    gap="inter",
                    raw=d_raw,
                    cal=d_cal,
                    cond=d_cond,
                    nbins=nb,
                    chan_match=bool(cm),
                )
            )
            print(
                f"  {circ:16s} HEK→{line:4s} raw={d_raw:5.2f} cal={d_cal:5.2f} cond={d_cond:5.2f} ({nb} bins)"
            )

    # intra-line: HEK->HEK pairs, SAME circuits, three time gaps (10d / 6wk / 1yr)
    for gap, a, b in INTRA_PAIRS:
        for cA, cB in match_green(a, b, MAX_INTRA_CIRC):
            rawA, rawB = raw_sample(a, cA), raw_sample(b, cB)
            calA, calB = cal_circuit(a, cA), cal_circuit(b, cB)
            if rawA is None or rawB is None or calA is None or calB is None:
                continue
            if OUT_DET not in rawA.columns or OUT_DET not in rawB.columns:
                continue
            base = re.sub(r"-r\d*$", "", cA)
            d_raw = std_edist(
                dec(winsor(rawA[OUT_DET].to_numpy()), 150.0),
                dec(winsor(rawB[OUT_DET].to_numpy()), 150.0),
            )
            d_cal = std_edist(
                dec(winsor(calA[OUT_CAL].to_numpy()), 200.0),
                dec(winsor(calB[OUT_CAL].to_numpy()), 200.0),
            )
            d_cond, nb = cond_edist(calA, calB, cntl_for(a), cntl_for(b))
            rows.append(
                dict(
                    circuit=base,
                    pair=f"HEK→HEK ({gap})",
                    line="HEK",
                    kind="intra",
                    gap=gap,
                    raw=d_raw,
                    cal=d_cal,
                    cond=d_cond,
                    nbins=nb,
                    chan_match=True,
                )
            )
            print(
                f"  {base:18s} HEK→HEK {gap:5s} raw={d_raw:5.2f} cal={d_cal:5.2f} cond={d_cond:5.2f} ({nb} bins)"
            )

    # split-half null: same population split in two -> the estimator's zero floor
    for line, exp, circ in [
        ("CHO", "2026-05-25_CHO", "BPv5_1"),
        ("ARPE", "2026-05-25_ARPE19", "DRBLTRv1_3"),
        ("HEK", "2024-08-09_BPBRTL", "BPBLTRv1_10"),
    ]:
        cal = cal_circuit(exp, circ)
        if cal is None:
            continue
        idx = RNG.permutation(len(cal))
        h = len(idx) // 2
        cA, cB = cal.iloc[idx[:h]], cal.iloc[idx[h:]]
        d_cond, nb = cond_edist(cA, cB, cntl_for(exp), cntl_for(exp))
        rows.append(
            dict(
                circuit=f"{circ} (split-half {line})",
                pair="split-half null",
                line="null",
                kind="null",
                gap="null",
                raw=0.0,
                cal=0.0,
                cond=d_cond,
                nbins=nb,
                chan_match=True,
            )
        )
        print(f"  split-half {line:4s} {circ:14s} cond={d_cond:5.2f} ({nb} bins)")

    df = pd.DataFrame(rows)
    _plot_ladder(df)
    return df


def _col_of(r):
    if r.kind == "null":
        return "#b0b0b0"
    if r.kind == "intra":
        return INTRA_GAP_COL.get(r.get("gap", "6wk"), "#3a3a3a")
    return LINE_COL[r.line]


def _plot_ladder(df):
    from matplotlib.lines import Line2D

    stages = ["raw", "cal", "cond"]
    slab = ["raw\n(FITC_A)", "calibrated\n(MEFL)", "conditioned\n(MEFL | dosage)"]
    intra_cond = df[df.kind == "intra"]["cond"]
    null_cond = df[df.kind == "null"]["cond"]

    # 1) ladder lines. raw->cal RISES (calibration exposes real MEFL differences, not an artefact-
    #    remover); cal->cond FALLS (conditioning removes the dosage/transfection baggage).
    fig, ax = plt.subplots(figsize=(7.8, 5.2))
    for _, r in df.iterrows():
        if r.kind == "null":
            continue
        col = _col_of(r)
        dashed = (r.kind == "inter") and (not r.get("chan_match", True))
        ax.plot(
            range(3),
            [r[s] for s in stages],
            "-o",
            color=col,
            alpha=0.45 if r.kind == "inter" else 0.8,
            lw=2.0 if r.kind == "intra" else 1.1,
            ms=4,
            ls="--" if dashed else "-",
            zorder=3 if r.kind == "intra" else 2,
        )
    if len(intra_cond):
        ax.axhspan(intra_cond.min(), intra_cond.max(), color="#3a3a3a", alpha=0.10, zorder=0)
        ax.text(
            2.03,
            intra_cond.median(),
            "HEK→HEK\nbatch band",
            fontsize=8,
            va="center",
            color="#3a3a3a",
        )
    ax.set_xticks(range(3))
    ax.set_xticklabels(slab)
    ax.set_xlim(-0.15, 2.45)
    ax.set_ylabel("standardized energy distance on green output\n(pooled-SD units)")
    ax.set_title(
        "Calibration exposes line differences; dosage conditioning removes\n"
        "the pop-level part, leaving the HEK→HEK floor",
        fontsize=11,
        weight="bold",
    )
    leg = (
        [Line2D([0], [0], color=INTRA_GAP_COL["1yr"], lw=2, label="HEK→HEK intra (10d–1yr)")]
        + [
            Line2D([0], [0], color=LINE_COL[ln], lw=1.3, label=f"HEK→{ln} inter")
            for ln in ("CHO", "ARPE")
        ]
        + [Line2D([0], [0], color="#888", lw=1.3, ls="--", label="inter, channel-mismatched")]
    )
    ax.legend(handles=leg, fontsize=7.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "B1_output_ladder.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 2) money plot: conditioned distance per circuit, sorted; inter vs intra(by gap) vs null
    fig, ax = plt.subplots(figsize=(8.4, 6.2))
    order = df.sort_values("cond").reset_index(drop=True)
    if len(null_cond):
        ax.axvspan(0, null_cond.max(), color="#cfcfcf", alpha=0.35, zorder=0)
        ax.text(
            null_cond.max(),
            len(order) - 0.5,
            " estimator floor (split-half)",
            fontsize=7.5,
            color="#777",
            va="top",
        )
    if len(intra_cond):
        ax.axvspan(intra_cond.min(), intra_cond.max(), color="#3a3a3a", alpha=0.10, zorder=0)
        ax.axvline(intra_cond.median(), color="#3a3a3a", ls="--", lw=1, alpha=0.6)
    for i, r in order.iterrows():
        mism = (r.kind == "inter") and (not r.get("chan_match", True))
        ax.scatter(
            r["cond"],
            i,
            s=48,
            color=_col_of(r),
            zorder=3,
            edgecolor="white",
            lw=0.6,
            marker="X" if r.kind == "null" else ("D" if mism else "o"),
            facecolors="none" if mism else _col_of(r),
        )
        if mism:
            ax.scatter(
                r["cond"],
                i,
                s=48,
                facecolors="none",
                edgecolors=_col_of(r),
                lw=1.4,
                marker="D",
                zorder=4,
            )
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{r.circuit}  ·  {r.pair}" for _, r in order.iterrows()], fontsize=6.5)
    ax.set_xlabel("conditioned energy distance on output (pooled-SD units)")
    ax.set_xlim(left=0)
    ax.set_ylim(-0.7, len(order) - 0.3)
    ax.set_title(
        "Conditioned computation: channel-matched circuits sit in the HEK→HEK batch band\n"
        "(single-ERN ◇ are channel-mismatched, old HEK batch)",
        fontsize=10.5,
        weight="bold",
    )
    leg = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=LINE_COL[ln], label=f"HEK→{ln}", ms=8)
        for ln in ("CHO", "ARPE")
    ] + [
        Line2D(
            [0],
            [0],
            marker="D",
            color="w",
            markerfacecolor="none",
            markeredgecolor="#888",
            label="inter, chan-mismatched",
            ms=8,
        ),
        Line2D(
            [0],
            [0],
            marker="s",
            color="w",
            markerfacecolor=INTRA_GAP_COL["1yr"],
            label="HEK→HEK intra",
            ms=8,
        ),
        Line2D(
            [0],
            [0],
            marker="X",
            color="w",
            markerfacecolor="#b0b0b0",
            label="split-half null",
            ms=8,
        ),
    ]
    ax.legend(handles=leg, fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "B2_conditioned_moneyplot.png", dpi=140, bbox_inches="tight")
    plt.close(fig)


# ---- synthesis --------------------------------------------------------------------------------
def analysis_synthesis(cdf, ldf):
    """The hypothesis stated directly: bulk pop-level divergence (controls) is large; the
    dosage-conditioned computation divergence (circuits) collapses to the HEK->HEK batch floor."""
    from matplotlib.lines import Line2D

    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    sc = cdf[
        cdf.ctrl.isin(["CNTL", "EBFP2", "mKO2", "mMaroon1", "green"])
    ]  # single-colour controls
    rows = [
        ("bulk pop-level signature\n(controls, single-colour)", sc, "kind", "d"),
        (
            "dosage-conditioned computation\n(circuits, output | dosage)",
            ldf[ldf.kind != "null"],
            "kind",
            "cond",
        ),
    ]
    for y, (_lab, sl, kcol, vcol) in enumerate(rows):
        for _, r in sl.iterrows():
            intra = str(r[kcol]).startswith("intra")
            line = r.get("line", "HEK")
            col = "#3a3a3a" if intra else LINE_COL.get(line, "#3a3a3a")
            ax.scatter(
                r[vcol],
                y + RNG.uniform(-0.17, 0.17),
                s=42,
                color=col,
                alpha=0.5 if intra else 0.9,
                edgecolor="white",
                lw=0.5,
                zorder=3,
            )
        med_inter = sl[~sl[kcol].astype(str).str.startswith("intra")][vcol].median()
        ax.plot([med_inter] * 2, [y - 0.28, y + 0.28], color="#c44e52", lw=2.4, zorder=4)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_ylim(len(rows) - 0.5, -0.6)
    ax.set_xlabel("standardized energy distance vs HEK (pooled-SD units)")
    ax.set_xlim(left=0)
    ax.set_title(
        "Lines diverge strongly at the population level; the divergence collapses to the\n"
        "HEK→HEK batch floor once you condition on per-cell dosage",
        fontsize=10.5,
        weight="bold",
    )
    leg = (
        [
            Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor="#3a3a3a",
                label="HEK→HEK (intra)",
                ms=8,
            )
        ]
        + [
            Line2D(
                [0], [0], marker="o", color="w", markerfacecolor=LINE_COL[ln], label=f"HEK→{ln}", ms=8
            )
            for ln in ("CHO", "ARPE", "iPSC")
        ]
        + [Line2D([0], [0], color="#c44e52", lw=2.4, label="inter-line median")]
    )
    ax.legend(handles=leg, fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "C_synthesis.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    print(f"\nwrote plots -> {OUT}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    circuits = INTER_CIRCUITS[:3] if a.quick else INTER_CIRCUITS
    cdf, wrows = analysis_controls()
    ldf = analysis_ladder(circuits)
    analysis_synthesis(cdf, ldf)
    summary = {
        "controls": cdf.to_dict("records"),
        "control_W1_decades": wrows,
        "ladder": ldf.to_dict("records"),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    # headline numbers
    print("\n=== HEADLINE ===")
    inter = ldf[ldf.kind == "inter"]
    inter_ok = inter[inter.chan_match]  # channel-matched (clean) comparisons
    intra = ldf[ldf.kind == "intra"]
    null = ldf[ldf.kind == "null"]["cond"]
    sc = cdf[cdf.ctrl.isin(["CNTL", "EBFP2", "mKO2", "mMaroon1", "green"])]
    bulk_inter = sc[~sc.kind.str.startswith("intra")].d.median()
    bulk_intra = sc[sc.kind.str.startswith("intra")].d.median()
    print(
        f"bulk pop-level (single-colour controls): inter median {bulk_inter:.2f} vs intra {bulk_intra:.2f} SD"
    )
    print(
        f"conditioned computation: inter(all) {inter['cond'].median():.2f} | "
        f"inter(channel-matched) {inter_ok['cond'].median():.2f} SD"
    )
    for gap, _, _ in INTRA_PAIRS:
        v = intra[intra.gap == gap]["cond"]
        if len(v):
            print(
                f"   intra HEK→HEK {gap:5s}: median {v.median():.2f}  [{v.min():.2f}–{v.max():.2f}]"
            )
    print(
        f"   estimator floor (split-half null): {null.median():.2f}  [{null.min():.2f}–{null.max():.2f}]"
    )
    print(
        f"channel-mismatched inter (single-ERN, caveat): median {inter[~inter.chan_match]['cond'].median():.2f}"
    )


if __name__ == "__main__":
    main()
