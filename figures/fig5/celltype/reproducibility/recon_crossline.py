#!/usr/bin/env python3
"""Recon for the cross-cell-line table job: enumerate every resolved network in
repro/all.yaml and dump (cell line, architecture, experiment, recipe_name, calibration,
dim, input protein order, n cells). Two questions:
  1. exact (xp, recipe_name, calibration) per circuit per line -> build the cross-line
     replicate-groups metadata file from this (SSOT, no hand-typed recipe names).
  2. is the input protein ORDER identical across lines for the same architecture? -> decides
     whether rep_grmse_for needs protein-alignment before gridding.

  BIOCOMP_SQLITE_DB_PATH=.../biocomp_celltype.sqlite python recon_crossline.py
"""

import json
import os
from collections import defaultdict
from pathlib import Path

PJ = Path(__file__).resolve().parents[4]
os.environ.setdefault(
    "BIOCOMP_SQLITE_DB_PATH", str(PJ / "out/celltype_repro/biocomp_celltype.sqlite")
)

from biocomptools.jeanplot_panels.pipelines import load_paper_dataset  # noqa: E402

D = load_paper_dataset(str(PJ / "data/cell_types/repro/all.yaml"))
print(f"{len(D)} resolved networks\n")

rows = []
for d in D:
    m = d.metadata or {}
    net = m.get("built_network")
    proteins = tuple(net.get_inverted_input_proteins()) if net is not None else ()
    cell = (getattr(net, "metadata", {}) or {}).get("cell_type", "HEK293FT")
    rows.append(
        dict(
            cell=cell,
            exp=m.get("experiment_name"),
            recipe=m.get("recipe_name"),
            display=m.get("recipe_display_name") or m.get("file_stem"),
            stem=m.get("file_stem"),
            cal=m.get("calibration_name"),
            dim=int(d.x.shape[1]),
            proteins=proteins,
            n=int(d.x.shape[0]),
        )
    )

# print all metadata keys once so we know what's available
print("metadata keys:", sorted((D[0].metadata or {}).keys()), "\n")

for r in sorted(rows, key=lambda r: (str(r["display"]), str(r["cell"]), str(r["stem"]))):
    print(
        f"{str(r['cell']):8s} {str(r['display']):16s} dim={r['dim']} n={r['n']:6d} "
        f"prot={list(r['proteins'])}  exp={r['exp']}  cal={r['cal']}"
    )

# protein-order consistency per architecture across lines
print(f"\n{'=' * 70}\nprotein-order consistency per architecture:")
by_arch = defaultdict(list)
for r in rows:
    # strip the v2 '-2' technical suffix so both v2 wells share an architecture key
    arch = str(r["display"])
    by_arch[arch].append(r)
for arch, rs in sorted(by_arch.items()):
    orders = {tuple(r["proteins"]) for r in rs}
    seteq = {frozenset(r["proteins"]) for r in rs}
    flag = "OK" if len(orders) == 1 else ("ORDER-DIFF" if len(seteq) == 1 else "SET-DIFF")
    lines = sorted({str(r["cell"]) for r in rs})
    print(f"  {arch:16s} {flag:10s} lines={lines} orders={[list(o) for o in orders]}")

# dump machine-readable for the groups-file generator
out = Path(__file__).parent / "out" / "crossline_recon.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(rows, indent=2, default=str))
print(f"\nwrote {out}")
print("RECON_DONE")
