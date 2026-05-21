"""paperplot CLI: jeanplot's PlotJob with paper-jobs-specific tweaks.

Differences from `jeanplot-plot`:
- Coerces every value in ``figure.metadata`` to ``str`` before save, so
  panel-injected fields like ``vlims: tuple`` don't crash PIL/PDF backends.
- Otherwise identical to jeanplot's CLI.

Install entry point (or run via ``python -m scripts.paperplot``):
    paperplot +plot/dataset.yaml -d data/.../11_L1_uORFs.yaml --mode data
"""

from typing import Annotated

from dracon.commandline import Arg, dracon_program
from pydantic import BaseModel, ConfigDict
from pathlib import Path

from jeanplot import DEFAULT_TYPES, load_default_theme
from jeanplot.compose import COMPOSE_HELPERS
from jeanplot.panels.figure import Figure


def _sanitize_metadata(md: dict) -> dict:
    """Coerce values to ``str`` so matplotlib backends don't crash on tuples / lists."""
    return {str(k): (v if isinstance(v, str) else repr(v)) for k, v in (md or {}).items()}


@dracon_program(
    name="paperplot",
    description="Render a jeanplot Figure YAML, sanitizing metadata for save.",
    context_types=DEFAULT_TYPES,
    context=COMPOSE_HELPERS,
)
class PaperPlotJob(BaseModel):
    figure: Figure
    overwrite: bool = True

    output_dir: Annotated[Path | None, Arg(short="o", help="Override the figure's output_dir.")] = None
    output_file: Annotated[str | None, Arg(help="Override the figure's output_file.")] = None

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def run(self) -> Figure:
        if self.output_dir is not None:
            self.figure.output_dir = str(self.output_dir)
        if self.output_file is not None:
            self.figure.output_file = self.output_file

        # Render, then sanitize metadata before save (workaround for
        # jeanplot's panel-metadata-into-savefig-metadata leak).
        from jeanplot._figure_render import render_figure, save_figure
        if not self.overwrite and self.figure.output_path is not None and self.figure.output_path.exists():
            return self.figure
        mfig = render_figure(self.figure)
        self.figure.metadata = _sanitize_metadata(self.figure.metadata)
        save_figure(self.figure, mfig)
        return self.figure


if __name__ == "__main__":
    PaperPlotJob.cli()
