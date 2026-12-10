"""Check whether a model may be printed at a given slicer scale.

    python tools/check_print_scale.py planter --scale 0.2195
    python tools/check_print_scale.py planter            # list + allowed range
    python tools/check_print_scale.py --lint             # every model declared

Uniform scaling in the slicer scales *everything*, including dimensions that
must not change: clearances between printed parts (FDM error does not shrink
with the part), purchased parts (magnets, screws) and standard fasteners.
Each such dimension is declared below by its parameter id; its value and
tolerance come only from ``specs/<model>/parameters.yaml``. A scale ``s`` is
allowed only when ``|value·s − value| ≤ tolerance`` for every declared
dimension.

Exit codes: 0 = scale allowed (or listing OK), 1 = scale not allowed or an
undeclared clearance parameter was found (``--lint``).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

try:
    from tools._models import REPO_ROOT, get, models
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools._models import REPO_ROOT, get, models

#: Kinds of scale-locked dimensions (why the value must not follow the scale).
KINDS = {
    "clearance": "luz między drukowanymi częściami — błąd FDM nie maleje ze skalą",
    "purchased": "wymiar części kupnej — ona się nie skaluje",
    "fastener": "otwór pod znormalizowany łącznik — łącznik się nie skaluje",
}

#: Scale-locked parameter ids of each model (values live in parameters.yaml).
SCALE_LOCKED: dict[str, dict[str, str]] = {
    "bracket": {"hole_diameter": "fastener"},
    "rifle-mount": {"magnet_diameter": "purchased", "magnet_thickness": "purchased"},
    "planter": {"fit_clearance": "clearance"},
    "pipe-cover": {"hex_clearance": "clearance", "snap_clearance": "clearance",
                   "hex_across_flats": "purchased"},
    "moss-pole-planter": {"thread_clearance": "clearance", "fit_clearance": "clearance"},
    "pipe-rosette": {"hole_clearance": "clearance", "snap_clearance": "clearance",
                     "snap_z_clearance": "clearance", "snap_axial_play": "clearance",
                     "pipe_diameter": "purchased"},
    "vase-lid": {"collar_clearance": "clearance", "plexi_edge_clearance": "clearance",
                 "plexi_thickness": "purchased", "vase_outer_diameter": "purchased"},
    "aquarium-lid": {"collar_clearance": "clearance", "plexi_edge_clearance": "clearance",
                     "bayonet_clearance": "clearance", "skirt_clearance": "clearance", "tube_clearance": "clearance",
                     "bulb_min_clearance": "clearance",
                     "plexi_thickness": "purchased", "vase_outer_diameter": "purchased",
                     "bulb_diameter": "purchased", "bulb_length": "purchased", "holder_diameter": "purchased",
                     "holder_height": "purchased", "holder_hole_spacing": "purchased",
                     "holder_screw_hole": "fastener", "cable_gland_hole": "purchased", "tube_diameter": "purchased"},
    "vase-filter": {"back_gap": "clearance", "lid_clearance": "clearance", "latch_hook_overlap": "clearance",
                    "vase_outer_diameter": "purchased", "airline_inner_diameter": "purchased",
                    "airline_outer_diameter": "purchased", "suction_clearance": "clearance",
                    "suction_neck_diameter": "purchased", "suction_head_diameter": "purchased",
                    "suction_neck_length": "purchased"},
    # one part, no fit to anything: scaling changes only the look (and the wall)
    "flower-wave-vase": {},
}

#: Parameter ids that look like a fit and therefore must be declared.
_FIT_ID = re.compile(r"(clearance|(^|_)fit(_|$)|(^|_)play(_|$))")


@dataclass(frozen=True)
class Locked:
    param_id: str
    kind: str
    name: str
    value: float
    tolerance: float
    unit: str

    def effective(self, scale: float) -> float:
        return self.value * scale

    def allowed(self, scale: float) -> bool:
        return abs(self.effective(scale) - self.value) <= self.tolerance + 1e-9

    def scale_range(self) -> tuple[float, float]:
        if self.value == 0:
            return (0.0, float("inf"))
        rel = self.tolerance / abs(self.value)
        return (1.0 - rel, 1.0 + rel)


def _parameters(model: str, root: Path) -> dict[str, dict[str, Any]]:
    data = yaml.safe_load(get(model, root).parameters_yaml.read_text(encoding="utf-8")) or {}
    return {p["id"]: p for p in data.get("parameters") or []}


def locked_dimensions(model: str, root: Path = REPO_ROOT) -> list[Locked]:
    params = _parameters(model, root)
    out = []
    for pid, kind in SCALE_LOCKED.get(model, {}).items():
        if kind not in KINDS:
            raise SystemExit(f"{model}: unknown kind '{kind}' for {pid}")
        if pid not in params:
            raise SystemExit(f"{model}: declared scale-locked parameter '{pid}' "
                             "is missing from parameters.yaml")
        p = params[pid]
        out.append(Locked(pid, kind, str(p.get("name", pid)), float(p["value"]),
                          float(p.get("tolerance", 0.0)), str(p.get("unit", ""))))
    return out


def lint(root: Path = REPO_ROOT) -> list[str]:
    """Problems: models without a declaration, undeclared fit-like parameters."""
    problems = []
    for key in models(root):
        if key not in SCALE_LOCKED:
            problems.append(f"{key}: no entry in SCALE_LOCKED (tools/check_print_scale.py)")
            continue
        locked_dimensions(key, root)  # raises on a stale declaration
        for pid in _parameters(key, root):
            if _FIT_ID.search(pid) and pid not in SCALE_LOCKED[key]:
                problems.append(f"{key}: parameter '{pid}' looks like a fit but is "
                                "not declared scale-locked")
    return problems


def allowed_range(dims: list[Locked]) -> tuple[float, float]:
    lo, hi = 0.0, float("inf")
    for d in dims:
        a, b = d.scale_range()
        lo, hi = max(lo, a), min(hi, b)
    return lo, hi


def main(argv: list[str] | None = None, root: Path = REPO_ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model", nargs="?")
    ap.add_argument("--scale", type=float,
                    help="slicer scale as a factor (0.2195) or percent (21.95%%)")
    ap.add_argument("--lint", action="store_true")
    args = ap.parse_args(argv)

    if args.lint:
        problems = lint(root)
        for p in problems:
            print(f"  PROBLEM  {p}")
        print("OK" if not problems else "FAIL")
        return 1 if problems else 0
    if not args.model:
        ap.error("model is required unless --lint")

    dims = locked_dimensions(args.model, root)
    lo, hi = allowed_range(dims)
    print(f"{args.model}: {len(dims)} scale-locked dimension(s); "
          f"allowed slicer scale {lo * 100:.1f}%–{hi * 100:.1f}%")
    if args.scale is None:
        for d in dims:
            print(f"  {d.param_id} = {d.value:g} ±{d.tolerance:g} {d.unit}  [{d.kind}: {KINDS[d.kind]}]")
        return 0

    scale = args.scale / 100.0 if args.scale > 5 else args.scale
    if scale <= 0:
        ap.error("scale must be positive")
    bad = 0
    for d in dims:
        ok = d.allowed(scale)
        bad += not ok
        print(f"  {'OK  ' if ok else 'FAIL'} {d.param_id}: {d.value:g} {d.unit} → "
              f"{d.effective(scale):.3f} {d.unit} at {scale * 100:.2f}% "
              f"(spec {d.value:g} ±{d.tolerance:g}) — {KINDS[d.kind]}")
    if bad:
        print(f"FAIL: scale {scale * 100:.2f}% breaks {bad} dimension(s). Do not scale in the "
              "slicer — print at 100%, use a 1:1 fit coupon, or add a smaller variant "
              "to the specification (/change-request).")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
