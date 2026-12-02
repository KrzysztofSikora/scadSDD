"""Annotated 2D cross-section explaining the self-watering mechanism.

The section is cut from the **real built geometry** (reservoir, insert,
water and soil solids from :func:`cad_project.planter.model.build_model`),
never drawn by hand. It is a stepped section through the axis: the right
half runs through the fill tube (angle 0), the left half through a ring of
wick columns, so both the filling path and the wicking path are visible.

Rendering failures never block STEP/STL export — :func:`render_section_diagram`
returns a :class:`cad_project.rendering.RenderOutcome` instead of raising.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from build123d import BuildSketch, Plane, Polygon, Shape, Vector

from cad_project.planter import parameters as p
from cad_project.planter.model import PlanterResult
from cad_project.rendering import RenderOutcome

_COLORS = {
    "reservoir": "#cfc8bc",
    "insert": "#6f9b78",
    "water": "#6fb3e6",
    "soil": "#8b5e3c",
}
_EDGE_SAMPLES = 24


def _section_polygons(shape: Shape, angle_deg: float, sign: float, radius: float, z_max: float):
    """Closed (u, z) polylines of ``shape`` cut by the half-plane at ``angle_deg``
    (u = signed radial distance, mirrored by ``sign``)."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    # z_dir chosen so the local Y axis (z_dir x x_dir) points up (+Z).
    plane = Plane(origin=(0, 0, -5), x_dir=(ux, uy, 0), z_dir=(uy, -ux, 0))
    with BuildSketch(plane) as sk:
        Polygon((0, 0), (radius, 0), (radius, z_max + 10), (0, z_max + 10), align=None)
    cut = shape & sk.sketch.faces()[0]
    loops: list[np.ndarray] = []
    if cut is None:
        return loops
    for face in cut.faces():
        for wire in (face.outer_wire(), *face.inner_wires()):
            pts: list[tuple[float, float]] = []
            for edge in wire.order_edges():
                for k in range(_EDGE_SAMPLES):
                    v: Vector = edge.position_at(k / _EDGE_SAMPLES)
                    pts.append((sign * (v.X * ux + v.Y * uy), v.Z))
            if len(pts) >= 3:
                loops.append(np.asarray(pts))
    return loops


def _column_angle(result: PlanterResult) -> float:
    """Direction of the wick column (other than the central one) closest to 180 deg."""
    best, best_angle = None, 180.0
    for x, y in result.dimensions.functional.wick_column_centers_mm:
        if math.hypot(x, y) < 1e-6:
            continue
        ang = math.degrees(math.atan2(y, x)) % 360
        diff = abs(ang - 180.0)
        if best is None or diff < best:
            best, best_angle = diff, ang
    return best_angle


def render_section_diagram(result: PlanterResult, path: Path) -> RenderOutcome:
    try:
        return _render(result, path)
    except Exception as exc:  # noqa: BLE001 - deliberately captured for the report
        return RenderOutcome(status="failed", path=str(path), error=str(exc))


def _render(result: PlanterResult, path: Path) -> RenderOutcome:
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, Patch, PathPatch
    from matplotlib.path import Path as MplPath

    f = result.dimensions.functional
    big_r = f.outer_diameter_mm / 2 + 2
    z_max = f.height_mm
    halves = ((0.0, 1.0), (_column_angle(result), -1.0))  # (angle, sign): right = tube

    fig, ax = plt.subplots(figsize=(11, 9.5), dpi=150)
    layers = (
        ("water", result.water_space),
        ("soil", result.insert.soil_space),
        ("reservoir", result.reservoir.part),
        ("insert", result.insert.part),
    )
    for name, shape in layers:
        for angle, sign in halves:
            loops = _section_polygons(shape, angle, sign, big_r, z_max)
            if not loops:
                continue
            verts, codes = [], []
            for loop in loops:
                verts.extend(loop.tolist() + [loop[0].tolist()])
                codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(loop) - 1) + [MplPath.CLOSEPOLY])
            patch = PathPatch(
                MplPath(verts, codes),
                facecolor=_COLORS[name],
                edgecolor="#333333" if name in ("reservoir", "insert") else "none",
                linewidth=0.6,
                alpha=0.85 if name == "water" else 1.0,
                zorder={"water": 1, "soil": 2, "reservoir": 3, "insert": 4}[name],
            )
            ax.add_patch(patch)

    ax.axvline(0, color="#999999", linewidth=0.6, linestyle=(0, (6, 3)), zorder=5)
    water_z = result.nominal_water_level_z_mm
    ax.plot([-f.reservoir_inner_radius_mm, f.reservoir_inner_radius_mm], [water_z, water_z],
            color="#1f6fb2", linewidth=1.0, linestyle="--", zorder=6)

    def note(text: str, xy: tuple[float, float], xytext: tuple[float, float]) -> None:
        ax.annotate(text, xy=xy, xytext=xytext, fontsize=9.5, zorder=10,
                    arrowprops={"arrowstyle": "-", "color": "#222222", "linewidth": 0.7},
                    bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "#bbbbbb", "lw": 0.5})

    def flow(x0: float, z0: float, x1: float, z1: float, color: str) -> None:
        ax.add_patch(FancyArrowPatch((x0, z0), (x1, z1), arrowstyle="-|>", mutation_scale=16,
                                     color=color, linewidth=2.2, zorder=9))

    tube_x = f.fill_tube_center_radius_mm
    flow(tube_x, z_max + 12, tube_x, f.z_cup_bottom_mm - 4, "#1f6fb2")
    note(f"1. Dolewanie: rurka Ø{p.FILL_TUBE_INNER_DIAMETER_MM:.0f} przez wkład\n    prosto do zbiornika",
         (tube_x, z_max - 20), (tube_x - 60, z_max + 18))

    col_u = -math.hypot(*min(
        (c for c in f.wick_column_centers_mm if math.hypot(*c) > 1e-6),
        key=lambda c: abs((math.degrees(math.atan2(c[1], c[0])) % 360) - halves[1][0]),
    ))
    for u in (0.0, col_u):
        flow(u, f.z_column_bottom_mm + 2, u, f.z_floor_top_max_mm + 14, "#c47a2c")
    note(f"2. Kolumny knotowe ({len(f.wick_column_centers_mm)} szt.) stoją w wodzie;\n"
         "    ziemia w nich podciąga wodę kapilarnie",
         (col_u, f.z_column_bottom_mm + 8), (-big_r - 10, -22))
    note("3. Miseczki 45° — dno zintegrowane z wkładem,\n    drukowane bez podpór; szczeliny napowietrzają",
         (col_u / 2, f.z_cup_bottom_mm + 6), (-big_r - 10, 62))
    note(f"Nominalny poziom wody ({result.water_capacity_ml:.0f} ml)",
         (f.reservoir_inner_radius_mm - 10, water_z), (20, -22))
    note(f"Ziemia: {result.soil_volume_ml / 1000:.2f} l", (-20, f.height_mm - 30), (-big_r - 10, z_max + 18))
    note("Zbiornik = zewnętrzna doniczka\n(wzór dekoracyjny tylko w strefie zewn.)",
         (f.outer_diameter_mm / 2, f.height_mm * 0.45), (big_r + 6, f.height_mm * 0.45))
    note("Gniazdo 45° + kołnierz wkładu", (f.seat_radius_mm, f.reservoir_height_mm),
         (big_r + 6, f.height_mm + 6))

    ax.legend(handles=[Patch(color=_COLORS[k], label=label) for k, label in (
        ("reservoir", "zbiornik"), ("insert", "wkład"), ("soil", "ziemia"), ("water", "woda"))],
        loc="upper left", fontsize=9, frameon=False)
    ax.set_title(
        f"{p.PROJECT_NAME} {result.dimensions.variant.id} v{p.SPEC_VERSION} — przekrój: "
        "prawa połowa przez rurkę, lewa przez kolumny knotowe",
        fontsize=11,
    )
    ax.set_aspect("equal")
    ax.set_xlim(-big_r - 75, big_r + 95)
    ax.set_ylim(-32, z_max + 35)
    ax.set_xlabel("mm")
    ax.grid(alpha=0.15)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return RenderOutcome(status="passed", path=str(path))
