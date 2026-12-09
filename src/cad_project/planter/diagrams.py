"""Annotated 2D cross-section explaining the self-watering mechanism.

The section is cut from the **real built geometry** (reservoir, insert,
water and soil solids from :func:`cad_project.planter.model.build_model`),
never drawn by hand. It is a stepped section through the axis: the right
half runs through the fill tube (angle 0), the left half through a slotted
funnel slot, so the filling path, the single wick and the funnel are all
visible.

Rendering failures never block STEP/STL export — :func:`render_section_diagram`
returns a :class:`cad_project.rendering.RenderOutcome` instead of raising.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from build123d import Align, Box, Pos, Rot, Shape, Vector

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
    (u = signed radial distance, mirrored by ``sign``).

    The cut is made by intersecting ``shape`` with a box lying on one side of
    the plane and keeping the box-side faces that lie ON the plane — boolean
    solid ∩ box is robust on lofted (B-spline) skins, while a direct
    solid ∩ planar-face section dropped parts of the bowl wall.
    """
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = uy, -ux  # plane normal (horizontal), local Y = +Z
    depth = 4 * radius
    box = (
        Pos(0, 0, -10)
        * Rot(0, 0, angle_deg)
        * Box(radius, depth, z_max + 30, align=(Align.MIN, Align.MAX, Align.MIN))
    )
    cut = shape & box
    loops: list[np.ndarray] = []
    if cut is None:
        return loops
    for face in cut.faces():
        c = face.center()
        nrm = face.normal_at(c)
        on_plane = abs(c.X * nx + c.Y * ny) < 1e-4 and abs(abs(nrm.X * nx + nrm.Y * ny) - 1) < 1e-6
        if not on_plane:
            continue
        for wire in (face.outer_wire(), *face.inner_wires()):
            # Sample the wire as ONE curve: per-edge sampling after
            # order_edges() can leave edges reversed (zig-zag polygons).
            n = _EDGE_SAMPLES * max(1, len(wire.edges()))
            pts: list[tuple[float, float]] = []
            for k in range(n):
                v: Vector = wire.position_at(k / n)
                pts.append((sign * (v.X * ux + v.Y * uy), v.Z))
            if len(pts) >= 3:
                loops.append(np.asarray(pts))
    return loops


def _petal_reservoir_section(result: PlanterResult, angle_deg: float, sign: float) -> list[np.ndarray]:
    """Petal Crown reservoir half-section from the SAME functions the solid is
    built from (outer surface r(θ, z), crown inner face, inner wall, seat) —
    booleans of a section box with the degree-1 B-spline petal skin are
    unreliable in OCCT (empty results), so the diagram does not cut it."""
    from cad_project.planter.forms import PetalDimensions

    b = result.dimensions.bowl
    assert isinstance(b, PetalDimensions)
    f = result.dimensions.functional
    th = math.radians(angle_deg)
    c, h = p.EDGE_CHAMFER_MM, b.reservoir_height_mm
    rim = float(b.top_edge(th))
    z_out = np.concatenate([np.arange(c, rim, 0.2), [rim]])
    outer = [(float(b.surface_radius(th, z)), float(z)) for z in z_out]
    crown = [(b.crown_inner_radius(float(z)), float(z)) for z in z_out[::-1] if z >= h]
    z_seat = h - (f.seat_radius_mm - f.reservoir_inner_radius_mm)
    z_in = np.concatenate([np.arange(z_seat, p.FLOOR_THICKNESS_MM, -0.2), [p.FLOOR_THICKNESS_MM]])
    inner = [(f.seat_radius_mm, h), *[(b.inner_radius(float(z)), float(z)) for z in z_in]]
    pts = [(0.0, 0.0), (outer[0][0] - c, 0.0), *outer, *crown, (b.crown_inner_radius(h), h),
           *inner, (0.0, p.FLOOR_THICKNESS_MM)]
    return [np.asarray([(sign * u, z) for u, z in pts])]


def _left_half_angle(result: PlanterResult) -> float:
    """A funnel slot direction as close to 180 deg as possible."""
    from cad_project.planter.model import funnel_slot_layout

    slots = funnel_slot_layout(result.dimensions.functional) or [180.0]
    return min(slots, key=lambda a: abs(a - 180.0))


def _is_petal(result: PlanterResult) -> bool:
    from cad_project.planter.forms import PetalDimensions

    return isinstance(result.dimensions.bowl, PetalDimensions)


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
    bowl = result.dimensions.bowl
    max_outer_r = bowl.belly_radius_mm if bowl is not None else f.outer_diameter_mm / 2
    big_r = max_outer_r + 2
    z_max = f.height_mm if not _is_petal(result) else result.reservoir.part.bounding_box().max.Z
    halves = ((0.0, 1.0), (_left_half_angle(result), -1.0))  # right = tube, left = slotted valley

    fig, ax = plt.subplots(figsize=(11, 9.5), dpi=150)
    layers = (
        ("water", result.water_space),
        ("soil", result.insert.soil_space),
        ("reservoir", result.reservoir.part),
        ("insert", result.insert.part),
    )
    for name, shape in layers:
        for angle, sign in halves:
            if name == "reservoir" and _is_petal(result):
                loops = _petal_reservoir_section(result, angle, sign)
            else:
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

    r_col_in = f.wick_column_radius_mm - p.WALL_THICKNESS_MM
    for u in (-r_col_in / 2, r_col_in / 2):
        flow(u, f.z_column_bottom_mm + 2, u, f.z_floor_top_max_mm + 14, "#c47a2c")
    note(f"2. Jeden knot: kolumna Ø{2 * f.wick_column_radius_mm:.0f}, "
         f"{p.WICK_COLUMN_HEIGHT_MM:.0f} mm, stoi w wodzie;\n"
         "    ziemia w niej podciąga wodę kapilarnie",
         (-r_col_in / 2, f.z_column_bottom_mm + 8), (-big_r - 10, -22))
    note(f"3. Lejek: gładki stożek {f.funnel_slope_deg:.0f}° z obu stron do knota\n"
         "    (spód drukowany na podporach); otwory napowietrzają",
         (-(f.insert_inner_radius_mm + f.wick_column_radius_mm) / 2, f.z_cup_bottom_mm + 8),
         (-big_r - 10, 70))
    note(f"Nominalny poziom wody ({result.water_capacity_ml:.0f} ml)",
         (f.reservoir_inner_radius_mm - 10, water_z), (20, -22))
    note(f"Ziemia: {result.soil_volume_ml / 1000:.2f} l", (-20, f.height_mm - 30), (-big_r - 10, z_max + 18))
    note("Zbiornik = zewnętrzna doniczka\n(wzór dekoracyjny tylko w strefie zewn.)",
         (max_outer_r, f.height_mm * 0.45), (big_r + 6, f.height_mm * 0.45))
    note("Gniazdo 45° + kołnierz wkładu", (f.seat_radius_mm, f.reservoir_height_mm),
         (big_r + 6, f.height_mm + 6))

    ax.legend(handles=[Patch(color=_COLORS[k], label=label) for k, label in (
        ("reservoir", "zbiornik"), ("insert", "wkład"), ("soil", "ziemia"), ("water", "woda"))],
        loc="upper left", fontsize=9, frameon=False)
    ax.set_title(
        f"{p.PROJECT_NAME} {result.dimensions.variant.id} v{p.SPEC_VERSION} — przekrój: "
        "prawa połowa przez rurkę, lewa przez otwór w lejku",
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
