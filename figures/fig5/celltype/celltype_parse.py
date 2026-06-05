"""SSOT for parsing cell-type eval network names -> (cell_line, circuit, n_inputs) and the
architecture family. Used by build_master_table.py and transfer_plot.py."""

import re


def parse_net(nm: str):
    rest = re.sub(r"^\d{4}-\d{2}-\d{2}_", "", nm)
    cl = "HEK293FT"
    for c in ("CHO", "ARPE19"):
        if rest.startswith(c + "_"):
            cl, rest = c, rest[len(c) + 1 :]
            break
    parts = rest.split("_")
    ri = max((i for i, p in enumerate(parts) if "-" in p), default=len(parts))
    reporter = parts[ri] if ri < len(parts) else ""
    circuit = "_".join(parts[:ri]) or rest
    n_inputs = reporter.count("-") + 1 if reporter else None
    return cl, circuit, n_inputs


def arch_of(c: str) -> str:
    if "_out" in c:
        return "single_out"
    if re.search(r"(^|_)Y", c):
        return "single_Y"
    if c.startswith("Cascade"):
        return "cascade"
    if c.startswith("3R"):
        return "triple"
    if c.startswith("DR"):
        return "dual_region"
    if c.startswith("BP"):
        return "bandpass"
    return "other"
