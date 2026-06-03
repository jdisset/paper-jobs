# Deploy → roy (GPU training server)

One command pushes your **local working tree** of every biocomp repo to the GPU box
and guarantees it is ready to train. SSOT lives in [`manifest.yaml`](manifest.yaml);
the driver is [`sync.py`](sync.py) (stdlib + PyYAML only — it deliberately depends on
nothing it deploys, so it still works when the stack is broken).

```bash
paper-jobs/deploy/roy preflight     # ssh + conda + GPU + DB are healthy
paper-jobs/deploy/roy sync          # rsync every repo; reinstall repos whose packaging changed
paper-jobs/deploy/roy check         # imports + GPU + a dataset selector resolve on the remote
paper-jobs/deploy/roy run -- biocomp-train +paper-jobs/train/generalization/start.yaml ++training_set_file=… ++seed=1
paper-jobs/deploy/roy run -- broodmon +paper-jobs/train/generalization/run.yaml   # parallel sweep (TUI)
```

`roy` is a thin wrapper for `python sync.py`. Run it from anywhere; it uses whatever
`python` is active (any biocomp env has PyYAML).

## What gets deployed

7 repos → `roy:/home/jean/Code/biocompiler/<dest>`, each already an **editable install**
in roy's conda env `py311`, so synced `.py` changes take effect with no reinstall:

| repo | local source | remote dest |
|---|---|---|
| dracon | `Weiss/dracon` | `dracon` |
| calibrie | `Weiss/calibrie` | `calibrie` |
| jeanplot | `Weiss/jeanplot` | `jeanplot` |
| broodmon | `Weiss/broodmonv1` ⚠ | `broodmon` |
| biocomp | `biocompiler/biocomp` | `biocomp` |
| biocomp-tools | `biocompiler/biocomp-tools` | `biocomp-tools` |
| paper-jobs | `biocompiler/paper-jobs` | `paper-jobs` |

⚠ The broodmon source is `broodmonv1` (the `broodmon_*` dirs in `Weiss/` are stale
decoys — `broodmonv1` is the one pip-installed locally).

## How it stays correct

- **rsync auto-detect.** Prefers a modern rsync 3.x (`brew install rsync`) for the full
  feature set; falls back to macOS openrsync with a conservative flag set. Both ends
  end up on rsync 3.x in the normal setup.
- **Editable installs.** Code changes need no reinstall. `sync` reinstalls a repo
  **only** when its `pyproject.toml`/`setup.*` changed (detected by sha256 compare,
  rsync-agnostic), so new entry points / dep changes land. Force with `roy install`.
- **Explicit remote env.** roy's `BIOCOMP_*` vars live in its `~/.zshrc`, which a
  non-login ssh shell does **not** source. `manifest.yaml`'s `remote.env` re-exports
  them before every command — the SSOT for the remote training environment. Every
  remote command runs `conda activate py311 && cd <root> && export …`.
- **Excludes = SSOT for "not deployed."** Caches, `.git`, build artifacts (`tuner-ui/`,
  `__cache/`), example data, and output files (`*.png`, `*.pdf`, `out/`, `logs/`).
  Edit `rsync.exclude_*` in the manifest to change what ships.

## Safety: `--delete` is opt-in

Default `sync` is **additive** — it never removes remote files. roy's repos are git
checkouts that may sit on different commits than your local tree, so an exact mirror
could remove remote-only files. Use `--delete` for an exact mirror when you want it;
`.git/` is always excluded, so any removed working-tree file is recoverable on roy with
`git restore`. Preview first:

```bash
paper-jobs/deploy/roy sync --dry-run --delete --repos paper-jobs
```

Because deploy overlays your working tree onto roy without touching `.git`, `git status`
on roy will look dirty after a sync. That is expected — roy runs the synced files, not
its own git HEAD.

## Commands

| command | does |
|---|---|
| `preflight` | ssh reachable · conda/python · `jax.devices()` (GPU) · DB file present |
| `sync` | rsync all repos (parallel); auto-reinstall on packaging change. Flags: `--repos a,b`, `--dry-run`, `--delete`, `--no-install` |
| `install` | force `pip install -e <repo> --no-deps` on the remote (`--repos` to subset) |
| `check` | remote imports of all 6 packages + `jax.devices()` + `biocomp-check` on `check_dataset` (proves DB + selectors resolve) |
| `run -- <cmd>` | run any command in the full remote training env (TTY by default for broodmon; `--no-tty` for non-interactive) |

## Typical loop

```bash
paper-jobs/deploy/roy sync                                   # push local changes
paper-jobs/deploy/roy run -- broodmon +paper-jobs/train/<job>/run.yaml   # launch the sweep
# outputs land in roy's $BIOCOMP_ROOT/Training/raw (Dropbox-synced back to you)
```

## Gotchas captured here

- **GPU driver/library mismatch** (`Failed to initialize NVML: Driver/library version
  mismatch`, `jax.devices()` → CPU): an unattended `apt` upgrade bumped the userspace
  driver but the old kernel module is still loaded. Fix = **reboot roy** (`/var/run/reboot-required`
  will be set). `preflight` warns when no CUDA device is visible.
- **No `sqlite3` CLI on roy** — query the DB via `python` + the `sqlite3` module instead.
- **macOS default rsync is openrsync** (2.6.9-compatible) with a partial flag set;
  `brew install rsync` gives the real 3.x. `sync.py` handles either.
- The active DB is Dropbox-synced (`biocomp_newnet.sqlite`); make sure Dropbox has
  finished syncing new experiments before training on them. `roy check` confirms a
  given selector resolves on the remote.
