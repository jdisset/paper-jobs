# Step 03 — `!if` over `!each` for optional list items

## Motivation

The `panels` builder in `plot/dataset_prediction.yaml:130-138` is a
three-branch nested-ternary inside a YAML string:

```yaml
!define panels: "${
  ([{'kind': 'data', 'plot_data': ground_truth_data, 'title': 'Ground Truth'}] if show_ground_truth else []) +
  ([{'kind': 'data', 'plot_data': predicted_data,   'title': 'Prediction'}]   if show_prediction   else []) +
  ([{'kind': 'mvp',  'mvp_data':  _mvp_data, ...}] if show_mvp_row else [])
}"
```

This shape was codified in `DRACON_GUIDELINES.md` before `!if` on list
items was reliable. It has been tested clean now
(see the updated guidelines — `common/plot_vocab.yaml` is not involved,
this is pure dracon behavior) and `!if` is the intended form.

The guideline was already updated in the review conversation. This
step applies the change to the code.

## Change

### 1. Rewrite the `panels` list in `plot/dataset_prediction.yaml`

Replace the stringy block with:

```yaml
!define panels:
  - !if ${show_ground_truth}:
      kind: data
      plot_data: ${ground_truth_data}
      title: Ground Truth
  - !if ${show_prediction}:
      kind: data
      plot_data: ${predicted_data}
      title: Prediction
  - !if ${show_mvp_row}:
      kind: mvp
      mvp_data: ${_mvp_data}
      title: Measured vs Predicted
      noise_nrmse: ${_stats.get('data_nrmse')}
      extra_metrics:
        NRE:   ${_stats.get('noise_relative_error')}
        nRMSE: ${_stats.get('grid_nrmse')}
        noise: ${_stats.get('data_nrmse')}
```

### 2. Rewrite the `show_mvp_global` branch

Still in `plot/dataset_prediction.yaml`, the bottom loop uses the same
`!each [1] if cond else []` shape:

```yaml
- !each(_) ${[1] if show_mvp_global else []}:
    - !deferred::reroot=true&clear_ctx=D&clear_ctx=pred&clear_ctx=prediction_data
      <<: !include file:$DIR/figures/autofig_mvp_scatter.yaml
```

Rewrite as a direct `!if`:

```yaml
- !if ${show_mvp_global}:
    !deferred::reroot=true&clear_ctx=D&clear_ctx=pred&clear_ctx=prediction_data
    <<: !include file:$DIR/figures/autofig_mvp_scatter.yaml
    <<{+<}:
      figure_spec:
        output_dir: ${output_dir}/${model_signature}
        output_file: mvp_${dataset_name}.pdf
        extra_output_paths:
          - ${output_dir}/${model_signature}/mvp_${dataset_name}.svg
```

*(Implementer: confirm the `!deferred::...` modifiers survive on the
`!if`'s value. If dracon's parser objects to the nested tag, define
the figure as a named local and reference it by tag:*

```yaml
!define _mvp_global_fig: !deferred::reroot=true&clear_ctx=...
  <<: !include file:...
  ...

- !if ${show_mvp_global}: ${_mvp_global_fig}
```

*Either form is fine — the point is no `!each` workaround.)*

### 3. Audit and apply elsewhere

Grep paper-jobs for `!each(_) ${[1] if`. Rewrite every hit as an `!if`
entry. There should only be a handful.

## Files touched

- **Modified:** `plot/dataset_prediction.yaml`, plus any other file
  the grep surfaces.
- **Unchanged:** vocab, figures, defaults — this is purely a local
  readability win.

## Validation

- `dracon show plot/dataset_prediction.yaml --show-vars ++show_mvp_row=true
  ++show_prediction=false` and confirm the composed `panels` list has
  length 2, in the expected order.
- Flip all toggles off and confirm `panels` composes to an empty list
  (the entry file's `_has_row_content` guard already covers this).
- Visual diff: one run with all toggles on, one with `show_mvp_row=false`;
  PDFs match the baseline.

## Unlocks

- Panel lists read declaratively. "Add a new optional panel" is a new
  `- !if ${show_x}:` entry, not a branch in a stringly-typed
  expression.
- Future panels can reference runtime-only values inside the `!if`
  body safely — lazy `${...}` inside a false branch is never
  evaluated, so guarded panels can reference `_stats.get(...)` / `pred.y`
  without triggering prediction computation on disabled branches.
