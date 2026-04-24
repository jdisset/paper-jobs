# Step 07 — Polish pass

## Motivation

Six unrelated nits each too small to justify their own step, but each
worth the one-file edit to close out the refactor in a tidy state.
Group them here so they land together.

## Changes

### 1. `dataset_plot.yaml` str/bool coercion → `!bool` tag

**Today.** Lines 22-25:

```yaml
!define _data_only: ${data_only if isinstance(data_only, bool) else str(data_only).lower() in ('true', '1', 'yes')}
```

Every entry file with a boolean CLI knob will hit this (CLI passes
strings). Stop open-coding.

**Change.** Add to `common/plot_vocab.yaml`:

```yaml
!define as_bool: !fn
  !require value: "CLI value to coerce"
  !fn : ${value if isinstance(value, bool) else str(value).lower() in ('true', '1', 'yes', 'y', 'on')}
```

Callers:

```yaml
!define _data_only: !as_bool { value: ${data_only} }
```

### 2. `dataset_prediction.yaml` force-evaluation trick → helper

**Today.** Line 124:

```yaml
!define _stats: "${(predicted_data.y, predicted_data.metadata.get('prediction_stats', {}))[1]}"
```

The tuple-indexing is there to force evaluation of `predicted_data.y`
(which populates the stats cache) before reading
`metadata['prediction_stats']`. Clever but obscure.

**Change.** Add a one-line helper to `biocomptools.toollib.common`:

```python
def force_eval(*xs):
    """Accept positional args, return the last one. Used to force
    composition-time evaluation of lazy ${...} dependencies in YAML."""
    return xs[-1] if xs else None
```

Register in the vocab:

```yaml
# common/plot_vocab.yaml (if not auto-captured already)
!define force_eval: ${force_eval}
```

Callers:

```yaml
!define _stats: ${force_eval(predicted_data.y, predicted_data.metadata.get('prediction_stats', {}))}
```

Same behavior, names the intent.

### 3. `autofig_mvp_scatter.yaml` inline single-key dict

**Today.** Line 36:

```yaml
- !deferred
  !define panel: "${ {'mvp_data': mvp_global} }"
  !define axnum: 0
  <<: !include file:$DIR/tasks/mvp_panel
```

**Change.** Plain mapping:

```yaml
- !deferred
  !define panel:
    mvp_data: ${mvp_global}
  !define axnum: 0
  <<: !include file:$DIR/tasks/mvp_panel
```

### 4. Lift hardcoded `model_specs` to `data/models.yaml`

**Today.** `broodmon/plot_all_predictions.yaml:19-22` and
`evaluate/benchmark.yaml:19-22` both hardcode the same list:

```yaml
- {name: nsml, path: "${DIR}/../../models/forward_nsml.bestmodel.pickle"}
- {name: ns,   path: "${DIR}/../../models/forward_ns.bestmodel.pickle"}
- {name: nsm,  path: "${DIR}/../../models/forward_nsm.bestmodel.pickle"}
```

**Change.** If step 5 already produced `data/models.yaml`, reuse it:

```yaml
# evaluate/benchmark.yaml
!define models: !include file:$DIR/../data/models.yaml
```

If not, create it now:

```yaml
# paper-jobs/data/models.yaml
- name: nsml
  path: "${DIR}/../models/forward_nsml.bestmodel.pickle"
- name: ns
  path: "${DIR}/../models/forward_ns.bestmodel.pickle"
- name: nsm
  path: "${DIR}/../models/forward_nsm.bestmodel.pickle"
- name: nsmlclbl
  path: "${DIR}/../models/forward_nsmlclbl.bestmodel.pickle"
- name: nsmlclbr
  path: "${DIR}/../models/forward_nsmlclbr.bestmodel.pickle"
```

Both launchers reference it. Sweeping a new model in the matrix is
one entry in `data/models.yaml`.

### 5. Promote `vlim_min_floor` / `vlim_min_range` to first-class kwargs

**Today.** `datasetsummary.render_data_panel` takes these two via
`smooth_2d_params`, forcing the row template to deep-merge them into
a subtree-include (`autofig_dataset_row.yaml:200-205`). Fragile.

**Change.** Add them as function kwargs:

```python
def render_data_panel(
    ax,
    plot_data: PlotData,
    ...,
    vlim_min_floor: float | None = -0.01,
    vlim_min_range: float | None = 0.10,
    ...,
    smooth_2d_params: dict | None = None,
    ...,
):
    smooth_2d_params = {**(smooth_2d_params or {}),
                        'vlim_min_floor': vlim_min_floor,
                        'vlim_min_range': vlim_min_range}
    ...
```

`tasks/data_panel.yaml` forwards them explicitly, and the row template
drops the deep-merge into `smooth_2d_params`.

### 6. `render_mvp_panel`: consolidate kwarg merge

**Today.** `datasetsummary.render_mvp_panel` does:

```python
kwargs = dict(mvp_params or {})
if extra_metrics is not None:
    kwargs.setdefault("extra_metrics", extra_metrics)
if noise_nrmse is not None:
    kwargs.setdefault("noise_nrmse", noise_nrmse)
if noise_floor is not None:
    kwargs.setdefault("noise_floor", noise_floor)
measured_vs_predicted(ax, ..., **kwargs)
```

The mix of "dict kwarg + three explicit kwargs that `setdefault` into
the dict" is the kind of API friction that invites bugs. Pick one:

**Option A (preferred).** Drop `mvp_params`; expose every forwarded
kwarg as an explicit parameter. The caller passes what it passes. If
the surface grows beyond ~8 kwargs, split further.

**Option B.** Drop the three explicit kwargs; require the caller to
fold them into `mvp_params`. Either direction — but not both.

The YAML side (`tasks/mvp_panel.yaml`) mirrors whichever is chosen.

## Files touched

- **New / modified:** `common/plot_vocab.yaml` (`as_bool`, maybe
  `force_eval`), `biocomptools.toollib.common`, `data/models.yaml`,
  `broodmon/plot_all_predictions.yaml`, `evaluate/benchmark.yaml`,
  `plot/dataset_plot.yaml`, `plot/dataset_prediction.yaml`,
  `plot/figures/autofig_mvp_scatter.yaml`,
  `biocomp-tools/biocomptools/toollib/figuremakers/datasetsummary.py`,
  `plot/figures/tasks/data_panel.yaml`, `plot/figures/tasks/mvp_panel.yaml`.

## Validation

- All three reference commands still produce pixel-equal PDFs.
- `ruff check && basedpyright` clean on the touched Python.
- The `as_bool` helper accepts `true`/`True`/`"true"`/`"1"`/`"yes"` as
  truthy and everything else as falsy in a small unit check.

## Unlocks

- YAML stops having special knowledge of CLI string-to-bool coercion —
  one helper covers the pattern.
- The "force this lazy expression to evaluate first" trick is named,
  so future readers understand it without decoding the tuple.
- Model lists come from `data/`, not from launcher files — consistent
  with "dataset lists live in `data/`" already enforced for the
  training / validation sets.
- `render_data_panel`'s two floor kwargs are visible in the function
  signature (discoverable) instead of buried in a dict (opaque).
- `render_mvp_panel`'s API stops contradicting itself.

## Closing state

After step 7, the grep findings from the review should come back
clean:

- No file (outside `common/`) declares the paper-wide `xlims`,
  `z_values`, or `show_*` toggles as literals.
- No entry file open-codes `BiocompModel.load(path) if path else
  ModelSelector(name).get_model().load()`.
- No YAML uses `!each(_) ${[1] if cond else []}` as a zero-or-one
  workaround.
- No Python caller threads 9 individual sampling kwargs.
- `paper-jobs/plot/*.yaml` entry files read as "inputs, outputs,
  toggles, delegate" — not as "inputs, outputs, toggles, and here is
  how to build a prediction from scratch."

At that point, adding a new paper figure is a new entry file of
~15-30 lines that reuses every primitive above it.
