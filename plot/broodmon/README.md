# `plot/broodmon/` — parallel batch-plot launchers

YAML configs for `broodmon` that fan out an entry-point job over many
datasets, models, or parameter settings. Each file composes over a
cross-product with `!each` and emits one `!Job` per tuple.

## Available launchers

| File | What it does |
|------|--------------|
| `plot_all_basic_sets.yaml` | `dataset_plot` for every basic dataset under `train/all_architectures/basic_sets/`. |
| `plot_all_predictions.yaml` | For a given training experiment, pick the best model per `training_dataset_hash` and run `dataset_prediction` against every validation set. |

## Running

```bash
broodmon +plot/broodmon/plot_all_basic_sets.yaml
broodmon +plot/broodmon/plot_all_predictions.yaml ++training_group=all_architectures
```

Concurrency is set by `parallelism:` (default 4). Override via:

```bash
broodmon +plot/broodmon/plot_all_basic_sets.yaml --execution.parallelism=8
```

## Writing a new launcher

1. Start with `!each` over your cross-product (list-of-tuples is easiest).
2. Emit a typed `!Job` rather than a raw command string — that way the
   runtime expressions (`${...}`) and extracts feed back into broodmon.
3. Use `group:` to tag the fan-out; you can then `broodmon kill
   --group ...` or build an `!OnStatus` edge scoped to the group.
4. If the plot command writes metrics to stdout and you want them
   captured, add an `extract:` block to the `!Job` — see the broodmon
   skill for patterns.
5. Put the artifact dir under `artifact_dir: ${output_root}/_broodmon`
   so all the per-job `meta.json` / logs land next to the outputs.
