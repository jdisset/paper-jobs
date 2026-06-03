#!/usr/bin/env python3
"""Deploy the biocompiler stack to the GPU training server. SSOT: manifest.yaml.

Stdlib + PyYAML only, on purpose: this tool must run even when the thing it deploys
is broken. It pushes each repo's working tree (rsync over ssh), reinstalls only the
repos whose packaging changed, and verifies the remote is ready to train.

  ./roy preflight              ssh + conda + GPU + DB health
  ./roy sync [--dry-run]       push every repo, reinstall on pkg change
  ./roy sync --repos biocomp,paper-jobs
  ./roy install [--repos ...]  force `pip install -e` on the remote
  ./roy check                  imports + GPU + a dataset selector resolve
  ./roy run -- broodmon +paper-jobs/train/generalization/run.yaml
"""

import argparse
import hashlib
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import yaml

MANIFEST_DIR = Path(__file__).resolve().parent
PKG_FILES = ("pyproject.toml", "setup.py", "setup.cfg")
C = {"ok": "\033[32m", "warn": "\033[33m", "fail": "\033[31m", "dim": "\033[2m", "_": "\033[0m"}


def tag(kind: str, msg: str) -> str:
    return f"{C[kind]}[{kind}]{C['_']} {msg}"


# ── config ────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Repo:
    name: str
    local: Path
    dest: str


@dataclass(frozen=True)
class Config:
    host: str
    root: str
    conda_sh: str
    conda_env: str
    env: dict[str, str]
    repos: list[Repo]
    exclude_global: list[str]
    exclude_per_repo: dict[str, list[str]]
    check_dataset: str

    def excludes(self, repo: Repo) -> list[str]:
        return [*self.exclude_global, *self.exclude_per_repo.get(repo.name, [])]


def load_config(manifest: Path) -> Config:
    m = yaml.safe_load(manifest.read_text())
    r = m["remote"]
    repos = []
    for d in m["repos"]:
        local = (manifest.parent / d["local"]).resolve()
        if not local.is_dir():
            sys.exit(tag("fail", f"repo '{d['name']}' local path missing: {local}"))
        repos.append(Repo(d["name"], local, d["dest"]))
    rs = m["rsync"]
    return Config(
        host=r["host"],
        root=r["root"],
        conda_sh=r["conda_sh"],
        conda_env=r["conda_env"],
        env=r.get("env", {}),
        repos=repos,
        exclude_global=rs.get("exclude_global", []),
        exclude_per_repo=rs.get("exclude_per_repo", {}),
        check_dataset=m["check_dataset"],
    )


# ── remote exec ───────────────────────────────────────────────────────────────


def _inner(cfg: Config, script: str) -> str:
    exports = "\n".join(f"export {k}={shlex.quote(str(v))}" for k, v in cfg.env.items())
    return (
        f"set -eo pipefail\n"
        f"source {cfg.conda_sh}\n"
        f"conda activate {cfg.conda_env}\n"
        f"cd {shlex.quote(cfg.root)}\n"
        f"{exports}\n"
        f"{script}"
    )


def ssh(cfg: Config, script: str, tty: bool = False, capture: bool = False, check: bool = True):
    remote = "bash -lc " + shlex.quote(_inner(cfg, script))
    cmd = ["ssh", *(["-t"] if tty else []), cfg.host, remote]
    r = subprocess.run(cmd, text=True, capture_output=capture)
    if check and r.returncode != 0:
        out = (r.stderr or "") + (r.stdout or "") if capture else ""
        sys.exit(tag("fail", f"remote command failed (rc={r.returncode}). {out.strip()}"))
    return r


# ── rsync ─────────────────────────────────────────────────────────────────────


def pick_rsync() -> tuple[str, bool]:
    """Return (binary, is_modern). Prefer a rsync 3.x (brew); fall back to system."""
    for cand in ("/opt/homebrew/bin/rsync", "/usr/local/bin/rsync", "rsync"):
        try:
            out = subprocess.run([cand, "--version"], capture_output=True, text=True).stdout
        except FileNotFoundError:
            continue
        if "version 3." in out:
            return cand, True
    return "/usr/bin/rsync", False  # macOS openrsync: conservative flag set


def rsync_repo(cfg: Config, repo: Repo, rb: str, modern: bool, dry: bool, delete: bool) -> str:
    src = f"{repo.local}/"
    dst = f"{cfg.host}:{cfg.root}/{repo.dest}/"
    flags = ["-azh", "--info=stats1,name0"] if modern else ["-a"]
    args = [rb, *flags, "-e", "ssh"]
    if dry:
        args.append("--dry-run")
    if delete:
        args.append("--delete")
    for e in cfg.excludes(repo):
        args += ["--exclude", e]
    args += [src, dst]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        return tag("fail", f"{repo.name}: rsync rc={r.returncode}\n{r.stderr.strip()}")
    stats = next((ln for ln in r.stdout.splitlines() if "Number of regular files" in ln), "")
    xfer = next((ln for ln in r.stdout.splitlines() if "Number of files transferred" in ln), "")
    detail = (xfer or stats).split(":", 1)[-1].strip() if (xfer or stats) else "synced"
    return tag("ok", f"{repo.name:14s} {C['dim']}{detail}{C['_']}")


# ── packaging-change detection (rsync-agnostic) ───────────────────────────────


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "-"


def local_pkg_hashes(cfg: Config) -> dict[str, str]:
    return {f"{repo.name}/{f}": _sha(repo.local / f) for repo in cfg.repos for f in PKG_FILES}


def remote_pkg_hashes(cfg: Config) -> dict[str, str]:
    lines = "\n".join(
        f"echo {repo.name}/{f} $(sha256sum {shlex.quote(cfg.root + '/' + repo.dest + '/' + f)} "
        f"2>/dev/null | cut -d' ' -f1)"
        for repo in cfg.repos
        for f in PKG_FILES
    )
    out = ssh(cfg, lines, capture=True).stdout
    h = {}
    for ln in out.splitlines():
        parts = ln.split()
        if len(parts) == 2:
            h[parts[0]] = parts[1]
        elif len(parts) == 1:
            h[parts[0]] = "-"
    return h


def repos_needing_install(cfg: Config, before: dict[str, str], local: dict[str, str]) -> list[Repo]:
    changed = {k for k, v in local.items() if before.get(k, "-") != v}
    names = {k.split("/")[0] for k in changed}
    return [r for r in cfg.repos if r.name in names]


def pip_install(cfg: Config, repos: list[Repo]) -> None:
    if not repos:
        return
    print(tag("warn", f"packaging changed -> reinstalling: {', '.join(r.name for r in repos)}"))
    for repo in repos:
        path = shlex.quote(f"{cfg.root}/{repo.dest}")
        ssh(cfg, f"pip install -e {path} --no-deps -q && echo '  installed {repo.name}'", tty=False)


# ── commands ──────────────────────────────────────────────────────────────────


def cmd_preflight(cfg: Config, _: argparse.Namespace) -> int:
    if (
        subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", cfg.host, "true"]
        ).returncode
        != 0
    ):
        print(tag("fail", f"cannot ssh to {cfg.host}"))
        return 1
    print(tag("ok", f"ssh {cfg.host}"))
    probe = (
        'python -c "import sys; print(\'python\', sys.version.split()[0])"; '
        'python -c "import jax; print(\'gpu\', jax.devices())"; '
        f"test -f {shlex.quote(cfg.env.get('BIOCOMP_SQLITE_DB_PATH', ''))} "
        '&& echo "db present" || echo "db MISSING"'
    )
    out = ssh(cfg, probe, capture=True, check=False).stdout
    for ln in out.splitlines():
        kind = "fail" if "MISSING" in ln else ("warn" if "CpuDevice" in ln else "ok")
        print(tag(kind, ln))
    if "CudaDevice" not in out:
        print(tag("warn", "no CUDA device visible -- training will fall back to CPU"))
    return 0


def cmd_sync(cfg: Config, a: argparse.Namespace) -> int:
    repos = _select(cfg, a.repos)
    rb, modern = pick_rsync()
    print(
        tag("ok" if modern else "warn", f"rsync: {rb} ({'3.x' if modern else 'openrsync/legacy'})")
    )
    before = {} if a.dry_run else remote_pkg_hashes(cfg)
    print(
        tag(
            "ok",
            f"{'dry-run ' if a.dry_run else ''}syncing {len(repos)} repos -> {cfg.host}:{cfg.root}",
        )
    )
    if a.delete:
        print(tag("warn", "--delete: remote files absent locally will be removed (.git preserved)"))
    with ThreadPoolExecutor(max_workers=min(8, len(repos))) as ex:
        for line in ex.map(lambda r: rsync_repo(cfg, r, rb, modern, a.dry_run, a.delete), repos):
            print(line)
    if a.dry_run:
        print(tag("warn", "dry-run: no packaging reinstall performed"))
        return 0
    if not a.no_install:
        pip_install(cfg, repos_needing_install(cfg, before, local_pkg_hashes(cfg)))
    return 0


def cmd_install(cfg: Config, a: argparse.Namespace) -> int:
    pip_install(cfg, _select(cfg, a.repos))
    print(tag("ok", "install done"))
    return 0


def cmd_check(cfg: Config, _: argparse.Namespace) -> int:
    mods = ["dracon", "calibrie", "jeanplot", "broodmon", "biocomp", "biocomptools"]
    py = (
        "import importlib, jax; "
        + "; ".join(f"importlib.import_module('{m}')" for m in mods)
        + f"; print('imports OK:', {mods}); print('gpu:', jax.devices())"
    )
    print(tag("ok", "remote imports + GPU:"))
    ssh(cfg, f'python -c "{py}"', tty=False)
    print(tag("ok", f"resolving dataset {cfg.check_dataset}:"))
    ssh(cfg, f"biocomp-check --dataset {shlex.quote(cfg.check_dataset)}", tty=False, check=False)
    return 0


def cmd_run(cfg: Config, a: argparse.Namespace) -> int:
    if not a.cmd:
        sys.exit(tag("fail", "nothing to run: ./roy run -- <command...>"))
    ssh(cfg, " ".join(a.cmd), tty=not a.no_tty, check=False)
    return 0


def _select(cfg: Config, spec: str | None) -> list[Repo]:
    if not spec:
        return cfg.repos
    want = {s.strip() for s in spec.split(",")}
    chosen = [r for r in cfg.repos if r.name in want]
    if unknown := want - {r.name for r in chosen}:
        sys.exit(tag("fail", f"unknown repos: {unknown}. known: {[r.name for r in cfg.repos]}"))
    return chosen


# ── cli ───────────────────────────────────────────────────────────────────────


def main() -> int:
    p = argparse.ArgumentParser(prog="roy", description=__doc__)
    p.add_argument("--manifest", type=Path, default=MANIFEST_DIR / "manifest.yaml")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("preflight", help="ssh + conda + GPU + DB health").set_defaults(fn=cmd_preflight)

    s = sub.add_parser("sync", help="rsync repos, reinstall on packaging change")
    s.add_argument("--repos", help="comma-separated subset")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument(
        "--delete",
        action="store_true",
        help="exact mirror: remove remote files absent locally (git-recoverable)",
    )
    s.add_argument("--no-install", action="store_true", help="skip auto pip reinstall")
    s.set_defaults(fn=cmd_sync)

    s = sub.add_parser("install", help="force pip install -e on the remote")
    s.add_argument("--repos", help="comma-separated subset")
    s.set_defaults(fn=cmd_install)

    sub.add_parser("check", help="imports + GPU + dataset resolve").set_defaults(fn=cmd_check)

    s = sub.add_parser("run", help="run a command on the remote in the training env")
    s.add_argument("--no-tty", action="store_true", help="no pseudo-tty (for non-interactive)")
    s.add_argument("cmd", nargs=argparse.REMAINDER, help="-- <command...>")
    s.set_defaults(fn=cmd_run)

    a = p.parse_args()
    if a.command == "run" and a.cmd and a.cmd[0] == "--":
        a.cmd = a.cmd[1:]
    cfg = load_config(a.manifest)
    return a.fn(cfg, a)


if __name__ == "__main__":
    sys.exit(main())
