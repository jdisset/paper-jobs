#!/usr/bin/env python3
"""SSOT analysis for the cell-type transfer campaign. Reads an eval_<set> dir (subdir per
model run, each with stats.json), groups seeds (strips trailing _s<N>), and prints per-model
ALL eRMSE mean±std + simple(2-input)/complex(3-input) split + optional per-circuit. Deterministic
eval (seed=0, disable_variational), so one stats.json per model is the canonical number.

  python parse_eval.py <eval_dir> [--line ARPE19|CHO|HEK293FT] [--percircuit]
"""

import argparse
import json
import os
import re
import statistics as st
from collections import defaultdict
from glob import glob

from celltype_parse import arch_of, parse_net


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return st.mean(xs) if xs else float("nan")


def load(modeldir, line):
    # one model run can accumulate multiple <signature>/stats.json over time (re-evals with a
    # different pickle to the same dir); only the NEWEST signature is current — never mix them.
    sjs = glob(f"{modeldir}/**/stats.json", recursive=True)
    if not sjs:
        return {}
    sj = max(sjs, key=os.path.getmtime)
    out = {}
    for n in json.load(open(sj))["networks"]:
        cl, circuit, ni = parse_net(n.get("network_name", ""))
        if line and cl != line:
            continue
        out[circuit] = (ni, n.get("ermse_latent"))
    return out


def group_key(name):
    return re.sub(r"_s\d+$", "", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_dir")
    ap.add_argument("--line", default="")
    ap.add_argument("--percircuit", action="store_true")
    a = ap.parse_args()

    subdirs = [d for d in sorted(glob(f"{a.eval_dir}/*")) if os.path.isdir(d)]
    groups = defaultdict(list)
    for d in subdirs:
        groups[group_key(os.path.basename(d))].append(d)

    print(f"== {a.eval_dir}  (line={a.line or 'all'}) ==")
    print(f"  {'model':42s} {'n':>2}  {'ALL':>8} {'±std':>7}   {'simple':>7} {'complex':>7}")
    summary = {}
    for key in sorted(groups):
        per_seed, allc, nin = [], defaultdict(list), {}
        for d in groups[key]:
            data = load(d, a.line)
            if not data:
                continue
            per_seed.append(mean([e for _, e in data.values()]))
            for c, (ni, e) in data.items():
                allc[c].append(e)
                nin[c] = ni
        if not per_seed:
            continue
        allm = mean(per_seed)
        sd = st.pstdev(per_seed) if len(per_seed) > 1 else 0.0
        simp = mean([mean(v) for c, v in allc.items() if nin.get(c) == 2])
        comp = mean([mean(v) for c, v in allc.items() if nin.get(c) == 3])
        summary[key] = (len(per_seed), allm, sd, simp, comp, {c: mean(v) for c, v in allc.items()}, nin)
        print(f"  {key:42s} {len(per_seed):>2}  {allm:8.4f} {sd:7.4f}   {simp:7.4f} {comp:7.4f}")

    if a.percircuit:
        print("\n  per-circuit eRMSE:")
        circuits = sorted({c for v in summary.values() for c in v[5]})
        keys = list(summary)
        print("    " + "circuit".ljust(16) + "arch".ljust(13) + "".join(k[:14].rjust(15) for k in keys))
        for c in circuits:
            ni = next((v[6].get(c) for v in summary.values() if c in v[6]), None)
            row = "    " + c.ljust(16) + arch_of(c).ljust(13)
            for k in keys:
                e = summary[k][5].get(c)
                row += (f"{e:.4f}" if isinstance(e, float) else "-").rjust(15)
            print(row + f"   ({ni}in)")


if __name__ == "__main__":
    main()
