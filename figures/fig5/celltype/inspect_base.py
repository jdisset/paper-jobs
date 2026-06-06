#!/usr/bin/env python3
"""Quick base-model diagnostic: codebook shape + best_loss, to confirm a base can warm-start
transfer (needs a context codebook) and to compare backbone quality. Usage:
  python inspect_base.py <model.pickle> [<model.pickle> ...]
"""

import sys

from biocomp.context import _codebook_logstdevs_path, _codebook_means_path, _indices_path
from biocomptools.modelmodel import BiocompModel


def get(p, path):
    try:
        return p[path]
    except Exception:
        return None


def show(path):
    m = BiocompModel.load(path)
    p = m.shared_params
    print(f"\n== {path.split('/')[-1]} ==")
    print(f"  signature: {m.signature}")
    for label, path_ in (("best_loss", "global/best_loss"), ("n_random_vars", "global/number_of_random_variables")):
        v = get(p, path_)
        print(f"  {label}: {None if v is None else float(v):.5f}" if v is not None else f"  {label}: n/a")
    for cp in (_codebook_means_path("cell_type"), _codebook_logstdevs_path("cell_type")):
        v = get(p, cp)
        if v is None:
            print(f"  {cp}: MISSING")
        else:
            print(f"  {cp}: shape={tuple(v.shape)} vals={[round(float(x), 3) for x in v.reshape(-1)[:6]]}")
    idx = get(p, _indices_path("cell_type"))
    print(f"  cell_type_indices: {None if idx is None else [int(i) for i in idx.reshape(-1)[:8]]}")


for pth in sys.argv[1:]:
    try:
        show(pth)
    except Exception as e:
        print(f"FAILED {pth}: {type(e).__name__}: {e}")
