#!/usr/bin/env python3
"""Resolve the HEK training corpus (hek_full / SMLcLblLbrN) against the live DB and dump the
exact experiments + (display_name -> experiment) the released model trained on. This confirms,
without doubt, which batch of each architecture-matched pair is in-corpus vs held-out."""

import sys
from collections import defaultdict
import dracon
from sqlmodel import Session, select
from biocomptools.toollib.common import config, make_context_from_types
from biocomptools.plot import DEFAULT_TYPES
import biocomptools.toollib.models as md

target = sys.argv[1] if len(sys.argv) > 1 else "paper-jobs/data/cell_types/hek_full.yaml"
ctx = make_context_from_types(DEFAULT_TYPES)
ns = dracon.load(target, context=ctx)
engine = md.get_biocompdb_sqlite_engine(config.db.sqlite.path)

all_exp_names = None


def exp_of(df_path, network_name):
    # datafile path encodes the experiment dir; match against the DB's known experiment names
    s = str(df_path)
    for e in all_exp_names:
        if e in s:
            return e
    return None


with Session(engine) as s:
    ns.run_selectors(s)
    all_exp_names = sorted(s.exec(select(md.Experiment.name)).all(), key=len, reverse=True)
    pairs = list(ns.content)
    print(f"resolved {len(pairs)} network-data pairs from {target}\n")
    print("== sample (network_name | datafile_path) ==")
    for ndp in pairs[:4]:
        print(f"  {ndp.network_name}  |  {ndp.datafile_path}")
    print()
    exps = defaultdict(int)
    for ndp in pairs:
        exps[exp_of(ndp.datafile_path, ndp.network_name)] += 1

print("== experiments in the training corpus (experiment -> n recipes) ==")
for xp, n in sorted(exps.items()):
    print(f"  {str(xp):44s} {n}")

# check candidate held-out batches
print("\n== candidate held-out-batch check ==")
candidates = {
    "NoiseFloor": ("2023-10-16_ConstraintsV2_1_NoiseFloor", "2025-04-03_NoiseFloorV2-2c"),
    "uORF": ("2024-12-11_uORFs", "2024-12-01_uORFs"),
    "GRANT": ("2026-03-28_grant2_m", "2026-02-17_GRANT"),
}
corpus_exps = set(exps)
for tag, (heldout, twin) in candidates.items():
    print(
        f"  [{tag}] heldout={heldout!r} in_corpus={heldout in corpus_exps} | "
        f"twin={twin!r} in_corpus={twin in corpus_exps}"
    )
