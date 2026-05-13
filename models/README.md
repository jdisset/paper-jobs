# models/

Two model artifacts ship in this directory:

| File | Role |
|------|------|
| `designer.pickle` | Fig 6 designer model for I, T, M designs (signature `tubatre-duodendrill-towellect`) |

All paper prediction models live outside the repo, under
`$BIOCOMP_ROOT/Models/generalization_models/<COND>.bestmodel.pickle`,
one per non-empty subset of `{S, M, Lc, Lbl, Lbr, N}` (63 total). They are
produced by the sweep in `paper-jobs/train/generalization/` and consumed by:

- `paper-jobs/plot/broodmon/eval_topology_classes.yaml` — the cross-product evaluation.
- `paper-jobs/plot/defaults/paper_{ns,nsm,nsml,nsmlclbl,nsmlclbr}.yaml` — Fig 4 / Fig 5 panel presets, each pinning one specific condition. Resolution is via the `!PaperModel` template in `paper-jobs/common/plot_vocab.yaml`.

To use a paper model directly:

```bash
biocomp-plot +plot/dataset_prediction.yaml \
  ++model_path=$BIOCOMP_ROOT/Models/generalization_models/SMLcLblLbrN.bestmodel.pickle \
  ++dataset_file=data/basic_sets/11_L1_uORFs.yaml
```

## Designer

The M design YAML (`design/selected_runs/mit_m/dishippinni-aboutthemanatorse.yaml`)
records a different designer signature (`nondentalissa-blackeredisplan-consiblenessoriza`).
That is the same model as `designer.pickle` — the signature mismatch is an
artifact of a model-hashing algorithm change between runs, not a different training.
