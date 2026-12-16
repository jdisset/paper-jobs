"""Extract the SI design benchmark from a compiled manuscript at its original page scale."""

import argparse
from pathlib import Path

import fitz
import yaml


def benchmark_pages(document, plan):
    sections = {title: page - 1 for level, title, page in document.get_toc() if level == 1}
    ern = sections["ERN Activation Functions: PgU and Csy4"]
    csy4 = next(
        i
        for i in range(ern, len(document))
        if "Dose–response of a Csy4 ERN node" in " ".join(document[i].get_text().split())
    )
    result = [
        ("Composition recipes", sections["Composition Circuit Recipes"]),
        ("Csy4 response", csy4),
        ("Two-color inputs", sections["Training Circuits: uORF Sums (2 Colors)"]),
    ]
    crossline = sections["Cross-Cell-Line Predictions"]
    transfer = sections["Training Data Transfer Between Topology Classes"]
    for i in range(crossline, transfer):
        result.append(
            (f"Cross-cell-line predictions {i - crossline + 1}/{transfer - crossline}", i)
        )
    result.append(("Topology transfer matrix", transfer))

    pairs = next(i for i in range(transfer + 1, len(document))
                 if "Pairwise agreement between topology classes" in " ".join(document[i].get_text().split()))
    result.append(("Pairwise topology transfer", pairs))

    # Sample the same measurements even when native table pagination changes.
    samples = {
        "NS": "S12-KCM/YF", "M": "M23-1M1/NG", "Lc": "C23-DG6/NG", "Lbl": "B33-J3Y/NG"
    }
    labels = {sheet["family"]: sheet["label"] for sheet in plan["pages"]}
    atlas = sections["Per-Topology Prediction Tables"]
    texts = {i: document[i].get_text() for i in range(atlas + 1, sections["Composition Circuit Recipes"])}
    for family, tag in samples.items():
        matches = [i for i, text in texts.items() if tag in text.splitlines() and labels[family] in text]
        if len(matches) != 1:
            raise ValueError(f"Expected one {family} sheet for {tag}, found {matches}")
        result.append((f"All circuits · {labels[family]}", matches[0]))
    result.append(("All circuits · family index", atlas))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manuscript", type=Path)
    parser.add_argument("benchmark", type=Path)
    args = parser.parse_args()
    plan_path = Path(__file__).parent / "topology_tables/plan.generated.yaml"
    with fitz.open(args.manuscript) as pdf:
        pages = benchmark_pages(pdf, yaml.safe_load(plan_path.read_text()))
        pdf.select([page for _, page in pages])
        pdf.set_toc(
            [
                [1, f"{name} · manuscript p. {page + 1}", i + 1]
                for i, (name, page) in enumerate(pages)
            ]
        )
        pdf.save(args.benchmark, garbage=4, deflate=True)
