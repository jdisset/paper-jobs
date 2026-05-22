#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Top-level orchestrator for the paper-archive build.

Runs the four phases in order:
  1. extract       — build data/index.json from paper-jobs sources
  2. collect       — copy/convert static design + analysis assets
  3. render        — pdftoppm fanout converting prediction PDFs to PNG
  4. stage-site    — rsync site/* into archive_build/

Idempotent. Each phase skips work already done (mtime check).

Usage:
  paper-jobs/archive/build.py                  # full build
  paper-jobs/archive/build.py --skip render    # everything except predictions
  paper-jobs/archive/build.py --only render    # only re-render predictions
  paper-jobs/archive/build.py -j 16            # parallel render workers
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
ARCHIVE = THIS.parent
PAPER_JOBS = ARCHIVE.parent
SITE = ARCHIVE / "site"

PHASES = ["extract", "collect", "render", "stage-site"]


def build_dir() -> Path:
    root = os.environ.get("BIOCOMP_ROOT")
    if not root:
        sys.exit("BIOCOMP_ROOT not set")
    return Path(root) / "archive_build"


def run(cmd: list[str], **kw) -> None:
    print(f"$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True, **kw)


def phase_extract() -> None:
    run(["biocomp-archive-extract"])


def phase_collect() -> None:
    run(["biocomp-archive-collect"])


def phase_render(jobs: int) -> None:
    run(["biocomp-archive-render", "--jobs", str(jobs)])


def phase_stage_site(build: Path) -> None:
    if not SITE.is_dir():
        sys.exit(f"site dir missing: {SITE}")
    build.mkdir(parents=True, exist_ok=True)
    run(["rsync", "-a", "--delete",
         "--exclude=/data", "--exclude=/assets",
         f"{SITE}/", f"{build}/"])


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--only", action="append", choices=PHASES, default=[],
                   help="only run these phase(s); repeatable")
    p.add_argument("--skip", action="append", choices=PHASES, default=[],
                   help="skip these phase(s); repeatable")
    p.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 4,
                   help="parallel workers for render phase")
    args = p.parse_args()

    selected = args.only or PHASES
    selected = [p_ for p_ in selected if p_ not in args.skip]

    build = build_dir()
    for ph in selected:
        if ph == "extract":
            phase_extract()
        elif ph == "collect":
            phase_collect()
        elif ph == "render":
            phase_render(args.jobs)
        elif ph == "stage-site":
            phase_stage_site(build)
    print(f"\nbuild complete: {build}")
    print(f"serve: cd '{build}' && python -m http.server 8000")


if __name__ == "__main__":
    main()
