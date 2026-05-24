# paper-jobs/archive — Browsable companion archive

Builds a static-HTML companion site for the manuscript: networks, models,
predictions, designed circuits — all from existing paper-jobs artifacts.
Zero-server, Zenodo + GitHub Pages friendly, works from `file://`.

## Quick start

```bash
# One-shot full build (extract + collect + render + stage)
paper-jobs/archive/build.py

# Serve locally
cd $BIOCOMP_ROOT/archive_build && python -m http.server 8000
open http://localhost:8000
```

Output lives at `$BIOCOMP_ROOT/archive_build/` (gitignored). Re-running is
idempotent: only stale/missing assets are re-emitted (mtime check).

## Layout

```
paper-jobs/archive/
├── build.py            top-level orchestrator (4 phases)
├── tours/              curated permalink sequences
│   ├── fig4_progressive.yaml
│   └── fig6_design.yaml
├── site/               static frontend (Preact + htm, no build step)
│   ├── index.html
│   ├── app.js
│   ├── style.css
│   └── vendor/         preact, preact-hooks, htm (vendored ESM)
└── release.py          package archive_build/ for Zenodo + gh-pages
```

Phases delegate to CLI entry points from `biocomptools.archive`:
`biocomp-archive-extract` (extract), the `collect_static` /
`render_pdf` modules (collect / render), and the static site under
`site/`.

Python helpers live in `biocomp-tools/biocomptools/archive/`:

| Module             | Phase    | What it does                                                |
|--------------------|----------|-------------------------------------------------------------|
| `extract.py`       | extract  | Walks paper-jobs/models, topology_classes, metrics.csv, design/selected_runs, archive/tours → `archive_build/data/index.json` |
| `collect_static.py`| collect  | Copies SVG/PNG from `analysis/generalization/figures_out/`; pdftoppm-converts the rest. Same for `design/selected_runs/{mit_i,mit_t,mit_m}/`. |
| `render_pdf.py`    | render   | Parallel pdftoppm conversion of the ~30K prediction PDFs referenced by metrics.csv to per-(model,network) tile PNGs. |

## Build output

```
$BIOCOMP_ROOT/archive_build/
├── index.html
├── app.js
├── style.css
├── vendor/
├── data/
│   └── index.json
└── assets/
    ├── predictions/<model>/<net_id>.png       (~30K tiles)
    ├── design/<mit_x>/{circuit,network,prediction,validation,summary}.png
    └── analysis/{shapley,heatmap,heatmap_class}_*_{full,coarse,l_focused}_regression.{svg,png}
```

## Re-running phases selectively

```bash
# extract index only (fast, ~5s)
paper-jobs/archive/build.py --only extract

# static asset collection only
paper-jobs/archive/build.py --only collect

# re-render all predictions (only stale ones)
paper-jobs/archive/build.py --only render -j 16

# everything except the expensive render phase
paper-jobs/archive/build.py --skip render
```

## How the index.json drives the site

The static site reads exactly one JSON: `data/index.json`. Every page is a
view over that document:

- `/networks/` reads `idx.networks` (~480 entries)
- `/models/` heatmap reads `idx.heatmap.cells` (~373 entries)
- `/predictions/<m>/<n>` reads `idx.predictions[]` filtered to the pair
- `/design/<k>` reads `idx.design[k]`
- `/tours/<t>` reads `idx.tours[t]`

This means schema additions are one-edit: extend `extract.py` to emit the
new field, the site picks it up on next page refresh.

## Releasing

```bash
# Tarball for Zenodo deposit
paper-jobs/archive/release.py            # → $BIOCOMP_ROOT/paper-archive-YYYY-MM-DD.tar.gz

# Stage to gh-pages worktree (does not push)
paper-jobs/archive/release.py --gh-pages
```

## Knobs worth knowing about

- **DPI of rendered prediction tiles** (`biocomp-archive-render --dpi N`).
  Default is 80, giving ~80 KB/tile → ~2.5 GB total for 30K predictions.
  - `--dpi 60`: smaller (~50 KB/tile, ~1.5 GB total), thumbnails-only quality
  - `--dpi 110`: sharper (~280 KB/tile, ~8 GB total), looks great at full zoom
- **Parallel workers** (`-j N`): default = CPU count. pdftoppm is CPU-bound.

If you've already rendered at one DPI and want to re-render at another, the
mtime check won't pick that up — `find $BIOCOMP_ROOT/archive_build/assets/predictions/ -name "*.png" -delete`
first.

## What's NOT in v1

- Sample-efficiency (Fig 3) uORF-matrix models. Has no pre-existing
  prediction PDFs on disk — would require running the matrix
  prediction logger for each replicate. Deferred to v2.
