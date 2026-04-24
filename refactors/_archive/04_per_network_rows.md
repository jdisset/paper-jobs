# Step 04 — Extract per-network row template

## Motivation

`plot/dataset_summary.yaml` and `plot/dataset_prediction.yaml` both
render "one figure per network in the dataset", and both do it with
the same shape:

```yaml
figures:
  !each(...) ${...D zipped with whatever...}:
    - !deferred::reroot=true&clear_ctx=D[&clear_ctx=pred...]
      !define plot_data / ground_truth_data / predicted_data: ...
      !define panels: [...]
      <<: !include file:$DIR/figures/autofig_dataset_row.yaml
      <<{+<}:
        figure_spec:
          output_dir: ${output_dir}/${subdir}
          output_file: ${_stem}.pdf
          extra_output_paths: [${output_dir}/.../${_stem}.svg]
```

The differences are only:
1. What iterable is zipped (`D` vs `zip(range, D, prediction_data)`).
2. What `panels` builds.
3. What the output subdir template looks like.

Extract one `figures/per_network_rows.yaml` that takes these three as
inputs.

## Change

### 1. Create `figures/per_network_rows.yaml`

```yaml
# figures/per_network_rows.yaml
#
# One figure per network in the dataset, rendered via autofig_dataset_row.
# Callers supply a panels_builder !fn that, given a per-network context,
# returns a panels list; plus an output-subdir template and any extra
# clear_ctx names to keep out of per-iteration scope.
#
# REQUIRED from caller:
#   D             list[PlotData] — dataset rows
#   panels_builder !fn           — (i, plot_data) -> list[panel dicts]
#   output_subdir  str           — template for the per-figure subdir
#
# OPTIONAL from caller:
#   iter_extra    list           — additional per-iteration kwargs, zipped
#                                  alongside D (e.g. prediction_data)
#   clear_ctx     list[str]      — context names to strip per iteration

!require D: "list[PlotData]"
!require panels_builder: "!fn taking (i, plot_data, ...) -> panels list"
!require output_subdir: "output subdir template (uses ${model_signature}, ${dataset_name}, ...)"

!set_default iter_extra: ${[]}
!set_default clear_ctx: ${[]}

figures:
  !each(_idx_row) "${list(enumerate(zip(D, *iter_extra)))}":
    - !deferred::reroot=true&clear_ctx=D
      !define _i: ${_idx_row[0]}
      !define plot_data: ${_idx_row[1][0]}
      !define _extras: ${_idx_row[1][1:]}
      !define _stem: ${plot_data.metadata.get('network_name', plot_data.metadata.get('file_stem', 'unknown'))}
      !define panels: ${panels_builder(i=_i, plot_data=plot_data, extras=_extras)}
      <<: !include file:$DIR/autofig_dataset_row.yaml
      <<{+<}:
        figure_spec:
          output_dir: ${output_subdir}
          output_file: ${_stem}.pdf
          extra_output_paths:
            - ${output_subdir.replace('/pdf/', '/svg/')}/${_stem}.svg
```

*(Implementer: the `clear_ctx` forwarding requires a small dracon trick
— if the straightforward approach doesn't work, have the caller
express `clear_ctx` directly on its `!deferred` and let this template
focus on the loop structure only. The goal is shape reuse, not full
parameterization.)*

### 2. Rewrite `plot/dataset_summary.yaml`

```yaml
<<(<): !include file:$DIR/../common/plot_vocab.yaml
<<(<): !include file:$DIR/../common/paper_latent.yaml

!require dataset_file: "path to a NetworkSet YAML"
!set_default output_dir: ${getenv("BIOCOMP_ROOT")}/Plots/dataset_summaries

!define D: !load_dataset { dataset_file: ${dataset_file} }
!define dataset_name: ${dataset_file.rsplit('/', 1)[-1].rsplit('.', 1)[0]}

!define panels_builder: !fn
  !require plot_data: "per-row plot data"
  !fn : [{kind: data, plot_data: ${plot_data}}]

nworkers: 1

<<: !include file:$DIR/figures/per_network_rows.yaml
<<{+<}:
  output_subdir: ${output_dir}/pdf/${dataset_name}
```

### 3. Rewrite `plot/dataset_prediction.yaml`

```yaml
<<(<): !include file:$DIR/../common/plot_vocab.yaml
<<(<): !include file:$DIR/../common/plot_toggles.yaml
<<(<): !include file:$DIR/../common/paper_latent.yaml

!require dataset_file: "..."
!set_default model_name: null
!set_default model_path: null
!set_default output_dir: ${getenv("BIOCOMP_ROOT")}/Plots/predictions
!set_default input_order: null
!set_default mvp_resample_per_experiment: 50000
!set_default mvp_lattice_res: null

!define model: !load_model { model_name: ${model_name}, model_path: ${model_path} }
!define D:     !load_dataset { dataset_file: ${dataset_file} }
!define pred:  !load_pred { model: ${model}, D: ${D}, input_order: ${input_order} }
!define model_signature: ${model.signature}
!define dataset_name: ${dataset_file.rsplit('/', 1)[-1].rsplit('.', 1)[0]}
!define prediction_data: ${pred.get_data_lazy()}

!define mvp_per_network: "${
  [MeasuredVsPredictedData(
    predictions=[pred],
    network_indices=[i],
    resample_per_experiment=mvp_resample_per_experiment,
    lattice_res=mvp_lattice_res,
  ) for i in range(len(D))]
}"

!define panels_builder: !fn
  !require i: "network index"
  !require plot_data: "ground truth plot_data"
  !require extras: "(predicted_data,) tuple"
  !define _pred: ${extras[0]}
  !define _stats: ${_pred.metadata.get('prediction_stats', {})}
  !define _mvp: ${mvp_per_network[i]}
  !fn :
    - !if ${show_ground_truth}:
        kind: data
        plot_data: ${plot_data}
        title: Ground Truth
    - !if ${show_prediction}:
        kind: data
        plot_data: ${_pred}
        title: Prediction
    - !if ${show_mvp_row}:
        kind: mvp
        mvp_data: ${_mvp}
        noise_nrmse: ${_stats.get('data_nrmse')}
        extra_metrics:
          NRE:   ${_stats.get('noise_relative_error')}
          nRMSE: ${_stats.get('grid_nrmse')}
          noise: ${_stats.get('data_nrmse')}

nworkers: 1

figures:
  - <<: !include file:$DIR/figures/per_network_rows.yaml
    <<{+<}:
      iter_extra: ${[prediction_data]}
      output_subdir: ${output_dir}/${model_signature}/pdf/${dataset_name}

  - !if ${show_mvp_global}:
      !deferred::reroot=true&clear_ctx=D&clear_ctx=pred
      <<: !include file:$DIR/figures/autofig_mvp_scatter.yaml
      <<{+<}:
        figure_spec:
          output_dir: ${output_dir}/${model_signature}
          output_file: mvp_${dataset_name}.pdf
```

*(Size before: 157 lines. Size after: ~60 lines, none of which
restate the vocab or the loop shape.)*

## Files touched

- **New:** `paper-jobs/plot/figures/per_network_rows.yaml`.
- **Modified:** `plot/dataset_summary.yaml`, `plot/dataset_prediction.yaml`.
- **Unchanged:** other entry files, task fragments, `autofig_dataset_row.yaml`.

## Validation

- Visual diff one 1D, one 2D, one 3D network on `dataset_summary.yaml`.
- Same three on `dataset_prediction.yaml`, all toggles on.
- Confirm CLI knobs still work: `++show_prediction=false`, `++output_dir=/tmp/x`,
  `+plot/defaults/paper_nsml.yaml`, `+plot/defaults/distribution.yaml`.

## Unlocks

- A new "summary flavor" (one row per network with a custom panel mix)
  is a new entry file with a `panels_builder !fn` and nothing else.
  E.g. `dataset_summary_with_mvp.yaml` becomes a 30-line file that
  reuses the loop and the row template.
- If a future feature wants to render per-network without a dataset
  (e.g. from a design output), it extends `per_network_rows.yaml` to
  accept an alternative iterable source — one place.
- The `clear_ctx` discipline is documented in one place instead of
  copy-pasted across every `!deferred::reroot=true&clear_ctx=...`
  header.
