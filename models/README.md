# models/

| Path | Role |
|------|------|
| `designer.pickle` | Fig 6 designer model for I, T, M designs (signature `tubatre-duodendrill-towellect`) |
| `generalization/<COND>.bestmodel.pickle` | One per non-empty subset of `{S, M, Lc, Lbl, Lbr, N}` (63 files, ~11 MB total). Outputs of the sweep in `paper-jobs/train/generalization/`. |

Topology class codes:

- `S`   — single ERN
- `M`   — multi-ERN, 1 layer
- `Lc`  — multi-layer cascade
- `Lbl` — multi-layer bandpass (TRBL)
- `Lbr` — multi-layer bandpass (TLBR)
- `N`   — no sequestron

Combinations are concatenations of those codes (e.g. `SN`, `SMLcLblLbrN`).

## Consumers

- `paper-jobs/plot/broodmon/eval_topology_classes.yaml` — cross-product evaluation against all classes.
- `paper-jobs/plot/broodmon/eval_topology_subsets.yaml` — per-subset evaluation.
- `paper-jobs/plot/profile/{dim_sample_pred,heavy_s_pred,s30_pred}.yaml` — profiling configs.
- `paper-jobs/plot/defaults/paper_{ns,nsm,nsml,nsmlclbl,nsmlclbr}.yaml` — Fig 4 / Fig 5 panel presets, each pinning one condition. Resolution is via the `!PaperModel` template in `paper-jobs/common/plot_vocab.yaml`.

## Direct use

```bash
biocomp-plot +plot/dataset_prediction.yaml \
  ++model_path=paper-jobs/models/generalization/SMLcLblLbrN.bestmodel.pickle \
  ++dataset_file=data/basic_sets/11_L1_uORFs.yaml
```

## Designer

The M design YAML (`design/selected_runs/mit_m/dishippinni-aboutthemanatorse.yaml`)
records a different designer signature (`nondentalissa-blackeredisplan-consiblenessoriza`).
That is the same model as `designer.pickle` — the signature mismatch is an
artifact of a model-hashing algorithm change between runs, not a different training.
