# `paper-jobs/common/` — paper-wide vocabulary, latent SSOT, toggles

Three files, each a single-responsibility paper-wide source of truth.
Entry yamls + figure templates pull from these via `<<(<): !include`
(propagating include) or `!include file:...@selector` (subtree pick).

## `plot_vocab.yaml` — vocabulary of plotting templates

Pull in via `<<(<): !include file:$DIR/../common/plot_vocab.yaml` to
expose these `!fn` templates / `!define` callables to the entry yaml's
scope:

| Symbol | Inputs | Returns |
|--------|--------|---------|
| `load_model` | `model_name?`, `model_path?` | `BiocompModel` (DB-resolved or path-loaded) |
| `load_dataset` | `dataset_file` | `list[PlotData]` from a NetworkSet YAML |
| `load_pred` | `model`, `D`, sampling knobs | `NetworkPrediction` |
| `PaperModel` | `slug` | path string to a paper model pickle (`designer` / `ns` / `nsm` / `nsml` / `nsmlclbl` / `nsmlclbr`) |
| `as_bool` | `value` | coerce a CLI string to bool |
| `force_eval` | `head`, `tail` | force `head` to evaluate, then return `tail` (lazy-dependency sequencing) |

## `paper_latent.yaml` — paper-wide latent-space visual policy

Value map of axes lims, vlims, and 3D slicing defaults. Consumed via
selector-includes in `!set_default`:

```yaml
!set_default xlims: !include file:$DIR/../common/paper_latent.yaml@xlims
!set_default slice_grid: !include file:$DIR/../common/paper_latent.yaml@slice_grid
```

| Key | Default | Meaning |
|-----|---------|---------|
| `xlims` / `ylims` / `zlims` | `[0, 0.65]` | Latent-space axes (canonical paper band). |
| `vlims` | `[null, null]` | Auto-resolved via quantiles. |
| `vlim_min_floor` | `-0.01` | Floor for near-flat slices. |
| `vlim_min_range` | `0.10` | Minimum vlim range. |
| `slice_grid` | `[3, 3]` | 3D side-slice grid shape `[R, C]`. |
| `slice_zrange` | `[0.05, 0.5]` | Linspaced into `R*C` slice z-values. |
| `slice_zvalues` | `null` | Explicit z-values (overrides). |
| `stack_n_slices` | `16` | Cube view: internal slice plane count. |
| `stack_zrange` | `[0.0, 0.6]` | Cube view: z-range. |
| `stack_zslices` | `null` | Cube view: explicit z-values. |
| `stack_vlim_quantiles` | `[0.01, 0.99]` | Cube view: per-slice quantile fallback. |

Why selector-include rather than `<<(<): !include`: a `!set_default`
inside an included file doesn't see same-file `!define`s through a
propagating include — selector-include reads the value at instruction
time so `${xlims}` interpolations resolve correctly.

## `plot_toggles.yaml` — paper-wide row column visibility

Value map of `show_*` toggles. Consumed via selector-includes in
`!set_default`:

```yaml
!set_default show_circuit: !include file:$DIR/../common/plot_toggles.yaml@show_circuit
```

| Key | Default | Meaning |
|-----|---------|---------|
| `show_circuit` | `true` | render the genetic circuit half of the schematic |
| `show_diagram` | `true` | render the network-diagram half of the schematic |
| `show_ground_truth` | `true` | render the ground-truth column |
| `show_prediction` | `true` | render the prediction column |
| `show_mvp_row` | `true` | render the per-network MVP scatter |
| `show_mvp_global` | `true` | render the across-dataset MVP figure |

Override at CLI as `--show-circuit=false` (the dashed form is
discovered when an entry yaml exposes the toggle via mapping-body
`!set_default`).

## `broodmon.yaml`

Default values for broodmon sweep launchers. See
`plot/broodmon/README.md` for usage.
