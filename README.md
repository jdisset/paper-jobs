# paper-jobs

Figure and Supplementary Information sources for **Generative Neuromorphic
Programming of Mammalian Cells** (Disset et al., 2026).

The [standalone statistical demo](https://github.com/jdisset/neuromorphic-analysis/tree/077783c5c57781b092c9ce3baaa8c411260b382c)
reproduces the three cross-cell prediction error medians from 64 error observations.
The underlying [comparison table](figures/fig5/celltype/reproducibility/out/repro_comparisons.csv)
and [summary](figures/fig5/celltype/reproducibility/out/repro_ladder_summary.csv)
are included here. The [supplementary index](SI/archive/out/locations.csv) maps
522 measurement identifiers to 470 circuit IDs across 131 table pages. It is an
index only. The associated measurement archive is not included here.

Some generated files contain paths from the original analysis computer.
The full working directory depends on local data and is not a standalone distribution.

This is a data + configuration repo, not a Python package. It depends
on locally-installed companion projects:

- `biocomp` — core ML framework (JAX-based BMNs)
- `biocomptools` — training / plotting / design CLIs
- `jeanplot` — figure-composition runtime
- `dracon` — YAML composition engine

## Layout

```
paper-jobs/
├── figures/            ← per-figure entry points (start here for any panel)
│   ├── fig1/             building blocks (ERN non-linearity)
│   ├── fig3/             uORF tuning matrix (single-node)
│   ├── fig4/             compositional circuits (dual/triple/cascade/bandpass)
│   ├── fig5/             modules + generalization (incl. analysis/)
│   └── fig6/             generative design (MIT letters)
├── plot/               ← reusable plot library
│   ├── jobs/             runnable entry points (dataset, dataset_prediction, ...)
│   ├── templates/        !fn / composer templates (rows, mvp, pred-vs-gt)
│   ├── fragments/        CLI-layerable preset bundles (paper_ns, paper_nsml, ...)
│   ├── broodmon/         parallel batch launchers
│   ├── validation/       validation-specific plots
│   └── profile/          profiling configs
├── common/             ← paper-wide vocab + skeleton + theme (see common/README.md)
├── data/               ← NetworkSet selectors (DB-backed dataset YAMLs)
│   └── idtags/           figure <-> experiment cross-reference (the data-ID tag table)
├── models/             ← trained model pickles (~11 MB total in-repo)
├── train/              ← training entry points (generalization sweep, etc.)
├── design/             ← scaffolds, targets, design configs, selected-run archives
├── evaluate/           ← non-figure-mapped studies (scaling, diagnostics)
├── special_study/      ← cross-cutting studies not mapped to one figure (gitignored)
│   └── promoters/        promoter × cell line — see its README for the report
├── SI/                 ← supplementary runs — see SI/README.md
│   ├── topology_tables/  THE big SI table: every training recipe, 7 rows/page (76 pages)
│   └── uorf_matrices/    single-node uORF 9x9 matrices per ERN (12 figures)
├── archive/            ← static-HTML companion-site builder
└── out/                ← default output dir (gitignored)
```

Each study / figure dir carries its own `README.md` with the entry points and, where the dir
is an analysis rather than a panel, its result. `special_study/promoters/README.md` is the
worked example: question, data, outputs, numbers, caveats.

**Tracing a figure back to its data.** Table rows carry a short data-ID tag
(`<cat><nodes><inputs>-<circuit>/<readout>[.<repeat>]`, e.g. `S12-K7Q/NG`) centred under the
Network diagram's title. It resolves back to the recipe / experiment / datafile through
`data/idtags/idtags_lookup.csv`, and it anonymizes the experiment: no date-stamped name appears
in the tag. See `data/idtags/README.md`, and `SI/archive/README.md` for the reader-facing
archive the tag addresses.

## Reproducing a figure

```bash
# Fig 4 dual-region prediction (panel c)
jeanplot +figures/fig4/dualRegion.yaml

# Same dataset, experimental data only (panel d) — no model needed.
# fig4 entries lock mode=full, so select the ground-truth panel directly:
jeanplot +figures/fig4/dualRegion.yaml ++panels='[ground_truth]'

# Fig 6 design + validation (one parametric job per stage; pick the letter)
biocomp-design +figures/fig6/design_mit.yaml ++letter=i
jeanplot       +figures/fig6/validate_i.yaml          # jeanplot, NOT biocomp-plot

# Fig 5 benchmark sweep
broodmon       +figures/fig5/benchmark.yaml
```

Each `figures/figN/README.md` lists every entry point and its
manuscript subpanel role.

## Prerequisites

1. `biocomp`, `biocomptools`, `dracon`, `jeanplot` installed (`uv pip install -e ...`).
2. The project-wide SQLite database (`$BIOCOMP_SQLITE_DB_PATH`)
   populated with experiments referenced by `data/basic_sets/*.yaml`.
3. Environment:
   ```bash
   export BIOCOMP_ROOT=/path/to/scratch/output/dir
   export BIOCOMP_SQLITE_DB_PATH=$BIOCOMP_ROOT/biocompdb.sqlite
   ```
   Plot jobs default-write under `$BIOCOMP_ROOT/Plots/...`; override
   with `++output_dir=...`. Figure jobs (via `common/skeleton.yaml`)
   default to `${figure_dir}/out`.

## Composing your own plot

Pull in `common/skeleton.yaml` and use the paper-domain panel aliases:

```yaml
<<(<): !include file:$DIR/../../common/skeleton.yaml
!define figure_dir: ${DIR}
!set_default output_stem: my_panel

!define D: !paper_predict      # or !paper_data for ground truth only
  xp_name:    <experiment_regex>
  rcp_name:   <recipe_regex>
  model_path: ${model_path}
  mode:       ${mode}          # prediction | data

figure: !PaperFigure
  children:
    - !PaperSurface2D
      D: ${D}
      vlims: ${vlims}
```

See `common/README.md` for the vocabulary (`!PaperFigure`, `!PaperCircuit`,
`!PaperSurface2D`, `!PaperCube3D`, `!paper_predict`, `!paper_data`, ...).
For more elaborate compositions, layer in a composer from `plot/templates/`
or an entry point from `plot/jobs/` — see `plot/README.md`.

## Training from scratch

The 63 generalization models in `models/generalization/` come from the
sweep in `train/generalization/`:

```bash
broodmon +train/generalization/run.yaml
biocomp-train +train/generalization/start.yaml \
  ++training_set_file=train/generalization/conditions/SMLcLblLbrN.yaml \
  ++seed=1
```

See `train/generalization/README.md` for layout and outputs.

## Provenance

`biocomp-jobs/` (root CLAUDE.md) is the obsolete legacy job repo;
everything we still use has been migrated here. Rough provenance:

| Source | paper-jobs destination |
|--------|------------------------|
| `$BIOCOMP_ROOT/Training/raw/generalization_v3b_classweight/.../<DATE>-<COND>-000/training/*.bestmodel.pickle` | `models/generalization/<COND>.bestmodel.pickle` |
| `$BIOCOMP_ROOT/Models/designers/tubatre-duodendrill-towellect/tubatre-duodendrill-towellect.pickle` | `models/designer.pickle` |
| `biocomp-jobs/design/{tbase,start,mit_{i,t,m}_manual}.yaml` | `figures/fig6/{tbase,start,design_mit_{i,t,m}}.yaml` |
| `biocomp-jobs/design/architectures/...` | `design/architectures/` |
| `biocomp-jobs/plot/**` | `plot/{jobs,templates,fragments,...}/**` |
| `biocomp-jobs/train/generalization/...` | `train/generalization/` |
| `biocomp-jobs/train/all_architectures/{basic,composite,validation}_sets/**` | `data/{basic,composite,validation}_sets/**` |
