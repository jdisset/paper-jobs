# SI/archive — the reader-facing data archive

Turns the data-ID tag printed under every SI network schematic into an **address**. A reader
holding `B33-0E1/NG` finds its measurement and its recipe without consulting anything, and no
date-stamped experiment name appears in the archive.

```bash
export BIOCOMP_SQLITE_DB_PATH="$BIOCOMP_ROOT/biocomp_newnet.sqlite"
python SI/archive/build_archive.py --dry-run   # locations.csv + README + leak scan, no GB
python SI/archive/build_archive.py             # full build into SI/archive/out/
```

`out/` is gitignored, so a full build never lands in the repo. `--dry-run` writes the small
reader-facing table so it can be reviewed (and diffed) without copying 1.76 GB.

## Layout

```
out/
├── data/<circuit>/<readout>[.r].parquet   calibrated measurement, one file per tag
├── recipes/<circuit>.recipe.yaml          circuit definition, one file per structure
├── locations.csv                          the reader-facing cross-reference
└── README.md                              written for whoever opens the archive
```

**The tag IS the path.** `<cat><nodes><inputs>-<circuit>/<readout>[.repeat]` already contains a
`/` separating circuit from readout, so `data/` + tag + `.parquet` is the file:

    B33-0E1/NG.2   ->   data/B33-0E1/NG.2.parquet   +   recipes/B33-0E1.recipe.yaml

Everything measured from one circuit sits in one directory, one file per readout and repeat,
and the circuit stem is globally unique so a single recipe file serves them all.

## locations.csv

| column | what |
|---|---|
| `tag` | the ID printed under the network schematic |
| `location` | where it is printed: `NS:56,1` = table NS, page 56, row 1 (`;`-joined if it appears twice) |
| `circuit` | the tag stem — every readout and repeat of one circuit shares it |
| `readout` | which protein(s) this record measures (`NG` mNeonGreen, `YF` eYFP, …) |
| `replicate` | 1-based repeat of this circuit AND readout, so it means a genuine repeat |
| `name` | human-readable circuit name (`recipe_short_name`) |
| `data_file` | path inside the archive |
| `recipe_file` | path inside the archive |

## State (checked 2026-09-15)

522 measurements, 470 circuits, 1.76 GB. Every referenced file present on disk; leak scan clean.

- **The 1.76 GB counts 522 per-tag copies of 484 distinct source files.** 38 files back two
  tags each: one measurement read out on two different proteins, which the tag distinguishes in
  its `/<readout>` segment. Copying per tag is what makes the tag an address; the cost is ~5%.
  Hardlink or dedupe them if that matters for the deposit.
- **4 structure codes have more than one source recipe file** (identical structure recorded in
  two experiments). The lexicographically first is copied; `--verbose` lists them.
- Scope is *what the SI prints*. The full tag table covers 1104 files / 4.51 GB; widen
  `load_locations` to include every pair if a complete dataset release is wanted instead.

## Anonymisation

`idtags_lookup.csv` is described as anonymised once `xp_name` is dropped, but its
`datafile_path` column contains the real date-stamped experiment name in **1314 of 1314 rows**,
so dropping the column alone does not anonymise anything. This archive sidesteps that by
never using source paths: filenames are built from tag segments. `build_archive.py --dry-run`
re-checks it, scanning both the generated paths and the **contents** of every copied recipe
for a `YYYY-MM-DD` pattern, and prints `leak scan: CLEAN` or the offenders.

If you want to publish the real provenance too, export `tag, xp_name, datafile_path` from
`data/idtags/idtags_lookup.csv` as a separate crosswalk rather than reintroducing paths here.

## Depends on

- `data/idtags/idtags_lookup.csv` — the tag table. **Regenerate it after `biocomp-updatedb`
  and before a build**, otherwise new measurements have no tag and are silently skipped.
- `SI/topology_tables/pages/*.yaml` — the page plan, which defines `location`. Re-running
  `build_plan.py` renumbers pages, so rebuild this archive whenever the plan changes.
- the DB, for the `network → recipe → file` chain.
