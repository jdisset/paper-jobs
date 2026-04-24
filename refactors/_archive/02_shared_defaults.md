# Step 02 — Shared defaults via `common/` includes

## Motivation

Paper-wide visual policy is currently scattered as literal defaults
across many files:

| Knob                              | Files declaring it                              |
|-----------------------------------|-------------------------------------------------|
| `xlims: [0, 0.65]`                | `autofig_dataset_row.yaml`                      |
| `xlims: [-0.7, 0.7]` (ERN)        | `ern_diff_density.yaml`, `activation_reference.yaml` |
| `zmin / zmax` latent              | `autofig_pred_slices.yaml`, `autofig_data_slices.yaml`, `dataset_prediction_slices.yaml` |
| `vlim_min_floor`, `vlim_min_range`| `autofig_dataset_row.yaml`                      |
| `z_values`, `z_labels`            | `autofig_dataset_row.yaml`, `dataset_summary.yaml` |
| `show_circuit` / `show_diagram`   | `autofig_dataset_row.yaml` **and** `dataset_prediction.yaml` |
| `show_ground_truth` / `show_prediction` / `show_mvp_row` / `show_mvp_global` | `dataset_prediction.yaml` |

The toggles are *doubly* declared because dracon's `!set_default` is
scope-local: entry-file defaults aren't visible inside included row
templates, and vice-versa. The current mitigation is a comment block
re-declaring them; a propagated include does the job properly.

## Change

### 1. Create `common/plot_toggles.yaml`

```yaml
# common/plot_toggles.yaml
#
# Paper-wide per-row column visibility toggles. Include with:
#   <<(<): !include file:$DIR/../common/plot_toggles.yaml
#
# Every file that consumes these toggles (entry files AND row
# templates) pulls them from here so a new toggle is one edit.

!set_default show_circuit: true
!set_default show_diagram: true
!set_default show_ground_truth: true
!set_default show_prediction: true
!set_default show_mvp_row: true
!set_default show_mvp_global: true
```

### 2. Create `common/paper_latent.yaml`

```yaml
# common/paper_latent.yaml
#
# Paper-wide latent-space axis lims and vlim policy. Include with:
#   <<(<): !include file:$DIR/../common/paper_latent.yaml
#
# All plotting entry files / row templates should read lims from here
# unless they have a domain-specific reason to override (e.g. the ERN
# diff plot, whose x-axis is a difference and runs negative).

!set_default xlims: [0, 0.65]
!set_default ylims: ${xlims}
!set_default zlims: ${xlims}
!set_default vlims: [null, null]
!set_default vlim_min_floor: -0.01
!set_default vlim_min_range: 0.10

# 3D z-slice configuration for dim-aware data panels.
!set_default z_values: [0.0, 0.25, 0.5]
!set_default z_labels: [low, med, high]

# 3D cube-view slicing for dim-aware data panels.
!set_default stack_n_slices: 20
!set_default stack_zrange: [0.0, 0.6]
!set_default stack_zslices: null
!set_default stack_vlim_quantiles: [0.01, 0.99]
```

*(Implementer: split further only if there's a real reason. Keep the
file short — paper policy changes rarely.)*

### 3. Rewire

In every file that declares any of these defaults today:

```yaml
<<(<): !include file:$DIR/../common/plot_toggles.yaml
<<(<): !include file:$DIR/../common/paper_latent.yaml
```

Then delete the local `!set_default` lines that are now covered.

**Key files to update.** `plot/dataset_prediction.yaml` (drops the
"Row column visibility" comment block entirely), `plot/dataset_summary.yaml`,
`plot/dataset_prediction_slices.yaml`, `figures/autofig_dataset_row.yaml`,
`figures/autofig_pred_slices.yaml`, `figures/autofig_data_slices.yaml`.

### 4. Leave domain-specific overrides alone

`ern_diff_density.yaml` legitimately wants `xlims: [-0.7, 0.7]` because
its x-axis is a difference. That file should include
`common/paper_latent.yaml` and then `!set_default xlims: [-0.7, 0.7]`
to override — that's the point of the layered defaults. Do not try to
genericize the ERN plot's axis convention.

## Files touched

- **New:** `paper-jobs/common/plot_toggles.yaml`,
  `paper-jobs/common/paper_latent.yaml`.
- **Modified:** the entry and figure files listed above — each loses
  more lines than it gains.
- **Unchanged:** Python, task fragments, broodmon, defaults/paper_*.yaml.

## Validation

- After the rewire, grep: no paper file should declare `xlims: [0, 0.65]`,
  `z_values: [0.0, 0.25, 0.5]`, `show_circuit: true` etc. as a literal
  outside `common/`.
- Visual diff: run `biocomp-plot +plot/dataset_summary.yaml
  ++dataset_file=data/basic_sets/11_L1_uORFs.yaml` before and after.
  PDFs should be pixel-equal.
- `dracon show plot/dataset_prediction.yaml --show-vars` shows the
  toggle + lim variables coming from the includes.

## Unlocks

- Paper-wide visual policy is a one-file edit. Changing the visible
  band from `[0, 0.65]` to `[0, 0.7]` is one line.
- Adding a new per-row toggle (say, `show_residuals`) is one line in
  `plot_toggles.yaml`; every consumer picks it up.
- The "entry file and row template both declare the same default"
  comment block in `dataset_prediction.yaml` is deleted along with
  the duplicated defaults — the scoping workaround is replaced with
  the structural fix.
