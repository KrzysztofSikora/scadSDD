"""File export for STEP and STL. Never called at import time.

Exporting is always explicit — triggered by the CLI or a script — so that
importing ``cad_project`` (e.g. in tests) never touches the filesystem.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from build123d import Part, export_step, export_stl
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.StlAPI import StlAPI_Writer

from cad_project.parameters import REPO_ROOT

# Fixed timestamp so repeated STEP exports of the same geometry are
# byte-identical; see specs/decisions.md ("Determinizm eksportu STEP").
_FIXED_STEP_TIMESTAMP = datetime(2000, 1, 1)

STEP_PATH: Path = REPO_ROOT / "output" / "step" / "model.step"
STL_PATH: Path = REPO_ROOT / "output" / "stl" / "model.stl"


@dataclass(frozen=True)
class ExportOutcome:
    """Result of a single export attempt, ready to embed in a report."""

    status: str  # "passed" | "failed"
    path: str
    error: str | None = None


def _run_export(path: Path, export_fn) -> ExportOutcome:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        export_fn(path)
    except Exception as exc:  # noqa: BLE001 - deliberately captured for the report
        return ExportOutcome(status="failed", path=str(path), error=str(exc))
    if not path.exists() or path.stat().st_size == 0:
        return ExportOutcome(
            status="failed",
            path=str(path),
            error="Export function returned without raising, but the output "
            "file is missing or empty.",
        )
    return ExportOutcome(status="passed", path=str(path))


def export_step_file(part: Part, path: Path = STEP_PATH) -> ExportOutcome:
    """Export ``part`` to STEP at ``path``."""
    return _run_export(
        path,
        lambda p: export_step(part, p, timestamp=_FIXED_STEP_TIMESTAMP),
    )


def export_stl_file(
    part: Part,
    path: Path = STL_PATH,
    *,
    tolerance_mm: float = 0.001,
    angular_tolerance_rad: float = 0.1,
    absolute: bool = False,
) -> ExportOutcome:
    """Export ``part`` to STL (binary) at ``path``.

    The defaults are build123d's (unchanged for every existing model):
    build123d passes ``tolerance`` to OCCT as a deflection RELATIVE to each
    edge's size. For large freeform (B-spline) skins that is far too coarse
    (1% of a 560 mm rim = several mm: faceted, "pixelated" texture in the
    slicer), so ``absolute=True`` meshes with an absolute chordal deflection
    of ``tolerance_mm`` instead.
    """
    if not absolute:
        return _run_export(
            path,
            lambda p: export_stl(part, p, tolerance=tolerance_mm,
                                 angular_tolerance=angular_tolerance_rad),
        )

    def write(p: Path) -> None:
        BRepTools.Clean_s(part.wrapped)  # drop coarser render/scan meshes
        BRepMesh_IncrementalMesh(part.wrapped, tolerance_mm, False, angular_tolerance_rad,
                                 True).Perform()
        writer = StlAPI_Writer()
        writer.ASCIIMode = False
        if not writer.Write(part.wrapped, str(p)):
            raise RuntimeError(f"STL writer failed for {p}")

    return _run_export(path, write)


def existing_export_outcome(path: Path, label: str) -> ExportOutcome:
    """Check whether a previously exported file exists, without exporting.

    Used by ``cad_project.cli validate`` (which reports on artifacts without
    regenerating them) as opposed to ``export``/``all`` (which perform a
    fresh export).
    """
    if path.exists() and path.stat().st_size > 0:
        return ExportOutcome(status="passed", path=str(path))
    return ExportOutcome(
        status="failed",
        path=str(path),
        error=f"{label} file not found at {path}. Run `export` or `all` first.",
    )


def export_text_file(text: str, path: Path) -> ExportOutcome:
    """Write a generated text artifact (e.g. a parametric OpenSCAD source) to ``path``."""
    return _run_export(path, lambda p: p.write_text(text, encoding="utf-8"))
