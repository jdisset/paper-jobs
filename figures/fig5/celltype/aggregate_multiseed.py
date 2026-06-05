#!/usr/bin/env python3
"""Aggregate multi-seed joint runs: mean ± std of held-out-line-B eRMSE per direction,
vs the L1 zero-shot baseline. Usage: python aggregate_multiseed.py <eval_remaining_dir>
"""
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

base = Path(sys.argv[1])
L1 = {"ARPE": 0.0260, "CHO": 0.0309}  # pristine base zero-shot, per line
LINES = ("HEK", "ARPE", "CHO")


def line_of(name: str) -> str:
    up = name.upper()
    return next((ln for ln in LINES if ln in up), "?")


# direction (la, lb) -> [held-out-B mean eRMSE per seed]
seeds: dict[tuple[str, str], list[float]] = defaultdict(list)
for sj in sorted(base.glob("joint_*_lr0p005_s*/**/stats.json")):
    run = sj.relative_to(base).parts[0]
    m = re.match(r"joint_([a-z0-9]+?)_([a-z0-9]+?)_lr0p005_s", run)
    if not m:
        continue
    la, lb = m.group(1), m.group(2)
    heldout = "ARPE" if lb.startswith("arpe") else "CHO"
    vals = [
        n["ermse_latent"]
        for n in json.loads(sj.read_text())["networks"]
        if line_of(n.get("network_name", "")) == heldout and isinstance(n.get("ermse_latent"), (int, float))
    ]
    if vals:
        seeds[(la, lb, heldout)].append(statistics.mean(vals))

for (la, lb, ho), means in sorted(seeds.items()):
    mu = statistics.mean(means)
    sd = statistics.pstdev(means) if len(means) > 1 else 0.0
    l1 = L1[ho]
    pts = ", ".join(f"{v:.4f}" for v in sorted(means))
    print(
        f"{la:>6}->{lb:<7} held-out {ho:4s} | n={len(means)} | {mu:.4f} ± {sd:.4f} "
        f"| vs L1 {l1:.4f} = {(mu - l1) / l1 * 100:+.0f}% | seeds: [{pts}]"
    )
