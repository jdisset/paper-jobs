# Step 06 — Fix `autofig_benchmark_row_slices.yaml` layout

## Motivation

`plot/figures/autofig_benchmark_row_slices.yaml` renders a benchmark
row as a 3×8 grid with explicit empty-cell fillers:

```yaml
layout: !SimpleLayout { cols: 8, rows: 3, axes_size: [3.5, 3.5] }

plot_tasks:
  - !deferred  # circuit at flat_ax[0]
    ...
  - !deferred  # empty at flat_ax[8]
    plot_method: { func: ..., kwargs: { ax: ${FIG.flat_ax[8]} } }
  - !deferred  # empty at flat_ax[16]
    plot_method: { func: ..., kwargs: { ax: ${FIG.flat_ax[16]} } }
  # ... ground-truth 3x3 grid over flat_ax[j*8+i] for j in 0..2, i in 1..3
  # ... prediction 3x3 grid over flat_ax[j*8+i] for j in 0..2, i in 4..6
  - !deferred  # metrics at flat_ax[7]
    ...
  - !deferred  # empty at flat_ax[15]
    ...
  - !deferred  # empty at flat_ax[23]
    ...
```

Four `render_empty_ax` tasks exist purely to clean up cells the grid
shouldn't have. The axis-index arithmetic `j*8 + i` is unreadable.
Layout intent lives neither in the layout spec nor in any single
place — it emerges from the interaction.

The repo already has a cleaner pattern: `autofig_design_summary.yaml`
uses `axes_to_remove` to handle the "row spans multiple cells" case.

## Change

### 1. Switch to `GridLayout` with explicit spans

Replace the `SimpleLayout` with a `GridLayout` that declares the row
structure directly. The row is: `circuit | ground-truth 3×3 | prediction 3×3 | metrics`
— one left column (1 wide, spans 3 rows tall), two 3×3 blocks in the
middle, one right column (1 wide, spans 3 rows tall).

Sketch:

```yaml
layout: !GridLayout
  rows: 3
  cols: 8
  axes_size: [3.5, 3.5]
  # Merge the left column (col 0) across 3 rows, and the right column
  # (col 7) across 3 rows. Implementer: use whatever GridLayout syntax
  # the codebase already supports for cell spans — e.g. `spans:`,
  # `merge:`, or `axes_to_remove:` + `add_axes:`.
```

If `GridLayout` doesn't expose native cell-span syntax, follow
`autofig_design_summary.yaml`'s precedent: keep the grid and
`axes_to_remove` the cells that should be part of a span, then call
`fig.add_axes` (via a helper) for the merged cell.

### 2. Rewrite the task list

The tasks then become, without the empty-ax fillers:

```yaml
plot_tasks:
  # Circuit — left column, vertically centered (or spanned)
  - !deferred
    plot_method:
      func: biocomptools.toollib.figuremakers.benchmarkutils.render_circuit_merged_left
      kwargs:
        fig: ${FIG.figure}
        axes_to_remove: ${[FIG.flat_ax[0], FIG.flat_ax[8], FIG.flat_ax[16]]}
        network: ${item.network}

  # Ground truth 3x3 grid — columns 1..3
  - !deferred
    plot_method:
      func: biocomptools.toollib.figuremakers.benchmarkutils.render_slice_grid
      kwargs:
        axes: ${[FIG.flat_ax[j*8 + i] for j in range(3) for i in range(1, 4)]}
        plot_data: ${item.gt_data}
        bench: ${bench}
        title: Ground Truth
        nslices: ${nslices}
        zlims: ${zlims}

  # Prediction 3x3 grid — columns 4..6
  - !deferred
    plot_method:
      func: biocomptools.toollib.figuremakers.benchmarkutils.render_slice_grid
      kwargs:
        axes: ${[FIG.flat_ax[j*8 + i] for j in range(3) for i in range(4, 7)]}
        plot_data: ${item.pred_data}
        bench: ${bench}
        title: Prediction
        nslices: ${nslices}
        zlims: ${zlims}

  # Metrics — right column, vertically centered (or spanned)
  - !deferred
    plot_method:
      func: biocomptools.toollib.figuremakers.benchmarkutils.render_metrics_merged_right
      kwargs:
        fig: ${FIG.figure}
        axes_to_remove: ${[FIG.flat_ax[7], FIG.flat_ax[15], FIG.flat_ax[23]]}
        item: ${item}
        bench: ${bench}
```

`render_circuit_merged_left` and `render_metrics_merged_right` are
thin wrappers around the existing `render_circuit_to_ax` /
`render_metrics_panel` renderers, each taking `fig` +
`axes_to_remove` and calling `fig.add_axes(bbox)` over the union of
the removed axes' bboxes. That helper should live in
`benchmarkutils.py` alongside `render_slice_grid`.

### 3. Drop `render_empty_ax` if it's now unused

Grep usage. If nothing else calls it, delete it from `benchmarkutils.py`.

## Files touched

- **Modified:** `plot/figures/autofig_benchmark_row_slices.yaml`,
  `biocomp-tools/biocomptools/toollib/figuremakers/benchmarkutils.py`
  (small helpers for merged cells; possibly delete `render_empty_ax`).
- **Unchanged:** row-pattern peers (`autofig_benchmark_row.yaml`),
  entry files, vocab.

## Validation

- Visual diff: `biocomp-plot +plot/benchmark_summary.yaml
  ++row=slices ++model_name=<nsml> ++dataset_file=...` on one 3D
  network in the paper's `validated_designs` set. The PDF layout
  should be visually indistinguishable from the baseline — same cell
  sizes, same contents, no extra whitespace.
- Confirm `biocomp-plot +plot/benchmark_summary.yaml ++row=slices` on a
  dataset with mixed 2D/3D networks still routes 2D rows to
  `autofig_benchmark_row.yaml` (the parent config decides, this
  template is 3D-only).

## Unlocks

- Layout intent lives in the layout spec. A future benchmark variant
  (2×N, 4×N, stacked) is a one-line `rows:`/`cols:` change plus
  cell-range updates in the `axes` comprehensions.
- `render_circuit_merged_left` / `_right` are the general "span cells
  and render into the union" helper. Any future row template that
  wants a tall-narrow side column gets it for free.
- The four empty-ax tasks disappear from the task list, which makes
  the figure spec read as "what the row actually contains" instead of
  "what the row contains minus cleanup".
