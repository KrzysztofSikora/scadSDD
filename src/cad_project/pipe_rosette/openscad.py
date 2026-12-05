"""Parametric OpenSCAD source of the pipe rosette for the MakerWorld customizer (REQ-001).

Generated on demand (``python -m cad_project.pipe_rosette.cli openscad``).
The Customizer exposes the look and size (outline, profile, pipe diameter,
rosette diameter, thicknesses, plateau); the snap and every clearance are
locked constants from ``parameters.yaml``. The derivation of
:func:`~cad_project.pipe_rosette.parameters.derive_dimensions` is repeated in
OpenSCAD (sections, snap position, ``assert()`` rules with the same
messages) and the result is compared with the Build123d model by
:mod:`cad_project.pipe_rosette.openscad_check`.
"""

from __future__ import annotations

from cad_project.pipe_rosette import parameters as p

SCAD_NAME = "pipe-rosette.scad"
PART_CHOICES = ("pair", "half", "assembly")

_RANGES = {
    "pipe_diameter": "[6:0.5:110]",
    "rosette_diameter": "[30:1:200]",
    "thickness": "[4:0.5:30]",
    "edge_thickness": "[1:0.5:20]",
    "plateau_width": "[1:0.5:20]",
}
_LABELS = {
    "outline": "Obrys rozety",
    "profile": "Profil przodu (płaska / ścięta / zaokrąglona)",
    "pipe_diameter": "Średnica rury (mm)",
    "rosette_diameter": "Średnica rozety (mm; sześciokąt: między ściankami)",
    "thickness": "Grubość przy rurze (mm)",
    "edge_thickness": "Grubość na krawędzi (mm; profil ścięty i zaokrąglony)",
    "plateau_width": "Płaski pierścień przy rurze (mm)",
}
_LOCKED = ("hole_clearance", "edge_chamfer", "bottom_chamfer", "snap_beam_thickness", "snap_beam_length",
           "snap_height", "snap_barb_depth", "snap_barb_length", "snap_clearance", "snap_z_clearance",
           "snap_axial_play", "min_wall", "top_skin", "max_snap_strain", "max_part_size")


def _n(x: float) -> str:
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _customizer(pid: str) -> str:
    v = p.PARAMETERS[pid]["value"]
    if pid in ("outline", "profile"):
        opts = ", ".join(p.PARAMETERS[pid]["choices"])
        return f'// {_LABELS[pid]}\n{pid} = "{v}"; // [{opts}]\n'
    return f"// {_LABELS[pid]}\n{pid} = {_n(float(v))}; // {_RANGES[pid]}\n"


_TEMPLATE = r'''// =============================================================================
// Rozeta dzielona do rur — parametryczna ({{MODEL_ID}} v{{SPEC_VERSION}})
// Plik OpenSCAD dla MakerWorld (Parametric Model Maker).
//
// WYGENEROWANY z specs/pipe-rosette/parameters.yaml przez
// src/cad_project/pipe_rosette/openscad.py — nie edytuj ręcznie.
// Wzorcem jest model Build123d; ten plik jest z nim porównywany.
//
// Dwie identyczne połówki (wydrukuj 2×, tyłem na stole) łączone zatrzaskiem
// sprężystym: hak ugina się w płaszczyźnie druku i wskakuje za zaczep w oknie.
// Zatrzask i luzy są zablokowane (sekcja Hidden). Nie skaluj w slicerze —
// skala zmienia luzy zatrzasku i otworu.
// Bez bibliotek; zgodny z OpenSCAD 2021.01 i nowszymi.
// =============================================================================

/* [Część] */
// Co wygenerować: dwie połówki na stole / jedna połówka / podgląd złożenia
part = "pair"; // [pair, half, assembly]

/* [Kształt] */
{{CUSTOM_SHAPE}}
/* [Wymiary] */
{{CUSTOM_SIZE}}
/* [Hidden] */
$fn = 180;
ROUNDED_POINTS = {{ROUNDED_POINTS}};
{{LOCKED}}
MAX_OVERHANG_DEG = {{MAX_OVERHANG_DEG}};

// --- wymiary pochodne (jak derive_dimensions) -------------------------------
R = rosette_diameter / 2;                        // koło: promień; sześciokąt: apotema
HOLE_R = pipe_diameter / 2 + hole_clearance;
PLATEAU_R = HOLE_R + plateau_width;
SPLIT_R = outline == "round" ? R : 2 * R / sqrt(3);

function sections() = let(base = [[R - bottom_chamfer, 0], [R, bottom_chamfer]])
    profile == "flat" ? concat(base, [[R, thickness - edge_chamfer], [R - edge_chamfer, thickness]])
  : profile == "chamfer" ? concat(base, [[R, edge_thickness], [PLATEAU_R, thickness]])
  : concat(base, [for (k = [0:ROUNDED_POINTS]) let(a = 90 * k / ROUNDED_POINTS)
        [PLATEAU_R + (R - PLATEAU_R) * cos(a), edge_thickness + (thickness - edge_thickness) * sin(a)]]);
SECTIONS = sections();

function outline_s(x, y) = outline == "round" ? norm([x, y])
    : max([for (k = [0:2]) abs(x * cos(30 + 60 * k) + y * sin(30 + 60 * k))]);
// wysokość przodu przy promieniu s (płaski pierścień wewnątrz ostatniego przekroju)
function top_z(s) = let(top = [for (i = [2:len(SECTIONS) - 1]) SECTIONS[i]], n = len(top))
    s <= top[n - 1][0] ? top[n - 1][1] : s >= top[0][0] ? top[0][1]
    : let(hits = [for (i = [0:n - 2]) if (top[i + 1][0] <= s && s <= top[i][0])
        top[i][0] == top[i + 1][0] ? top[i][1]
        : top[i][1] + (top[i + 1][1] - top[i][1]) * (top[i][0] - s) / (top[i][0] - top[i + 1][0])])
      hits[0];

SNAP_W = snap_beam_thickness / 2 + snap_barb_depth + snap_clearance;   // pół szerokości okna
SNAP_X = HOLE_R + min_wall + SNAP_W;
SNAP_DEPTH = snap_beam_length + snap_clearance;
SNAP_SHOULDER = snap_beam_length - snap_barb_length - snap_axial_play;
SNAP_STRAIN = 1.5 * snap_beam_thickness * (snap_barb_depth - snap_clearance)
              / pow(snap_beam_length - snap_barb_length, 2);
SNAP_CORNERS = [[SNAP_X - SNAP_W, 0], [SNAP_X + SNAP_W, 0], [SNAP_X - SNAP_W, SNAP_DEPTH], [SNAP_X + SNAP_W, SNAP_DEPTH]];
SNAP_S_MAX = max([for (c = SNAP_CORNERS) outline_s(c[0], c[1])]);
SNAP_APEX = snap_height + snap_z_clearance + SNAP_W;
SNAP_Z_MIN = min([for (c = SNAP_CORNERS) top_z(outline_s(c[0], c[1]))]);

// Reguły wykonalności — te same co derive_dimensions(); wariant niewykonalny jest odrzucany.
assert(outline == "round" || outline == "hex", "outline must be round or hex.");
assert(profile == "flat" || profile == "chamfer" || profile == "rounded", "profile must be flat, chamfer or rounded.");
assert(pipe_diameter > 0, "pipe_diameter must be positive.");
assert(thickness > edge_chamfer + bottom_chamfer + 0.4, "thickness is too small for the edge chamfers.");
assert(plateau_width >= edge_chamfer, "plateau_width must be ≥ edge_chamfer (room for the hole chamfer).");
assert(profile == "flat" || (edge_thickness >= bottom_chamfer + 0.4 && edge_thickness < thickness),
       "edge_thickness must be ≥ bottom chamfer + 0.4 mm and < thickness.");
assert(PLATEAU_R + 2 * edge_chamfer <= R, "Rosette diameter too small for the pipe hole and the plateau.");
assert(2 * SPLIT_R <= max_part_size, str("Rosette (", 2 * SPLIT_R, " mm) exceeds max_part_size."));
assert(SNAP_STRAIN <= max_snap_strain, "Snap beam strain exceeds max_snap_strain — beam too short/thick.");
assert(SNAP_S_MAX + min_wall <= R,
       str("Snap window does not fit between the pipe hole and the outline: needs outline radius ≥ ",
           SNAP_S_MAX + min_wall, " mm, has ", R, " mm."));
assert(SNAP_Z_MIN - top_skin >= SNAP_APEX,
       str("Rosette too thin for the snap: ", SNAP_Z_MIN, " mm over the snap window, needs ",
           SNAP_APEX + top_skin, " mm (snap window + top skin)."));

// --- geometria (jak model.py) ---------------------------------------------
function hex_ring(s, z) = [for (k = [0:5]) let(rc = 2 * s / sqrt(3)) [rc * cos(60 * k), rc * sin(60 * k), z]];
module hex_body() {
    n = len(SECTIONS);
    pts = [for (sec = SECTIONS) for (q = hex_ring(sec[0], sec[1])) q];
    faces = concat([[0, 1, 2, 3, 4, 5]], [[for (k = [5:-1:0]) (n - 1) * 6 + k]],
        [for (i = [0:n - 2]) for (k = [0:5]) let(k2 = (k + 1) % 6)
            [i * 6 + k2, i * 6 + k, (i + 1) * 6 + k, (i + 1) * 6 + k2]]);
    polyhedron(points = pts, faces = faces, convexity = 4);
}
module body() {
    difference() {
        if (outline == "round") rotate_extrude(convexity = 4) polygon(concat([[0, 0]], SECTIONS, [[0, thickness]]));
        else hex_body();
        rotate_extrude(convexity = 4) polygon([[0, -1], [HOLE_R + bottom_chamfer + 1, -1], [HOLE_R, bottom_chamfer],
            [HOLE_R, thickness - edge_chamfer], [HOLE_R + edge_chamfer + 1, thickness + 1], [0, thickness + 1]]);
    }
}
function hook_outline() = let(xa = SNAP_X - snap_beam_thickness / 2, xb = SNAP_X + snap_beam_thickness / 2,
    L = snap_beam_length) [[xa, 0.5], [xa, -L], [xb, -L], [xb + snap_barb_depth, -L + snap_barb_length],
    [xb, -L + snap_barb_length], [xb, 0.5]];
function pent(xl, xr) = let(top = snap_height + snap_z_clearance)
    [[xl, -1], [xr, -1], [xr, top], [(xl + xr) / 2, top + (xr - xl) / 2], [xl, top]];
module xz_prism(pts, y0, y1) {   // pięciokąt w płaszczyźnie XZ wyciągnięty wzdłuż +Y
    translate([0, y0, 0]) rotate([-90, 0, 0]) linear_extrude(y1 - y0) polygon([for (q = pts) [q[0], -q[1]]]);
}
module half() {
    big = 4 * SPLIT_R;
    x0 = -SNAP_X;
    difference() {
        union() {
            intersection() { body(); translate([-big / 2, 0, -big / 2]) cube(big); }
            linear_extrude(snap_height) polygon(hook_outline());
        }
        // okno zatrzasku: kanał (miejsce na ugięcie haka) i komora za zaczepem, sklepienie 45°
        xz_prism(pent(x0 - snap_beam_thickness / 2 - snap_clearance,
                      x0 + snap_beam_thickness / 2 + snap_barb_depth + snap_clearance), -1, SNAP_SHOULDER);
        xz_prism(pent(x0 - SNAP_W, x0 + SNAP_W), SNAP_SHOULDER, SNAP_DEPTH);
    }
}

if (part == "half") half();
else if (part == "pair") {   // obie połówki tyłem na stole, obok siebie
    half();
    translate([0, -snap_beam_length - 3, 0]) rotate([0, 0, 180]) half();
}
else if (part == "assembly") { half(); rotate([0, 0, 180]) half(); }
else assert(false, str("Unknown part: ", part));
'''


def render_scad() -> str:
    """Full text of the parametric ``.scad`` file for the current specification."""
    values = {
        "MODEL_ID": p.MODEL_ID,
        "SPEC_VERSION": p.SPEC_VERSION,
        "CUSTOM_SHAPE": "".join(_customizer(pid) for pid in ("outline", "profile")),
        "CUSTOM_SIZE": "".join(_customizer(pid) for pid in ("pipe_diameter", "rosette_diameter", "thickness",
                                                             "edge_thickness", "plateau_width")),
        "ROUNDED_POINTS": str(p.ROUNDED_POINTS),
        "LOCKED": "".join(f"{pid} = {_n(p.value(pid))};\n" for pid in _LOCKED),
        "MAX_OVERHANG_DEG": _n(p.value("max_overhang_angle_deg")),
    }
    out = _TEMPLATE
    for key, val in values.items():
        out = out.replace("{{" + key + "}}", val)
    if "{{" in out:
        raise ValueError("Unfilled placeholder in the OpenSCAD template.")
    return out


def makerworld_readme() -> str:
    rows = "\n".join(f"| `{pid}` | {_LABELS[pid]} | {p.PARAMETERS[pid]['value']} | "
                     f"`{_RANGES.get(pid, ', '.join(p.PARAMETERS[pid].get('choices', [])))}` |"
                     for pid in _LABELS)
    return f"""# OpenSCAD — {p.MODEL_ID} v{p.SPEC_VERSION} (MakerWorld)

`{SCAD_NAME}` to parametryczne źródło rozety dla MakerWorld (Parametric Model
Maker / „Customize”). Wygenerowany ze specyfikacji komendą
`python -m cad_project.pipe_rosette.cli openscad` i porównany z modelem
Build123d (`openscad-report.json`) — nie edytuj go ręcznie.

## Publikacja na MakerWorld

1. Wgraj STL-e z `../stl/` (jedna połówka na kombinację obrys × profil — drukuj 2×).
2. Dołącz `{SCAD_NAME}` — MakerWorld doda przycisk „Customize”.
3. Domyślnie `part = pair`: obie połówki na stole, tyłem do stołu, bez podpór.

## Parametry w Customizerze

| Parametr | Opis | Domyślnie | Zakres |
|---|---|---|---|
{rows}

Zatrzask (hak sprężysty w płaszczyźnie druku), luzy otworu i zatrzasku oraz
fazy są zablokowane. Niewykonalne ustawienie (np. za cienka rozeta na
zatrzask, za mała średnica względem rury) kończy się czytelnym błędem
`assert()` zamiast modelu. **Nie skaluj w slicerze** — skala zmienia luzy.

Montaż: przyłóż połówki do rury z dwóch stron i dociśnij — haki wskakują
z kliknięciem. Demontaż: zdejmij rozetę z podłogi i odegnij hak przez okno
otwarte od tyłu (płaski śrubokręt).
"""


__all__ = ["PART_CHOICES", "SCAD_NAME", "makerworld_readme", "render_scad"]
