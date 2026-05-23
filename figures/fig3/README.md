# `figures/fig3/` — uORF tuning matrix (single-node)

Per-ERN matrix-heatmap entry points. The five tagged matrix YAMLs share
a structure via `_matrix_base.yaml` and only differ in which ERN
(Pgu / CasE / Csy4) and which model are pinned.

| Entry point | ERN |
|---|---|
| `matrix_pgu.yaml` | Pgu |
| `matrix_case.yaml` | CasE |
| `matrix_csy4.yaml` | Csy4 |
| `matrix_pgu_MANUAL.yaml` | Pgu, custom annotated cells |
| `matrix_pgu_withoutRMSE.yaml` | Pgu, hide per-cell RMSE |
| `uorfmatrix.yaml` | General entry point — pick ERN via `++ern_name=Pgu\|CasE\|Csy4` |
| `_matrix_base.yaml` | Shared body, included by the per-ERN files above |
