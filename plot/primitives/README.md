# `plot/primitives/` — single-panel YAML presets

Drop-in panel bodies pre-wired with paper defaults (`vlims`, `xlims`,
`ylims`, `rescaler` — all from `common/skeleton.yaml`). Use inside a
`!Figure`'s `children` via `<<: !include`.

```yaml
figure: !Figure
  output_dir:  ${output_dir}
  output_file: ${output_file}
  layout: col
  children:
    - <<: !include file:$DIR/../../plot/primitives/smooth_2d_paper.yaml
      plot_data: ${_pd}
      xtitle:    ${get_pretty_axis_label(0, D)}
      ytitle:    ${get_pretty_axis_label(1, D)}
      vtitle:    ${D.output_name}
```

| File | Wraps | Defaults from |
|------|-------|---------------|
| `smooth_2d_paper.yaml` | `!SmoothPanel2D` | `common/skeleton.yaml` (`vlims/xlims/ylims`, `_shared_knn_grid`) |
| `cube_stack_paper.yaml` | `!CubeStackPanel` | `common/skeleton.yaml` + `${nslices}` |

The seed set is intentionally small. Most figures now use the
higher-level `!PaperSurface2D` / `!PaperCube3D` aliases from
`common/panels.yaml` (which also auto-derive `plot_data` and titles
from a `D` `PlotData`). Add a primitive here only when the panel-body
form keeps recurring across three or more figures with the same
paper-default styling.
