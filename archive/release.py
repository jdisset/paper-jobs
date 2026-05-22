#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Package the built archive for distribution.

Two outputs:
  - a tar.gz suitable for Zenodo upload
  - (optional) a push to a `gh-pages` branch in a sibling git worktree

Usage:
  paper-jobs/archive/release.py [--build-dir DIR] [--out PATH] [--gh-pages]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import date
from pathlib import Path


def default_build_dir() -> Path:
    root = os.environ.get("BIOCOMP_ROOT")
    if not root:
        sys.exit("BIOCOMP_ROOT not set — pass --build-dir explicitly.")
    return Path(root) / "archive_build"


def make_tarball(build_dir: Path, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_path, "w:gz") as tf:
        tf.add(build_dir, arcname="paper-archive")
    return out_path


def push_gh_pages(build_dir: Path, repo_root: Path, branch: str = "gh-pages") -> None:
    """Push the built archive to a gh-pages branch in a temporary worktree."""
    worktree = repo_root / ".gh-pages-worktree"
    if worktree.exists():
        shutil.rmtree(worktree)
    # Create or update the branch
    try:
        subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--verify", branch],
            check=True, capture_output=True,
        )
    except subprocess.CalledProcessError:
        # Orphan branch
        subprocess.run(
            ["git", "-C", str(repo_root), "worktree", "add", "--orphan", "-b", branch, str(worktree)],
            check=True,
        )
    else:
        subprocess.run(
            ["git", "-C", str(repo_root), "worktree", "add", str(worktree), branch],
            check=True,
        )

    # Clear existing content (except .git) and copy build_dir
    for entry in worktree.iterdir():
        if entry.name == ".git":
            continue
        if entry.is_dir():
            shutil.rmtree(entry)
        else:
            entry.unlink()
    subprocess.run(["rsync", "-a", f"{build_dir}/", f"{worktree}/"], check=True)
    (worktree / ".nojekyll").touch()

    subprocess.run(["git", "-C", str(worktree), "add", "-A"], check=True)
    msg = f"archive build {date.today().isoformat()}"
    subprocess.run(["git", "-C", str(worktree), "commit", "-m", msg], check=False)
    print(f"\nTo push: git -C {worktree} push origin {branch}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build-dir", type=Path, default=None,
                   help="Path to archive_build (default: $BIOCOMP_ROOT/archive_build)")
    p.add_argument("--out", type=Path, default=None,
                   help="Output tarball path (default: $BIOCOMP_ROOT/paper-archive-<date>.tar.gz)")
    p.add_argument("--gh-pages", action="store_true",
                   help="Also stage the build into a gh-pages worktree (does not push)")
    p.add_argument("--repo", type=Path, default=Path.cwd(),
                   help="Repo root for gh-pages worktree (default: cwd)")
    args = p.parse_args()

    build = args.build_dir or default_build_dir()
    assert build.is_dir(), f"build-dir not a directory: {build}"
    index = build / "data" / "index.json"
    assert index.exists(), f"missing {index} — run biocomp-archive-extract first"

    today = date.today().isoformat()
    out = args.out or (build.parent / f"paper-archive-{today}.tar.gz")
    tarball = make_tarball(build, out)
    size_mb = tarball.stat().st_size / 1024 / 1024
    print(f"wrote tarball: {tarball} ({size_mb:.1f} MB)")

    if args.gh_pages:
        push_gh_pages(build, args.repo)


if __name__ == "__main__":
    main()
