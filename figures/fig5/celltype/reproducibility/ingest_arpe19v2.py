#!/usr/bin/env python3
"""Surgically ingest the 2026-06-04_ARPE19v2 experiment into the DB at
$BIOCOMP_SQLITE_DB_PATH (point this at a COPY of the shared DB to stay reversible).

Why a script and not plain `biocomp-updatedb`: a full crawl re-reads every experiment's
parquets. We only need v2, so we crawl the real Experiments dir (base_dir = real root, so the
stored datafile path stays `Experiments/2026-06-04_ARPE19v2/...` and resolves normally) while
ignoring every other experiment. `delete_existing` is False on the updater and inserts are
INSERT OR REPLACE on natural keys, so this is purely additive — other experiments untouched.

The macOS spawn'd ProcessPool worker crashes natively here; the worker fns are top-level and
serializable, so we swap in a ThreadPoolExecutor.

  cp "$BIOCOMP_ROOT/biocomp_newnet.sqlite" paper-jobs/out/celltype_repro/biocomp_celltype.sqlite
  BIOCOMP_SQLITE_DB_PATH=$PWD/paper-jobs/out/celltype_repro/biocomp_celltype.sqlite \
  BIOCOMP_SQLITE_DB_BACKUP_DIR=$PWD/paper-jobs/out/celltype_repro/db_backups_scratch/ \
    python paper-jobs/figures/fig5/celltype/reproducibility/ingest_arpe19v2.py
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import biocomptools.update_biocompdb as U
from biocomptools.toollib.config import config
from biocomptools.update_biocompdb import BiocompDBUpdater

U.ProcessPoolExecutor = ThreadPoolExecutor

KEEP = "2026-06-04_ARPE19v2"
xpdir = Path(config.paths.root) / "Experiments"
names = {d.name for d in xpdir.iterdir() if d.is_dir()}
assert KEEP in names, f"{KEEP} not found under {xpdir}"
ignore = sorted(names - {KEEP})
print(f"DB     = {config.db.sqlite.path}")
print(f"keeping {KEEP}, ignoring {len(ignore)} other experiments")
BiocompDBUpdater(
    no_models=True, no_figures=True, ignore_dirs=ignore, verbose=False, nworkers=4
).run()
print("INGEST_DONE")
