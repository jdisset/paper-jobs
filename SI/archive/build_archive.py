# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jean Disset
"""Build the reader-facing SI data archive: tag-addressed and anonymised.

Every circuit drawn in the SI carries a short data-ID tag (`<Cnm>-<Yyy>/<RO>[.<r>]`, see
`paper-jobs/data/idtags/README.md`). This turns that tag into an ADDRESS: the archive is laid
out so a reader holding a tag can find its measurement and its recipe with no lookup table,
and so no date-stamped experiment name appears anywhere.

    data/<tag>.parquet               the calibrated measurement -- the tag IS the path, because
                                     its `/` already separates circuit from readout:
                                     `B33-0E1/NG.2`  ->  `data/B33-0E1/NG.2.parquet`
    recipes/<circuit>.recipe.<ext>   the circuit, named by the tag's stem (`B33-0E1`)
    locations.csv                    tag -> where it is printed, + circuit + readout + paths
    README.md                        written for whoever opens the archive

Every measurement of one circuit lands in one directory, one file per readout and repeat.
The circuit stem is globally unique, so one recipe file serves them all. Where several source
files share a structure (different experiments, identical parts) the lexicographically first
is copied and the rest are reported as `--verbose` duplicates.

    export BIOCOMP_SQLITE_DB_PATH="$BIOCOMP_ROOT/biocomp_newnet.sqlite"
    python paper-jobs/SI/archive/build_archive.py --dry-run     # sizes + leak scan, copies nothing
    python paper-jobs/SI/archive/build_archive.py               # build into ./out
"""

import argparse
import csv
import os
import re
import shutil
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
PAPER_JOBS = HERE.parent.parent
IDTAGS_CSV = PAPER_JOBS / "data" / "idtags" / "idtags_lookup.csv"
PAGES_DIR = PAPER_JOBS / "SI" / "topology_tables" / "pages"
# Any date-stamped experiment name looks like this; the archive must contain none of them.
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Entry:
    tag: str
    location: str  # "NS:56,1" = family NS, page 56, row 1
    circuit: str  # the tag stem; every readout and repeat of one circuit shares it
    readout: str  # which protein(s) this record measures
    replicate: int  # 1-based repeat of this circuit AND readout -- a true repeat
    name: str  # human-readable circuit name
    data_src: Path
    recipe_src: Path
    data_rel: str
    recipe_rel: str


def load_locations() -> dict[tuple[str, str], list[str]]:
    """(network_name, datafile_path) -> ["NS:56,1", ...] in page/row order."""
    loc: dict[tuple[str, str], list[str]] = defaultdict(list)
    for page in sorted(PAGES_DIR.glob("*.yaml")):
        family, _, number = page.stem.partition("_p")
        for row, item in enumerate(yaml.safe_load(page.read_text()) or [], start=1):
            loc[(item["network_name"], item["datafile_path"])].append(
                f"{family}:{int(number)},{row}"
            )
    return loc


def recipe_files(db_path: Path) -> dict[str, str]:
    """network_name -> recipe source file, via the DB's network->recipe->file chain."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    net = dict(con.execute("select name, recipe_name from network"))
    rec = dict(con.execute("select name, file from recipe"))
    con.close()
    return {n: rec[r] for n, r in net.items() if r in rec and rec[r]}


def collect(root: Path, db_path: Path, verbose: bool) -> list[Entry]:
    locations = load_locations()
    recipes = recipe_files(db_path)
    by_code: dict[str, list[str]] = defaultdict(list)
    entries: list[Entry] = []

    for row in csv.DictReader(IDTAGS_CSV.open()):
        key = (row["network_name"], row["datafile_path"])
        if key not in locations:
            continue  # measured, but not printed in the SI
        src = recipes.get(row["network_name"])
        assert src, f"{row['tag']}: no recipe file for network {row['network_name']}"
        by_code[row["circuit"]].append(src)

    # One representative recipe file per structure code, chosen deterministically.
    chosen = {code: sorted(set(paths))[0] for code, paths in by_code.items()}
    if verbose:
        for code, paths in sorted(by_code.items()):
            if len(set(paths)) > 1:
                print(
                    f"  note: recipe {code} has {len(set(paths))} source files, using {chosen[code]}"
                )

    for row in csv.DictReader(IDTAGS_CSV.open()):
        key = (row["network_name"], row["datafile_path"])
        if key not in locations:
            continue
        tag, circuit = row["tag"], row["circuit"]
        recipe_src = root / chosen[circuit]
        data_src = root / row["datafile_path"]
        assert data_src.exists(), f"{tag}: missing measurement {data_src}"
        assert recipe_src.exists(), f"{tag}: missing recipe {recipe_src}"
        # `.recipe.yaml` / `.recipe.json5` -> keep the real suffix, drop the source stem.
        ext = (
            "".join(recipe_src.suffixes[-2:]) if len(recipe_src.suffixes) > 1 else recipe_src.suffix
        )
        entries.append(
            Entry(
                tag=tag,
                location=";".join(locations[key]),
                circuit=circuit,
                readout=row["readout"],
                replicate=int(row["replicate"]),
                name=row["recipe_short_name"],
                data_src=data_src,
                recipe_src=recipe_src,
                data_rel=f"data/{tag}.parquet",  # the tag's own `/` makes the directory
                recipe_rel=f"recipes/{circuit}{ext}",
            )
        )
    entries.sort(key=lambda e: e.tag)
    return entries


def leak_scan(entries: list[Entry]) -> list[str]:
    """Anything in the archive that would still carry a date-stamped experiment name."""
    bad = [e.tag for e in entries if DATE_RE.search(e.data_rel) or DATE_RE.search(e.recipe_rel)]
    for src in sorted({e.recipe_src for e in entries}):
        hits = sorted(set(DATE_RE.findall(src.read_text(errors="replace"))))
        if hits:
            bad.append(f"{src.name} content: {', '.join(hits[:3])}")
    return bad


def write_readme(out: Path, entries: list[Entry], nbytes: int) -> None:
    n_recipes = len({e.recipe_rel for e in entries})
    (out / "README.md").write_text(f"""# Supplementary data archive

{len(entries)} measurements, {n_recipes} circuits, {nbytes / 1e9:.2f} GB.

Every circuit shown in the Supplementary Information carries a short tag of the form
`Xx-Yyy-Zz`, printed under the network name. The tag is the address of its data here.

    Xx   the experiment/batch      Yyy   the circuit      Zz   the individual measurement

A tag reads `<category><nodes><inputs>-<circuit>/<readout>[.repeat]`:

    S12-K7Q/NG     single-ERN circuit, 1 node, 2 inputs, read out on mNeonGreen
    C23-9PP/YF.2   cascade, 2 nodes, 3 inputs, eYFP readout, second repeat

    category   N no sequestron · S single ERN · M multi-node one layer · C cascade
               B bandpass TRBL · R bandpass TLBR
    readout    NG mNeonGreen · YF eYFP · BF eBFP2 · MR mMaroon1 · KO mKO2 · TB tagBFP

The tag IS the path, because its `/` already separates circuit from readout:

| what | where |
|---|---|
| the measurement | `data/<tag>.parquet`, e.g. `data/B33-0E1/NG.2.parquet` |
| the circuit it came from | `recipes/<circuit>.recipe.yaml`, e.g. `recipes/B33-0E1.recipe.yaml` |
| where it is printed | `locations.csv`, e.g. `NS:56,1` = table NS, page 56, row 1 |

Everything measured from one circuit sits in one directory, one file per readout and repeat.
Tags differing only in `.repeat` are genuine repeats of the same quantity; tags differing in
the readout measure different proteins from the same circuit, so they are not repeats.

`locations.csv` columns: `tag, location, circuit, readout, replicate, name, data_file, recipe_file`.

Measurements are calibrated single-cell flow cytometry in parquet: one row per cell, one
column per measured protein, in absolute units. Recipes are the circuit definitions the
models were compiled from.
""")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--out", type=Path, default=HERE / "out")
    ap.add_argument("--root", type=Path, default=os.environ.get("BIOCOMP_ROOT"))
    ap.add_argument("--db", type=Path, default=os.environ.get("BIOCOMP_SQLITE_DB_PATH"))
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="write locations.csv + README only (skip the GB of parquet copies)",
    )
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    assert args.root, "set BIOCOMP_ROOT or pass --root"
    assert args.db, "set BIOCOMP_SQLITE_DB_PATH or pass --db"

    entries = collect(Path(args.root), Path(args.db), args.verbose)
    nbytes = sum(e.data_src.stat().st_size for e in entries)
    n_recipes = len({e.recipe_rel for e in entries})
    print(f"{len(entries)} measurements, {n_recipes} circuits, {nbytes / 1e9:.2f} GB")

    leaks = leak_scan(entries)
    print(f"leak scan: {'CLEAN' if not leaks else str(len(leaks)) + ' date-stamped names remain'}")
    for item in leaks[:10]:
        print(f"    {item}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not args.dry_run:
        (out / "recipes").mkdir(parents=True, exist_ok=True)
        for e in entries:
            dst = out / e.data_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(e.data_src, dst)
            shutil.copy2(e.recipe_src, out / e.recipe_rel)

    with (out / "locations.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "tag",
                "location",
                "circuit",
                "readout",
                "replicate",
                "name",
                "data_file",
                "recipe_file",
            ]
        )
        for e in entries:
            w.writerow(
                [
                    e.tag,
                    e.location,
                    e.circuit,
                    e.readout,
                    e.replicate,
                    e.name,
                    e.data_rel,
                    e.recipe_rel,
                ]
            )

    write_readme(out, entries, nbytes)
    print(f"wrote {out}" + (" (locations.csv + README only)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
