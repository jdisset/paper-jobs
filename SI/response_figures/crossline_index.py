"""Write the manuscript include list from the finished publication sheets."""

import argparse
from pathlib import Path

import fitz


def write_index(directory, page_count):
    sheets = []
    for i in range(1, page_count + 1):
        stem = f"crossline_p{i}"
        with fitz.open(directory / f"{stem}.pdf") as doc:
            if len(doc) != 1 or (page_count > 1 and f"({i}/{page_count})" not in doc[0].get_text()):
                raise ValueError(f"Unexpected pagination in {stem}")
        sheets.append(r"\SIcrosssheet{" + stem + "}")
    (directory / "pages.tex").write_text("\n".join(sheets) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("page_count", type=int)
    args = parser.parse_args()
    write_index(args.directory, args.page_count)
