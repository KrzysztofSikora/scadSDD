"""FDM printability measurements on built solids — shared by every model.

All functions measure the solid in the orientation it is given; callers
pass each part in its **print orientation** (resting on Z = 0). See
``.claude/skills/printability-check/SKILL.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Face, Part, Shape

# Samples per face direction for the overhang scan (N x N normals per face):
# at least OVERHANG_SAMPLES, more for large faces (one lofted skin can carry
# dozens of grooves) — about one sample row per 2.5 mm of face size.
OVERHANG_SAMPLES = 7
_MAX_SAMPLES = 160


def _samples(face: Face) -> int:
    return max(OVERHANG_SAMPLES, min(_MAX_SAMPLES, int(math.sqrt(face.area) / 2.5)))
_ON_BED_EPS_MM = 1e-3


def max_overhang_angle_deg(part: Shape) -> tuple[float, float | None]:
    """Largest downward-facing surface angle from vertical, measured on the solid.

    Samples surface normals on an N x N grid of every face (N grows with the
    face size, see _samples); faces lying on
    the build plate (the part's lowest Z) are excluded. A vertical wall is
    0 deg, a horizontal ceiling 90 deg. Returns ``(angle_deg, z_of_worst)``.
    Sampling, not exact analysis — see the skill for its limits.
    """
    z_bed = part.bounding_box().min.Z
    worst = 0.0
    worst_z: float | None = None
    for face in part.faces():
        face_top_z = face.bounding_box().max.Z
        if face_top_z - z_bed <= _ON_BED_EPS_MM:
            continue
        n = _samples(face)
        for i in range(n):
            for j in range(n):
                u = (i + 0.5) / n
                v = (j + 0.5) / n
                normal = face.normal_at(u, v)
                if normal.Z >= 0:
                    continue
                angle = math.degrees(math.asin(min(1.0, -normal.Z / normal.length)))
                if angle > worst:
                    worst = angle
                    worst_z = face.position_at(u, v).Z
    return worst, worst_z


def overhang_faces(part: Shape, limit_deg: float) -> list[tuple[float, Face]]:
    """(worst angle, face) of every face (not on the bed) whose sampled
    downward-facing normals exceed ``limit_deg`` from vertical (+0.5 deg)."""
    z_bed = part.bounding_box().min.Z
    found = []
    for face in part.faces():
        if face.bounding_box().max.Z - z_bed <= _ON_BED_EPS_MM:
            continue
        worst = 0.0
        n = _samples(face)
        for i in range(n):
            for j in range(n):
                normal = face.normal_at((i + 0.5) / n, (j + 0.5) / n)
                if normal.Z < 0:
                    worst = max(worst, math.degrees(math.asin(min(1.0, -normal.Z / normal.length))))
        if worst > limit_deg + 0.5:
            found.append((worst, face))
    return found


def horizontal_ceilings(part: Shape, *, min_area_mm2: float = 0.5) -> list[tuple[float, float]]:
    """(z, area) of every planar face pointing straight down that is not on the bed.

    These are unsupported bridges/ceilings — the most common sign that a
    boolean silently closed a hole or that a feature hangs in the air.
    """
    z_bed = part.bounding_box().min.Z
    found = []
    for face in part.faces():
        bb = face.bounding_box()
        if bb.max.Z - z_bed <= _ON_BED_EPS_MM or face.area < min_area_mm2:
            continue
        normal = face.normal_at(0.5, 0.5)
        if normal.Z < -0.999 and bb.max.Z - bb.min.Z < 1e-6:
            found.append((bb.min.Z, face.area))
    return found


def bed_contact_area_mm2(part: Shape) -> float:
    """Total area of the faces resting on the bed (lowest Z)."""
    z_bed = part.bounding_box().min.Z
    return sum(
        face.area for face in part.faces() if face.bounding_box().max.Z - z_bed <= _ON_BED_EPS_MM
    )


@dataclass(frozen=True)
class PrintabilityReport:
    max_overhang_deg: float
    worst_overhang_z_mm: float | None
    horizontal_ceilings: tuple[tuple[float, float], ...]
    bed_contact_area_mm2: float
    footprint_mm: float
    height_mm: float

    def problems(self, *, max_overhang_deg: float, bed_size_mm: float,
                 min_bed_contact_mm2: float) -> list[str]:
        out = []
        if self.max_overhang_deg > max_overhang_deg + 0.5:
            out.append(
                f"overhang {self.max_overhang_deg:.1f} deg > {max_overhang_deg} deg "
                f"(at Z={self.worst_overhang_z_mm})"
            )
        if self.horizontal_ceilings:
            out.append(f"horizontal ceilings at {list(self.horizontal_ceilings)}")
        if self.footprint_mm > bed_size_mm:
            out.append(f"footprint {self.footprint_mm:.1f} mm > bed {bed_size_mm} mm")
        if self.bed_contact_area_mm2 < min_bed_contact_mm2:
            out.append(
                f"small bed contact {self.bed_contact_area_mm2:.0f} mm^2 "
                f"(< {min_bed_contact_mm2}) — recommend a brim"
            )
        return out


def analyse(part: Part) -> PrintabilityReport:
    """Full printability snapshot of ``part`` in its print orientation."""
    angle, z = max_overhang_angle_deg(part)
    bb = part.bounding_box()
    return PrintabilityReport(
        max_overhang_deg=angle,
        worst_overhang_z_mm=z,
        horizontal_ceilings=tuple(horizontal_ceilings(part)),
        bed_contact_area_mm2=bed_contact_area_mm2(part),
        footprint_mm=max(bb.size.X, bb.size.Y),
        height_mm=bb.size.Z,
    )
