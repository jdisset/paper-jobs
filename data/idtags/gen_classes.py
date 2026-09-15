# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jean Disset
"""Resolve the six training topology classes into the class map the tag generator consumes.

The tag's category letter IS the topology class a circuit was trained under, and the map also
DEFINES THE TAG UNIVERSE: only measurements we actually used get an ID. Everything else in the
DB (inverse-design outputs, cross-line copies made after the training sets were fixed, promoter
variants) is deliberately untagged rather than given a vaguer label.

    train/generalization/topology_classes/*.yaml   the SSOT classification
      -> network_classes.generated.csv             network, datafile, class
      -> idtags_db --classes ...                   tags

Verified 2026-09-15: the six classes are a clean PARTITION of the full training condition
(`SMLcLblLbrN`) -- 549 pairs, no overlap, union exactly equal. `--check` re-asserts that, so a
selector edit that breaks the partition fails here rather than silently producing odd tags.

    export BIOCOMP_SQLITE_DB_PATH="$BIOCOMP_ROOT/biocomp_newnet.sqlite"
    python paper-jobs/data/idtags/gen_classes.py
"""

import argparse
import csv
import inspect
import os
from pathlib import Path

import dracon
from sqlmodel import Session

from biocomptools.toollib import models as md
from biocomptools.toollib import networkselector as ns
from biocomptools.toollib.common import make_context_from_types

HERE = Path(__file__).resolve().parent
TOPOLOGY_CLASSES = HERE.parent.parent / "train" / "generalization" / "topology_classes"
FULL_CONDITION = HERE.parent.parent / "train" / "generalization" / "conditions" / "SMLcLblLbrN.yaml"

# category letter -> the topology-class selector that defines it. 1:1 with the training atoms
# (S, M, Lc, Lbl, Lbr, N), so the letter says which class the model was trained on.
CLASS_SELECTORS = {
    "N": "no_sequestron",  # atom N — no sequestron
    "S": "single_ern",  # atom S — single ERN
    "M": "multi_ern_1layer",  # atom M — multi-node, one layer
    "C": "fine_cascade",  # atom Lc — cascade
    "B": "fine_bandpass_TRBL",  # atom Lbl — bandpass, TRBL orientation
    "R": "fine_bandpass_TLBR",  # atom Lbr — bandpass, TLBR orientation
}


def _loader() -> dracon.DraconLoader:
    types = [v for _, v in inspect.getmembers(ns, inspect.isclass) if v.__module__ == ns.__name__]
    return dracon.DraconLoader(enable_interpolation=True, context=make_context_from_types(types))


def resolve(loader: dracon.DraconLoader, session: Session, path: Path) -> set[tuple[str, str]]:
    ds = loader.load(str(path))
    ds.run_selectors(session)
    return {(p.network_name, p.datafile_path) for p in ds.content}


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--db", default=os.environ.get("BIOCOMP_SQLITE_DB_PATH"))
    ap.add_argument("--out", type=Path, default=HERE / "network_classes.generated.csv")
    ap.add_argument("--check", action="store_true", help="also assert the partition, then exit")
    args = ap.parse_args()
    assert args.db, "set BIOCOMP_SQLITE_DB_PATH or pass --db"

    loader = _loader()
    eng = md.get_biocompdb_sqlite_engine(args.db)
    with Session(eng) as s:
        classes = {
            k: resolve(loader, s, TOPOLOGY_CLASSES / f"{v}.yaml")
            for k, v in CLASS_SELECTORS.items()
        }
        full = resolve(loader, s, FULL_CONDITION)

    for a, sa in classes.items():
        for b, sb in classes.items():
            if a < b:
                assert not (sa & sb), f"classes {a} and {b} overlap on {len(sa & sb)} pairs"
    union = set().union(*classes.values())
    assert union == full, (
        f"the classes do not partition the full training condition: "
        f"{len(union - full)} only in classes, {len(full - union)} only in full"
    )

    for k, v in classes.items():
        print(f"  {k}  {CLASS_SELECTORS[k]:22s} {len(v):4d} pairs")
    print(f"total {len(union)} pairs — clean partition of the full training condition")
    if args.check:
        return

    with args.out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["network_name", "datafile_path", "class"])
        for k, pairs in classes.items():
            for net, data in sorted(pairs):
                w.writerow([net, data, k])
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
