"""Compute reference baselines for the scaling plot.

Writes `data/baselines.json` with:
  - noise_floor_rmse: per-observation measurement std, averaged across all 81 PgU
    matrix cells (weighted by number of obs). This is the floor a per-datapoint
    RMSE would hit if the model predicted each cell's true mean perfectly.
  - noise_floor_min, noise_floor_max: range of per-cell stds
  - perfect_overfit_rmse: mean RMSE of the k=81 ``full_matrix`` handpicked model
    across all 81 cells. Serves as the "trained on everything" lower bound for
    the model family.

Invocation:
    uv run --no-project python compute_baselines.py +compute_baselines.yaml
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict

from biocomptools.toollib.datasources import DBSource
from biocomptools.toollib.figuremakers.uorfmatrixfigure import bundle_uorf_data
from biocomptools.toollib.networkselector import iRegex
from dracon.commandline import Arg, make_program

ERN_XP_PATTERNS = {
    "Pgu": ".*MatrixPgu",
    "CasE": "2023-02-16_Matrix",
    "Csy4": ".*MatrixCsy4",
}


class BaselinesConfig(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")

    ern: Annotated[Literal["Pgu", "CasE", "Csy4"], Arg(help="ERN matrix")] = "Pgu"
    handpicked_stats: Annotated[str, Arg(help="path to handpicked stats.parquet (for perfect-overfit)")]
    reference_model: Annotated[str, Arg(help="path to a model pickle whose rescaler defines raw→latent (any trained model on this dataset works)")]
    out: Annotated[str, Arg(help="output baselines.json")]

    def run(self) -> None:
        # 1. Noise floor in LATENT units. DBSource returns raw-space y; we use the
        #    reference model's rescaler to push to latent space (same rescaler used
        #    during training/eval for every model in this study).
        from biocomptools.modelmodel import BiocompModel
        model = BiocompModel.load(self.reference_model)
        rescaler = model.rescaler

        src = DBSource(content=[{
            "experiment_name": iRegex(ERN_XP_PATTERNS[self.ern]),
            "calibration_name": iRegex(".*[Ff][Ii][Nn][Aa][Ll].*"),
        }])
        matrix_data = bundle_uorf_data(src.get_data())[0]
        per_cell = []
        for d in matrix_data:
            ni = d.metadata.get("network_info", {})
            uvs = ni.get("uorf_values")
            if not uvs or not len(uvs):
                continue
            ux, uy = int(uvs[0][0]), int(uvs[0][1])
            y_raw = np.asarray(d.y)
            if y_raw.ndim == 1:
                y_raw = y_raw.reshape(-1, 1)
            # rescaler.fwd: raw -> latent (inv would be the reverse)
            y_lat = np.asarray(rescaler.fwd(y_raw)).ravel()
            y_lat = y_lat[np.isfinite(y_lat)]
            if y_lat.size < 10:
                continue
            per_cell.append({
                "ern_uorf": ux, "target_uorf": uy,
                "n_obs": int(y_lat.size), "std": float(y_lat.std()),
            })
        df = pd.DataFrame(per_cell)
        # Weight by n_obs so the average reflects the actual noise a per-datapoint
        # RMSE metric would hit.
        w = df["n_obs"].values
        noise_floor = float((df["std"].values * w).sum() / w.sum())
        print(f"noise floor (weighted per-obs std across {len(df)} cells): {noise_floor:.4f}")
        print(f"  range: [{df['std'].min():.4f}, {df['std'].max():.4f}]  "
              f"mean(unweighted)={df['std'].mean():.4f}")

        # 2. Perfect overfit: full_matrix handpicked model's mean RMSE.
        hp = pd.read_parquet(self.handpicked_stats)
        full = hp[hp["run_name"] == "full_matrix"]
        perfect_overfit = float(full["rmse"].mean()) if len(full) else float("nan")
        perfect_overfit_grid = float(full["grid_rmse"].mean()) if len(full) else float("nan")
        print(f"perfect-overfit RMSE (k=81 full_matrix): {perfect_overfit:.4f}")
        print(f"perfect-overfit grid_rmse: {perfect_overfit_grid:.4f}")

        out_path = Path(self.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ern": self.ern,
            "noise_floor_rmse": noise_floor,
            "noise_floor_min": float(df["std"].min()),
            "noise_floor_max": float(df["std"].max()),
            "noise_floor_mean_unweighted": float(df["std"].mean()),
            "n_cells": int(len(df)),
            "perfect_overfit_rmse": perfect_overfit,
            "perfect_overfit_grid_rmse": perfect_overfit_grid,
            "per_cell_noise": df.to_dict(orient="records"),
        }
        with open(out_path, "w") as f:
            json.dump(payload, f, indent=2)
        print(f"wrote {out_path}")


def main():
    prog = make_program(BaselinesConfig, name="compute-baselines",
                        description="Compute noise floor + perfect-overfit baselines.")
    config, _ = prog.parse_args(sys.argv[1:])
    assert isinstance(config, BaselinesConfig)
    config.run()


if __name__ == "__main__":
    main()
