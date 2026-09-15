# Dracon Guidelines for `paper-jobs`

This directory should read like a small declarative language for paper
experiments, not like Python embedded in YAML. A good config exposes knobs,
names reusable building blocks, and composes those blocks with Dracon's native
mechanisms: `!include`, `!fn`, `!pipe`, `!each`, `!deferred`, selectors, and
layered merge operators.

## The layering spine (v2)

> Full doctrine + per-figure migration recipes: `refactors/plot_layer_v2/SPEC.md`.

A figure layers **deltas** onto shared building blocks via deep-merge — it does
not re-declare a flat wall of `!set_default`s that it then re-nests by hand.

- **`<<{+<}:` is the spine.** Recursive deep-merge, new-wins, keeps unspecified
  siblings. Override one nested leaf (`smooth_params: {radius: 0.15}`) and every
  sibling field is preserved. This is the single mechanism for "override a
  nested param".
- **Three override scopes, one mechanism each.** By component *type / role*
  across all figures → `common/theme.yaml` cascade, keyed by **type / `style_class`
  / `id` selector** (`SmoothPanel2D[id=prediction]`, `Table[style_class=topology-table]
  TableRow`, …). Per *figure* → the Figure's **`theme_overrides` attribute** (skeleton
  knob → `!PaperFigure`, deep-merged onto the theme at render). Per *subplot instance*
  → the template's `__extras__` pass-through.
- **Styling AND parameters are data in the cascade tree, NOT knobs.** (Full jeanplot
  doctrine: jeanplot/README.md "Everything is a selectable primitive".) Anything visual
  *or parametric* — colors, borders, corner radius, *and* `smooth_grid_params`, `vlims`,
  axis lims — is a jstyle rule in `theme.yaml`, keyed by selector.
  A builder emits **structure only** (it tags components a `style_class`); the cascade
  paints them. Never invent a flat `!set_default grid_lw / header_bg / …` surface and
  thread it through a Python `build(**kwargs)` — that flattens a tree into N params and
  loses the merge semantics. Look first: the component type probably already has a
  `Table:` / `PlotPanel:` block in `jeanplot/resources/themes/default.yaml` to extend.
- **Merge into a real attribute, not a magic `!define` reach-back.** Per-figure
  theme deltas go into `Figure.theme_overrides` (a typed attribute jeanplot merges via
  `merge_jstyle_rules`) — explicit path: skeleton knob → `!PaperFigure(theme_overrides=…)`
  → render merge. Do **not** resurrect the old `!define _theme_overrides` + a deep-nested
  `<<{+<}: !include var:_theme_overrides` hook reaching back into job scope; a value
  travelling through a named attribute beats one a distant file secretly pulls.
  (`_smooth_overrides` is different and legitimate: one shared smooth-params delta fanned
  into the three resolution-variant smooth grids — a parametrized base, not an
  unreachable late-included theme.)
- **`!set_default` = genuine scalar CLI knob only** (a path, a count, a `--mode`,
  a toggle). If nobody tunes it from the CLI it is not a `!set_default`: constants are
  plain merged keys, derived values are `!define`, **visuals are cascade rules**. The
  exception: overriding a *canonical config's existing* flat knobs
  (e.g. `design_configs/base.yaml`'s loss weights) is fine — that flat surface is
  a real owned interface. Inventing a *new* flat surface to re-nest yourself
  (the old `fig6/validate.yaml`, the old `table_style.yaml`) is the antipattern.
- **Roles:** *template* (a `!fn` constructor, layerable via `__extras__`),
  *fragment* (an includable mapping merged via `<<{+<}:`), *job* (a runnable
  file). Thin jobs, shared templates/fragments.

## Design Goals

- Make entrypoints small. They should choose datasets, models, outputs, and
  task variants, then delegate details to shared templates.
- Keep one source of truth for every shared list or policy: dataset sets,
  model specs, job wrappers, figure rows, panel fragments, and plot defaults.
- Prefer YAML data over expression strings. Use Python expressions for short
  indexing, metadata lookup, or simple conditionals; move larger construction
  logic into a vocabulary tag or a small imported helper.
- Compose with native nodes. Merge `!include`d mappings and selector subtrees
  directly instead of interpolating dicts into merge keys.
- Keep phase boundaries explicit. Composition builds the config tree;
  construction builds Python objects; resolution evaluates lazy `${...}` values.

## File Roles

- `common/*.yaml`: shared vocabulary, skeleton, theme, and panel templates
  (`panels.yaml` defines `!PaperFigure`, `!PaperSurface2D`, …). See `common/README.md`.
- `data/**/*.yaml`: named data sets and paper-level collections. Lists should
  live here, not in job launchers.
- `figures/figN/*.yaml`: per-figure entry points (run with `jeanplot`). Thin —
  pick model/data/mode, layer per-figure deltas, delegate to common/ + plot/.
- `plot/jobs/*.yaml`: reusable user-facing plotting entry points. Define inputs,
  output paths, toggles, and call composer templates.
- `plot/templates/*.yaml`: reusable figure/row composers (`!fn` constructors) that
  own layout and row-level defaults given input data.
- `plot/fragments/*.yaml`: optional presets that layer cleanly on top of an
  entry point via `<<{+<}:`.
- `*/broodmon/*.yaml` or `*.broodmon.yaml`: Broodmon execution plans. They
  should compose job vocabulary from `common/broodmon.yaml` and shared data
  lists from `data/`.

## Layering

Use propagated includes for vocabulary:

```yaml
<<(<): !include file:$DIR/../common/broodmon.yaml
```

Use plain includes for concrete data:

```yaml
validation_sets: !include file:$DIR/../../data/all_architectures/paper_validation_sets.yaml
```

Use selector includes when a config owns a subtree:

```yaml
histogram_params: !include pkg:biocomptools:configs/plot_config/default_plotconf_v2@callstack_params.histogram_params
```

Use native merge keys for layering:

```yaml
plot_config:
  <<: !include pkg:biocomptools:configs/plot_config/default_plotconf_v2
  <<{+<}:
    callstack_params:
      smooth_2d_params:
        xlims: ${xlims}
        ylims: ${ylims}
```

Do not use an interpolated dict as the right side of a merge key:

```yaml
# Avoid
<<: ${some_mapping}
```

## Defaults and Overrides

Use `!require` for inputs the caller must provide:

```yaml
!require dataset_file: "path to a NetworkSet or CleanupFilter YAML"
```

Use `!set_default` for public knobs that a CLI layer may override:

```yaml
!set_default output_dir: ${getenv("BIOCOMP_ROOT")}/Plots/dataset_summaries
!set_default row_height: 4.0
```

Use `!define` for derived values, private helpers, and values that should not
be overridden by later layers:

```yaml
!define dataset_name: ${dataset_file.rsplit('/', 1)[-1].rsplit('.', 1)[0]}
```

Keep defaults close to the template that owns them. If an entrypoint must see a
template default before including the template, move that default into a shared
vocabulary file rather than duplicating it silently.

## Building Vocabularies

Prefer named Dracon tags over repeated config shapes:

```yaml
!define PlotJob: !fn
  !require config: "plot config path"
  !set_default overrides: {}
  !CliJob
    executable: jeanplot
    config: ${config}
    overrides: ${overrides}
```

Call vocabulary tags declaratively:

```yaml
- !PlotJob
  config: plot/dataset_summary.yaml
  overrides:
    dataset_file: ${dataset_file}
```

Use `!fn:path` for small Python helpers that are genuinely logic, not
configuration. Keep helpers generic and reusable. A good helper turns a dense
Python expression into a named concept, such as `!PredictionPanels` or
`!PerNetworkMVPData`.

## Iteration and Conditionals

Use `!each` for generated lists and maps:

```yaml
figures:
  !each(plot_data) ${D}:
    - !deferred::reroot=true&clear_ctx=D
      !define plot_data: ${plot_data}
      <<: !include file:$DIR/figures/autofig_dataset_row.yaml
```

For optional list items, use `!if` directly on the item. When the condition is
false dracon drops the entry entirely (the list is shorter by one), and the
body's lazy `${...}` interpolations are only evaluated when the branch
survives, so you can reference runtime-only values inside a guarded item
without triggering them on the skipped branch:

```yaml
panels:
  - !if ${show_ground_truth}:
      kind: data
      plot_data: ${ground_truth_data}
      title: Ground Truth
  - !if ${show_prediction}:
      kind: data
      plot_data: ${predicted_data}
      title: Prediction
  - !if ${show_mvp_row}:
      kind: mvp
      mvp_data: ${_mvp_data}
```

Reserve `!each` for actual iteration (generating N items from a collection).
Do not use `!each(_) ${[1] if cond else []}` as a zero-or-one workaround —
`!if` is the direct form, tested cleanly for mixed true/false siblings and
lazy interpolations inside the bodies.

Caveat: if the list is under a `!define` and later consumed from another file
scope via a list comprehension that subscripts the items (for example
`[p['kind'] for p in panels]` inside an included template), the per-item
`!if` results can land as `LazyInterpolable` wrappers, which fail to
subscript. In that one narrow case, either force eager resolution in the
consumer, or keep the builder as a single `${... if cond else [] ...}`
expression so every dict is a resolved Python value. Direct-item `!if`
(for example `- !if ${show_mvp_global}:` at the top of `figures:`) is
unaffected.

If a condition starts to need multi-line Python list concatenation, it probably
deserves a vocabulary tag or helper.

### Sibling `!each` keys must each have a plain-sequence body

Several `!each` keys in one mapping splice their sequences together in source
order — but only while every body is a plain sequence. Nest an `!each` inside
one of them and the splice breaks, in one of two ways depending on order:

```yaml
# WORKS — both bodies are plain sequences, spliced in source order
items:
  !each(i) ${[1, 2]}:
    - "a${i}"
  !each(j) ${[3, 4]}:
    - "b${j}"                     # -> [a1, a2, b3, b4]

# SILENTLY WRONG — first body is a nested !each; the second key is DROPPED
items:
  !each(i) ${[1, 2]}:
    !each(k) ${['x']}:
      - "a${i}${k}"
  !each(j) ${[3, 4]}:
    - "b${j}"                     # -> [a1x, a2x]   (no b's, no error)

# ERRORS — same thing with the nesting on the second key
#   "!each with sequence value must be the only key in its mapping"
```

The silent case is the dangerous one: a whole block of generated jobs/panels
simply never appears. So a nested `!each` must be the **only** key in its
mapping. When you need a cross product *and* a sibling block, pre-flatten the
product into one tuple/dict per item and keep every loop single-level:

```yaml
!define _renders: ${[dict(t=t, a=a) for t in topologies for a in arms]}
jobs:
  !each(_j) ${_renders}:
    - !Job { name: "${_j['a']}_${_j['t']['name']}" }
  !each(_v) ${_videos}:
    - !Job { name: "${_v['a']}_video" }
```

Flattening also keeps the item accessible by name (`_j['a']`) instead of by
loop-variable nesting, which reads better at the use site.

## Deferred Runtime Values

Use `!deferred` when a branch needs runtime objects such as `FIG`, axes,
plot data, predictions, or values produced by another lazy object.

Use `reroot=true` when each expansion should behave like an independent figure
or job. Use `clear_ctx=...` to keep large objects out of nested contexts and
serialized task specs.

```yaml
- !deferred::reroot=true&clear_ctx=D&clear_ctx=pred
  !define predicted_data: ${d[2]}
  <<: !include file:$DIR/figures/autofig_dataset_row.yaml
```

Do not defer whole files by habit. Defer the smallest branch that needs runtime
context.

## Plotting Patterns

The preferred plotting shape is:

1. Entry file loads or selects data.
2. Entry file builds a small `panels` list.
3. Figure template owns layout, shared plot config, and row-level defaults.
4. Task fragments render individual panel kinds.

For row figures, `panels` is the extension point:

```yaml
!define panels:
  - kind: data
    plot_data: ${plot_data}
    title: Ground Truth
  - kind: mvp
    mvp_data: ${mvp_data}
```

Then the row template dispatches by kind:

```yaml
<<: !include "file:$DIR/tasks/${panel['kind']}_panel"
```

Adding a new panel kind should normally mean adding a panel template to
`common/panels.yaml` (or a composer in `plot/templates/`) and wiring it into the
`--mode` map in `common/plot_modes.yaml`, not editing every plotting entry point.

## Broodmon Patterns

Broodmon configs should describe the matrix of work, not shell strings. Use the
shared job vocabulary:

```yaml
<<(<): !include file:$DIR/../../common/broodmon.yaml

jobs:
  !each(ds) ${validation_sets}:
    - !BiocompPlotJob
      name: ${ds.name}
      config: plot/dataset_summary.yaml
      overrides:
        dataset_file: ${ds.path}
```

Keep model lists, dataset lists, and path policies outside the launcher. The
launcher should only combine them.

## Python in YAML

Short expressions are fine:

```yaml
!define stem: ${path.rsplit('/', 1)[-1].rsplit('.', 1)[0]}
```

Avoid large expression blocks that construct domain objects or assemble complex
lists:

```yaml
# Avoid unless there is no practical Dracon-level alternative
!define panels: "${
  ([{...}] if a else []) + ([{...}] if b else [])
}"
```

Better options, in order:

1. Express the data directly as YAML.
2. Build a reusable `!fn` vocabulary tag.
3. Use `!pipe` when values flow through named transformations.
4. Use `!fn:path` to call a small, tested Python helper.

## Comments

Comments should explain ownership, phase boundaries, and non-obvious
workarounds. Avoid decorative separators and comments that restate the YAML.

Good comments:

```yaml
# PlotConfig injection loses to explicit task kwargs, so this task receives the
# composed leaf params directly.
```

Avoid comments that age into policy:

```yaml
# Inline because shared vocab is broken.
```

If a workaround mentions a Dracon bug, keep a minimal repro in
`../dracon/bugs` while it is active. If current Dracon no longer reproduces it,
remove the workaround comment or rewrite it as historical context.

## Validation Checklist

Before landing a config refactor:

1. Run `dracon show` or the owning CLI's config printer on the smallest target.
2. Run `broodmon config validate` for Broodmon launchers.
3. Check that every public knob still works from `++name=value`.
4. Check that shared lists come from `data/` or `common/`, not copied literals.
5. Search for large `${ ... }` blocks and ask whether they want a named tag.
6. Search for stale paths and raw shell strings.
7. Keep generated output out of the config diff.

Useful searches:

```bash
rg -n 'run: >-|commands:|!broodmon\\.Broodmon' --glob '*.yaml'
rg -n '\\$\\{[^{]*for |\\$\\{[^{]*if .* else' --glob '*.yaml'
rg -n 'dracon/bug|broodmon.*bug|TODO|FIXME' --glob '*.yaml'
```

The goal is not to eliminate every expression. The goal is that the YAML tells
the story of the experiment, and the few expressions that remain are small,
local, and obvious.
