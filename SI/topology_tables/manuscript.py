"""Write the manuscript's atlas index and sheet order from the paper-jobs page plan.

Run with the destination TeX file as the sole argument after rebuilding the plan.
The manuscript defines the presentation commands used by this generated file.
"""

import argparse
import csv
import re
from pathlib import Path

import fitz
import yaml


def tex(text: str) -> str:
    return text.replace("&", r"\&").replace("_", r"\_")


def slice_guide(words: list) -> str:
    """Use one page-level legend only when every native grid repeats the same levels."""
    labels = [w[4][2:] for w in words if w[4].startswith("z=")]
    if not labels:
        return ""
    levels = list(dict.fromkeys(labels))
    if labels != levels * (len(labels) // len(levels)):
        return r"Read the $z$-slices across each row, from top to bottom."

    def number(value: str) -> str:
        if "e" not in value:
            return value
        mantissa, exponent = value.split("e")
        multiplier = "" if mantissa == "1" else mantissa + r"\times"
        return multiplier + "10^{" + str(int(exponent)) + "}"

    scale = r",\;".join(number(v) for v in levels)
    return rf"\textbf{{$z$-slices}}\enspace Left to right by row\enspace\({scale}\)"


def row_key(pdf: Path, selector: Path, tags: dict) -> tuple[str, int, str]:
    """Read the printed badges in native row order, retaining their exact rounding."""
    with fitz.open(pdf) as render:
        page = render[0]
        lines = page.get_text().splitlines()
        words = page.get_text("words")
    recipes = yaml.safe_load(selector.read_text())
    ids = [tags[row["network_name"], row["datafile_path"]] for row in recipes]
    starts = [lines.index(tag) for tag in ids]
    if starts != sorted(set(starts)):
        raise ValueError(f"{pdf.name}: rendered row order differs from the selector")
    entries = []
    has_repeat = False
    for tag, start, end in zip(ids, starts, [*starts[1:], len(lines)]):
        row = " ".join(lines[start:end])
        pred = re.search(r"\bpred gRMSE\s+([.\d]+)", row)
        rep = re.search(r"\brep gRMSE\s+([.\d]+)", row)
        if pred is None:
            raise ValueError(f"{pdf.name}: missing prediction badge for {tag}")
        count = re.search(r"Experimental data(?: from | \()(\d+) repeats?\b", row)
        if count is None:
            raise ValueError(f"{pdf.name}: missing experimental repeat count for {tag}")
        has_repeat |= int(count[1]) > 1 or rep is not None
        prediction = f"{float(pred[1]):.3f}"
        repeat = f"{float(rep[1]):.3f}" if rep else r"\textemdash"
        entries.append(
            rf"\SIatlasrow{{{tex(tag)}}}{{{prediction}}}{{{repeat}}}{{{count[1]}}}"
        )
    return "".join(entries), int(has_repeat), slice_guide(words)


def manuscript(plan: dict, families: list[dict], renders: Path, tags: dict) -> str:
    pages = plan["pages"]
    lines = [
        "% Generated from the paper-jobs topology table plan by manuscript.py.",
        rf"\SIatlasintro{{{sum(page['n_rows'] for page in pages)}}}{{{plan['page_size']}}}",
        r"\begin{SIatlasindex}",
    ]
    sheets = []
    for family in families:
        key = family["key"]
        group = sorted((p for p in pages if p["family"] == key), key=lambda p: p["page"])
        if not group:
            continue
        title = family["label"].split(" · ", 1)[1]
        title = tex(title[0].upper() + title[1:])
        count = sum(p["n_rows"] for p in group)
        lines.append(
            rf"\SIatlasentry{{{key}}}{{{title}}}{{{tex(family['description'])}}}"
            rf"{{{family['color']}}}{{{count}}}{{{group[0]['model']}}}"
        )
        for page in group:
            heading = rf"\SIatlastarget{{{key}}}{{{title}}}" if page["page"] == 1 else ""
            stem = page["stem"]
            pdf = renders / key / (stem + ".pdf")
            data, repeats, guide = row_key(pdf, Path(page["selector"]), tags)
            sheets.append(
                rf"\SIatlassheet{{{stem}}}{{{heading}}}{{{data}}}{{{repeats}}}{{{page['n_rows']}}}{{{guide}}}"
            )
    return "\n".join([*lines, r"\end{SIatlasindex}", r"\clearpage", *sheets, ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--renders", type=Path, help="paper-jobs PDF output root")
    args = parser.parse_args()
    dest = args.destination
    here = Path(__file__).resolve().parent
    plan = yaml.safe_load((here / "plan.generated.yaml").read_text())
    families = yaml.safe_load((here / "families.yaml").read_text())["families"]
    with (here.parents[1] / "data/idtags/idtags_lookup.csv").open() as lookup:
        tags = {
            (row["network_name"], row["datafile_path"]): row["tag"]
            for row in csv.DictReader(lookup)
        }
    dest.write_text(manuscript(plan, families, args.renders or here.parent / "out", tags))
