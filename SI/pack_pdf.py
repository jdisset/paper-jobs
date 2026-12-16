"""Losslessly repack rendered SI sheet PDFs for the manuscript project.

Usage: python SI/pack_pdf.py --output DIRECTORY sheet1.pdf sheet2.pdf ...
Only the Flate compression changes. The decoded bytes, image dimensions,
colour spaces, transparency masks, page boxes and drawing commands are preserved.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from shutil import copyfile
import zlib

import pikepdf


def pack_file(paths):
    source, destination = paths
    with pikepdf.open(source) as document:
        for obj in document.objects:
            if (
                not isinstance(obj, pikepdf.Stream)
                or obj.get("/Filter") != pikepdf.Name.FlateDecode
            ):
                continue
            original = obj.read_raw_bytes()
            decoded = zlib.decompress(original)
            smaller = zlib.compress(decoded, level=9)
            if len(smaller) < len(original):
                obj.write(
                    smaller, filter=pikepdf.Name.FlateDecode, decode_parms=obj.get("/DecodeParms")
                )
        document.save(destination, object_stream_mode=pikepdf.ObjectStreamMode.generate)
    if destination.stat().st_size > source.stat().st_size:
        copyfile(source, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("sheets", nargs="+", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    destinations = [args.output / p.name for p in args.sheets]
    if len(set(destinations)) != len(destinations) or any(
        p.resolve() == d.resolve() for p, d in zip(args.sheets, destinations)
    ):
        parser.error("Each input needs a distinct output file")
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(pack_file, zip(args.sheets, destinations)))
