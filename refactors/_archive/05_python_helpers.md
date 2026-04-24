# Step 05 — Python helpers: `PredictionSamplingConfig` + `Recipe.load_from_paper_yaml`

## Motivation

Two Python-side smells survive steps 1-4:

### Smell 1 — the 9-kwarg sampling tax

`NetworkPrediction`, `BenchmarkData`, and `RecipePredictionData` each
accept 9 sampling-related kwargs: `z_value`, `z_normal_mean`,
`z_normal_std`, `z_normal_clip`, `disable_variational`, `max_evals`,
`seed`, `device`, `input_order`. Every call site threads all nine
through. Every YAML layer names all nine. `!load_pred` in the vocab
re-declares them. `BenchmarkData._do_initialize` re-declares them.
`defaults/distribution.yaml` sets a subset of them.

When a tenth sampling knob is added (it happened with
`disable_variational`), every one of these sites must be updated.

### Smell 2 — the paper recipe YAML split hack

`RecipePredictionData._compute()` contains this block:

```python
with open(self.recipe_path, 'r') as f:
    content = f.read()
if '\n!biocomp.recipe.Recipe' in content:
    idx = content.index('\n!biocomp.recipe.Recipe')
    recipe_part = content[idx + 1:]
elif content.startswith('!biocomp.recipe.Recipe'):
    recipe_part = content
else:
    recipe_part = content
recipe_context = {'Recipe': Recipe, 'biocomp.recipe.Recipe': Recipe}
recipe = dr.loads(recipe_part, context=recipe_context)
if hasattr(recipe, 'get'):
    recipe = recipe.get('recipe', recipe)
```

This knows about the `_metadata:` block that paper design recipes
prepend to `!biocomp.recipe.Recipe` — a quirk the project memory file
explicitly flags as a known gotcha. The same hack appears in at least
one other script per the memory note. It belongs on `Recipe`.

## Change

### 1. `PredictionSamplingConfig(BaseModel)`

`biocomp-tools/biocomptools/toollib/networkprediction.py` (or a new
`sampling.py` if you prefer; I'd keep it next to `NetworkPrediction`):

```python
from typing import Literal, Union
from pydantic import BaseModel, Field

class PredictionSamplingConfig(BaseModel):
    """Controls how NetworkPrediction samples the stochastic layers.

    Grouped because these knobs move together — a `distribution` preset
    flips several at once, and every prediction-bearing caller accepts
    the full set.
    """
    z_value: Union[Literal['uniform', 'normal'], float] = 'uniform'
    z_normal_mean: float = 0.5
    z_normal_std: float = 0.2
    z_normal_clip: bool = True
    disable_variational: bool = True
    max_evals: int = 250_000
    seed: int = 0
    device: Literal['cpu', 'gpu'] = 'gpu'
    input_order: list | None = None
```

Change `NetworkPrediction` to accept an optional
`sampling: PredictionSamplingConfig | None = None`. When supplied, it
wins; otherwise the existing per-field defaults apply (for backward
compatibility during the transition).

**Preferred end state**, once no callers use the scalar fields:

```python
class NetworkPrediction(GridStatsFields, DataSource):
    predict_at: ...
    network_model: ...
    ground_truth: ... = None
    per_prediction_info: ... = None
    collection_points: ... = None
    sampling: PredictionSamplingConfig = Field(default_factory=PredictionSamplingConfig)
    # gridstats_* fields still inherited from GridStatsFields
    ...
```

The 9 fields collapse into one sub-model. `model_copy(update={'sampling': ...})`
is one call.

Update `BenchmarkData` and `RecipePredictionData` to accept a
`sampling: PredictionSamplingConfig` field and pass it straight to
`NetworkPrediction`. They stop having their own copies of the 9 knobs.

### 2. Update `!load_pred` + `defaults/distribution.yaml`

```yaml
# common/plot_vocab.yaml
!define load_pred: !fn
  !require model: "..."
  !require D: "..."
  !set_default sampling: !PredictionSamplingConfig {}
  !fn : !NetworkPrediction
    predict_at: ${[d.x for d in D]}
    ground_truth: ${[d.y for d in D]}
    per_prediction_info: ${[d.metadata for d in D]}
    sampling: ${sampling}
    network_model: !NetworkModel
      model: ${model}
      network: ${[d.metadata['built_network'] for d in D]}

# defaults/distribution.yaml
sampling: !PredictionSamplingConfig
  z_value: normal
  z_normal_mean: 0.5
  z_normal_std: 0.2
  z_normal_clip: true
  disable_variational: true

# defaults/deterministic.yaml
sampling: !PredictionSamplingConfig
  z_value: uniform
  disable_variational: true
```

Entry files that want to override a single field:

```yaml
sampling: !PredictionSamplingConfig
  <<: !include file:$DIR/defaults/distribution.yaml@sampling
  <<{+<}:
    max_evals: 500000
```

*(Implementer: verify dracon's `@selector` include into a typed model
works the way this sketch assumes. If not, a top-level preset file
works instead — `defaults/distribution.yaml` simply sets the
`sampling` field on the entry file.)*

### 3. `Recipe.load_from_paper_yaml`

`biocomp/recipe.py`:

```python
@classmethod
def load_from_paper_yaml(cls, path: str | Path) -> "Recipe":
    """Load a Recipe from a paper-recipe YAML (possibly with a leading
    `_metadata:` block before `!biocomp.recipe.Recipe`)."""
    import dracon as dr

    content = Path(path).read_text()
    # design pipelines dump `yaml.dump({'_metadata': ...}) + dracon.dump(recipe)`
    tag = '!biocomp.recipe.Recipe'
    if f'\n{tag}' in content:
        content = content[content.index(f'\n{tag}') + 1:]
    obj = dr.loads(content, context={'Recipe': cls, 'biocomp.recipe.Recipe': cls})
    return obj if isinstance(obj, cls) else obj.get('recipe', obj)
```

Replace the inline hack in `recipepredictutils.py` with one call.

Grep `biocomp-devbook/` and any helper scripts for the same pattern;
replace. The project memory note documents this as a hotspot.

### 4. `make_paper_model_paths_configurable` (optional, same-step nit)

The `!PaperModel` helper added in step 1 hardcodes the
`forward_<slug>.bestmodel.pickle` layout. If step 5 has bandwidth,
promote model metadata to a `data/models.yaml`:

```yaml
# data/models.yaml
nsml:     { path: "models/forward_nsml.bestmodel.pickle",     mode: deterministic }
ns:       { path: "models/forward_ns.bestmodel.pickle",       mode: deterministic }
nsm:      { path: "models/forward_nsm.bestmodel.pickle",      mode: deterministic }
nsmlclbl: { path: "models/forward_nsmlclbl.bestmodel.pickle", mode: deterministic }
nsmlclbr: { path: "models/forward_nsmlclbr.bestmodel.pickle", mode: deterministic }
designer: { path: "models/designer.pickle",                   mode: deterministic }
```

`!PaperModel { slug: nsm }` now resolves both the path *and* can carry
"layer deterministic preset". One more duplication gone.

Defer if it stretches the scope; it slots into step 7 naturally.

## Files touched

- **New:** `PredictionSamplingConfig` in networkprediction.py (or
  `biocomp-tools/biocomptools/toollib/sampling.py`), classmethod on
  `Recipe`, optional `data/models.yaml`.
- **Modified:** `NetworkPrediction` signature and field list,
  `BenchmarkData`, `RecipePredictionData`, `common/plot_vocab.yaml`,
  `defaults/distribution.yaml`, `defaults/deterministic.yaml`,
  `defaults/paper_*.yaml` (if step 4 touches them).
- **Unchanged:** figure templates, task fragments, entry files that
  already use `!load_pred`.

## Validation

- **Type checks:** `ruff check && basedpyright` clean.
- **Regression run:** all three of the reference commands
  (`measured_vs_predicted.yaml`, `benchmark.yaml`, one
  `dataset_prediction.yaml`) produce pixel-equal PDFs.
- **Recipe loader:** unit test `Recipe.load_from_paper_yaml` on one
  paper recipe with `_metadata:` and one without. Confirm both return
  a valid `Recipe`.
- **Distribution preset:** `biocomp-plot +plot/validation/quantile_coverage.yaml
  +plot/defaults/distribution.yaml ...` runs and the
  per-field `z_value=normal` etc. arrive at `NetworkPrediction`.

## Unlocks

- Adding a 10th sampling knob is one edit (add a field to
  `PredictionSamplingConfig`); every caller and every preset benefits
  automatically.
- Presets become composable: an experiment that wants "distribution,
  but with `max_evals=500k`" writes two lines of override instead of
  duplicating the nine-field preset file.
- Recipe loading is a documented classmethod; the memory note about
  the `_metadata:` parser quirk can be deleted (or shortened to "use
  `Recipe.load_from_paper_yaml`").
- Future "training dataset on this model" queries, scaffold loaders,
  design replays, etc. get the same typed sampling surface — no
  special cases.
