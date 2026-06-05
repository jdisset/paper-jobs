#!/usr/bin/env python3
"""Consolidate every cell-type eval into ONE tidy long table (1 row per run x circuit) +
print the schema and the headline pivots. Usage: python build_master_table.py"""
import csv
import json
import os
import re
import statistics as st
from collections import defaultdict
from glob import glob

from celltype_parse import arch_of, parse_net

EVAL_DIRS = {  # local synced roots -> eval_set label
    "/tmp/cell_eval": "remaining",
    "/tmp/cell_eval_remaining": "remaining",
    "/tmp/hek_eval": "hek",
}
# metric columns: keep the paper's stats.json names verbatim (matches analysis/data/metrics.csv)
METRICS = [
    "ermse_latent", "kernel_rmse_latent", "model_rmse_latent",
    "model_r_squared_latent", "kernel_r_squared_latent", "grid_r_squared",
    "ratio_rmse", "grid_snr", "grid_nrmse", "eval_npoints",
]


def parse_run(run: str):
    cond = (
        "L1_base"
        if run in ("base", "zero_shot")
        else "joint_bp"
        if "_bp" in run
        else "backbone"
        if run.startswith("backbone")
        else "embed"
        if run.startswith("embed")
        else "joint"
        if run.startswith("joint")
        else "?"
    )
    lr = float("0." + re.search(r"lr0p(\d+)", run).group(1)) if "lr0p" in run else 0.01
    seed = int(m.group(1)) if (m := re.search(r"_s(\d+)", run)) else 1
    batch = (
        "partial_fix"
        if cond == "joint_bp"
        else "multiseed"
        if "_s" in run
        else "lr_sweep"
        if "lr0p" in run
        else "main"
    )
    la = lb = None
    if cond == "backbone":
        la = re.match(r"backbone_hek_(cho|arpe19)", run).group(1)
        lb = "arpe19" if la == "cho" else "cho"
    elif cond in ("joint", "joint_bp"):
        m = re.match(r"joint_(cho|arpe19)_(cho|arpe19)", run)
        la, lb = m.group(1), m.group(2)
    elif cond == "embed":
        m = re.match(r"embed_(cho|arpe19)_on_(cho|arpe19)", run)
        lb, la = m.group(1), m.group(2)  # embed_<B>_on_<A>
    return cond, la, lb, lr, seed, batch


def role_of(cond, cl, la, lb, eval_set, circuit):
    if eval_set == "hek" or cl == "HEK293FT":
        return "HEK_train"
    if cond == "L1_base":
        return "zeroshot"
    clu = cl.upper()
    la, lb = (la or "").upper(), (lb or "").upper()
    if clu == la:
        return "seen_A"
    if clu == lb:
        if cond == "backbone":
            return "zeroshot_B"
        if cond == "joint_bp" and circuit.startswith("BPBLTRv1_7"):
            return "leaked_partial"
        return "heldout_B"
    return "?"


rows = []
for root, eval_set in EVAL_DIRS.items():
    for sj in glob(f"{root}/*/*/stats.json"):
        run = sj.split("/")[-3]
        cond, la, lb, lr, seed, batch = parse_run(run)
        for n in json.load(open(sj))["networks"]:
            cl, circuit, n_inputs = parse_net(n.get("network_name", ""))
            r = {
                "run": run, "eval_set": eval_set, "condition": cond, "batch": batch,
                "line_a": la, "line_b": lb, "peak_lr": lr, "seed": seed,
                "cell_line": cl, "circuit": circuit, "arch": arch_of(circuit),
                "n_inputs": n_inputs, "role": role_of(cond, cl, la, lb, eval_set, circuit),
            }
            for k in METRICS:
                r[k] = n.get(k)
            rows.append(r)

cols = list(rows[0].keys())
out = os.environ.get("OUT", "/tmp/celltype_master.csv")
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)

print(f"MASTER TABLE: {len(rows)} rows x {len(cols)} cols -> {out}")
print("columns:", ", ".join(cols))
print(f"runs: {len(set(r['run'] for r in rows))}  circuits: {len(set(r['circuit'] for r in rows))}")


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return st.mean(xs) if xs else float("nan")


def sel(**kw):
    return [r for r in rows if all(r.get(k) in (v if isinstance(v, (list, set)) else {v}) for k, v in kw.items())]


print("\n== PIVOT 1: mean eRMSE by condition x role (joint/embed = lr0.005 only) ==")
for cond in ["L1_base", "backbone", "embed", "joint", "joint_bp"]:
    for role in ["seen_A", "heldout_B", "zeroshot_B", "zeroshot", "HEK_train"]:
        sub = [r for r in rows if r["condition"] == cond and r["role"] == role
               and (cond in ("L1_base",) or r["peak_lr"] == 0.005)]
        if sub:
            print(f"  {cond:9s} {role:11s} n={len(sub):3d}  eRMSE={mean(r['ermse_latent'] for r in sub):.4f}"
                  f"  kernel={mean(r['kernel_rmse_latent'] for r in sub):.4f}  model_r2={mean(r['model_r_squared_latent'] for r in sub):.3f}")

print("\n== PIVOT 2: per-circuit SEEN-A vs HELD-OUT-B eRMSE (the transfer gap; joint lr0.005, seed-averaged) ==")
gap = defaultdict(lambda: defaultdict(list))
for r in sel(condition="joint", peak_lr=0.005):
    if r["role"] in ("seen_A", "heldout_B"):
        gap[(r["cell_line"], r["circuit"], r["arch"], r["n_inputs"])][r["role"]].append(r["ermse_latent"])
print(f"  {'cell':5s} {'circuit':16s} {'arch':11s} {'in':2s} | {'seen_A':>8s} {'heldout':>8s} {'gap':>8s}")
for k in sorted(gap, key=lambda k: -(mean(gap[k].get("heldout_B", [0])) - mean(gap[k].get("seen_A", [0])))):
    cl, ci, ar, ni = k
    s, h = mean(gap[k].get("seen_A", [float("nan")])), mean(gap[k].get("heldout_B", [float("nan")]))
    print(f"  {cl:5s} {ci:16s} {ar:11s} {str(ni):2s} | {s:8.4f} {h:8.4f} {h - s:+8.4f}")

print("\n== PIVOT 3: partial-fix delta on held-out complex CHO (joint_arpe19_cho seed1: bp-partial vs standard) ==")
base = {r["circuit"]: r["ermse_latent"] for r in sel(run="joint_arpe19_cho_lr0p005_s1") if r["cell_line"] == "CHO"}
bp = {r["circuit"]: r["ermse_latent"] for r in sel(run="joint_arpe19_cho_bp_s1") if r["cell_line"] == "CHO"}
for ci in sorted(set(base) & set(bp), key=lambda c: -(base[c] or 0)):
    tag = " (leaked->train)" if ci.startswith("BPBLTRv1_7") else ""
    print(f"  {ci:18s}  baseline {base[ci]:.4f} -> bp-partial {bp[ci]:.4f}  ({(bp[ci] - base[ci]):+.4f}){tag}")
