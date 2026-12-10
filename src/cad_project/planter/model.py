"""Parametric Build123d geometry for the self-watering planter system (v3).

Exactly **two** printed parts, both returned in their assembled position
(common vertical axis, Z=0 at the reservoir's bottom face):

* **Reservoir** (outer pot = water tank) = functional shell (floor, wall,
  45 deg seat for the insert, embossed release label) ∪ decorative relief
  (pattern module from :mod:`cad_project.planter.patterns`, clipped to the
  decor zone outside the functional wall) − 45 deg edge chamfers.
* **Insert** (removable soil pot) with an **integrated funnel floor**:
  a smooth gentle cone on both sides towards ONE central wick column
  (scaled with the pot, closed by a slotted bottom plate) that reaches down
  into the water; radial slots in the funnel. The funnel underside needs
  slicer supports (user's choice, REQ-021) — the only supported surface. Built-in fill tube with a
  chamfered mouth, two finger notches in the rim.

Functional geometry never depends on the pattern (see
``FunctionalDimensions``); swapping the pattern only changes the relief.

Both parts print upright; the reservoir without supports, the insert
standing on its wick column with supports only under the smooth funnel —
every other downward-facing surface is inclined at most
``max_overhang_angle_deg`` (checked on the built solids by
``cad_project.planter.validation``). Building never exports or writes any
file. See ``specs/planter/spec.md`` ("Geometria") and ``decisions.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cone,
    Cylinder,
    Edge,
    Face,
    GeomType,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    Shape,
    Shell,
    Solid,
    Text,
    Vector,
    Wire,
    extrude,
)
from build123d.geometry import VectorLike

from cad_project.geom_utils import as_part, revolve_profile
from cad_project.mesh_union import TriangleMesh, check_mesh, solid_mesh, union_meshes
from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.forms import BowlDimensions, PetalDimensions, RoseDimensions
from cad_project.planter.parameters import FunctionalDimensions, PlanterDimensions
from cad_project.planter.patterns import PATTERNS, TextureSpec
from cad_project.planter.rose_bloom import PlacedPetal, RoseBloomDimensions

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_CENTER = (Align.CENTER, Align.CENTER, Align.CENTER)
_RELIEF_INSET_MM = 0.02

RESERVOIR = "reservoir"
INSERT = "insert"
PART_NAMES = (RESERVOIR, INSERT)


@dataclass(frozen=True)
class ReservoirFeatures:
    outer_diameter_mm: float
    functional_wall_outer_diameter_mm: float
    inner_diameter_mm: float
    height_mm: float
    wall_thickness_mm: float
    floor_thickness_mm: float
    seat_chamfer_mm: float
    edge_chamfer_mm: float
    pattern: TextureSpec
    pattern_band_height_mm: float
    pattern_helix_angle_deg: float
    label_text: str
    form: str = "cylinder"
    belly_diameter_mm: float | None = None
    groove_count: int | None = None
    groove_depth_mm: float | None = None
    petal_count: int | None = None
    petal_rows: int | None = None
    crown_top_mm: float | None = None


@dataclass(frozen=True)
class InsertFeatures:
    outer_diameter_mm: float
    inner_diameter_mm: float
    seat_diameter_mm: float
    top_z_mm: float
    wick_column_count: int
    wick_column_outer_diameter_mm: float
    wick_column_bottom_z_mm: float
    wick_slot_count: int
    wick_bottom_thickness_mm: float
    wick_bottom_slot_count: int
    wick_bottom_slot_width_mm: float
    cup_bottom_z_mm: float
    floor_top_max_z_mm: float
    funnel_slope_deg: float
    funnel_slot_count: int
    fill_tube_inner_diameter_mm: float
    fill_tube_center_radius_mm: float
    fill_tube_mouth_chamfer_mm: float
    grip_notch_count: int
    grip_notch_depth_mm: float


@dataclass(frozen=True)
class ReservoirPartResult:
    part: Part
    features: ReservoirFeatures
    cavity: Part
    """The reservoir's inner space minus the embossed label (for the water
    volume). Never exported."""
    print_mesh: TriangleMesh | None = None
    """When set, the STL to print (a textured skin the exact ``part`` leaves
    out — Rose Bloom petal veins); ``part`` stays the measured model."""


@dataclass(frozen=True)
class InsertPartResult:
    part: Part
    features: InsertFeatures
    soil_space: Part
    """Space inside the insert available for soil (incl. the column bores).
    Used for the volume report and the section diagram. Never exported."""


@dataclass(frozen=True)
class PlanterResult:
    dimensions: PlanterDimensions
    reservoir: ReservoirPartResult
    insert: InsertPartResult
    water_space: Part
    """Water up to the nominal level (around the wick columns). Never exported."""
    nominal_water_level_z_mm: float
    water_capacity_ml: float
    soil_volume_ml: float

    def parts(self) -> dict[str, Part]:
        return {RESERVOIR: self.reservoir.part, INSERT: self.insert.part}


def _z_cylinder(radius: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0) -> Part:
    return Pos(x, y, z0) * Cylinder(radius, z1 - z0, align=_BOTTOM)


def label_text(variant_id: str) -> str:
    return f"{variant_id} v{p.SPEC_VERSION}"


# --------------------------------------------------------------------------
# Reservoir = functional shell + decorative relief
# --------------------------------------------------------------------------


def _reservoir_functional_shell(f: FunctionalDimensions) -> Part:
    h = f.reservoir_height_mm
    r_in = f.reservoir_inner_radius_mm
    r_seat = f.seat_radius_mm
    outer = _z_cylinder(f.wall_outer_radius_mm, 0.0, h)
    cavity = revolve_profile(
        [
            (0, p.FLOOR_THICKNESS_MM),
            (r_in, p.FLOOR_THICKNESS_MM),
            (r_in, h - (r_seat - r_in)),
            (r_seat, h),
            (r_seat, h + 1),
            (0, h + 1),
        ]
    )
    return outer - cavity


def reservoir_decor(dims: PlanterDimensions) -> Part:
    """The decorative layer alone: decor-zone annulus (with smooth bands)
    plus the pattern relief clipped to the zone. Never touches r < wall."""
    f, dec = dims.functional, dims.decor
    tex = dec.texture
    big_r = f.outer_diameter_mm / 2
    h = f.reservoir_height_mm
    # Overlap 0.5 mm into the functional wall so the union is robust; that
    # region is solid wall anyway, so nothing functional changes.
    r_zone = dec.zone_inner_radius_mm - 0.5
    pattern = PATTERNS[tex.type]
    if not pattern.has_relief:
        return revolve_profile([(r_zone, 0), (big_r, 0), (big_r, h), (r_zone, h)])

    z0, z1 = dec.relief_z_mm
    r_base = dec.relief_base_radius_mm
    # The band body steps in to r_step, slightly *inside* the relief's core
    # (r_base): coincident revolved and twisted cylinder surfaces make the
    # OCCT fuse fail, overlapping volumes do not. The top band still starts
    # with a 45 deg cone.
    r_step = max(r_zone + 0.1, r_base - 0.3)
    bands = revolve_profile(
        [
            (r_zone, 0),
            (big_r, 0),
            (big_r, z0),
            (r_step, z0),
            (r_step, z1),
            (big_r, z1 + (big_r - r_step)),
            (big_r, h),
            (r_zone, h),
        ]
    )
    zone = revolve_profile([(r_zone, z0), (big_r, z0), (big_r, z1), (r_zone, z1)])
    # The relief tip stays _RELIEF_INSET_MM inside the bands' radius: spline
    # patterns overshoot by ~1e-3 mm and a relief poking past the band would
    # leave a sliver overhang on the band's top face. The outer diameter is
    # defined by the bands.
    relief = pattern.relief(tex, r_base - _RELIEF_INSET_MM, z0, z1) & zone
    return bands + relief


def _edge_chamfer_cutters(big_r: float, h: float) -> Part:
    c = p.EDGE_CHAMFER_MM
    bottom = revolve_profile([(big_r - c - 1, -1), (big_r + 2, -1), (big_r + 2, c + 2)])
    top = revolve_profile([(big_r - c - 1, h + 1), (big_r + 2, h + 1), (big_r + 2, h - c - 2)])
    return bottom + top


def _label(f: FunctionalDimensions, variant_id: str) -> tuple[Part, str]:
    text = label_text(variant_id)
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(p.FLOOR_THICKNESS_MM)):
            Text(text, p.LABEL_TEXT_HEIGHT_MM, align=(Align.CENTER, Align.CENTER))
        extrude(amount=p.LABEL_EMBOSS_HEIGHT_MM)
    assert bp.part is not None
    bbox = bp.part.bounding_box()
    half_diag = math.hypot(max(abs(bbox.min.X), bbox.max.X), max(abs(bbox.min.Y), bbox.max.Y))
    if half_diag >= f.reservoir_inner_radius_mm - p.WALL_THICKNESS_MM:
        raise SpecificationError(
            f"Variant '{variant_id}': label '{text}' ({2 * half_diag:.1f} mm) does not fit on "
            "the reservoir floor — use a shorter variant id or smaller label_text_height."
        )
    return bp.part, text


def reservoir_functional_shell(dims: PlanterDimensions) -> Part:
    """Functional reservoir alone (shell + label), without any pattern. The
    Organic Bowl carries no label (see _build_bowl_reservoir)."""
    shell = _reservoir_functional_shell(dims.functional)
    if dims.bowl is not None:
        return shell
    label, _text = _label(dims.functional, dims.variant.id)
    return shell + label


def _cylinder_cavity(f: FunctionalDimensions) -> Part:
    h, r_in, r_seat = f.reservoir_height_mm, f.reservoir_inner_radius_mm, f.seat_radius_mm
    return revolve_profile(
        [(0, p.FLOOR_THICKNESS_MM), (r_in, p.FLOOR_THICKNESS_MM), (r_in, h - (r_seat - r_in)),
         (r_seat, h), (r_seat, h + 1), (0, h + 1)]
    )


# Organic Bowl loft resolution: sections along Z (body + rounded lip) and
# points per section (per groove). Fine enough that the grooves stay smooth
# in the slicer (no faceting along the spiral). Deterministic.
_BOWL_LOFT_SECTIONS = 64
_BOWL_LIP_SECTIONS = 4
_BOWL_POINTS_PER_GROOVE = 6
_BOWL_CAVITY_SECTIONS = 60


def _bowl_section(b: BowlDimensions, z: float) -> Wire:
    """Closed periodic spline through the textured outer surface at height z."""
    n_pts = b.groove_count * _BOWL_POINTS_PER_GROOVE
    pts: list[VectorLike] = []
    for k in range(n_pts):
        th = 2 * math.pi * k / n_pts
        r = b.textured_radius(th, z)
        pts.append(Vector(r * math.cos(th), r * math.sin(th), z))
    return Wire([Edge.make_spline(pts, periodic=True)])


def _bowl_cavity_solids(b: BowlDimensions | PetalDimensions | RoseBloomDimensions,
                        f: FunctionalDimensions,
                        *, ruled_step_mm: float | None = None) -> tuple[Solid, Part]:
    """Inner space of the bowl as (wall loft, interface revolve).

    Wall loft: circles on the inner profile (plain B-spline: fast booleans
    and meshing) from the floor up to where the wall reaches the insert
    interface radius. Interface: exactly the cylinder's r_in + 45 deg seat,
    sharing that circle.
    """
    h, r_in, r_seat = b.reservoir_height_mm, f.reservoir_inner_radius_mm, f.seat_radius_mm
    z_if = b.interface_start_mm()
    n_sections = (_BOWL_CAVITY_SECTIONS if ruled_step_mm is None
                  else max(2, math.ceil((z_if - b.smooth_base_height_mm) / ruled_step_mm) + 1))
    zs = [float(z) for z in np.linspace(b.smooth_base_height_mm, z_if, n_sections)[:-1]]
    zs.insert(0, b.floor_thickness_mm)
    circles = [Wire.make_circle(b.inner_radius(z), Plane.XY.offset(z)) for z in zs]
    loft = Solid.make_loft([*circles, Wire.make_circle(r_in, Plane.XY.offset(z_if))],
                           ruled=ruled_step_mm is not None)
    interface = revolve_profile(
        [(0.0, z_if), (r_in, z_if), (r_in, h - (r_seat - r_in)), (r_seat, h), (0.0, h)]
    )
    return loft, interface


def _bowl_outer_loft(b: BowlDimensions, z_from: float) -> Solid:
    """Textured outer skin: ONE loft from ``z_from`` to the opening through
    closed periodic splines — body sections up to the start of the rounded
    lip (grooves fade to zero there), then a few sections on the lip."""
    h, z_lip = b.reservoir_height_mm, b.lip_start_mm()
    body = np.linspace(z_from, z_lip, _BOWL_LOFT_SECTIONS)
    lip = z_lip + (h - z_lip) * np.arange(1, _BOWL_LIP_SECTIONS + 1) / _BOWL_LIP_SECTIONS
    return Solid.make_loft([_bowl_section(b, float(z)) for z in (*body, *lip)])


def _faces_of(shape: Solid | Part, *kinds: GeomType) -> list[Face]:
    return [fc for fc in shape.faces() if fc.geom_type in kinds]


def _planar_faces_between(shape: Solid | Part, z_lo: float, z_hi: float) -> list[Face]:
    out = []
    for fc in _faces_of(shape, GeomType.PLANE):
        z = fc.center().Z
        if z_lo <= z <= z_hi:
            out.append(fc)
    return out


def _build_bowl_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    """Organic Bowl, SEWN from its faces — no boolean against the lofted skin.

    Faces: flat bottom + 45 deg anti-elephant-foot chamfer (exact cone, the
    skin is groove-free there) + textured outer skin (one loft, ending in the
    rounded lip) + flat top face (lip → seat) + the insert interface (45 deg
    seat, r_in cylinder) + the inner wall loft + the flat floor. Booleans of
    the cavity against the B-spline skin took minutes and > 4 GB of RAM at
    the texture resolution needed here; sewing takes < 1 s and yields the
    same closed solid.

    No embossed floor label on this form: every way of adding text to a
    lofted B-spline solid was minutes slow or silently wrong in OCCT (see
    the occt-pitfalls skill); the release is identified by the variant id,
    the report and the release manifest instead.
    """
    f, b = dims.functional, dims.bowl
    assert isinstance(b, BowlDimensions)
    c = p.EDGE_CHAMFER_MM
    h, r_seat = b.reservoir_height_mm, f.seat_radius_mm
    r_c = b.outer_radius(c)
    foot = revolve_profile([(0.0, 0.0), (r_c - c, 0.0), (r_c, c), (0.0, c)])
    skin = _bowl_outer_loft(b, c)
    top_cap = _planar_faces_between(skin, h - 1e-3, h + 1e-3)[0]
    top_face = Face(top_cap.outer_wire(), [Wire.make_circle(r_seat, Plane.XY.offset(h))])
    wall_loft, interface = _bowl_cavity_solids(b, f)
    z_if = b.interface_start_mm()
    faces = [
        *_planar_faces_between(foot, -1e-6, 1e-6),
        *_faces_of(foot, GeomType.CONE),
        *[fc for fc in skin.faces() if fc.geom_type != GeomType.PLANE],
        top_face,
        *_faces_of(interface, GeomType.CYLINDER, GeomType.CONE),
        *[fc for fc in wall_loft.faces() if fc.geom_type != GeomType.PLANE],
        *_planar_faces_between(wall_loft, -1.0, z_if - 1e-3),
    ]
    part = as_part(Solid(Shell(faces)))
    if not (part.is_valid and part.volume > 0 and len(part.solids()) == 1):
        raise RuntimeError("Organic Bowl: sewing the reservoir faces did not give one valid solid")
    cavity = as_part(wall_loft) + interface
    text = ""
    features = ReservoirFeatures(
        outer_diameter_mm=2 * b.belly_radius_mm,
        functional_wall_outer_diameter_mm=2 * f.wall_outer_radius_mm,
        inner_diameter_mm=2 * f.reservoir_inner_radius_mm,
        height_mm=h,
        wall_thickness_mm=b.wall_thickness_mm,
        floor_thickness_mm=p.FLOOR_THICKNESS_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        edge_chamfer_mm=c,
        pattern=dims.decor.texture,
        pattern_band_height_mm=0.0,
        pattern_helix_angle_deg=0.0,
        label_text=text,
        form=dims.variant.form.type,
        belly_diameter_mm=2 * b.belly_radius_mm,
        groove_count=b.groove_count,
        groove_depth_mm=b.groove_depth_mm,
    )
    return ReservoirPartResult(part=part, features=features, cavity=cavity)


# Petal Crown surface resolution (deterministic): grid points per petal
# around, the vertical step below the reservoir top and the rows across the
# crown. Fine enough for the veins (~10 points per vein) and the petal edges
# (ramp PETAL_EDGE_MM). The grid is the pole net of a degree-1 B-spline
# surface: each cell is a bilinear patch between two vertical columns, so its
# slope never exceeds that of its columns (checked by derive_petal) — no
# facet can tilt into an overhang, and the whole surface is ONE face.
_PETAL_POINTS_PER_PETAL = 96
_PETAL_Z_STEP_MM = 0.6
# Rose: finer grid for the striations (~6 points per striation) and the lips.
_ROSE_POINTS_PER_PETAL = 240
_ROSE_Z_STEP_MM = 0.5
# Rose grid faces: blocks of this many columns (each with its attached mesh).
_ROSE_MESH_BLOCK_COLUMNS = 48
# Mesh of the Rose's other faces (relative deflection / angle, as build123d's
# default STL export).
_ROSE_OTHER_FACES_DEFLECTION = 0.001
_ROSE_OTHER_FACES_ANGLE_RAD = 0.1
_PETAL_CROWN_ROWS = 24
_PETAL_SEW_TOLERANCE_MM = 1e-4
# Inner wall of the Petal Crown: a RULED loft (cones between circles every
# 1 mm), not a smooth spline — the cup narrows along the insert's funnel and
# bends into the 40 deg interface cone, where an interpolating spline dips
# inwards between sections (measured 0.22 mm insert gap at z 124.4 instead of
# the derived >= 0.5). Between ruled sections the radius is interpolated
# linearly, as is the insert envelope, so the gap never drops below the
# sampled one.
_PETAL_CAVITY_STEP_MM = 1.0


def _bilinear_faces(grid: np.ndarray, block: int | None) -> list[tuple[Any, Any]]:
    """(Geom surface, TopoDS face) pairs of degree-1 B-splines through a
    (rows, columns, 3) grid periodic in the columns (counter-clockwise around
    Z; rows go up). The pole net IS the surface at the grid points.

    ``block`` None: one periodic face (Petal Crown, as released in v5.3.0).
    Otherwise blocks of ``block`` columns sharing their boundary columns
    (Rose): each block later gets the grid's own triangulation attached
    (:func:`_attach_grid_meshes`)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
    from OCP.Geom import Geom_BSplineSurface
    from OCP.gp import gp_Pnt

    rows, cols, _ = grid.shape

    def knots(n: int) -> tuple[Any, Any]:
        k, m = Array1_double(1, n), Array1_int(1, n)
        for i in range(n):
            k.SetValue(i + 1, float(i))
            m.SetValue(i + 1, 2 if i in (0, n - 1) else 1)
        return k, m

    out = []
    v_knots, v_mult = knots(rows)
    if block is None:
        poles = Array2_gp_Pnt(1, cols, 1, rows)
        for i in range(cols):
            for j in range(rows):
                poles.SetValue(i + 1, j + 1, gp_Pnt(*(float(v) for v in grid[j, i])))
        u_knots, u_mult = Array1_double(1, cols + 1), Array1_int(1, cols + 1)
        for i in range(cols + 1):
            u_knots.SetValue(i + 1, float(i))
            u_mult.SetValue(i + 1, 1)
        surface = Geom_BSplineSurface(poles, u_knots, v_knots, u_mult, v_mult, 1, 1, True, False)
        return [(surface, BRepBuilderAPI_MakeFace(surface, 1e-6).Face())]
    for start in range(0, cols, block):
        idx = [i % cols for i in range(start, min(start + block, cols) + 1)]
        poles = Array2_gp_Pnt(1, len(idx), 1, rows)
        for a, i in enumerate(idx):
            for j in range(rows):
                poles.SetValue(a + 1, j + 1, gp_Pnt(*(float(v) for v in grid[j, i])))
        u_knots, u_mult = knots(len(idx))
        surface = Geom_BSplineSurface(poles, u_knots, v_knots, u_mult, v_mult, 1, 1, False, False)
        out.append((surface, BRepBuilderAPI_MakeFace(surface, 1e-6).Face()))
    return out


def ensure_exact_mesh(shape: Shape) -> None:
    """(Re)attach the exact grid meshes of a Rose reservoir and mesh its other
    faces onto the same edge nodes — call right before anything meshes the
    part (STL export, renders).

    Needed again after every ``bounding_box()``: build123d's BoundBox runs
    ``BRepTools.Clean`` on the shape (drops all meshes), and OCCT's own mesher
    needs many minutes for the Rose grid faces. A no-op on shapes without
    degree-1 B-spline grid faces."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh

    if _attach_grid_meshes(shape):
        BRepMesh_IncrementalMesh(shape.wrapped, _ROSE_OTHER_FACES_DEFLECTION, True,
                                 _ROSE_OTHER_FACES_ANGLE_RAD, True)


def _attach_grid_meshes(solid: Shape) -> int:
    """Give every degree-1 B-spline grid face its exact triangulation — two
    triangles per grid cell through the poles, which ARE the surface's grid
    points — plus the matching node chains on its edges.

    OCCT's own mesher needs ~200 s and ~60 triangles per (nearly flat) cell
    of the Rose grid at the STL tolerance; with this mesh attached (deflection
    0, so every mesh request accepts it) STL export and renders reuse it, and
    the neighbouring planar faces are meshed onto the same edge nodes — a
    watertight STL in well under a second. Returns the number of grid faces."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve2d
    from OCP.collections import Array1_double, Array1_int
    from OCP.GeomAbs import GeomAbs_BSplineSurface
    from OCP.GeomAdaptor import GeomAdaptor_Surface
    from OCP.gp import gp_Pnt2d
    from OCP.Poly import Poly_PolygonOnTriangulation, Poly_Triangle, Poly_Triangulation
    from OCP.TopLoc import TopLoc_Location

    builder = BRep_Builder()
    attached = 0
    for face in solid.faces():
        adaptor = GeomAdaptor_Surface(BRep_Tool.Surface_s(face.wrapped))
        if adaptor.GetType() != GeomAbs_BSplineSurface:
            continue
        bs = adaptor.BSpline()
        if bs.UDegree() != 1 or bs.VDegree() != 1 or bs.IsUPeriodic():
            continue  # only the Rose's (non-periodic) grid blocks
        nu, nv = bs.NbUPoles(), bs.NbVPoles()

        def nid(i: int, j: int, nu: int = nu) -> int:
            return j * nu + i + 1

        tri = Poly_Triangulation(nu * nv, 2 * (nu - 1) * (nv - 1), True)
        for j in range(nv):
            for i in range(nu):
                tri.SetNode(nid(i, j), bs.Pole(i + 1, j + 1))
                tri.SetUVNode(nid(i, j), gp_Pnt2d(bs.UKnot(i + 1), bs.VKnot(j + 1)))
        k = 1
        for j in range(nv - 1):
            for i in range(nu - 1):
                a, b, c, d = nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)
                tri.SetTriangle(k, Poly_Triangle(a, b, c))
                tri.SetTriangle(k + 1, Poly_Triangle(a, c, d))
                k += 2
        tri.Deflection(0.0)
        builder.UpdateFace(face.wrapped, tri)
        attached += 1
        for edge in face.edges():
            pc = BRepAdaptor_Curve2d(edge.wrapped, face.wrapped)
            t0, t1 = pc.FirstParameter(), pc.LastParameter()
            p0, p1 = pc.Value(t0), pc.Value(t1)
            if abs(p0.X() - p1.X()) < 1e-6:  # u = const: runs along v
                i = round(p0.X())
                nodes = [(nid(i, j), float(j)) for j in range(nv)]
                s0, s1 = p0.Y(), p1.Y()
            else:
                j = round(p0.Y())
                nodes = [(nid(i, j), float(i)) for i in range(nu)]
                s0, s1 = p0.X(), p1.X()
            if s1 < s0:
                nodes.reverse()
            ids, params = Array1_int(1, len(nodes)), Array1_double(1, len(nodes))
            for q, (node, sv) in enumerate(nodes):
                ids.SetValue(q + 1, node)
                params.SetValue(q + 1, t0 + (t1 - t0) * (sv - s0) / (s1 - s0))
            poly = Poly_PolygonOnTriangulation(ids, params)
            poly.Deflection(0.0)
            builder.UpdateEdge(edge.wrapped, poly, tri, TopLoc_Location())
    return attached


def _horizontal_face(surfaces: list[Any], v: float, z: float, hole: Any = None) -> Any:
    """Planar face at height z bounded by the v-iso curves of a ring of grid
    surface blocks (the same curves as their edges, so sewing joins them
    exactly), optionally holed by a closed edge."""
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakeEdge,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_MakeWire,
    )
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from OCP.ShapeFix import ShapeFix_Face

    mw = BRepBuilderAPI_MakeWire()
    for surface in surfaces:
        mw.Add(BRepBuilderAPI_MakeEdge(surface.VIso(float(v))).Edge())
    outer = mw.Wire()
    mf = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0.0, 0.0, z), gp_Dir(0.0, 0.0, 1.0)), outer, True)
    if hole is not None:
        mf.Add(BRepBuilderAPI_MakeWire(hole).Wire())
    fix = ShapeFix_Face(mf.Face())
    fix.FixOrientation()
    fix.Perform()
    return fix.Face()


def _petal_cavity_shell(b: PetalDimensions | RoseBloomDimensions, f: FunctionalDimensions) -> tuple[list[Face], Part, Edge]:
    """Exact inner faces (wall loft + floor + insert interface, as for the
    Organic Bowl), sewn, and the 45 deg seat's top circle (shared with the
    top face)."""
    wall_loft, interface = _bowl_cavity_solids(b, f, ruled_step_mm=_PETAL_CAVITY_STEP_MM)
    z_if = b.interface_start_mm()
    faces = [
        *_faces_of(interface, GeomType.CYLINDER, GeomType.CONE),
        *[fc for fc in wall_loft.faces() if fc.geom_type != GeomType.PLANE],
        *_planar_faces_between(wall_loft, -1.0, z_if - 1e-3),
    ]
    sewn = Shell(faces)
    h, r_seat = b.reservoir_height_mm, f.seat_radius_mm
    seat = [e for e in sewn.edges()
            if abs(e.center().Z - h) < 1e-6 and abs(e.radius - r_seat) < 1e-6]
    if len(seat) != 1:
        raise RuntimeError("Petal Crown: seat circle of the insert interface not found")
    return list(sewn.faces()), as_part(wall_loft) + interface, seat[0]


def petal_surface_grids(b: PetalDimensions, chamfer: float) -> dict[str, np.ndarray]:
    """Grids (rows, columns, 3) of the Petal Crown's outer surfaces: the 45
    deg chamfer ring, the petal surface (rows at fixed Z below the reservoir
    top, then at fractions of the local rim height, so the last row IS the
    scalloped rim), the rim strip and the crown's inner face (from the
    reservoir top up to the rim)."""
    h = b.reservoir_height_mm
    rose = isinstance(b, RoseDimensions)
    n = b.petal_count * (_ROSE_POINTS_PER_PETAL if rose else _PETAL_POINTS_PER_PETAL)
    th = 2 * math.pi * np.arange(n) / n
    cos_t, sin_t = np.cos(th), np.sin(th)
    rim = b.top_edge(th)

    def ring(r: np.ndarray, z: np.ndarray | float) -> np.ndarray:
        z_arr = np.broadcast_to(np.asarray(z, dtype=float), r.shape)
        return np.stack([r * cos_t, r * sin_t, z_arr], axis=-1)

    r0 = np.vectorize(b.outer_radius)
    n_z = max(2, math.ceil((h - chamfer) / (_ROSE_Z_STEP_MM if rose else _PETAL_Z_STEP_MM)))
    zs = np.linspace(chamfer, h, n_z + 1)
    s = np.arange(1, _PETAL_CROWN_ROWS + 1) / _PETAL_CROWN_ROWS
    crown_z = [h + si * (rim - h) for si in s]
    outer = np.stack([ring(r0(z) + b.relief(th, z), z) for z in [*zs, *crown_z]])
    foot = ring(np.hypot(outer[0, :, 0], outer[0, :, 1]) - chamfer, 0.0)
    inner = np.stack([ring(r0(z) - b.wall_thickness_mm, z) for z in [np.full(n, h), *crown_z]])
    return {
        "chamfer": np.stack([foot, outer[0]]),
        "petals": outer,
        "rim": np.stack([outer[-1], inner[-1]]),
        "crown_inner": inner,
    }


def _build_petal_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    """Petal Crown: degree-1 B-spline faces in column blocks (chamfer, petals, rim strip,
    crown inner face) + flat bottom and top faces + the exact inner wall and
    insert interface of the Organic Bowl, sewn into one closed solid — no
    booleans with the petal surface (a face-per-triangle mesh gave a 630 MB
    STEP; this one is ~12 MB and builds in about a second)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.ShapeFix import ShapeFix_Solid
    from OCP.TopoDS import TopoDS

    f, b = dims.functional, dims.bowl
    assert isinstance(b, PetalDimensions)
    c = p.EDGE_CHAMFER_MM
    h = b.reservoir_height_mm
    grids = petal_surface_grids(b, c)
    rose = isinstance(b, RoseDimensions)
    block = _ROSE_MESH_BLOCK_COLUMNS if rose else None
    surfaces = {k: _bilinear_faces(g, block) for k, g in grids.items()}
    cavity_faces, cavity, seat = _petal_cavity_shell(b, f)
    bottom = _horizontal_face([sf for sf, _fc in surfaces["chamfer"]], 0.0, 0.0)
    top = _horizontal_face([sf for sf, _fc in surfaces["crown_inner"]], 0.0, h, hole=seat.wrapped)
    sewing = BRepBuilderAPI_Sewing(_PETAL_SEW_TOLERANCE_MM)
    grid_faces = [fc for blocks in surfaces.values() for _sf, fc in blocks]
    for face in [bottom, top, *grid_faces, *(fc.wrapped for fc in cavity_faces)]:
        sewing.Add(face)
    sewing.Perform()
    if sewing.NbFreeEdges() or sewing.NbMultipleEdges():
        raise RuntimeError(
            f"Petal Crown: shell not closed ({sewing.NbFreeEdges()} free, "
            f"{sewing.NbMultipleEdges()} multiple edges)")
    fix = ShapeFix_Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(sewing.SewedShape())).Solid())
    fix.Perform()
    solid = Solid(fix.Solid())
    if rose:
        ensure_exact_mesh(solid)
    part = as_part(solid)
    features = ReservoirFeatures(
        outer_diameter_mm=2 * b.belly_radius_mm,
        functional_wall_outer_diameter_mm=2 * f.wall_outer_radius_mm,
        inner_diameter_mm=2 * f.reservoir_inner_radius_mm,
        height_mm=h,
        wall_thickness_mm=b.wall_thickness_mm,
        floor_thickness_mm=p.FLOOR_THICKNESS_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        edge_chamfer_mm=c,
        pattern=dims.decor.texture,
        pattern_band_height_mm=0.0,
        pattern_helix_angle_deg=0.0,
        label_text="",
        form=dims.variant.form.type,
        belly_diameter_mm=2 * b.belly_radius_mm,
        petal_count=b.petal_count,
        petal_rows=b.petal_rows,
        crown_top_mm=b.crown_top_mm,
    )
    return ReservoirPartResult(part=part, features=features, cavity=cavity)


# Rose Bloom: smooth (degree-3) B-spline approximation of each petal face
# through its sample grid — a few dozen poles per face, so the OCCT fuse of
# 15 petals with the cup stays robust (the degree-1 grid skins of the Rose
# made booleans fail).
_BLOOM_FIT_TOLERANCE_MM = 0.02
_BLOOM_SEW_TOLERANCE_MM = 1e-3
_BLOOM_FUSE_FUZZY_MM = 1e-3
_BLOOM_PROFILE_POINTS = 60
_BLOOM_BED_EXTENSION_MM = 1.0
_BLOOM_MESH_TOLERANCE_MM = 0.05  # as BOWL_STL_TOLERANCE_MM: smooth veins in the slicer
_BLOOM_MESH_ANGLE_RAD = 0.15


def _fit_surface(grid: np.ndarray) -> Any:
    """Degree-3 B-spline surface through a (rows, columns, 3) grid (U across)."""
    from OCP.Approx import Approx_IsoParametric
    from OCP.collections import Array2_gp_Pnt
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
    from OCP.gp import gp_Pnt

    rows, cols, _ = grid.shape
    pts = Array2_gp_Pnt(1, cols, 1, rows)
    for i in range(cols):
        for j in range(rows):
            pts.SetValue(i + 1, j + 1, gp_Pnt(*(float(c) for c in grid[j, i])))
    # Iso-parametric: grid index (i, j) <-> parameter (i, j) on EVERY fitted
    # face, so the ruled edge strips join each outer point to its own inner
    # point (chord-length parameters differ between the outer and inner
    # faces and skew the strips).
    fit = GeomAPI_PointsToBSplineSurface()
    fit.Init(pts, Approx_IsoParametric, 3, 3, GeomAbs_C2, _BLOOM_FIT_TOLERANCE_MM)
    if not fit.IsDone():
        raise RuntimeError("Rose Bloom: fitting a petal surface failed")
    return fit.Surface()


def _sew_solid(faces: list[Any], what: str) -> Solid:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.ShapeFix import ShapeFix_Solid
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopoDS import TopoDS

    sewing = BRepBuilderAPI_Sewing(_BLOOM_SEW_TOLERANCE_MM)
    for face in faces:
        sewing.Add(face)
    sewing.Perform()
    sewn = sewing.SewedShape()
    if sewn.ShapeType() != TopAbs_SHELL or sewing.NbFreeEdges() or sewing.NbMultipleEdges():
        raise RuntimeError(f"Rose Bloom: {what} did not sew into one closed shell "
                           f"({sewing.NbFreeEdges()} free, {sewing.NbMultipleEdges()} multiple edges)")
    fix = ShapeFix_Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(sewn)).Solid())
    fix.Perform()
    solid = Solid(fix.Solid())
    if not (solid.is_valid and solid.volume > 0):
        raise RuntimeError(f"Rose Bloom: {what} is not a valid solid")
    return solid


def petal_solid(b: RoseBloomDimensions, placed: PlacedPetal) -> Solid:
    """One petal sheet as a closed solid: outer and inner B-spline faces and
    the four ruled strips between their boundaries (root, top edge, sides)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace
    from OCP.BRepFill import BRepFill

    outer, inner, _n = b.petal_grids(placed)
    on_bed = placed.base_height_mm <= p.EDGE_CHAMFER_MM
    if on_bed:
        # A petal standing on the bed: extend the root straight down and cut
        # it with the exact bed plane below — its foot is then exactly
        # coplanar with the cup's flat bottom (a fitted near-planar root
        # strip leaves slivers against the foot chamfer in the fuse).
        drop = np.array([0.0, 0.0, placed.base_height_mm + _BLOOM_BED_EXTENSION_MM])
        outer = np.concatenate([outer[:1] - drop, outer])
        inner = np.concatenate([inner[:1] - drop, inner])
    s_out, s_in = _fit_surface(outer), _fit_surface(inner)
    faces = [BRepBuilderAPI_MakeFace(s_out, 1e-6).Face(), BRepBuilderAPI_MakeFace(s_in, 1e-6).Face()]
    for iso in ("U1", "U2", "V1", "V2"):
        edges = []
        for srf in (s_out, s_in):
            u1, u2, v1, v2 = srf.Bounds()
            par = {"U1": u1, "U2": u2, "V1": v1, "V2": v2}[iso]
            curve = srf.UIso(par) if iso[0] == "U" else srf.VIso(par)
            edges.append(BRepBuilderAPI_MakeEdge(curve).Edge())
        faces.append(BRepFill.Face_s(edges[0], edges[1]))
    solid = _sew_solid(faces, f"petal {placed.layer}/{placed.index}")
    if not on_bed:
        return solid
    size = 4 * (b.belly_radius_mm + b.top_z_mm)
    above_bed = Pos(-size / 2, -size / 2, 0) * Solid.make_box(size, size, size)
    cut = Compound(solid.intersect(above_bed)).solids()
    if len(cut) != 1 or not cut[0].is_valid:
        raise RuntimeError(f"Rose Bloom: trimming petal {placed.layer}/{placed.index} at the bed failed")
    return cut[0]


def _bloom_cup(b: RoseBloomDimensions, f: FunctionalDimensions) -> tuple[Solid, Part]:
    """The functional cup, sewn from exact faces: flat bottom, 45 deg foot
    chamfer, the smooth revolved outer profile, the flat round rim at the
    reservoir top (outer circle -> seat) and the insert cavity."""
    c = p.EDGE_CHAMFER_MM
    h = b.reservoir_height_mm
    r_c = b.outer_radius(c)
    zs = np.linspace(c, h, _BLOOM_PROFILE_POINTS)
    profile = Edge.make_spline([Vector(b.outer_radius(float(z)), 0, float(z)) for z in zs])
    side = Face.revolve(profile, 360, Axis.Z)
    foot = Face.revolve(Edge.make_line((r_c - c, 0, 0), (r_c, 0, c)), 360, Axis.Z)
    bottom = Face(Wire.make_circle(r_c - c))
    cavity_faces, cavity, seat = _petal_cavity_shell(b, f)
    rim = Face(Wire.make_circle(b.outer_radius(h), Plane.XY.offset(h)), [Wire([seat])])
    faces = [bottom.wrapped, foot.wrapped, side.wrapped, rim.wrapped, *(fc.wrapped for fc in cavity_faces)]
    return _sew_solid(faces, "cup"), cavity


def _fill_enclosed_voids(solid: Solid) -> Solid:
    """The solid bounded by its outer shell only: closed pockets trapped
    where neighbouring petal roots overlap against the cup (inner shells,
    unreachable from outside) become material."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid
    from OCP.BRepClass3d import BRepClass3d
    from OCP.TopoDS import TopoDS

    if len(solid.shells()) == 1:
        return solid
    outer = BRepClass3d.OuterShell_s(TopoDS.Solid(solid.wrapped))
    filled = Solid(BRepBuilderAPI_MakeSolid(outer).Solid())
    if not filled.is_valid or len(filled.shells()) != 1 or filled.volume < solid.volume:
        raise RuntimeError("Rose Bloom: filling the enclosed pockets failed")
    return filled


def _build_rose_bloom_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    """Rose Bloom: the functional cup fused with every (smooth) petal sheet
    in OCCT general fuses — the exact model, measured and exported as STEP.
    With the petal texture on, the STL to print is the cup and the textured
    petals united on the mesh (``print_mesh``): OCCT booleans of many wavy
    B-spline faces are unreliable (lost bodies, unmeshable faces)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.collections import List_TopoDS_Shape

    f, textured = dims.functional, dims.bowl
    assert isinstance(textured, RoseBloomDimensions)
    b = textured.smooth()
    cup, cavity = _bloom_cup(b, f)
    # One general fuse per petal layer (A, then B, then C): near-tangent
    # contacts between the tucked edge of one layer and the face of the next
    # are resolved layer by layer, which keeps the shell orientable.
    shape = cup.wrapped
    for li, layer in enumerate(b.spec.layers):
        tools = List_TopoDS_Shape()
        for placed in b.petals:
            if placed.layer == li:
                tools.Append(petal_solid(b, placed).wrapped)
        args = List_TopoDS_Shape()
        args.Append(shape)
        fuse = BRepAlgoAPI_Fuse()
        fuse.SetArguments(args)
        fuse.SetTools(tools)
        fuse.SetRunParallel(True)
        fuse.SetFuzzyValue(_BLOOM_FUSE_FUZZY_MM)
        fuse.Build()
        if not fuse.IsDone():
            raise RuntimeError(f"Rose Bloom: fusing petal layer {layer.name} with the cup failed")
        shape = fuse.Shape()
    solids = Compound(shape).solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise RuntimeError(f"Rose Bloom: the fuse gave {len(solids)} solid(s) — expected one valid solid")
    solid = _fill_enclosed_voids(solids[0])
    part = as_part(solid)
    h = b.reservoir_height_mm
    features = ReservoirFeatures(
        outer_diameter_mm=2 * b.belly_radius_mm,
        functional_wall_outer_diameter_mm=2 * f.wall_outer_radius_mm,
        inner_diameter_mm=2 * f.reservoir_inner_radius_mm,
        height_mm=h,
        wall_thickness_mm=b.wall_thickness_mm,
        floor_thickness_mm=p.FLOOR_THICKNESS_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        edge_chamfer_mm=p.EDGE_CHAMFER_MM,
        pattern=dims.decor.texture,
        pattern_band_height_mm=0.0,
        pattern_helix_angle_deg=0.0,
        label_text="",
        form=dims.variant.form.type,
        belly_diameter_mm=2 * b.belly_radius_mm,
        petal_count=len(b.petals),
        petal_rows=len(b.spec.layers),
        crown_top_mm=b.top_z_mm,
    )
    print_mesh = _bloom_print_mesh(textured, cup) if textured.spec.texture.enabled else None
    return ReservoirPartResult(part=part, features=features, cavity=cavity, print_mesh=print_mesh)


def _bloom_print_mesh(b: RoseBloomDimensions, cup: Solid) -> TriangleMesh:
    """Cup + textured petals, each meshed alone and united on the mesh."""
    meshes = [solid_mesh(cup, _BLOOM_MESH_TOLERANCE_MM, _BLOOM_MESH_ANGLE_RAD)]
    meshes += [solid_mesh(petal_solid(b, placed), _BLOOM_MESH_TOLERANCE_MM, _BLOOM_MESH_ANGLE_RAD)
               for placed in b.petals]
    mesh = union_meshes(meshes, fill_voids=True)
    check = check_mesh(mesh)
    if not check.watertight:
        raise RuntimeError(f"Rose Bloom: the print mesh is not one closed body: {check}")
    return mesh


def build_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    if isinstance(dims.bowl, RoseBloomDimensions):
        return _build_rose_bloom_reservoir(dims)
    if isinstance(dims.bowl, PetalDimensions):
        return _build_petal_reservoir(dims)
    if dims.bowl is not None:
        return _build_bowl_reservoir(dims)
    f, dec = dims.functional, dims.decor
    _label_part, text = _label(f, dims.variant.id)
    part = reservoir_functional_shell(dims) + reservoir_decor(dims)
    part = part - _edge_chamfer_cutters(f.outer_diameter_mm / 2, f.reservoir_height_mm)

    features = ReservoirFeatures(
        outer_diameter_mm=f.outer_diameter_mm,
        functional_wall_outer_diameter_mm=2 * f.wall_outer_radius_mm,
        inner_diameter_mm=2 * f.reservoir_inner_radius_mm,
        height_mm=f.reservoir_height_mm,
        wall_thickness_mm=p.WALL_THICKNESS_MM,
        floor_thickness_mm=p.FLOOR_THICKNESS_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        edge_chamfer_mm=p.EDGE_CHAMFER_MM,
        pattern=dec.texture,
        pattern_band_height_mm=p.TEXTURE_BAND_HEIGHT_MM
        if PATTERNS[dec.texture.type].has_relief
        else 0.0,
        pattern_helix_angle_deg=dec.helix_angle_deg,
        label_text=text,
    )
    label_only, _t = _label(f, dims.variant.id)
    return ReservoirPartResult(
        part=part, features=features, cavity=_cylinder_cavity(f) - label_only
    )


# --------------------------------------------------------------------------
# Insert with integrated cup floor
# --------------------------------------------------------------------------


def below_smooth_funnel_underside(f: FunctionalDimensions) -> Part:
    """Solid region below the funnel underside: a smooth cone rising from the
    wick column top (``z_cup_bottom``) with ``funnel_slope`` (REQ-021)."""
    m = math.tan(math.radians(f.funnel_slope_deg))
    r_c = f.wick_column_radius_mm
    z0 = f.z_cup_bottom_mm
    r_big = f.seat_radius_mm + 5.0
    z_bot = f.z_column_bottom_mm - 5.0
    return revolve_profile(
        [(0, z_bot), (r_big, z_bot), (r_big, z0 + m * (r_big - r_c)), (0, z0 - m * r_c)]
    )


def below_smooth_funnel_top(f: FunctionalDimensions) -> Part:
    """Solid region below the smooth soil-side funnel cone (REQ-018/021): a cone
    through ``z_funnel_top_at_column`` at the column radius, rising with
    ``funnel_top_slope`` — parallel to the funnel underside."""
    m = math.tan(math.radians(f.funnel_top_slope_deg))
    r_c = f.wick_column_radius_mm
    z0 = f.z_funnel_top_at_column_mm
    r_big = f.seat_radius_mm + 5.0
    z_bot = f.z_column_bottom_mm - 5.0
    return revolve_profile(
        [(0, z_bot), (r_big, z_bot), (r_big, z0 + m * (r_big - r_c)), (0, z0 - m * r_c)]
    )


def wick_bottom_slot_offsets(f: FunctionalDimensions) -> list[float]:
    """Y offsets of the parallel slots in the wick column's bottom plate:
    centred on the axis, every ``wick_bottom_slot_pitch``, kept fully inside
    the bore minus one slot width (so the plate keeps a solid rim)."""
    r_bore = f.wick_column_radius_mm - p.WALL_THICKNESS_MM
    pitch, width = p.WICK_BOTTOM_SLOT_PITCH_MM, p.WICK_BOTTOM_SLOT_WIDTH_MM
    limit = r_bore - 1.5 * width
    n = int(limit // pitch)
    return [k * pitch for k in range(-n, n + 1)]


def funnel_slot_layout(f: FunctionalDimensions) -> list[float]:
    """Angles (deg) of the radial funnel slots: ``floor_slot_count`` evenly
    spaced from 0°, skipping slots that would cut the fill tube."""
    n = p.FLOOR_SLOT_COUNT
    r1 = f.wick_column_radius_mm + p.FLOOR_SLOT_INNER_OFFSET_MM
    r2 = r1 + p.FLOOR_SLOT_LENGTH_MM
    tube_x = f.fill_tube_center_radius_mm
    keep = f.fill_tube_outer_radius_mm + p.FLOOR_SLOT_WIDTH_MM / 2 + p.WALL_THICKNESS_MM
    angles = []
    for j in range(n):
        a = 360.0 * j / n
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        t = min(max(tube_x * ux, r1), r2)
        if math.hypot(tube_x - t * ux, -t * uy) >= keep:
            angles.append(a)
    return angles


def build_insert(dims: PlanterDimensions) -> InsertPartResult:
    f = dims.functional
    w = p.WALL_THICKNESS_MM
    c = p.EDGE_CHAMFER_MM
    r_ins, r_in = f.insert_outer_radius_mm, f.insert_inner_radius_mm
    r_col = f.wick_column_radius_mm
    z_cb, z_cup = f.z_column_bottom_mm, f.z_cup_bottom_mm
    h_res, z_top = f.reservoir_height_mm, f.height_mm
    centers = f.wick_column_centers_mm

    # Outer body: cylinder/seat/rim envelope minus everything below the
    # smooth funnel underside, plus the single central wick column (clipped
    # by the soil-side surface so it ends flush with the funnel).
    envelope = revolve_profile(
        [
            (0, z_cup),
            (r_ins, z_cup),
            (r_ins, f.z_seat_start_mm),
            (f.seat_radius_mm, h_res),
            (f.seat_radius_mm, z_top),
            (0, z_top),
        ]
    )
    below_outer = below_smooth_funnel_underside(f)
    below_inner = below_smooth_funnel_top(f)
    outer = envelope - below_outer
    col_top = f.z_funnel_top_at_column_mm + 1.0
    column = _z_cylinder(r_col, z_cb, col_top) & below_inner
    outer = outer + column

    # Soil cavity: sleeve above the smooth soil-side funnel cone (chamfered
    # top edge) + the column bore, open at the bottom.
    sleeve = revolve_profile(
        [(0, z_cup), (r_in, z_cup), (r_in, z_top - c), (r_in + c, z_top), (r_in + c, z_top + 1),
         (0, z_top + 1)]
    )
    # The bore starts above the column's bottom plate (REQ-020): soil stays in
    # the wick; water enters through the narrow bottom slots and side slots.
    z_bore = z_cb + p.WICK_BOTTOM_THICKNESS_MM
    cavity = (sleeve - below_inner) + _z_cylinder(r_col - w, z_bore, col_top + 1)
    part = outer - cavity

    # Fill tube: merged into the wall, resting on the cup floor (clipped by
    # the outer body, so it never hangs), bore through the floor into the
    # reservoir, 45 deg chamfered mouth.
    tube_x = f.fill_tube_center_radius_mm
    bore_r = p.FILL_TUBE_INNER_DIAMETER_MM / 2
    m = p.FILL_TUBE_MOUTH_CHAMFER_MM
    tube_body = _z_cylinder(f.fill_tube_outer_radius_mm, z_cup, z_top, x=tube_x)
    part = part + (tube_body & outer)

    cutters: list[Part] = [
        _z_cylinder(bore_r, z_cb - 1, z_top + 1, x=tube_x),
        Pos(tube_x, 0, z_top - m) * Cone(bore_r, bore_r + m + 1, m + 1, align=_BOTTOM),
    ]

    # Finger notches in the rim (90/270 deg): arc of a horizontal, radial
    # cylinder — its surface faces upward, no overhang.
    half_w, depth = p.GRIP_NOTCH_WIDTH_MM / 2, p.GRIP_NOTCH_DEPTH_MM
    notch_r = (half_w**2 + depth**2) / (2 * depth)
    notch = Pos((r_in + f.seat_radius_mm) / 2, 0, z_top - depth + notch_r) * (
        Rot(0, 90, 0) * Cylinder(notch_r, f.seat_radius_mm - r_in + 4, align=_CENTER)
    )
    cutters += [Rot(0, 0, a) * notch for a in (90.0, 270.0)]

    # Rhombic wick slots in the column (no horizontal overhang).
    hw, hh = p.WICK_SLOT_WIDTH_MM / 2, p.WICK_SLOT_HEIGHT_MM / 2
    with BuildPart() as rhombus:
        with BuildSketch(Plane.YZ):
            Polygon((0, -hh), (hw, 0), (0, hh), (-hw, 0), align=None)
        extrude(amount=r_col + 1)
    assert rhombus.part is not None
    slot_z = z_cb + p.WICK_COLUMN_HEIGHT_MM / 2
    for x, y in centers:
        for k in range(p.WICK_SLOT_COUNT):
            angle = (k + 0.5) * 360.0 / p.WICK_SLOT_COUNT
            cutters.append(Pos(x, y, slot_z) * Rot(0, 0, angle) * rhombus.part)

    # Parallel narrow slots through the column's bottom plate, clipped to
    # the bore (the plate rests on the bed when printing — no overhang).
    bottom_slots = wick_bottom_slot_offsets(f)
    bore_disc = _z_cylinder(r_col - w, z_cb - 1, z_bore + 0.5)
    slot_len = 2 * r_col
    cutters += [
        Pos(0, y, z_cb - 1) * Box(slot_len, p.WICK_BOTTOM_SLOT_WIDTH_MM, z_bore - z_cb + 1.5,
                                  align=_BOTTOM) & bore_disc
        for y in bottom_slots
    ]

    # Radial funnel slots (drainage/aeration): vertical prisms through the
    # funnel only.
    funnel_slots = funnel_slot_layout(f)
    r1 = r_col + p.FLOOR_SLOT_INNER_OFFSET_MM
    length = p.FLOOR_SLOT_LENGTH_MM
    prism_h = (
        f.z_funnel_top_at_column_mm - z_cup
        + math.tan(math.radians(f.funnel_top_slope_deg)) * (r1 + length - r_col) + 2
    )
    slot_prism = Pos(r1 + length / 2, 0, z_cup - 1) * Box(
        length, p.FLOOR_SLOT_WIDTH_MM, prism_h + 1, align=_BOTTOM
    )
    cutters += [Rot(0, 0, a) * slot_prism for a in funnel_slots]

    part = part.cut(*cutters)

    soil_space = (cavity & _z_cylinder(r_in + c + 1, z_cb, z_top)) - tube_body

    features = InsertFeatures(
        outer_diameter_mm=2 * r_ins,
        inner_diameter_mm=2 * r_in,
        seat_diameter_mm=2 * f.seat_radius_mm,
        top_z_mm=z_top,
        wick_column_count=len(centers),
        wick_column_outer_diameter_mm=2 * r_col,
        wick_column_bottom_z_mm=z_cb,
        wick_slot_count=p.WICK_SLOT_COUNT,
        wick_bottom_thickness_mm=p.WICK_BOTTOM_THICKNESS_MM,
        wick_bottom_slot_count=len(bottom_slots),
        wick_bottom_slot_width_mm=p.WICK_BOTTOM_SLOT_WIDTH_MM,
        cup_bottom_z_mm=z_cup,
        floor_top_max_z_mm=f.z_floor_top_max_mm,
        funnel_slope_deg=f.funnel_slope_deg,
        funnel_slot_count=len(funnel_slots),
        fill_tube_inner_diameter_mm=p.FILL_TUBE_INNER_DIAMETER_MM,
        fill_tube_center_radius_mm=tube_x,
        fill_tube_mouth_chamfer_mm=m,
        grip_notch_count=2,
        grip_notch_depth_mm=depth,
    )
    return InsertPartResult(part=part, features=features, soil_space=soil_space)


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------


def build_model(variant_id: str | None = None) -> PlanterResult:
    """Build both parts of ``variant_id`` (default variant if ``None``).

    Raises :class:`cad_project.parameters.SpecificationError` for an
    infeasible variant, before any geometry is created.
    """
    dims = p.derive_dimensions(p.get_variant(variant_id))
    f = dims.functional
    reservoir = build_reservoir(dims)
    insert = build_insert(dims)

    # Nominal water level = bottom of the cups (top of the wick columns).
    water_level = f.z_cup_bottom_mm
    water_space = (
        (reservoir.cavity & _z_cylinder(f.outer_diameter_mm, p.FLOOR_THICKNESS_MM - 1, water_level))
        - insert.part
        - insert.soil_space
    )
    return PlanterResult(
        dimensions=dims,
        reservoir=reservoir,
        insert=insert,
        water_space=water_space,
        nominal_water_level_z_mm=water_level,
        water_capacity_ml=water_space.volume / 1000.0,
        soil_volume_ml=insert.soil_space.volume / 1000.0,
    )


def print_oriented(name: str, part: Part) -> Part:
    """``part`` as printed: upright, resting on Z=0 (the insert stands on its
    wick columns). ``name`` is kept for API symmetry with other models."""
    del name
    dz = -part.bounding_box().min.Z
    # Sub-micron offsets are numerical noise: keep the part itself (a moved
    # copy loses the exact meshes the Rose attaches to its faces).
    return part if abs(dz) < 1e-6 else Pos(0, 0, dz) * part


def assembly(result: PlanterResult, *, explode_mm: float = 0.0) -> Compound:
    """Both parts assembled (optionally with the insert lifted by ``explode_mm``)."""
    return Compound(
        children=[result.reservoir.part, Pos(0, 0, explode_mm) * result.insert.part]
    )


def half_section_keep_box(result: PlanterResult) -> Part:
    """Box keeping the half behind the vertical plane facing the isometric camera."""
    r = result.dimensions.functional.outer_diameter_mm
    h = result.dimensions.functional.height_mm
    return Rot(0, 0, 45) * Pos(-r, 0, -h) * Box(2 * r, 4 * r, 3 * h, align=_BOTTOM)


def assembly_section(result: PlanterResult) -> Compound:
    """Half-section of the assembled planter (for previews only)."""
    keep = half_section_keep_box(result)
    return Compound(children=[part & keep for part in result.parts().values()])
