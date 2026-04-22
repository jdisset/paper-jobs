# models/

Pickled `BiocompModel` instances. Loaded by plot/design/evaluate jobs
via `++model_path=$DIR/../models/<file>.pickle` or the `plot/defaults/paper_*.yaml`
presets.

| File | Role | Source sig |
|------|------|------------|
| `forward_nsml.bestmodel.pickle` | Fig 5 canonical forward (regression-only, SMLN) | `sledonei-overection-hishericabi` |
| `forward_ns.bestmodel.pickle`   | Fig 4.a, 4.b (dual/triple regions) | `andancelerot-nontologicallyop-electionma` |
| `forward_nsm.bestmodel.pickle`  | Fig 4.e (cascade) | `horousedthesec-overactat-whitectlyana` |
| `forward_nsmlclbl.bestmodel.pickle` | Fig 4.f.1 (right bandpass) | `werediscussionali-antandered-preheadednesce` (v3b_classweight SMLcLblN) |
| `forward_nsmlclbr.bestmodel.pickle` | Fig 4.f.2 (left bandpass)  | `betractednessma-freezinglin-orthodontinuatio` (v3b_classweight SMLcLbrN) |
| `designer.pickle`               | Fig 6 designer for I, T | `tubatre-duodendrill-towellect` |

The M design YAML (`design/selected_runs/mit_m/dishippinni-aboutthemanatorse.yaml`) records a
different designer signature (`nondentalissa-blackeredisplan-consiblenessoriza`). That is the
same model as the shipped `designer.pickle` — the signature mismatch is an artifact of a
model-hashing algorithm change between runs, not a different training.

Not shipped: improved SMLN candidate `mysentist-milliferoupi-servandri` (grid_nRMSE 1.575
vs shipped `sledonei` at 1.645). Its eval stats.json exists on roy but the best-model pickle
was not retained.
