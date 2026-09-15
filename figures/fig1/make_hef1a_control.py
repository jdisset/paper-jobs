"""Calibrate the `ALL` control of the 2026-07-12 promoter panel into a plottable parquet.

The panel's only hEF1a x hEF1a co-transfection is its `ALL` calibration control: eBFP2,
mNeonGreen, mMaroon1 and mKO2, all hEF1a-driven, 0.25 each, same well, same run as
`All_Promoters`. It is a control, so it is not written to the calibrated output dir and is not
in the DB. This rebuilds the experiment's own pipeline (asserting the namehash matches, so it
is byte-for-byte the calibration the samples got) and applies it to that one file.

Output goes OUTSIDE the experiment tree on purpose: `biocomp-updatedb` rglobs every *.parquet
under the calibrated dirs, so dropping this next to the samples would mint a phantom `ALL`
datafile + network in the shared DB.

READ figures/fig1/README.md BEFORE PLOTTING IT. `ProteinMapping` fits its per-protein transfer
function to eBFP2 on exactly this well (the events where every protein is present), so after
calibration this control is a diagonal BY CONSTRUCTION. It is the calibration's reference, not
an independent measurement.

    python figures/fig1/make_hef1a_control.py            # all three lines

BLOCKED as of 2026-08-20: the experiment's `calibration/final.yaml` includes
`$CALIBRATION_TEMPLATE_DIR/KochFortessa/final-2.yaml`, which is not on this machine or on roy,
so the pipeline cannot be rebuilt and the namehash cannot be matched. Recovering that template
is the whole fix; it is also what this experiment's calibration needs to be reproducible at
all. The dumped `calibration.yaml` next to the samples does NOT substitute for it: it records
only priorities, notes and diagnostics settings, not the task types or their parameters.
"""

import json
import os
import sys
from pathlib import Path

import json5

CAL = "final-YF5EKX7OBZ47Q"
LINES = ["H", "A", "C"]
OUT = Path(os.environ["BIOCOMP_ROOT"]) / "__cache" / "promoter_controls"


def calibrate(line: str) -> Path:
    import dracon as dr
    import calibrie as cal
    from dracon.lazy import resolve_all_lazy

    xp_dir = Path(os.environ["BIOCOMP_ROOT"]) / "Experiments" / f"2026-07-12_PromotersCellTypes-{line}"
    xp = json5.loads((xp_dir / "experiment.json5").read_text())
    data = xp_dir / "data" / "raw_data"
    controls = {s["name"]: (data / s["file"]).as_posix() for s in xp["samples"] if s["control"]}
    assert "ALL" in controls, f"{line}: no ALL control"

    ctx = {
        "$BEAD_FILE": (data / xp["beads_file"]).as_posix(),
        "$CONTROL_FILES": controls,
        "$XP_FILE": (xp_dir / "experiment.json5").as_posix(),
        "$XP_DIRNAME": xp_dir.name,
        "$XP_DATADIR": data.as_posix(),
    }
    tmpl = Path(os.environ["CALIBRATION_TEMPLATE_DIR"])
    missing = [t for t in ("KochFortessa/final-2.yaml",) if not (tmpl / t).exists()]
    assert not missing, (
        f"calibration template(s) missing under {tmpl}: {missing}. "
        f"{xp_dir.name}/calibration/final.yaml includes them, so its pipeline cannot be rebuilt "
        "and this control cannot be calibrated the way the samples were. See the module docstring."
    )
    loader = dr.DraconLoader(context={"CALIBRATION_TEMPLATE_DIR": tmpl.as_posix()})
    pipeline = loader.load(f"file:{xp_dir}/calibration/final.yaml").construct(context=ctx)
    resolve_all_lazy(pipeline)
    if not isinstance(pipeline, cal.Pipeline):
        pipeline = cal.Pipeline(**pipeline)
    pipeline.initialize()

    got = pipeline.get_namehash()
    assert CAL.endswith(got), f"{line}: rebuilt pipeline is {got}, samples were calibrated with {CAL}"

    df = pipeline.apply_all(controls["ALL"]).output_df
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{line}_ALL.parquet"
    df.attrs["provenance"] = json.dumps({"xp": xp_dir.name, "sample": "ALL", "calibration": CAL})
    df.to_parquet(p, compression="zstd")
    print(f"{line}: {len(df):>8d} events -> {p}")
    return p


if __name__ == "__main__":
    os.environ.setdefault("CALIBRATION_TEMPLATE_DIR", os.environ["BIOCOMP_ROOT"] + "/CalibrationTemplates")
    for ln in sys.argv[1:] or LINES:
        calibrate(ln)
