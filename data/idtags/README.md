# data/idtags — short data-ID tags (figure ↔ experiment cross-reference)

**This is the lookup table that connects a plotted circuit back to the experiment it came from.**

Every measured `(network, datafile)` pair gets a short deterministic tag
`<cat><nodes><inputs>-<circuit>/<readout>[.<repeat>]`. Figures draw it as a chip under the network
diagram's title; this CSV maps it back to recipe / experiment / datafile. It also **anonymizes**
the experiment: no date-stamped name appears in the tag, and the real names live only in this
master CSV's `xp_name` / `datafile_path` columns.

| file | what |
|---|---|
| `idtags_lookup.csv` | **master** table, one row per pair: `tag, circuit, readout, category, n_nodes, n_inputs, replicate, recipe_short_name, xp_name, network_name, datafile_path, cell_type, recipe_fingerprint` |
| `idtags_registry.json` | the append-only assignment SSOT. Pass it back as `--registry` and existing tags **never move** as the DB grows |

The **public export** is `idtags_lookup.csv` minus the `xp_name` **and `datafile_path`** columns.

> ⚠️ **Dropping `xp_name` alone does not anonymize.** `datafile_path` contains the date-stamped
> experiment name in **1314 of 1314 rows**, so both columns have to go. Anything published
> must drop or rewrite the paths too, or accept that the experiment dates are public. The
> reader-facing archive (`SI/archive/`) takes the first route: it addresses files by tag segments
> and never uses a source path. Checked 2026-09-15.

## The tag

    S12-K7Q/NG     single-ERN circuit, 1 node, 2 inputs, read out on mNeonGreen
    C23-9PP/YF.2   cascade, 2 nodes, 3 inputs, eYFP readout, SECOND repeat
    C23-9PP/BF     the same circuit read out on eBFP2 -- a different quantity, NOT a repeat

It **leads with what the circuit is**, so it sorts into meaningful groups and a reader can
classify a circuit off a printed figure without any lookup.

| segment | what | source |
|---|---|---|
| `<cat>` | the TOPOLOGY CLASS it was trained under: `N` no sequestron · `S` single ERN · `M` multi-node one layer · `C` cascade · `B` bandpass TRBL · `R` bandpass TLBR | `network_classes.generated.csv` (from the training selectors) |
| `<n><m>` | ERN node count, then input count | `network_info.ern_names` / `nb_inputs` |
| `<Yyy>` | 3 base32 chars, the CIRCUIT, unique within its prefix bucket | `structkey.recipe_fingerprint` (marker-blind) |
| `/<RO>` | the readout: `NG` mNeonGreen · `YF` eYFP · `BF` eBFP2 · `MR` mMaroon1 · `KO` mKO2 · `TB` tagBFP | `network_info.dependent_outputs` |
| `.<r>` | 1-based repeat of this circuit AND readout. Omitted for the first | registry, in first-assignment order |

Crockford base32 (`0-9A-Z` minus `I L O U`) for the circuit code, so it is unambiguous to read
off a printed figure.

**Why the readout is part of the identity.** One circuit is often recorded several times over
with a different protein as the dependent output (the `markers`, i.e. which proteins are inputs,
differ). Those measure *different quantities*, so folding them into the repeat counter would make
`.2` mean "another readout" as often as "another repeat". With the readout in the tag, `.r` means
a genuine repeat and nothing else — verified: no two records sharing a `<circuit>/<readout>` stem
come from the same datafile.

**Uniqueness** is guaranteed by the **registry** (deterministic linear probe on collision), not by
hash width: 3 base32 chars is far too narrow for a bare truncated hash at DB scale. Repeat indices
are pinned the same way, so a later-arriving measurement appends rather than renumbering anything
already published. Because the circuit code is the marker-blind structural fingerprint, every
readout, replicate and cell line of one circuit shares `<cat><n><m>-<Yyy>`; a structural change (a
ratio edit, the 2026 parts rename) is a new circuit and correctly gets a new code.

**Only what we used is tagged.** The class map defines the tag universe, so the 765 DB measurements
outside the training set — inverse-design outputs, cross-line copies made after the training sets
were fixed, promoter variants — get no tag at all, rather than a vaguer one. All 522 SI rows are
inside it, so nothing the paper prints loses its ID.

**The category letter maps 1:1 onto the SI table**: `Lbl`→`B`, `Lbr`→`R`, `Lc`→`C`, `M`→`M`, and
`NS`→`N`/`S`. Because the classification comes from the training selectors rather than from the
compiled network, both bandpass orientations are distinguished, which `architecture: bandpass`
alone cannot do.

**Bucket sizes** (2026-09-15, 476 circuits): `S12` 275 · `C23` 54 · `N01` 33 · `B33` 32 · `S13` 30 ·
`M23` 16 · `R33` 12 · `N03` 9 · `M33` 7 · `M22` 5 · `N02` 3. The prefix earns its place by telling the reader
what the circuit is, not by shortening the hash: `S12` alone holds half the circuits, and 3 chars
run at under 1% load in the worst bucket.

## Regenerate

Two steps: the class map first (it defines the categories AND which measurements get tagged), then
the tags.

```bash
export BIOCOMP_SQLITE_DB_PATH="$BIOCOMP_ROOT/biocomp_newnet.sqlite"   # NOT biocompdb.sqlite (empty)
python paper-jobs/data/idtags/gen_classes.py          # resolves the 6 training selectors (~40 s)
python -m biocomptools.toollib.idtags_db \
  --classes  paper-jobs/data/idtags/network_classes.generated.csv \
  --out-csv  paper-jobs/data/idtags/idtags_lookup.csv \
  --registry paper-jobs/data/idtags/idtags_registry.json
```

`gen_classes.py` asserts the six classes are a clean partition of the full training condition, so a
selector edit that breaks it fails there rather than quietly producing odd tags.

Takes ~3 s. No network build and no model needed (the recipe code is a content fingerprint). Always
pass the existing `--registry`: it is loaded as `base` so already-published tags are pinned.

**Rerun it whenever the DB grows** (after `biocomp-updatedb`), and **before** an SI re-render.

## State (checked 2026-09-15)

`idtags_lookup.csv` covers **549 measurements / 476 circuits** — exactly the full training
condition (`SMLcLblLbrN`), which the six topology classes partition cleanly (549 pairs, no overlap).
The DB holds 1314 taggable pairs; the other 765 are deliberately untagged.

**The scheme changed on 2026-09-15** from the experiment-led `Xx-Yyy-Zz` to the category-led form
above, because leading with the experiment put an implementation detail first and sorted the
printed index by batch rather than by anything a reader cares about. In the same change the tag
universe was narrowed to the training set, which is what makes the category a real classification
rather than a guess. Every tag was reissued and the registry re-seeded; nothing had been published,
so nothing broke. Tags issued under the new scheme are pinned as before.

## Where it is consumed

`plot/templates/dataset_row.yaml` → `!set_default id_tags_csv` (defaults to this file) →
`id_tag_for(plot_data, id_tags_csv)` (a `biocomptools/jeanplot_panels/pipelines.py` helper, memoized
per file mtime, exported to YAML via `common/pipelines.yaml`) → `NetworkDiagramPanel.tag_id`.
A missing file or an unmatched pair silently omits the tag; set `++id_tags_csv=` to disable.

At render time nothing is recomputed: it is a straight CSV lookup keyed by
`(network_name, datafile_path)`.

## See also

- `biocomp-doc/structure/biocomptools/idtags.md` — the scheme, the registry, the CLI, in full.
- `biocomp-tools/biocomptools/toollib/{idtags,structkey,idtags_db}.py` — implementation
  (scheme / fingerprint / DB adapter). Tests: `tests/test_idtags.py` (12), `test_idtags_db.py` (6),
  `test_structkey.py`.
- `SI/README.md` — the main consumer. As of 2026-09-15 **all 522 SI table rows across 76 pages
  carry a tag** (verified against this CSV); the earlier "only `Lbr_p01`" note is stale.
- `SI/archive/README.md` — the reader-facing archive built on these tags.
