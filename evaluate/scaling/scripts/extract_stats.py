"""Evaluate trained models on the full 9×9 PgU matrix — Dracon-driven entry point.

Walks ``runs_dir`` (each sub-dir is a training run with ``training/*.bestmodel.pickle``),
runs ``NetworkPrediction(enable_gridstats=True)`` against the full PgU matrix, writes
``stats.parquet`` matching the ``sample_efficiency_pgu_v1/_store`` schema.

Invocation:
    uv run --no-project python extract_stats.py +extract_handpicked.yaml
    uv run --no-project python extract_stats.py +extract_random.yaml
    uv run --no-project python extract_stats.py +extract_handpicked.yaml --glob "3corners"
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Annotated, Literal, Optional

import pandas as pd
from pydantic import BaseModel, ConfigDict
from tqdm import tqdm

from biocomptools.modelmodel import BiocompModel, NetworkModel
from biocomptools.toollib.datasources import DBSource
from biocomptools.toollib.figuremakers.uorfmatrixfigure import bundle_uorf_data
from biocomptools.toollib.networkselector import iRegex
from biocomptools.toollib.networkprediction import NetworkPrediction
from dracon.commandline import Arg, make_program


ERN_XP_PATTERNS = {
    "Pgu": ".*MatrixPgu",
    "CasE": "2023-02-16_Matrix",
    "Csy4": ".*MatrixCsy4",
}

UORF_NAME_TO_VALUE = {
    "": 0,  # "(Pgu)" -> 0
    "1w": 5, "1x": 10,
    "2w": 15, "2x": 20,
    "3w": 25, "3x": 30,
    "4w": 35, "4x": 40,
    "5w": 45, "5x": 50,
    "6w": 55, "6x": 60,
    "8x": 80,
}
_UORF_RX = re.compile(r"\(([0-9]*[wx]?)Pgu\)\+\(PguR([0-9]*[wx]?)_Y\+B\)")


def load_ern_matrix(ern_name: str):
    pattern = ERN_XP_PATTERNS[ern_name]
    src = DBSource(content=[{
        "experiment_name": iRegex(pattern),
        "calibration_name": iRegex(".*[Ff][Ii][Nn][Aa][Ll].*"),
    }])
    bundles = bundle_uorf_data(src.get_data())
    assert bundles, f"no complete {ern_name} matrix bundle found in DB"
    return bundles[0]


def parse_training_subset(metadata_path: Path) -> list[tuple[int, int]]:
    with open(metadata_path) as f:
        meta = json.load(f)
    pairs: set[tuple[int, int]] = set()
    for entry in meta.get("training_set", {}).get("content", []):
        nn = entry.get("network_name", "")
        if "MatrixPgu" not in nn:
            continue
        m = _UORF_RX.search(nn)
        if not m:
            continue
        a_tok, b_tok = m.groups()
        if a_tok not in UORF_NAME_TO_VALUE or b_tok not in UORF_NAME_TO_VALUE:
            continue
        pairs.add((UORF_NAME_TO_VALUE[a_tok], UORF_NAME_TO_VALUE[b_tok]))
    return sorted(pairs)


def extract_one(run_dir: Path, matrix_data, *, override_label: Optional[str] = None) -> pd.DataFrame:
    training_dir = run_dir / "training"
    metadata_path = training_dir / "metadata.json"
    pickles = list(training_dir.glob("*.bestmodel.pickle"))
    assert pickles, f"no bestmodel.pickle in {training_dir}"
    model = BiocompModel.load(str(pickles[0]))

    trained_pairs = parse_training_subset(metadata_path) if metadata_path.exists() else []
    k = len(trained_pairs)
    label = override_label or run_dir.name

    built = [d.metadata["built_network"] for d in matrix_data]
    nm = NetworkModel(model=model, network=built)
    pred = NetworkPrediction(
        input_order=[[1, 0]],
        predict_at=[d.x for d in matrix_data],
        ground_truth=[d.y for d in matrix_data],
        per_prediction_info=[d.metadata for d in matrix_data],
        network_model=nm,
        enable_gridstats=True,
        device="cpu",
    )
    pred_data = pred.get_data()

    trained_set = set(trained_pairs)
    rows = []
    for d in pred_data:
        md = d.metadata
        ps = md.get("prediction_stats", {})
        ni = md.get("network_info", {})
        uvs = ni.get("uorf_values")
        ux, uy = (None, None)
        if uvs and len(uvs) >= 1 and len(uvs[0]) >= 2:
            ux, uy = int(uvs[0][0]), int(uvs[0][1])
        was_trained = ux is not None and uy is not None and (ux, uy) in trained_set
        rows.append({
            "run_name": label,
            "model_signature": getattr(model, "signature", None),
            "k": k,
            "ern_uorf": ux,
            "target_uorf": uy,
            "was_trained": was_trained,
            "network_name": md.get("network_name", ""),
            "eval_npoints": ps.get("eval_npoints"),
            "samples": ps.get("samples"),
            "rmse": ps.get("rmse"),
            "mse": ps.get("mse"),
            "grid_mse": ps.get("grid_mse"),
            "grid_rmse": ps.get("grid_rmse"),
            "grid_nrmse": ps.get("grid_nrmse"),
            "grid_snr": ps.get("grid_snr"),
            "grid_kl": ps.get("grid_kl"),
            "grid_kl_similarity": ps.get("grid_kl_similarity"),
            "grid_r_squared": ps.get("grid_r_squared"),
            "grid_gt_var": ps.get("grid_gt_var"),
            # kernel-regression noise floor + excess (eRMSE = sqrt(mMSE - kMSE)),
            # density-balanced subsample. SSOT: biocomp.metric_utils.ermse.
            "model_rmse_latent": ps.get("model_rmse_latent"),
            "kernel_rmse_latent": ps.get("kernel_rmse_latent"),
            "ermse_latent": ps.get("ermse_latent"),
            "data_nrmse": ps.get("data_nrmse"),
            "noise_relative_error": ps.get("noise_relative_error"),
            "latent_mean": ps.get("latent_mean"),
            "latent_std": ps.get("latent_std"),
            "latent_min": ps.get("latent_min"),
            "latent_max": ps.get("latent_max"),
        })
    return pd.DataFrame(rows)


class ExtractStatsConfig(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")

    runs_dir: Annotated[str, Arg(help="directory of training-run subdirs")]
    out: Annotated[str, Arg(help="output stats.parquet path")]
    ern: Annotated[Literal["Pgu", "CasE", "Csy4"], Arg(help="ERN matrix")] = "Pgu"
    glob: Annotated[str, Arg(help="glob filter for run dirs (default '*')")] = "*"
    label_from_dirname: Annotated[bool, Arg(help="use run dirname as run_name (default: training id)")] = False

    def run(self) -> None:
        runs_dir = Path(self.runs_dir).expanduser().resolve()
        runs = sorted(p for p in runs_dir.glob(self.glob) if (p / "training").is_dir())
        assert runs, f"no runs with training/ under {runs_dir} (glob={self.glob!r})"

        print(f"Loading {self.ern} full matrix once...", flush=True)
        matrix_data = load_ern_matrix(self.ern)
        print(f"  got {len(matrix_data)} networks", flush=True)

        all_rows, errors = [], []
        t0 = time.time()
        for run in tqdm(runs, desc="eval"):
            try:
                df = extract_one(
                    run, matrix_data,
                    override_label=run.name if self.label_from_dirname else None,
                )
                all_rows.append(df)
            except Exception as e:
                errors.append({"run": str(run), "error": repr(e)})
                print(f"  FAILED {run.name}: {e}", flush=True)

        assert all_rows, "no successful extractions"
        out_df = pd.concat(all_rows, ignore_index=True)
        out_path = Path(self.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_df.to_parquet(out_path, index=False)

        log_path = out_path.with_name(out_path.stem + "_log.json")
        with open(log_path, "w") as f:
            json.dump({
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "runs_dir": str(runs_dir),
                "ern": self.ern,
                "n_runs": len(runs),
                "n_stat_rows": len(out_df),
                "n_errors": len(errors),
                "errors": errors,
                "elapsed_seconds": round(time.time() - t0, 1),
            }, f, indent=2)
        print(f"wrote {out_path} ({len(out_df)} rows)  log={log_path}")


def main():
    prog = make_program(
        ExtractStatsConfig,
        name="extract-stats",
        description="Evaluate trained models on the full PgU matrix.",
    )
    config, _ = prog.parse_args(sys.argv[1:])
    assert isinstance(config, ExtractStatsConfig)
    config.run()


if __name__ == "__main__":
    main()
