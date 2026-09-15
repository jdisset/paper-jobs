# Cascade (Lc) input-ordering audit

**Question.** Some Lc predictions look much worse than others — is an input-ordering bug (silent X-column misalignment) responsible, or is it genuine model error?

**Verdict. No ordering bug.** Input order is correct end to end (recipe → network → raw parquet → X/Y → prediction support → model). The bad predictions are the expected cost of the held-out generalization scheme: the held-out model (`SMLblLbrN`, never trained on any cascade) is worse, while the full model (`SMLcLblLbrN`) fits the *same pipeline-ordered* inputs at HEK-noise-floor level.

---

## A. Structural ordering audit (all recipes)

- Recipes audited: **54**, status OK: **54/54**.
- All cascades are **3-input** circuits: inputs `[mKO2, <middle>, eBFP2]` (middle = `1xiRFP720` for 37 recipes, `mMaroon1` for 17), pinned explicitly by each recipe's `input_axes`. The cascade's actual output reporter is a 4th protein (`mNeonGreen`), which is *not* an input.
- **Name-anchored join verified:** every escaped output-protein name is present as a parquet column (0 missing across all recipes); `get_network_data` selects columns by name, so parquet column order is irrelevant.
- **Eval contract verified:** `X[:, i] == Y[:, mapping[i]]` (nan-aligned) for every recipe, and an **independent** name-based reconstruction of X straight from the parquet matches the framework's X array column-for-column for all 54/54 recipes.
- The framework's own `network_data_check` (asserts input/output column identity) passes for every recipe.

## B. Prediction + scramble control

Per-recipe smoothed-surface gRMSE (model's latent ruler) on the experimental support, over **54** recipes:

| model | mean gRMSE | median | min | max |
|---|---|---|---|---|
| held-out `SMLblLbrN` | 0.1142 | 0.1140 | 0.0398 | 0.2033 |
| full `SMLcLblLbrN` | 0.0390 | 0.0390 | 0.0239 | 0.0588 |

- The full model fits cascades at **0.0390** median gRMSE — HEK between-experiment noise-floor territory (~0.02–0.05). It achieves this on the **exact same pipeline-ordered inputs**. A wrong column order would wreck this fit too (see sensitivity below), so the good full-model fit is itself proof the order is correct.
- The held-out model is worse (median **0.1140**), as expected when the entire cascade family is removed from training.

**Scramble control** — re-predict each recipe under all 6 input-column permutations and check the correct (identity) order is best:

- Order **sensitivity** (max |Δŷ| under a swap), full model: median **29196.8** raw fluo units — the model is strongly order-dependent, so if the pipeline fed scrambled columns the fit would be catastrophic, not subtle.
- Best non-identity permutation beats identity by at most **0.0166** gRMSE (full) / **0.0104** (held-out) — **no permutation meaningfully beats the correct order**. (Identity is the strict numerical min for only 8/54 recipes, but the spread is ≤0.017 gRMSE — second-order lattice noise: the cascades' 3 input marginals are similar, so a permuted point cloud grids to a similar *surface* even though pointwise ŷ swings by ~3e4. The ≤0.017 deltas are ≪ the ~0.07 held-vs-full generalization gap.)
- **Decisive evidence is the full-model fit, not the scramble delta:** the full model reaches 0.0390 gRMSE *on the pipeline's ordering*. Given the sensitivity above, it could only do that if the columns are wired exactly as it was trained — which is the same `recipe_to_networks → apply_input_axes → get_network_XY` (name-anchored) path used at eval. Train/eval column identity is therefore consistent by construction.

## Worst held-out recipes (genuine generalization error, not ordering)

| recipe | held gRMSE | full gRMSE | full≪held? |
|---|---|---|---|
| 2023-10-10_Cascades_CCv4_2_CascadeCsy4Pgu_1xiRFP720-eB | 0.2033 | 0.0431 | yes |
| 2023-10-10_Cascades_CCv4_2_1wCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1915 | 0.0320 | yes |
| 2023-10-10_Cascades_CCv4_2_8xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1859 | 0.0366 | yes |
| 2023-10-10_Cascades_CCv4_2_3xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1858 | 0.0423 | yes |
| 2023-10-10_Cascades_CCv4_2_5xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1782 | 0.0406 | yes |
| 2023-10-10_Cascades_CCv4_2_1xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1757 | 0.0380 | yes |
| 2023-10-10_Cascades_CCv4_2_2xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1756 | 0.0387 | yes |
| 2023-10-10_Cascades_CCv4_2_6xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1746 | 0.0433 | yes |
| 2023-10-10_Cascades_CCv4_2_4xCsy4R_Pgu_1xiRFP720-eBFP2 | 0.1716 | 0.0552 | yes |
| 2023-10-10_Cascades_CCv4_2_CascadeCasEPgu_1xiRFP720-eB | 0.1706 | 0.0380 | yes |

In every worst case the full model (which saw cascades) predicts the same inputs far better — the signature of a generalization gap, not a column-order bug (a scramble would hurt the full model equally).

## Latent fragility found — and FIXED (was not triggered here)

`NetworkPrediction` consumes `predict_at` in **network order** (it never reorders inputs; `input_order` only permutes the *display* surface — see the comment at `networkprediction.py:952`). It has a structural anti-scramble guard (`predict_at_column_proteins`, asserts columns == `get_inverted_input_proteins()`), but `build_support_prediction` does **not** pass it, so the guard is bypassed.

This is **safe in the SI tables** (`input_order=None` → `reorder_plot_data_for_display` is a no-op → `_pred_support.x` stays in network order). The latent risk: with a non-null `input_order` **and no replicate group**, `_gts = [plot_data]` where `plot_data` is display-permuted (`reorder_plot_data_for_display` applies `x[:, order]`), so `_pred_support.x` would reach the model in display order while it's interpreted as network order. (With a replicate group, `_gts = _rep_runs` from DBSource stay in network order — so the support's column order would even depend on replicate presence.)

**Fix applied** (`biocomptools/jeanplot_panels/pipelines.py::build_support_prediction`): before predicting, realign `support.x` to the network's wired input order using its *declared* column identity (`_surface_input_names`), then pass `predict_at_column_proteins` so `NetworkPrediction`'s structural guard asserts it. This **self-heals** a display-permuted support (instead of silently corrupting) and turns any residual mismatch into a loud failure. It is a strict no-op when the support is already in network order (every current job, `input_order=None`).

Verified: re-rendering an Lc page after the fix is **pixel-identical** to the pre-fix output (guard passes, realign never triggers).

## How to reproduce

```
python paper-jobs/debug/cascade_input_order/audit.py A        # structural audit
python paper-jobs/debug/cascade_input_order/audit.py B --full   # prediction + scramble
python paper-jobs/debug/cascade_input_order/report.py           # this report
```
