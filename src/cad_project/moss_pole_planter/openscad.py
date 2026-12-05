"""Parametric OpenSCAD source of the moss pole planter for the MakerWorld customizer (REQ-025).

:func:`render_scad` writes one self-contained ``.scad`` file (no libraries,
OpenSCAD 2021.01+). Only the look is customizable (user decision, REQ-025):
the leaf windows of the segments and the twist of the cover. Everything that
decides whether parts screw together or fit — threads, clearances, wall
thicknesses, part sizes — is emitted as fixed constants in the ``[Hidden]``
section, computed here from ``parameters.yaml`` through the same
:mod:`~cad_project.moss_pole_planter.parameters` / ``model`` functions the
Build123d model uses (the numbers are never typed twice).

The customizable rules of :func:`~cad_project.moss_pole_planter.parameters.derive_dimensions`
are repeated as ``assert()`` so an infeasible look is refused on MakerWorld
with the same message instead of being "adjusted". The file is checked
against the Build123d parts by the on-demand ``cli openscad`` command.
"""

from __future__ import annotations

from collections.abc import Sequence

from cad_project.moss_pole_planter import model as m
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.parameters import Dimensions

SCAD_NAME = "moss-pole-planter.scad"
PART_CHOICES = ("segment", "cover", "insert", "stem", "sieve", "reservoir", "lid")

#: Customizer ranges (UI bounds only — feasibility is decided by the asserts).
_RANGES = {
    "window_length": "[12:0.5:30]",
    "window_width": "[3:0.5:12]",
    "window_tilt_deg": "[-35:1:35]",
    "windows_per_row": "[3:1:12]",
    "window_row_pitch": "[8:0.5:30]",
    "twist_rib_count": "[3:1:24]",
    "twist_rib_height": "[0.5:0.5:10]",
    "twist_angle_deg": "[-360:5:360]",
}

_LABELS = {
    "window_length": "Długość liścia (mm)",
    "window_width": "Szerokość liścia (mm)",
    "window_tilt_deg": "Pochylenie liścia od pionu (°, + = w stronę skrętu)",
    "windows_per_row": "Liści w rzędzie",
    "window_row_pitch": "Odstęp rzędów liści (mm)",
    "twist_rib_count": "Liczba grzbietów twist",
    "twist_rib_height": "Wysokość grzbietu twist (mm)",
    "twist_angle_deg": "Skręt grzbietów od dna do krawędzi (°)",
}


def _n(x: float) -> str:
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _pts(points: Sequence[tuple[float, float]]) -> str:
    return "[" + ", ".join(f"[{_n(a)}, {_n(b)}]" for a, b in points) + "]"


def _num_list(values: Sequence[float]) -> str:
    return "[" + ", ".join(_n(v) for v in values) + "]"


def _customizer(pid: str) -> str:
    v = p.PARAMETERS[pid]["value"]
    val = str(int(v)) if isinstance(v, int) else _n(float(v))
    return f"// {_LABELS[pid]}\n{pid} = {val}; // {_RANGES[pid]}\n"


def _constants(d: Dimensions) -> dict[str, str]:
    t, c, st = d.thread, d.cover, d.stem
    L = d.segment_length_mm
    female_start = L - t.female_length_mm - (d.pole_inner_r_mm - t.female_bore_r_mm)
    margin = p.value("window_margin")
    seg_cut_z = L - t.female_length_mm
    stem_cut_z = st.thread_start_z_mm
    res_cut_z = d.reservoir_length_mm - t.female_length_mm
    ins_cut_z = c.socket_top_z_mm - t.female_length_mm
    half_w, depth = c.grip_notch_width_mm / 2, c.grip_notch_depth_mm
    z_top = c.height_mm + c.rim_height_mm
    r_in_top = c.insert_inner_r(z_top)
    return {
        "SPEC_VERSION": f'"{p.SPEC_VERSION}"',
        "MODEL_ID": f'"{p.MODEL_ID}"',
        "MAX_OVERHANG_DEG": _n(d.max_overhang_deg),
        "MAX_PART_SIZE": _n(d.max_part_size_mm),
        "POLE_R": _n(d.pole_r_mm),
        "WALL": _n(d.wall_mm),
        "LEAF_SIDE_POINTS": str(p.LEAF_SIDE_POINTS),
        "WIN_Z_BOTTOM": _n(t.engagement_mm + d.shoulder_mm + margin),
        "WIN_Z_TOP": _n(female_start - margin),
        "SEGMENT_LENGTH": _n(L),
        # threads (bd_warehouse-compatible helical profile)
        "TH_PITCH": _n(t.pitch_mm),
        "TH_APEX_W": _n(t.apex_width_mm),
        "TH_ROOT_W": _n(t.root_width_mm),
        "TH_INTERFERENCE": _n(m._THREAD_INTERFERENCE_MM),
        "TH_MALE_ROOT_R": _n(t.male_root_r_mm),
        "TH_MALE_APEX_R": _n(t.male_apex_r_mm),
        "TH_FEMALE_BORE_R": _n(t.female_bore_r_mm),
        "TH_FEMALE_ROOT_R": _n(t.female_root_r_mm),
        "TH_ENGAGEMENT": _n(t.engagement_mm),
        "TH_FEMALE_LENGTH": _n(t.female_length_mm),
        "TH_CORE_OVERLAP": _n(m._SPIGOT_OVERLAP_MM),
        # profiles (r, z) for rotate_extrude
        "TUBE_SEGMENT": _pts(m.tube_profile(d, L)),
        "TUBE_RESERVOIR": _pts(m.tube_profile(d, d.reservoir_length_mm)),
        "SEG_CUT_Z": _n(seg_cut_z),
        "RES_CUT_Z": _n(res_cut_z),
        "RES_FUNNEL": _pts(m.reservoir_funnel_profile(d)),
        "FUNNEL_APEX_Z": _n(d.funnel_apex_z_mm),
        "DRIP_D": _n(d.drip_hole_d_mm),
        "DRIP_POS": _pts(m.drip_positions(d)),
        "LID": _pts(m.lid_profile(d)),
        "LID_H": _n(m.lid_height(d)),
        "VENT_D": _n(d.vent_hole_d_mm),
        "VENT_POS": _pts([m.lid_vent_position(d)]),
        "STEM_OUTER": _pts(m.stem_outer_profile(d)),
        "STEM_INNER": _pts(m.stem_inner_profile(d)),
        "STEM_CUT_Z": _n(stem_cut_z),
        "STEM_LENGTH": _n(st.length_mm),
        "SIEVE_R": _n(st.sieve_r_mm),
        "SIEVE_T": _n(st.sieve_thickness_mm),
        "SIEVE_HOLE_D": _n(st.sieve_hole_d_mm),
        "SIEVE_HOLES": _pts(st.sieve_holes),
        # cover
        "COVER_H": _n(c.height_mm),
        "COVER_BOTTOM_R": _n(c.bottom_r_mm),
        "COVER_TOP_R": _n(c.top_r_mm),
        "COVER_INTERIOR": _pts(m.cover_interior_profile(d)),
        "TWIST_POINTS": str(m._TWIST_POINTS),
        # insert
        "INS_ENVELOPE": _pts(m.insert_envelope_profile(d)),
        "INS_BELOW_FUNNEL": _pts(m.below_funnel_underside_profile(d)),
        "INS_SLEEVE": _pts(m.insert_sleeve_profile(d)),
        "INS_BELOW_SOIL": _pts(m.below_soil_cone_profile(d)),
        "INS_BORE": _pts(m.insert_bore_profile(d)),
        "INS_COL_R": _n(c.column_r_mm),
        "INS_COL_BOTTOM_Z": _n(c.column_bottom_z_mm),
        "INS_SOCKET_TOP_Z": _n(c.socket_top_z_mm),
        "INS_TOP_Z": _n(z_top),
        "INS_CUT_Z": _n(ins_cut_z),
        "INS_PLATE_Z": _n(c.column_bottom_z_mm + c.bottom_thickness_mm),
        "INS_PLATE_T": _n(c.bottom_thickness_mm),
        "POLE_INNER_R": _n(d.pole_inner_r_mm),
        "INS_BOTTOM_SLOT_W": _n(c.bottom_slot_width_mm),
        "INS_BOTTOM_SLOTS": _num_list(m.bottom_slot_offsets(d)),
        "INS_WICK_W": _n(c.wick_slot_width_mm),
        "INS_WICK_H": _n(c.wick_slot_height_mm),
        "INS_WICK_N": str(c.wick_slot_count),
        "INS_WICK_Z": _n(m.wick_slot_z(d)),
        "INS_FLOOR_SLOT_R1": _n(c.column_r_mm + c.floor_slot_inner_offset_mm),
        "INS_FLOOR_SLOT_L": _n(c.floor_slot_length_mm),
        "INS_FLOOR_SLOT_W": _n(c.floor_slot_width_mm),
        "INS_FLOOR_SLOT_Z0": _n(c.cup_z_mm - 5.0),
        "INS_SLOPE_DEG": _n(c.soil_slope_deg),
        "INS_FLOOR_SLOT_ANGLES": _num_list(m.floor_slot_angles(d)),
        "INS_NOTCH_R": _n((half_w ** 2 + depth ** 2) / (2 * depth)),
        "INS_NOTCH_DEPTH": _n(depth),
        "INS_NOTCH_MID_R": _n((r_in_top + c.seat_r_mm) / 2),
        "INS_NOTCH_LEN": _n(c.seat_r_mm - r_in_top + 4),
    }


_TEMPLATE = r'''// =============================================================================
// Doniczka z tyczką mchową — system skręcany ({{MODEL_ID}} v{{SPEC_VERSION}})
// Parametryczny plik OpenSCAD dla MakerWorld (Parametric Model Maker).
//
// WYGENEROWANY z specs/moss-pole-planter/parameters.yaml przez
// src/cad_project/moss_pole_planter/openscad.py — nie edytuj ręcznie.
// Wzorcem jest model Build123d; ten plik jest z nim porównywany w walidacji.
//
// Do zmiany jest tylko wygląd: okna-liście segmentów i twist osłonki.
// Gwinty, luzy, ścianki i rozmiary są zablokowane (sekcja Hidden), więc każda
// dopuszczona kombinacja skręca się z częściami z innych wydruków.
// Nie skaluj modelu w slicerze: skala zmienia luzy gwintów i pasowań.
// Bez bibliotek; zgodny z OpenSCAD 2021.01 i nowszymi.
// =============================================================================

/* [Część] */
// Która część ma być wygenerowana (każda w orientacji do druku)
part = "segment"; // [segment, cover, insert, stem, sieve, reservoir, lid]

/* [Okna-liście w segmencie] */
{{CUSTOM_WINDOWS}}
/* [Osłonka twist] */
{{CUSTOM_TWIST}}
/* [Hidden] */
$fn = 180;
THREAD_STEPS = 72;      // odcinków helisy gwintu na zwój
TWIST_SECTIONS = 72;    // przekrojów osłonki na wysokości
MAX_OVERHANG_DEG = {{MAX_OVERHANG_DEG}};
MAX_PART_SIZE = {{MAX_PART_SIZE}};
POLE_R = {{POLE_R}};
WALL = {{WALL}};
LEAF_SIDE_POINTS = {{LEAF_SIDE_POINTS}};
WIN_Z_BOTTOM = {{WIN_Z_BOTTOM}};
WIN_Z_TOP = {{WIN_Z_TOP}};
SEGMENT_LENGTH = {{SEGMENT_LENGTH}};

TH_PITCH = {{TH_PITCH}};
TH_APEX_W = {{TH_APEX_W}};
TH_ROOT_W = {{TH_ROOT_W}};
TH_INTERFERENCE = {{TH_INTERFERENCE}};
TH_MALE_ROOT_R = {{TH_MALE_ROOT_R}};
TH_MALE_APEX_R = {{TH_MALE_APEX_R}};
TH_FEMALE_BORE_R = {{TH_FEMALE_BORE_R}};
TH_FEMALE_ROOT_R = {{TH_FEMALE_ROOT_R}};
TH_ENGAGEMENT = {{TH_ENGAGEMENT}};
TH_FEMALE_LENGTH = {{TH_FEMALE_LENGTH}};
TH_CORE_OVERLAP = {{TH_CORE_OVERLAP}};

TUBE_SEGMENT = {{TUBE_SEGMENT}};
TUBE_RESERVOIR = {{TUBE_RESERVOIR}};
SEG_CUT_Z = {{SEG_CUT_Z}};
RES_CUT_Z = {{RES_CUT_Z}};
RES_FUNNEL = {{RES_FUNNEL}};
FUNNEL_APEX_Z = {{FUNNEL_APEX_Z}};
DRIP_D = {{DRIP_D}};
DRIP_POS = {{DRIP_POS}};
LID = {{LID}};
LID_H = {{LID_H}};
VENT_D = {{VENT_D}};
VENT_POS = {{VENT_POS}};
STEM_OUTER = {{STEM_OUTER}};
STEM_INNER = {{STEM_INNER}};
STEM_CUT_Z = {{STEM_CUT_Z}};
STEM_LENGTH = {{STEM_LENGTH}};
SIEVE_R = {{SIEVE_R}};
SIEVE_T = {{SIEVE_T}};
SIEVE_HOLE_D = {{SIEVE_HOLE_D}};
SIEVE_HOLES = {{SIEVE_HOLES}};

COVER_H = {{COVER_H}};
COVER_BOTTOM_R = {{COVER_BOTTOM_R}};
COVER_TOP_R = {{COVER_TOP_R}};
COVER_INTERIOR = {{COVER_INTERIOR}};
TWIST_POINTS = {{TWIST_POINTS}};

INS_ENVELOPE = {{INS_ENVELOPE}};
INS_BELOW_FUNNEL = {{INS_BELOW_FUNNEL}};
INS_SLEEVE = {{INS_SLEEVE}};
INS_BELOW_SOIL = {{INS_BELOW_SOIL}};
INS_BORE = {{INS_BORE}};
INS_COL_R = {{INS_COL_R}};
INS_COL_BOTTOM_Z = {{INS_COL_BOTTOM_Z}};
INS_SOCKET_TOP_Z = {{INS_SOCKET_TOP_Z}};
INS_TOP_Z = {{INS_TOP_Z}};
INS_CUT_Z = {{INS_CUT_Z}};
INS_PLATE_Z = {{INS_PLATE_Z}};
INS_PLATE_T = {{INS_PLATE_T}};
POLE_INNER_R = {{POLE_INNER_R}};
INS_BOTTOM_SLOT_W = {{INS_BOTTOM_SLOT_W}};
INS_BOTTOM_SLOTS = {{INS_BOTTOM_SLOTS}};
INS_WICK_W = {{INS_WICK_W}};
INS_WICK_H = {{INS_WICK_H}};
INS_WICK_N = {{INS_WICK_N}};
INS_WICK_Z = {{INS_WICK_Z}};
INS_FLOOR_SLOT_R1 = {{INS_FLOOR_SLOT_R1}};
INS_FLOOR_SLOT_L = {{INS_FLOOR_SLOT_L}};
INS_FLOOR_SLOT_W = {{INS_FLOOR_SLOT_W}};
INS_FLOOR_SLOT_Z0 = {{INS_FLOOR_SLOT_Z0}};
INS_SLOPE_DEG = {{INS_SLOPE_DEG}};
INS_FLOOR_SLOT_ANGLES = {{INS_FLOOR_SLOT_ANGLES}};
INS_NOTCH_R = {{INS_NOTCH_R}};
INS_NOTCH_DEPTH = {{INS_NOTCH_DEPTH}};
INS_NOTCH_MID_R = {{INS_NOTCH_MID_R}};
INS_NOTCH_LEN = {{INS_NOTCH_LEN}};

// --- okna-liście (REQ-023) -------------------------------------------------
// Kontur jak parameters.leaf_outline(): podstawa półkole Ø szerokości, boki
// b·cos(π·t/2) do ostrego czubka, obrót o pochylenie, wyśrodkowany.
function leaf_raw(len, wid, n) = let(b = wid / 2, up = len - b) concat(
    [for (k = [0:n]) [b * cos(90 * k / n), k / n * up]],
    [for (k = [1:n]) let(t = 1 - k / n) [-b * cos(90 * t), t * up]],
    [for (k = [1:2 * n - 1]) let(a = 180 + 180 * k / (2 * n)) [b * cos(a), b * sin(a)]]);
function rot2(pts, a) = [for (q = pts) [q[0] * cos(a) + q[1] * sin(a), -q[0] * sin(a) + q[1] * cos(a)]];
function centred(pts) = let(us = [for (q = pts) q[0]], vs = [for (q = pts) q[1]],
    cu = (max(us) + min(us)) / 2, cv = (max(vs) + min(vs)) / 2) [for (q = pts) [q[0] - cu, q[1] - cv]];
function leaf_outline(len, wid, tilt, n) = centred(rot2(leaf_raw(len, wid, n), tilt));
function leaf_overhang(len, wid, tilt) = let(b = wid / 2) atan(b * PI / 2 / (len - b)) + abs(tilt);
function seg_dist(q, a, b) = let(d = b - a, l2 = d * d == 0 ? 1 : d * d,
    t = max(0, min(1, ((q - a) * d) / l2))) norm(q - a - t * d);
function poly_dist(P, Q) = min([for (q = P) for (i = [0:len(Q) - 1]) seg_dist(q, Q[i], Q[(i + 1) % len(Q)])]);
function shifted(P, du, dv) = [for (q = P) [q[0] + du, q[1] + dv]];

LEAF = leaf_outline(window_length, window_width, window_tilt_deg, LEAF_SIDE_POINTS);
LEAF_HH = max([for (q = LEAF) q[1]]);
WIN_Z_LO = WIN_Z_BOTTOM + LEAF_HH;
WIN_Z_HI = WIN_Z_TOP - LEAF_HH;
WIN_ROWS = floor((WIN_Z_HI - WIN_Z_LO) / window_row_pitch) + 1;
WIN_CIRC = 2 * PI * POLE_R / windows_per_row;
WIN_WEB = min([for (s = [[WIN_CIRC, 0], [WIN_CIRC / 2, window_row_pitch],
                         [-WIN_CIRC / 2, window_row_pitch], [0, 2 * window_row_pitch]])
               poly_dist(LEAF, shifted(LEAF, s[0], s[1]))]);
COVER_LEAN = (COVER_TOP_R - COVER_BOTTOM_R) / COVER_H;
TWIST_OVERHANG = atan(COVER_LEAN + twist_rib_height * twist_rib_count * abs(twist_angle_deg) * PI / 180
                      / (2 * COVER_H));

// Reguły wykonalności — te same co derive_dimensions(); wariant niewykonalny jest odrzucany.
assert(windows_per_row == floor(windows_per_row) && windows_per_row >= 1, "windows_per_row must be a positive integer.");
assert(window_width > 0 && window_width < window_length,
       "Leaf window: width must be positive and smaller than its length.");
assert(leaf_overhang(window_length, window_width, window_tilt_deg) <= MAX_OVERHANG_DEG,
       str("Leaf window overhang ", leaf_overhang(window_length, window_width, window_tilt_deg),
           "° (tip + tilt) exceeds max_overhang_angle_deg."));
assert(WIN_Z_HI >= WIN_Z_LO, "Segment too short for even one row of windows.");
assert(WIN_WEB >= 2 * WALL,
       str("Web between windows ", WIN_WEB, " mm < 2 × wall: too many/too large windows."));
assert(twist_rib_count == floor(twist_rib_count) && twist_rib_count >= 3 && twist_rib_height > 0,
       "Twist needs >= 3 ribs of positive height.");
assert(2 * (COVER_TOP_R + twist_rib_height) <= MAX_PART_SIZE,
       "Twist ribs make the cover wider than max_part_size.");
assert(TWIST_OVERHANG <= MAX_OVERHANG_DEG,
       str("Twist rib overhang ", TWIST_OVERHANG, "° exceeds max_overhang_angle_deg."));

// --- gwint (profil jak bd_warehouse.Thread, prawoskrętny) ------------------
// Przekrój zęba (oś, promień od korzenia) z zakładką w rdzeń; wierzchołek na r_apex.
function th_profile(h) = [[TH_ROOT_W / 2, -TH_INTERFERENCE], [TH_ROOT_W / 2, 0], [TH_APEX_W / 2, h],
                          [-TH_APEX_W / 2, h], [-TH_ROOT_W / 2, 0], [-TH_ROOT_W / 2, -TH_INTERFERENCE]];
// Punkt przekroju przy kącie a (°): środek zęba na z0 + skok·a/360; skala s wokół punktu helisy.
function th_section(r_root, h, z0, a, s) = [for (q = th_profile(h))
    let(r = r_root + s * q[1], z = z0 + TH_PITCH * a / 360 + s * q[0]) [r * cos(a), r * sin(a), z]];
// Helisa od a0 do a1 (°); fade = zanik zęba do 1/11 na 90° na obu końcach (jak "fade").
module thread(r_root, r_apex, z0, a0, a1, fade) {
    h = r_apex - r_root;
    n = max(2, ceil((a1 - a0) / 360 * THREAD_STEPS));
    secs = [for (i = [0:n]) let(a = a0 + (a1 - a0) * i / n,
        s = !fade ? 1 : a < 0 ? 1 - (10 / 11) * (-a / 90) : a > a1 - 90 ? 1 - (10 / 11) * ((a - (a1 - 90)) / 90) : 1)
        th_section(r_root, h, z0, a, s)];
    k = 6;
    pts = [for (sec = secs) for (q = sec) q];
    faces = concat(
        [[for (j = [0:k - 1]) j]],
        [[for (j = [k - 1:-1:0]) n * k + j]],
        [for (i = [0:n - 1]) for (j = [0:k - 1]) let(j2 = (j + 1) % k)
            [i * k + j2, i * k + j, (i + 1) * k + j]],
        [for (i = [0:n - 1]) for (j = [0:k - 1]) let(j2 = (j + 1) % k)
            [i * k + j2, (i + 1) * k + j, (i + 1) * k + j2]]);
    polyhedron(points = pts, faces = faces, convexity = 10);
}
// Gwint zewnętrzny czopa (z = 0 .. TH_ENGAGEMENT), końce "fade".
module male_thread() {
    loops = (TH_ENGAGEMENT - TH_PITCH) / TH_PITCH;
    thread(TH_MALE_ROOT_R, TH_MALE_APEX_R, TH_PITCH / 2, -90, 360 * loops + 90, true);
}
// Narzędzie gwintu wewnętrznego dla strefy [z_start, z_start + TH_FEMALE_LENGTH].
module female_cutter(z_start) {
    origin = z_start - TH_PITCH;
    total = TH_FEMALE_LENGTH + 2 * TH_PITCH;
    union() {
        thread(TH_FEMALE_BORE_R, TH_FEMALE_ROOT_R, origin - TH_PITCH / 2, 0, 360 * (total + TH_PITCH) / TH_PITCH, false);
        translate([0, 0, origin]) cylinder(r = TH_FEMALE_BORE_R + TH_CORE_OVERLAP, h = total);
    }
}

module revolve(profile) { rotate_extrude(convexity = 10) polygon(profile); }

module tube(profile, cut_z) {
    difference() {
        revolve(profile);
        female_cutter(cut_z);
    }
    male_thread();
}

// --- części ----------------------------------------------------------------
module leaf_cutter() {
    depth = WALL + 4;
    translate([POLE_R - depth + 1, 0, 0]) rotate([90, 0, 90]) linear_extrude(depth) polygon(LEAF);
}

module segment() {
    difference() {
        tube(TUBE_SEGMENT, SEG_CUT_Z);
        for (row = [0:WIN_ROWS - 1]) for (k = [0:windows_per_row - 1])
            translate([0, 0, WIN_Z_LO + row * window_row_pitch])
                rotate([0, 0, 360 * (k + (row % 2 == 1 ? 0.5 : 0)) / windows_per_row]) leaf_cutter();
    }
}

module reservoir() {
    difference() {
        union() { tube(TUBE_RESERVOIR, RES_CUT_Z); revolve(RES_FUNNEL); }
        for (q = DRIP_POS) translate([q[0], q[1], FUNNEL_APEX_Z - 5]) cylinder(d = DRIP_D, h = 40, $fn = 48);
    }
}

module lid() {   // druk do góry nogami: płaski dysk na stole
    translate([0, 0, LID_H]) rotate([180, 0, 0]) difference() {
        union() { revolve(LID); male_thread(); }
        for (q = VENT_POS) translate([q[0], q[1], -1]) cylinder(d = VENT_D, h = LID_H + 2, $fn = 48);
    }
}

module stem() {   // trzon podziemny (REQ-022, REQ-024): pełna ścianka, bez otworów
    difference() {
        revolve(STEM_OUTER);
        revolve(STEM_INNER);
        intersection() {
            female_cutter(STEM_CUT_Z);
            translate([0, 0, STEM_CUT_Z]) cylinder(r = POLE_R + 1, h = STEM_LENGTH);
        }
    }
    male_thread();
}

module sieve() {   // sitko (REQ-021), druk na płasko
    difference() {
        cylinder(r = SIEVE_R, h = SIEVE_T);
        for (q = SIEVE_HOLES) translate([q[0], q[1], -1]) cylinder(d = SIEVE_HOLE_D, h = SIEVE_T + 2, $fn = 48);
    }
}

// Osłonka twist (REQ-019/020): r(θ, z) = stożek + h·(1 + cos(n·(θ − φ(z))))/2, φ = skręt·z/H.
function twist_r(a, z) = COVER_BOTTOM_R + COVER_LEAN * z
    + twist_rib_height * (1 + cos(twist_rib_count * (a - twist_angle_deg * z / COVER_H))) / 2;
module twist_skin() {
    nz = TWIST_SECTIONS; nt = TWIST_POINTS;
    pts = [for (i = [0:nz]) let(z = COVER_H * i / nz) for (k = [0:nt - 1])
        let(a = 360 * k / nt, r = twist_r(a, z)) [r * cos(a), r * sin(a), z]];
    faces = concat(
        [[for (k = [0:nt - 1]) k]],
        [[for (k = [nt - 1:-1:0]) nz * nt + k]],
        [for (i = [0:nz - 1]) for (k = [0:nt - 1]) let(k2 = (k + 1) % nt)
            [i * nt + k2, i * nt + k, (i + 1) * nt + k]],
        [for (i = [0:nz - 1]) for (k = [0:nt - 1]) let(k2 = (k + 1) % nt)
            [i * nt + k2, (i + 1) * nt + k, (i + 1) * nt + k2]]);
    polyhedron(points = pts, faces = faces, convexity = 4);
}
module cover() { difference() { twist_skin(); revolve(COVER_INTERIOR); } }

module insert_body() {
    difference() {
        union() {
            difference() {
                difference() { revolve(INS_ENVELOPE); revolve(INS_BELOW_FUNNEL); }
                difference() { revolve(INS_SLEEVE); revolve(INS_BELOW_SOIL); }
                translate([0, 0, INS_SOCKET_TOP_Z]) cylinder(r = INS_COL_R, h = INS_TOP_Z);
            }
            translate([0, 0, INS_COL_BOTTOM_Z]) cylinder(r = INS_COL_R, h = INS_SOCKET_TOP_Z - INS_COL_BOTTOM_Z);
        }
        revolve(INS_BORE);
        intersection() {
            female_cutter(INS_CUT_Z);
            translate([0, 0, INS_PLATE_Z + 0.5]) cylinder(r = INS_COL_R - 0.5, h = INS_SOCKET_TOP_Z);
        }
        // szczeliny w dnie kolumny
        intersection() {
            translate([0, 0, INS_COL_BOTTOM_Z - 1]) cylinder(r = POLE_INNER_R, h = INS_PLATE_T + 1.5);
            for (y = INS_BOTTOM_SLOTS) translate([-INS_COL_R, y - INS_BOTTOM_SLOT_W / 2, INS_COL_BOTTOM_Z - 1])
                cube([2 * INS_COL_R, INS_BOTTOM_SLOT_W, INS_PLATE_T + 1.5]);
        }
        // rombowe szczeliny w ściance kolumny
        for (k = [0:INS_WICK_N - 1]) translate([0, 0, INS_WICK_Z]) rotate([0, 0, (k + 0.5) * 360 / INS_WICK_N])
            rotate([90, 0, 90]) linear_extrude(INS_COL_R + 1)
                polygon([[0, -INS_WICK_H / 2], [INS_WICK_W / 2, 0], [0, INS_WICK_H / 2], [-INS_WICK_W / 2, 0]]);
        // pionowe szczeliny w lejku
        for (a = INS_FLOOR_SLOT_ANGLES) rotate([0, 0, a])
            translate([INS_FLOOR_SLOT_R1, -INS_FLOOR_SLOT_W / 2, INS_FLOOR_SLOT_Z0])
                cube([INS_FLOOR_SLOT_L, INS_FLOOR_SLOT_W,
                      INS_SOCKET_TOP_Z + tan(INS_SLOPE_DEG) * (INS_FLOOR_SLOT_R1 + INS_FLOOR_SLOT_L - INS_COL_R)
                      + 2 - INS_FLOOR_SLOT_Z0]);
        // wycięcia na palce w kołnierzu
        for (a = [90, 270]) rotate([0, 0, a])
            translate([INS_NOTCH_MID_R, 0, INS_TOP_Z - INS_NOTCH_DEPTH + INS_NOTCH_R])
                rotate([0, 90, 0]) cylinder(r = INS_NOTCH_R, h = INS_NOTCH_LEN, center = true);
    }
}
module insert() { translate([0, 0, -INS_COL_BOTTOM_Z]) insert_body(); }   // stoi na dnie kolumny

if (part == "segment") segment();
else if (part == "cover") cover();
else if (part == "insert") insert();
else if (part == "stem") stem();
else if (part == "sieve") sieve();
else if (part == "reservoir") reservoir();
else if (part == "lid") lid();
else assert(false, str("Unknown part: ", part));
'''


def render_scad(d: Dimensions) -> str:
    """Full text of the parametric ``.scad`` file for the current specification."""
    values = _constants(d)
    values["CUSTOM_WINDOWS"] = "".join(_customizer(pid) for pid in (
        "window_length", "window_width", "window_tilt_deg", "windows_per_row", "window_row_pitch"))
    values["CUSTOM_TWIST"] = "".join(_customizer(pid) for pid in (
        "twist_rib_count", "twist_rib_height", "twist_angle_deg"))
    out = _TEMPLATE
    for key, val in values.items():
        out = out.replace("{{" + key + "}}", val)
    if "{{" in out:
        raise ValueError(f"Unfilled placeholder in the OpenSCAD template: {out[out.index('{{'):][:40]}")
    return out


def makerworld_readme() -> str:
    """Short upload guide that ships next to the ``.scad`` file."""
    rows = "\n".join(f"| `{pid}` | {_LABELS[pid]} | {_n(float(p.PARAMETERS[pid]['value']))} | "
                     f"`{_RANGES[pid]}` |" for pid in _LABELS)
    return f"""# OpenSCAD — {p.MODEL_ID} v{p.SPEC_VERSION} (MakerWorld)

Plik `{SCAD_NAME}` jest parametrycznym źródłem modelu dla MakerWorld
(Parametric Model Maker / przycisk „Customize”). Jest wygenerowany ze
specyfikacji komendą `python -m cad_project.moss_pole_planter.cli openscad`
i sprawdzony z modelem Build123d (`openscad-report.json`) — nie edytuj go ręcznie.

## Publikacja na MakerWorld

1. Wgraj STL-e z katalogu `../stl/` jak zwykle.
2. Dołącz `{SCAD_NAME}` — MakerWorld doda przycisk „Customize”.
3. W Customizerze użytkownik wybiera część (`part`) i wygląd; każda część
   wychodzi w orientacji do druku.

## Co można zmienić (tylko wygląd)

| Parametr | Opis | Domyślnie | Zakres suwaka |
|---|---|---|---|
{rows}

Zakres suwaka to tylko granice interfejsu: o wykonalności decydują reguły
`assert()` w pliku (nawis ≤ 45°, mostek między oknami ≥ 2 × ścianka, osłonka
≤ {_n(p.value("max_part_size"))} mm). Wygląd niewykonalny kończy się komunikatem
błędu zamiast modelu.

Gwinty, luzy, ścianki i wymiary są zablokowane, więc części z różnych
wydruków i ustawień zawsze się skręcają. **Nie skaluj modelu w slicerze** —
skala zmienia luzy gwintów i pasowań.

Bez bibliotek, zgodny z OpenSCAD 2021.01 i nowszymi.
"""


__all__ = ["PART_CHOICES", "SCAD_NAME", "makerworld_readme", "render_scad"]
