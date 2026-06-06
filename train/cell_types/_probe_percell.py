#!/usr/bin/env python3
"""What per-cell columns exist across cell lines (FSC/SSC, transfection marker, fluo channels)?
Grounds the cross-line biology comparison. Loads one calibrated datafile per line."""
import os
import pandas as pd
from sqlmodel import Session, select
from biocomptools.toollib.common import config
import biocomptools.toollib.models as md

root = os.path.expanduser(config.paths.root)
engine = md.get_biocompdb_sqlite_engine(config.db.sqlite.path)

want = {
    "CHO":   "2026-05-25_CHO",
    "ARPE19":"2026-05-25_ARPE19",
    "iPSC":  "2026-04-19_iPS11",
    "HEK":   "2024-08-09_BPBRTL",
}

with Session(engine) as s:
    for line, xp in want.items():
        rec = s.exec(select(md.Recipe).where(md.Recipe.name.like(f"{xp}%"))).first()
        if not rec:
            print(f"{line}: no recipe for {xp}"); continue
        df_rows = s.exec(select(md.DataFile).where(md.DataFile.recipe_name == rec.name)).all()
        if not df_rows:
            print(f"{line}: no datafile for {rec.name}"); continue
        path = os.path.join(root, df_rows[0].file)
        if not os.path.exists(path):
            print(f"{line}: missing on disk {path}"); continue
        d = pd.read_parquet(path)
        print(f"\n== {line}  ({xp})  recipe={rec.display_name}  n_cells={len(d)} ==")
        print("  columns:", list(d.columns))
        for c in d.columns:
            if any(k in c.upper() for k in ("FSC", "SSC")):
                print(f"  {c:24s} median={d[c].median():.1f}  IQR=[{d[c].quantile(.25):.1f}, {d[c].quantile(.75):.1f}]")
