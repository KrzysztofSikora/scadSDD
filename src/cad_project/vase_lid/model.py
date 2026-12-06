"""Build123d geometry for "Pokrywka do szklanego wazonu z plexi". Never exports or renders.

Print orientation (the visible top on the bed at Z = 0, the collar pointing
up = into the vase): a revolved ring + smooth collar with chamfers (REQ-005:
no snap tongues since v1.0.0). The plexi disc is glued in from the collar
side onto the ring (REQ-004/REQ-006) — it is not part of the model.
"""

from __future__ import annotations

from dataclasses import dataclass

from build123d import Align, Part, Pos

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile
from cad_project.vase_lid import parameters as p
from cad_project.vase_lid.parameters import Dimensions

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


@dataclass(frozen=True)
class LidResult:
    dimensions: Dimensions
    lid: Part                      # print orientation


def body_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) of the ring + collar (print orientation)."""
    ce, tc = d.top_chamfer_mm, d.tip_chamfer_mm
    R, T, H = d.R_mm, d.plate_mm, d.height_mm
    ro, rc, ri = d.opening_r_mm, d.collar_outer_r_mm, d.collar_inner_r_mm
    return [(ro + ce, 0.0), (R - ce, 0.0), (R, ce), (R, T), (rc, T), (rc, H - tc), (rc - tc, H),
            (ri, H), (ri, T), (ro, T), (ro, ce)]


def build_lid(d: Dimensions) -> Part:
    return revolve_profile(body_profile(d))


def build_model() -> LidResult:
    d = p.derive_dimensions()
    lid = build_lid(d)
    check_single_valid_solid(lid, "lid")
    return LidResult(d, lid)


def vase_ring(d: Dimensions, inner_r: float | None = None, height: float = 30.0) -> Part:
    """The vase rim (glass tube) in the lid's print coordinates: rim at Z = plate, glass towards +Z."""
    from build123d import Cylinder
    ri = d.vase_inner_r_mm if inner_r is None else inner_r
    return as_part(Pos(0, 0, d.plate_mm) * (Cylinder(d.R_mm, height, align=_BOTTOM)
                                            - Cylinder(ri, height, align=_BOTTOM)))


__all__ = ["LidResult", "body_profile", "build_lid", "build_model", "vase_ring"]
