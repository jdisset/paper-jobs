# `paper-jobs/plot/` — plotting jobs

Composable plotting via `biocomp-plot`. All entry points compose from
small reusable building blocks; YAML drives policy, Python only owns
mechanics (matplotlib bbox subdivision + the canonical primitives).

## Layout

```
plot/
├── README.md                       ← you are here
├── dataset_plot.yaml               ← data-only entry point
├── dataset_prediction.yaml         ← prediction entry point
├── measured_vs_predicted.yaml      ← MVP-only entry point
├── benchmark_summary.yaml          ← multi-network benchmark
├── recipe_prediction.yaml          ← single-recipe uniform-vs-experimental
├── fluo_densities.yaml             ← fluorescence density plot
├── innernodes.yaml                 ← inner-node activations
├── uorfmatrix.yaml                 ← uORF strength matrix
├── ern_diff_density.yaml           ← ERN-difference density plot
├── activation_reference.yaml       ← activation reference curves
├── scaffold_circuitplot.yaml       ← scaffold-level circuit visualisation
├── validation/                     ← validation entry points
├── figures/                        ← reusable Figure templates (see figures/README.md)
├── defaults/                       ← preset bundles (see defaults/README.md)
└── broodmon/                       ← parallel batch launchers
```

## Quickstart

```bash
# Data-only plot (one figure per network in the dataset)
biocomp-plot +paper-jobs/plot/dataset_plot.yaml \
  -d paper-jobs/data/basic_sets/1_Single_CasE_no_ratios.yaml \
  -o /tmp/data_2d

# Prediction plot (schematic | ground-truth | prediction | mvp)
biocomp-plot +paper-jobs/plot/dataset_prediction.yaml \
  -d paper-jobs/data/basic_sets/7_3_Corners_3D_no_uORFs.yaml \
  --model-path=paper-jobs/models/forward_nsm.bestmodel.pickle \
  -o /tmp/pred_3d

# Same but model resolved by DB slug:
... -m my-model
```

CLI flags are auto-discovered from the YAML's `!require` /
`!set_default` declarations and surface in `--help` with proper
kebab-case (`--dataset-file`) and short aliases (`-d`, `-o`, `-m`).
Use `++name=value` only for context vars without a declared flag.

## Smoke-test datasets

| File | Purpose |
|------|---------|
| `data/composite_sets/dim_sample_set.yaml` | One recipe per dimension (1D/2D/3D). Canonical set referenced in the original docs; relies on three specific experiments being in the local DB. |
| `data/composite_sets/dim_sample_local.yaml` | Same intent but uses selectors verified to resolve in the typical local DB (4 figures: 2× 1D + 1× 2D + 1× 3D). Use this when `dim_sample_set` returns "No data found". |

```bash
# Hits all three dim paths in one go (~2 min on GPU)
biocomp-plot +paper-jobs/plot/dataset_plot.yaml \
  -d paper-jobs/data/composite_sets/dim_sample_local.yaml \
  -o /tmp/dim_smoke
```

## Worked example: end-to-end 3D prediction

```bash
# 1. Inspect available flags. Add `++dataset_file=foo` to surface the
#    full row-template knob set (see CLI caveat below).
biocomp-plot +paper-jobs/plot/dataset_prediction.yaml --help

# 2. Run prediction on a 3D dataset, drop the global MVP figure,
#    layer the NSM-model preset, override the slice grid to 2x4.
biocomp-plot +paper-jobs/plot/dataset_prediction.yaml \
  +paper-jobs/plot/defaults/paper_nsm.yaml \
  -d paper-jobs/data/basic_sets/7_3_Corners_3D_no_uORFs.yaml \
  -m my-nsm-model \
  -o /tmp/pred_run \
  --show-mvp-global=false \
  ++slice_grid='[2, 4]' ++slice_zrange='[0.1, 0.55]'

# 3. Output:
#   /tmp/pred_run/<model_signature>/
#   ├── pdf/<dataset_name>/<network_name>.pdf   (per-network row)
#   └── svg/<dataset_name>/<network_name>.svg

# 4. Inspect embedded metadata (recipe, dataset, model, metrics):
pdfinfo /tmp/pred_run/*/pdf/*/<network>.pdf
# or, structured:
python -c "import pikepdf, json; \
  with pikepdf.open('/tmp/pred_run/.../foo.pdf') as p: \
    print(json.dumps(json.loads(p.docinfo['/Subject']), indent=2))"
```

## Three kinds of files

- **Entry points** (flat, top level): what you invoke with `biocomp-plot +...`.
  Each declares its `!require` / `!set_default` contract at the top
  with mapping-body form (`{ default, help, short }`) so flags
  surface in `--help`. Then a lazy `!define` for model / dataset /
  predictor, then `figures: !each ... !deferred <<: !include ...`.

- **Figure templates** (`figures/`): reusable `!Figure` building
  blocks. The canonical row template is
  `figures/autofig_dataset_row.yaml` — a single ROW figure
  `[schematic | N panels]` driven by a `panels: [...]` list.
  See `figures/README.md`.

- **Presets** (`defaults/`): small bundles of parameter overrides
  (sampling knobs for distributional models, etc.). Layer into any
  entry-point call with `+plot/defaults/<preset>.yaml`. See
  `defaults/README.md`.

## Output & embedded metadata

Figures are saved as PDF (with optional SVG copies via
`extra_output_paths`). `FigureSpec.metadata` is JSON-embedded in the
PDF `Subject` field; entry points populate it via `extra_metadata`:

| Entry point | Embedded fields |
|-------------|----------------|
| `dataset_plot.yaml` | `recipe_path`, `dataset_file` |
| `dataset_prediction.yaml` | above + `model_path`, `model_signature`, `metrics` |

Inspect via `pdfinfo file.pdf` (or `python -c "import pikepdf; ..."`
for structured access).

## CLI flag discovery: caveat

Discovery walks through `!deferred` subtrees and `!include`
references on the success path; on the cold static-fallback path
(when full compose can't run because a `!require` is unset), it
walks `!deferred` bodies and direct `!include`s but does NOT
currently follow `<<: !include` *merge-includes* across files.
Concretely: `paper-jobs/plot/dataset_plot.yaml --help` shows the
4 entry-yaml flags but not the row-template flags
(`--slice-grid`, `--stack-n-slices`, ...). Workarounds:

```bash
# Surface every flag including row-template knobs
biocomp-plot +plot/dataset_plot.yaml ++dataset_file=foo --help

# Or query the row template directly:
biocomp-plot +plot/figures/autofig_dataset_row.yaml --help
```

All flags are still settable via `++name=value` (no help text,
no kebab-case, but functional) regardless.

## Writing a new entry point

1. Comment header documenting CLI usage (one example invocation).
2. Use mapping-body form for user-facing flags — `!require/!set_default`
   with `{ default, help, short }` keys — so `--help` surfaces them.
3. Layer `<<(<): !include file:$DIR/../common/plot_vocab.yaml` at the
   top to pick up `load_model` / `load_dataset` / `load_pred` /
   `force_eval` / `as_bool` templates.
4. `!define` model / dataset / predictor lazily — never eagerly
   construct heavy objects at top level.
5. Build `figures:` with `!each` + `!deferred` + `<<: !include
   figures/per_network_rows.yaml`.
6. Set `extra_metadata` so the saved PDF carries enough context to
   reproduce the plot.

If complex Python is needed (data holders, custom renderers), add a
Pydantic model under `biocomp-tools/biocomptools/toollib/figuremakers/`
and reference it via a `!<tag>` in YAML.

## Related docs

- `figures/README.md` — figure templates + atomic task fragments
- `defaults/README.md` — sampling presets
- `../common/README.md` — paper-wide vocab / latent / toggles
- `../DRACON_GUIDELINES.md` — dracon idioms used in this codebase
