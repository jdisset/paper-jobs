# paper-jobs Plot Layer Refactor — Summary

## Goal

Turn `paper-jobs/plot/` from "a set of entry files that each re-derive
model-loading, dataset-loading, prediction, and styling defaults" into a
small declarative language on top of a shared vocabulary. A new paper
figure should be a dozen YAML lines — not a 150-line file that
rediscovers everything its neighbour already encoded.

## Why this matters

Today the plot layer has structural duplication that forces every
change to be made in many places:

- **6 entry files** open-code the identical model-resolution ladder
  `BiocompModel.load(model_path) if model_path is not None else
  ModelSelector(name=model_name).get_model().load()`. Four of them
  also open-code the same 18-line `!NetworkPrediction` block.
- **2 Python classes** (`BenchmarkData`, `RecipePredictionData`)
  reimplement the same "load model, load dataset, build network model,
  run prediction, gather stats" path — each differently.
- **Paper-wide latent-space policy** (`xlims: [0, 0.65]`, `vlim_min_floor`,
  `z_values`, `z_labels`, etc.) lives as literals scattered across six
  templates. Changing the visible band means editing all six.
- **Toggles** (`show_circuit`, `show_diagram`, `show_mvp_row`, ...) are
  declared in both the entry file and the row template because dracon
  `!set_default` is scope-local. When someone adds a new toggle they
  have to remember both places.
- **Optional list items** use the `!each(_) ${[1] if cond else []}`
  workaround codified in the guidelines before `!if` on list entries
  was reliable. It now works; the workaround adds noise.
- **Layout problems are worked around in the plot layer**
  (`render_empty_ax` called four times in `autofig_benchmark_row_slices.yaml`
  to fill a grid that shouldn't have had those cells).

Every item on that list is a place where the intent — "plot this model
on this dataset" — has to be restated rather than composed.

A bigger ML framework paper-jobs looks like is built on layers of
reusable primitives. The Python side already reaches for this
(`BiocompModel`, `NetworkPrediction`, `PlotData`) but the YAML side
doesn't yet. The refactor closes that gap.

## Codestyle reminder

This repo optimises for three things, in order:

1. **Single Source of Truth (SSOT).** One canonical definition per
   concept. `biocomp/metric_utils.py` is metrics, `biocomptools/toollib/models.py`
   is the schema, `biocomp-jobs/train/training_configs/distribution.yaml`
   is the canonical distributional-training config. Everything else
   imports/includes. Never a "local copy", re-export, or wrapper.
2. **DRY.** Duplication is inconsistency waiting to happen. If similar
   code exists, extract the common pattern. If a YAML block is copied
   10+ lines, it becomes a template or a vocabulary tag.
3. **Composability.** Build primitives; compose them. Adding a new
   figure kind should mean dropping a new `tasks/<kind>_panel.yaml`
   fragment or registering a new vocabulary tag — never editing
   every plotting entry point.

Concrete rules that come out of these:

- `!include` from canonical locations; do not restate.
- `!set_default` for caller-overridable knobs, `!define` for derived /
  private values, `!require` for mandatory inputs.
- Python expressions in YAML should be small and local. If an
  expression starts stringing together list comprehensions or mixing
  conditionals with dict construction, it wants a `!fn` vocabulary tag
  or a small imported helper.
- Merge keys (`<<:`) want compose-time content (`!include`, inline
  mapping, anchor). They do not want `<<: ${interpolated_dict}`.
- Use the type system. Group related kwargs into a Pydantic model
  instead of threading 9 parameters through every call site.
- Adding a feature should not require touching unrelated files. If it
  does, the structure is wrong — stop and lift.

Read `paper-jobs/DRACON_GUIDELINES.md` before writing YAML. Read
`biocomp-doc/howto/plotting_things.md` before writing a new plot.

## The refactor, in seven steps

Each step is a single reviewable unit. Sequential by default: each
step builds on the prior ones. Detailed plans live next to this file
(`01_plot_vocabulary.md`, `02_shared_defaults.md`, ...).

| # | Step                                        | Scope             | Risk |
|---|---------------------------------------------|-------------------|------|
| 1 | Plot vocabulary + `BiocompModel.resolve`    | YAML + small Py   | low  |
| 2 | Shared defaults (`common/` includes)        | YAML only         | low  |
| 3 | Replace nested-ternary panels with `!if`    | YAML only         | low  |
| 4 | Extract per-network row template            | YAML only         | low  |
| 5 | `PredictionSamplingConfig` + recipe loader  | Python + YAML     | med  |
| 6 | Fix `benchmark_row_slices` layout           | YAML only         | low  |
| 7 | Polish pass                                 | YAML + small Py   | low  |

### Step 1 — Plot vocabulary
Port `biocomp-jobs/plot/_vocab.yaml` to `paper-jobs/common/plot_vocab.yaml`
and add `!PaperModel { slug }` to resolve `defaults/paper_*.yaml` via tag.
Add `BiocompModel.resolve(name=, path=)` classmethod so the YAML vocab and
every Python call site share one model-resolution function.

**Unlocks.** Adding a new prediction entry file drops from ~40 lines to
~15. Changing a sampling default (e.g. a new `device` option) is one
edit that propagates everywhere.

### Step 2 — Shared defaults
Extract paper-wide latent-space lims + panel toggles into
`common/paper_latent.yaml` and `common/plot_toggles.yaml`. Delete the
"re-declared for scope visibility" blocks.

**Unlocks.** Paper-wide visual policy (visible band, vlim floors) lives
in one file. Changing the band from `[0, 0.65]` to `[0, 0.7]` is a
one-line edit instead of a six-file search-and-replace.

### Step 3 — `!if` over `!each` for optional list items
Replace the nested-ternary `panels` builder in `dataset_prediction.yaml`
and the `!each [1] if show_mvp_global else []` pattern with direct
`!if` list entries. Behavior tested clean (see
`../DRACON_GUIDELINES.md`).

**Unlocks.** Panel lists read declaratively. Adding a new optional
panel is one `!if` entry, not a branch in a stringly-typed expression.

### Step 4 — Extract per-network row template
`dataset_summary.yaml` and `dataset_prediction.yaml` repeat the same
`!each(plot_data) ${D}` → `!deferred::reroot=true&clear_ctx=D` →
`<<: !include autofig_dataset_row.yaml` loop. Lift to
`figures/per_network_rows.yaml` taking a `panels_builder: !fn`.

**Unlocks.** A new "summary flavor" (one row per network with a custom
panel mix — say, uORF annotation + ground truth + prediction) is a new
entry file with a `!fn` panel builder and nothing else.

### Step 5 — Python helpers
- `PredictionSamplingConfig(BaseModel)` groups the 9 sampling kwargs.
  `NetworkPrediction`, `BenchmarkData`, `RecipePredictionData` all
  accept one. YAML passes one object instead of 9.
- `Recipe.load_from_paper_yaml(path)` — one classmethod that knows
  about the `_metadata:` prefix + `!biocomp.recipe.Recipe` split. Kills
  a parser hack that appears in `recipepredictutils.py` and (per
  project memory) several other scripts.

**Unlocks.** Any future script that wants "trained model + dataset +
sampling" gets a typed interface instead of a 9-kwarg call. Recipe
loading stops being a known-gotcha in the memory file.

### Step 6 — Fix `benchmark_row_slices` layout
Replace the 3×8 grid + four `render_empty_ax` filler tasks with a
proper `GridLayout` using spans / `axes_to_remove` (same pattern
`autofig_design_summary.yaml` already uses).

**Unlocks.** Layout intent is visible in the layout spec, not buried
in axis-index arithmetic. Future benchmark variants (2×N, 4×N) are a
one-line layout swap.

### Step 7 — Polish pass
- `dataset_plot.yaml` str/bool dance → `!bool` converter in vocab.
- `dataset_prediction.yaml` tuple-indexing "force eval" trick →
  `force_eval(*xs)` helper.
- `autofig_mvp_scatter.yaml` inline single-key dict → plain mapping.
- `broodmon/plot_all_predictions.yaml` + `evaluate/benchmark.yaml`
  both hardcode the same `model_specs` list → lift to `data/models.yaml`.
- `render_data_panel`: promote `vlim_min_floor` / `vlim_min_range` to
  first-class kwargs (stop threading through `smooth_2d_params`).
- `render_mvp_panel`: pick one of `mvp_params` or explicit kwargs,
  drop the `setdefault(...)` dance.

**Unlocks.** Fewer inline-Python expressions in YAML. Fewer kwargs
threaded through dict-of-dicts. A tidier final state that later
changes can build on without first paying the "clean this up" tax.

## What does not change

- **Output equivalence.** Each step should produce pixel-equivalent
  PDFs to the baseline. Visual diffs on `evaluate/measured_vs_predicted.yaml`,
  `broodmon +evaluate/benchmark.yaml`, and one `dataset_prediction.yaml`
  run are the validation gate at every step.
- **Entry-file CLI surface.** Every `++name=value` override that works
  today still works after the refactor. `!require` is `!require` and
  `!set_default` is `!set_default`. The CLI contract is the stable
  surface.
- **Figure semantics.** No renderer gets reimplemented. Python-side
  changes in step 5 are signature-level (accept a config object
  instead of 9 kwargs); the body stays byte-equivalent.
- **File identity.** No entry file gets renamed. Consumers of
  `biocomp-plot +paper-jobs/plot/dataset_prediction.yaml` keep working.

## Implementation discipline

- **One step per PR/commit-series.** Steps are sequential; landing
  them together defeats the review.
- **Validate after each step.** Run the three reference commands
  (above). If a PDF differs, stop and diagnose before moving on.
- **Update docs with the code.** `DRACON_GUIDELINES.md`, the relevant
  `biocomp-doc/` entries, and this summary's status table get updated
  in the same commit as the code. Documentation rot is a bug.
- **Delete as you go.** If a file or block becomes dead weight after a
  step, delete it in the same commit. Do not leave "keep for
  compatibility" shims — the CLI contract is what we're preserving,
  not internal filenames.

## Provenance

This plan grew out of a review of every plot entry point, figure
template, task fragment, default, broodmon launcher, and the backing
Python classes (`BiocompModel`, `NetworkModel`, `NetworkPrediction`,
`MeasuredVsPredictedData`, `BenchmarkData`, `RecipePredictionData`,
`datasetsummary.render_*`) on 2026-04-23. The full review conversation
captured the rationale; the per-step files below carry the actionable
detail.
