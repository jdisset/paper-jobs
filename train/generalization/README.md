# Generalization training sweep

Trains 63 BNN models, one per non-empty subset of the six topology classes
`{S, M, Lc, Lbl, Lbr, N}`. Each model is trained *exclusively* on the
networks of its subset — no data leakage from held-out classes — so the
resulting cross-product evaluation is a clean measure of generalization
across topology families.

This is the canonical training sweep that produces the model set under
`paper-jobs/models/generalization/<COND>.bestmodel.pickle` (~11 MB total,
shipped in-repo).

## Topology classes

| Code | Description |
|------|-------------|
| `S`   | single ERN |
| `M`   | multi-ERN, 1 layer |
| `Lc`  | multi-layer cascade |
| `Lbl` | multi-layer bandpass (TRBL) |
| `Lbr` | multi-layer bandpass (TLBR) |
| `N`   | no sequestron |

## Layout

```
paper-jobs/train/generalization/
├── run.yaml                 broodmon entry point — full 63-condition sweep
├── start.yaml               per-condition training entry (used internally)
├── train_if_needed.sh       resume-aware skip wrapper
├── conditions/              63 condition YAMLs (S.yaml, ..., SMLcLblLbrN.yaml)
│   └── atoms/               per-class atomic dataweight files
├── topology_classes/        per-class NetworkSet definitions
└── README.md
```

## Running

```bash
# Full sweep
broodmon +paper-jobs/train/generalization/run.yaml

# Single condition (e.g. for debugging)
biocomp-train +paper-jobs/train/generalization/start.yaml \
  ++training_set_file=paper-jobs/train/generalization/conditions/SMLcLblLbrN.yaml \
  ++seed=1
```

## Outputs

- Per-run training artifacts → `$BIOCOMP_ROOT/Training/raw/generalization/<DATE>-<COND>-000/`
- Chained eval against `paper-jobs/data/basic_sets/` → `<output_root>/eval_all/`
- Canonical released models (one per condition, copied/renamed flat) →
  `paper-jobs/models/generalization/<COND>.bestmodel.pickle`

The flat `models/generalization/` layout is what
`paper-jobs/plot/broodmon/eval_topology_classes.yaml` reads from.
