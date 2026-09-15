#!/usr/bin/env python
"""Collate per-network pred gRMSE from a celltype_generalization eval tree into tidy CSVs.

Input tree (produced by eval_all.sh):
    <eval_root>/<line>/<arm>__<cond>/<model_signature>/stats.json

Each stats.json carries one entry per evaluated network with a `grid_rmse` (the pred
gRMSE) and `ermse_latent`. We map network_name -> recipe display_name via the DB so the
two ARPE-19 batches (and the `-2` technical reps) collapse to one architecture key
("virtually merged"). Emits:
    grmse_long.csv   one row per (line, arm, cond, model_sig, network, architecture, batch)
    grmse_pivot_<line>.csv   architecture x (arm__cond) mean grid_rmse (batches pooled)

Usage:
    python aggregate_grmse.py --eval-root <dir> --out-dir <dir> [--db <sqlite>]
"""
import argparse
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

ARM_LABELS = {"A": "anchors_only", "B": "anchors+HEK", "C": "HEK_only"}


def db_network_map(db_path: str) -> dict[str, dict]:
    """network_name -> {display_name, xp, arch_key}. arch_key strips the `-2` tech-rep suffix."""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    out: dict[str, dict] = {}
    for r in con.execute("select name, recipe_name from network"):
        out[r["name"]] = {"recipe_name": r["recipe_name"]}
    for nname, rec in out.items():
        row = con.execute(
            "select display_name, xp from recipe where name = ?", (rec["recipe_name"],)
        ).fetchone()
        rec["display_name"] = row["display_name"] if row else nname
        rec["xp"] = row["xp"] if row else ""
        rec["arch_key"] = re.sub(r"-\d+$", "", rec["display_name"])
    con.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-root", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--db", default=None)
    args = ap.parse_args()

    import os
    db = args.db or os.environ.get("BIOCOMP_SQLITE_DB_PATH")
    assert db and Path(db).exists(), f"DB not found: {db}"
    netmap = db_network_map(db)

    root = Path(args.eval_root)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    long_rows: list[dict] = []
    for stats_path in sorted(root.glob("*/*/*/stats.json")):
        # <eval_root>/<line>/<arm>__<cond>/<sig>/stats.json
        sig = stats_path.parent.name
        label = stats_path.parent.parent.name
        line = stats_path.parent.parent.parent.name
        arm, _, cond = label.partition("__")
        d = json.loads(stats_path.read_text())
        for n in d["networks"]:
            nname = n.get("network_name", "")
            meta = netmap.get(nname, {})
            long_rows.append({
                "line": line,
                "arm": arm,
                "arm_desc": ARM_LABELS.get(arm, arm),
                "cond": cond,
                "model_signature": sig,
                "network_name": nname,
                "architecture": meta.get("arch_key", nname),
                "experiment": meta.get("xp", ""),
                "grid_rmse": n.get("grid_rmse"),
                "ermse_latent": n.get("ermse_latent"),
            })

    # long CSV
    import csv
    long_cols = ["line", "arm", "arm_desc", "cond", "model_signature", "network_name",
                 "architecture", "experiment", "grid_rmse", "ermse_latent"]
    with (out / "grmse_long.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=long_cols)
        w.writeheader()
        w.writerows(long_rows)
    print(f"wrote {len(long_rows)} rows -> {out/'grmse_long.csv'}")

    # per-line pivot: architecture x (arm__cond), grid_rmse pooled (mean) across batches/reps
    by_line: dict[str, list] = defaultdict(list)
    for r in long_rows:
        by_line[r["line"]].append(r)
    for line, rows in by_line.items():
        cells: dict[tuple, list[float]] = defaultdict(list)
        archs, cols = set(), set()
        for r in rows:
            if r["grid_rmse"] is None:
                continue
            col = f"{r['arm']}__{r['cond']}"
            cells[(r["architecture"], col)].append(float(r["grid_rmse"]))
            archs.add(r["architecture"]); cols.add(col)
        cols = sorted(cols); archs = sorted(archs)
        with (out / f"grmse_pivot_{line}.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["architecture", *cols])
            for a in archs:
                w.writerow([a, *[
                    (f"{sum(v)/len(v):.5f}" if (v := cells.get((a, c))) else "")
                    for c in cols
                ]])
        print(f"wrote pivot ({len(archs)} arch x {len(cols)} models) -> {out/f'grmse_pivot_{line}.csv'}")


if __name__ == "__main__":
    main()
