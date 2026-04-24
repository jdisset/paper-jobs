# Step 01 — Plot vocabulary + `BiocompModel.resolve`

## Motivation

The same model-resolution ladder appears in every prediction-bearing
entry file:

```yaml
!define model: ${BiocompModel.load(model_path) if model_path is not None else ModelSelector(name=model_name).get_model().load()}
```

and the same 18-line `!NetworkPrediction` block follows it (4 copies).
A vocabulary for this already exists at `biocomp-jobs/plot/_vocab.yaml`
— but it was never ported to `paper-jobs/`, so paper-jobs hand-rolls
every site.

There are also three paper-jobs-specific duplications that the existing
`_vocab.yaml` does not address:

1. `defaults/paper_*.yaml` are each a single `model_path: ".../forward_<slug>.bestmodel.pickle"`
   line. No way to extend them with per-model mode flags without
   editing each file.
2. On the Python side, `BenchmarkData._do_initialize` and
   `RecipePredictionData._compute` each reimplement the resolution
   ladder differently.

A single vocabulary file on the YAML side, plus a `BiocompModel.resolve`
classmethod on the Python side, fixes both.

## Change

### 1. Add `BiocompModel.resolve`

`biocomp-tools/biocomptools/modelmodel.py`:

```python
class BiocompModel(ArbitraryModel):
    ...

    @classmethod
    def resolve(cls, *, name: str | None = None, path: str | None = None) -> "BiocompModel":
        """Resolve a model from a DB name or a pickle path. Exactly one must be set."""
        assert (name is None) != (path is None), \
            "BiocompModel.resolve: exactly one of name / path required"
        if path is not None:
            return cls.load(path)
        from biocomptools.toollib.modelselector import ModelSelector
        return ModelSelector(name=name).get_model().load()
```

Update `BenchmarkData._do_initialize` and
`RecipePredictionData._compute` (when it loads the model) to call
`BiocompModel.resolve(...)`. Drop the now-redundant branches.

### 2. Create `paper-jobs/common/plot_vocab.yaml`

Start from `biocomp-jobs/plot/_vocab.yaml`. Use `BiocompModel.resolve`
as the body of `!load_model`. Add `!PaperModel` for defaults.

```yaml
# paper-jobs/common/plot_vocab.yaml
#
# Shared vocabulary of plotting primitives for paper-jobs.
# Include with: <<(<): !include file:$DIR/../common/plot_vocab.yaml
#
# Exposed tags:
#
#   !load_model  { model_name?, model_path? }    -> BiocompModel
#   !load_dataset { dataset_file }               -> list[PlotData]
#   !load_pred    { model, D, [sampling knobs] } -> NetworkPrediction
#   !PaperModel   { slug }                       -> path string

!define load_model: !fn
  !set_default model_name: null
  !set_default model_path: null
  !fn : ${BiocompModel.resolve(name=model_name, path=model_path)}

!define load_dataset: !fn
  !require dataset_file: "path to a NetworkSet / CleanupFilter YAML"
  !define _src: !DBSource
    content: !include file:${dataset_file}
  !fn : ${_src.get_data()}

!define load_pred: !fn
  !require model: "BiocompModel instance"
  !require D: "list[PlotData]"
  !set_default input_order: null
  !set_default max_evals: 250000
  !set_default seed: 0
  !set_default z_value: uniform
  !set_default z_normal_mean: 0.5
  !set_default z_normal_std: 0.2
  !set_default z_normal_clip: true
  !set_default disable_variational: true
  !set_default device: gpu
  !fn : !NetworkPrediction
    predict_at: ${[d.x for d in D]}
    ground_truth: ${[d.y for d in D]}
    per_prediction_info: ${[d.metadata for d in D]}
    input_order: ${input_order}
    max_evals: ${max_evals}
    seed: ${seed}
    z_value: ${z_value}
    z_normal_mean: ${z_normal_mean}
    z_normal_std: ${z_normal_std}
    z_normal_clip: ${z_normal_clip}
    disable_variational: ${disable_variational}
    device: ${device}
    network_model: !NetworkModel
      model: ${model}
      network: ${[d.metadata['built_network'] for d in D]}

# Resolve a paper model by slug (nsml, ns, nsm, nsmlclbl, nsmlclbr, designer).
!define PaperModel: !fn
  !require slug: "paper model slug"
  !fn : ${getenv('BIOCOMP_PAPER_ROOT', '${DIR}/../..') + '/models/forward_' + slug + '.bestmodel.pickle' if slug != 'designer' else getenv('BIOCOMP_PAPER_ROOT', '${DIR}/../..') + '/models/designer.pickle'}
```

*(Implementer: adjust the `!PaperModel` body to use the repo's
established path convention; the sketch above is illustrative. The
simpler form `${DIR}/../models/forward_${slug}.bestmodel.pickle` is
fine if the vocab file stays in `common/`.)*

### 3. Rewire entry files

Convert these 6 files:

- `plot/dataset_prediction.yaml`
- `plot/dataset_prediction_slices.yaml`
- `plot/measured_vs_predicted.yaml`
- `plot/innernodes.yaml`
- `plot/uorfmatrix.yaml`
- `plot/dataset_summary.yaml` and `plot/dataset_plot.yaml` (dataset-only
  forms, don't need `!load_pred` but still benefit from `!load_dataset`).

Each becomes roughly:

```yaml
<<(<): !include file:$DIR/../common/plot_vocab.yaml

!require dataset_file: "..."
!set_default model_name: null
!set_default model_path: null
# ... entry-specific knobs ...

!define model: !load_model { model_name: ${model_name}, model_path: ${model_path} }
!define D:     !load_dataset { dataset_file: ${dataset_file} }
!define pred:  !load_pred { model: ${model}, D: ${D}, input_order: ${input_order} }

figures:
  # ... entry-specific figure list ...
```

Convert `defaults/paper_*.yaml` to use `!PaperModel`:

```yaml
# defaults/paper_nsml.yaml
<<(<): !include file:$DIR/../../common/plot_vocab.yaml
model_path: !PaperModel { slug: nsml }
```

### 4. Delete the duplicated ladders

Grep for and delete every remaining `BiocompModel.load(model_path) if
model_path is not None else ModelSelector(name=model_name)...`
expression in `paper-jobs/`.

## Files touched

- **New:** `paper-jobs/common/plot_vocab.yaml`.
- **Modified:** `biocomp-tools/biocomptools/modelmodel.py` (new
  classmethod), the 6 entry files, the 5 `defaults/paper_*.yaml`
  files, `benchmarkutils.py`, `recipepredictutils.py`.
- **Unchanged:** figure templates, task fragments, the broodmon layer.

## Validation

- `ruff check && basedpyright` on the touched Python.
- Run `biocomp-plot +plot/measured_vs_predicted.yaml
  +plot/defaults/paper_nsml.yaml ++dataset_file=...`; compare the PDF
  to the pre-refactor baseline (pixel-equal expected).
- Run one `dataset_prediction.yaml` on a small basic set; compare PDF.
- Run `broodmon +evaluate/benchmark.yaml` on a shortened matrix
  (one model, one dataset) and confirm benchmark PDFs match.

## Unlocks

- Adding a new prediction-bearing entry file is ~15 lines.
- Changing a sampling default (e.g. a new `device` option) is one edit
  in the vocab, not six.
- `BiocompModel.resolve` is the hook for future resolution logic
  (MLflow-by-URI, fallback search paths, etc.) without touching
  every caller.
- `!PaperModel` is the extension point for future per-model metadata
  (default mode, default `input_order`, noise floor, ...).
