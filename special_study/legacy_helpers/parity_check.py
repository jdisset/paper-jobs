#!/usr/bin/env python3
"""Pixel-parity verification for the jeanplot port of paper-jobs.

For each (jobname, extra_args) pair:
  - Run OLD path: `biocomp-plot +plot/<job>.yaml ...` in paper-jobs/
  - Run NEW path: `jeanplot +plot/<job>.yaml ...` in paper-jobs-jeanplot/
    (with biocomp-tools-jeanplot on PYTHONPATH)
  - Convert produced PDF(s) to PNG, compute mean absolute pixel diff,
    save side-by-side diff PNG, write a markdown report.

The PDFs are not expected to be byte-identical -- the rendering engine
changed from matplotlib (with biocomptools.plot panels) to jeanplot
(with biocomptools.jeanplot_panels adapter layer).
Acceptable tolerance: <5% (good), <15% (close), >15% (follow-up).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

OLD_REPO = Path("/Users/jeandisset/Code/Weiss/biocompiler/paper-jobs")
NEW_REPO = Path("/Users/jeandisset/Code/Weiss/biocompiler/paper-jobs-jeanplot")
NEW_TOOLS = Path("/Users/jeandisset/Code/Weiss/biocompiler/biocomp-tools-jeanplot")

OUT_ROOT = Path("/tmp/parity")
OLD_PNG_DIR = OUT_ROOT / "old"
NEW_PNG_DIR = OUT_ROOT / "new"
DIFF_DIR = OUT_ROOT / "diff"


@dataclass
class JobSpec:
    name: str
    yaml_path: str  # relative path from repo root, e.g. "plot/dataset_plot.yaml"
    args: list[str] = field(default_factory=list)
    # Output file name relative to the per-run output_dir. The script always
    # appends ++output_dir=<unique_dir>; the YAML decides the filename.
    output_glob: str = "*.pdf"


def run_old(job: JobSpec, out_dir: Path) -> tuple[int, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "biocomp-plot",
        f"+{job.yaml_path}",
        f"++output_dir={out_dir}",
        *job.args,
    ]
    proc = subprocess.run(
        cmd, cwd=OLD_REPO, capture_output=True, text=True, timeout=600
    )
    return proc.returncode, proc.stderr[-4000:] + "\n--STDOUT--\n" + proc.stdout[-2000:]


def run_new(job: JobSpec, out_dir: Path) -> tuple[int, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(NEW_TOOLS) + ":" + env.get("PYTHONPATH", "")
    cmd = [
        "jeanplot",
        f"+{job.yaml_path}",
        f"++output_dir={out_dir}",
        *job.args,
    ]
    proc = subprocess.run(
        cmd, cwd=NEW_REPO, capture_output=True, text=True, env=env, timeout=600
    )
    return proc.returncode, proc.stderr[-4000:] + "\n--STDOUT--\n" + proc.stdout[-2000:]


def pdf_to_png(pdf: Path, out_png: Path, dpi: int = 100) -> bool:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # pdftoppm writes <prefix>-<page>.png; we use page 1 only.
    prefix = out_png.with_suffix("")
    proc = subprocess.run(
        ["pdftoppm", "-r", str(dpi), "-png", "-f", "1", "-l", "1", str(pdf), str(prefix)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        return False
    # pdftoppm produces <prefix>-1.png or <prefix>-01.png
    for candidate in [prefix.parent / f"{prefix.name}-1.png", prefix.parent / f"{prefix.name}-01.png"]:
        if candidate.exists():
            candidate.rename(out_png)
            return True
    return False


def find_first_pdf(out_dir: Path) -> Path | None:
    pdfs = sorted(out_dir.rglob("*.pdf"))
    return pdfs[0] if pdfs else None


def compare_pngs(old_png: Path, new_png: Path, diff_png: Path) -> dict:
    old = np.asarray(Image.open(old_png).convert("RGB"), dtype=np.float32) / 255.0
    new = np.asarray(Image.open(new_png).convert("RGB"), dtype=np.float32) / 255.0
    old_size = old.shape[:2]
    new_size = new.shape[:2]
    resized_note = ""
    if old.shape != new.shape:
        # Resize new to old via PIL.
        tgt = (old.shape[1], old.shape[0])  # PIL (w, h)
        new_img = Image.open(new_png).convert("RGB").resize(tgt, Image.LANCZOS)
        new = np.asarray(new_img, dtype=np.float32) / 255.0
        resized_note = f" (new resized {new_size} -> {old_size})"
    diff = np.abs(old - new)
    mean_abs = float(diff.mean())
    max_abs = float(diff.max())
    # Build side-by-side composite: old | new | diff x 3 contrast-boosted
    boosted = np.clip(diff * 3.0, 0, 1)
    composite = np.concatenate([old, new, boosted], axis=1)
    composite_u8 = (composite * 255).astype(np.uint8)
    diff_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(composite_u8).save(diff_png)
    return {
        "old_size": old_size,
        "new_size": new_size,
        "mean_abs_diff": mean_abs,
        "max_abs_diff": max_abs,
        "resized_note": resized_note,
    }


def status_for(mean_abs: float) -> str:
    pct = mean_abs * 100
    if pct < 5.0:
        return "OK"
    if pct < 15.0:
        return "CLOSE"
    return "FAIL"


def run_job(job: JobSpec) -> dict:
    print(f"\n=== {job.name} ===", flush=True)
    old_dir = OUT_ROOT / "raw_old" / job.name
    new_dir = OUT_ROOT / "raw_new" / job.name
    for d in (old_dir, new_dir):
        if d.exists():
            shutil.rmtree(d)
    result: dict = {"name": job.name}

    print("  [old] running...", flush=True)
    rc_old, log_old = run_old(job, old_dir)
    result["old_rc"] = rc_old
    print(f"  [old] rc={rc_old}", flush=True)

    print("  [new] running...", flush=True)
    rc_new, log_new = run_new(job, new_dir)
    result["new_rc"] = rc_new
    print(f"  [new] rc={rc_new}", flush=True)

    old_pdf = find_first_pdf(old_dir)
    new_pdf = find_first_pdf(new_dir)
    result["old_pdf"] = str(old_pdf) if old_pdf else None
    result["new_pdf"] = str(new_pdf) if new_pdf else None

    if old_pdf is None or new_pdf is None:
        result["status"] = "NO_PDF"
        result["notes"] = f"old_pdf={old_pdf} new_pdf={new_pdf}"
        if old_pdf is None:
            (OUT_ROOT / f"old_fail_{job.name}.log").write_text(log_old)
        if new_pdf is None:
            (OUT_ROOT / f"new_fail_{job.name}.log").write_text(log_new)
        return result

    old_png = OLD_PNG_DIR / f"{job.name}.png"
    new_png = NEW_PNG_DIR / f"{job.name}.png"
    diff_png = DIFF_DIR / f"{job.name}.png"
    if not pdf_to_png(old_pdf, old_png):
        result["status"] = "OLD_PNG_FAIL"
        return result
    if not pdf_to_png(new_pdf, new_png):
        result["status"] = "NEW_PNG_FAIL"
        return result

    metrics = compare_pngs(old_png, new_png, diff_png)
    result.update(metrics)
    result["status"] = status_for(metrics["mean_abs_diff"])
    print(
        f"  mean_abs_diff={metrics['mean_abs_diff']*100:.2f}%  "
        f"max={metrics['max_abs_diff']*100:.1f}%  status={result['status']}",
        flush=True,
    )
    return result


def write_report(results: list[dict], out_path: Path) -> None:
    lines = ["# Pixel parity results (wave 5)", "", "Comparing OLD (`biocomp-plot` on paper-jobs main) vs NEW (`jeanplot` on paper-jobs-jeanplot).", ""]
    lines.append("| Job | Status | Old size | New size | Mean abs diff | Max diff | Notes |")
    lines.append("|-----|--------|----------|----------|---------------|----------|-------|")
    for r in results:
        if r["status"] in ("OK", "CLOSE", "FAIL"):
            mean_pct = f"{r['mean_abs_diff']*100:.2f}%"
            max_pct = f"{r['max_abs_diff']*100:.1f}%"
            old_sz = f"{r['old_size'][1]}x{r['old_size'][0]}"
            new_sz = f"{r['new_size'][1]}x{r['new_size'][0]}"
            note = r.get("resized_note", "").strip()
        else:
            mean_pct = "-"
            max_pct = "-"
            old_sz = "-"
            new_sz = "-"
            note = r.get("notes", "")
        lines.append(f"| {r['name']} | {r['status']} | {old_sz} | {new_sz} | {mean_pct} | {max_pct} | {note} |")

    # Aggregate
    ok = sum(1 for r in results if r["status"] == "OK")
    close = sum(1 for r in results if r["status"] == "CLOSE")
    fail = sum(1 for r in results if r["status"] == "FAIL")
    other = len(results) - ok - close - fail
    lines.append("")
    lines.append(f"**Aggregate:** {ok} OK (<5%), {close} CLOSE (<15%), {fail} FAIL (>=15%), {other} ERROR.")
    lines.append("")
    lines.append("## Diff images")
    lines.append("")
    for r in results:
        diff_p = DIFF_DIR / f"{r['name']}.png"
        if diff_p.exists():
            lines.append(f"- `{r['name']}`: `{diff_p}`")
    lines.append("")
    out_path.write_text("\n".join(lines))
    print(f"\nReport written to {out_path}")


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    DIFF_DIR.mkdir(parents=True, exist_ok=True)
    OLD_PNG_DIR.mkdir(parents=True, exist_ok=True)
    NEW_PNG_DIR.mkdir(parents=True, exist_ok=True)

    # Pick a model with a sensible topology + a few small datasets.
    model_path = str(OLD_REPO / "models/generalization/SMLcLblLbrN.bestmodel.pickle")
    dataset = str(OLD_REPO / "data/older_sets/basic_sets/1_Single_CasE_no_ratios.yaml")

    jobs = [
        JobSpec(
            "activation_reference",
            "plot/activation_reference.yaml",
            ["++output_file=activation_reference.pdf"],
        ),
        JobSpec(
            "scaffold_circuitplot",
            "plot/scaffold_circuitplot.yaml",
            ["++architecture=two_and_one"],
        ),
        JobSpec(
            "dataset_plot",
            "plot/dataset_plot.yaml",
            [f"++dataset_file={dataset}", "++network_index=0"],
        ),
        JobSpec(
            "dataset_prediction",
            "plot/dataset_prediction.yaml",
            [
                f"++dataset_file={dataset}",
                f"++model_path={model_path}",
                "++network_index=0",
                "++device=cpu",
            ],
        ),
        JobSpec(
            "uorfmatrix_truth",
            "plot/uorfmatrix.yaml",
            ["++ern_name=Pgu", "++mode=truth", "++output_file=uorfmatrix_truth.pdf"],
        ),
        JobSpec(
            "ern_diff_density",
            "plot/ern_diff_density.yaml",
            [f"++dataset_file={dataset}"],
        ),
        JobSpec(
            "fluo_densities",
            "plot/fluo_densities.yaml",
            [f"++dataset_file={dataset}"],
        ),
        JobSpec(
            "innernodes",
            "plot/innernodes.yaml",
            [f"++model_path={model_path}"],
        ),
    ]

    # Filter to user-selected if argv passed.
    if len(sys.argv) > 1:
        wanted = set(sys.argv[1:])
        jobs = [j for j in jobs if j.name in wanted]

    results = [run_job(j) for j in jobs]
    report_path = NEW_REPO / "refactors/parity_results.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_report(results, report_path)


if __name__ == "__main__":
    main()
