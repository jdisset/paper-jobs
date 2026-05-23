# `plot/primitives/` — single-panel YAML presets

Drop-in panel bodies pre-wired with paper defaults (vlims, xlims,
ylims, rescaler). Drop into a `!Figure`'s `children:` list via
`<<: !include`.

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
| `smooth_2d_paper.yaml` | `!SmoothPanel2D` | `common/paper_latent.yaml` (vlims/xlims/ylims) |
| `cube_stack_paper.yaml` | `!CubeStackPanel` | `common/paper_latent.yaml` + `${nslices}` |

The seed set is intentionally small. Add more primitives here as the
need recurs (rather than copying the same panel body into multiple
figures). A primitive earns its place when it shows up in three or
more figures with the same paper-default styling.
