// =============================================================================
// Doniczka z tyczką mchową — system skręcany ("moss-pole-planter-001" v"4.1.0")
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
// Długość liścia (mm)
window_length = 20; // [12:0.5:30]
// Szerokość liścia (mm)
window_width = 7; // [3:0.5:12]
// Pochylenie liścia od pionu (°, + = w stronę skrętu)
window_tilt_deg = 20; // [-35:1:35]
// Liści w rzędzie
windows_per_row = 7; // [3:1:12]
// Odstęp rzędów liści (mm)
window_row_pitch = 13; // [8:0.5:30]

/* [Osłonka twist] */
// Liczba grzbietów twist
twist_rib_count = 12; // [3:1:24]
// Wysokość grzbietu twist (mm)
twist_rib_height = 3; // [0.5:0.5:10]
// Skręt grzbietów od dna do krawędzi (°)
twist_angle_deg = 90; // [-360:5:360]

/* [Hidden] */
$fn = 180;
THREAD_STEPS = 72;      // odcinków helisy gwintu na zwój
TWIST_SECTIONS = 72;    // przekrojów osłonki na wysokości
MAX_OVERHANG_DEG = 45;
MAX_PART_SIZE = 220;
POLE_R = 30;
WALL = 2;
LEAF_SIDE_POINTS = 24;
WIN_Z_BOTTOM = 23.9;
WIN_Z_TOP = 177.1;
SEGMENT_LENGTH = 200;

TH_PITCH = 5;
TH_APEX_W = 0.6;
TH_ROOT_W = 4.413611;
TH_INTERFERENCE = 0.2;
TH_MALE_ROOT_R = 26.1;
TH_MALE_APEX_R = 27.7;
TH_FEMALE_BORE_R = 26.4;
TH_FEMALE_ROOT_R = 28;
TH_ENGAGEMENT = 15;
TH_FEMALE_LENGTH = 16.3;
TH_CORE_OVERLAP = 0.02;

TUBE_SEGMENT = [[24.1, 0], [26.12, 0], [26.12, 15], [30, 18.9], [30, 200], [27.4, 200], [26.4, 199], [26.4, 183.7], [28, 182.1], [28, 18.9], [24.1, 15]];
TUBE_RESERVOIR = [[24.1, 0], [26.12, 0], [26.12, 15], [30, 18.9], [30, 200], [27.4, 200], [26.4, 199], [26.4, 183.7], [28, 182.1], [28, 18.9], [24.1, 15]];
SEG_CUT_Z = 183.7;
RES_CUT_Z = 183.7;
RES_FUNNEL = [[0, 18.9], [28.5, 47.4], [28.5, 50.228427], [0, 21.728427]];
FUNNEL_APEX_Z = 18.9;
DRIP_D = 1.2;
DRIP_POS = [[0, 0], [5, 0], [-5, 0]];
LID = [[24.1, 0], [26.12, 0], [26.12, 15], [30, 18.9], [30, 21.9], [0, 21.9], [0, 18.9], [24.1, 15]];
LID_H = 21.9;
VENT_D = 1.5;
VENT_POS = [[12.05, 0]];
STEM_OUTER = [[0, 0], [26.12, 0], [26.12, 15], [30, 18.9], [16, 32.9], [16, 138.501021], [30, 152.501021], [30, 171.029448], [0, 171.029448]];
STEM_INNER = [[0, -1], [24.1, -1], [24.1, 15.828427], [14, 25.928427], [14, 139.329448], [26.4, 151.729448], [26.4, 170.029448], [27.4, 171.029448], [27.4, 172.029448], [0, 172.029448]];
STEM_CUT_Z = 154.729448;
STEM_LENGTH = 171.029448;
SIEVE_R = 25.9;
SIEVE_T = 2;
SIEVE_HOLE_D = 3;
SIEVE_HOLES = [[-2.5, -21.650635], [2.5, -21.650635], [-10, -17.320508], [-5, -17.320508], [0, -17.320508], [5, -17.320508], [10, -17.320508], [-17.5, -12.990381], [-12.5, -12.990381], [-7.5, -12.990381], [-2.5, -12.990381], [2.5, -12.990381], [7.5, -12.990381], [12.5, -12.990381], [17.5, -12.990381], [-20, -8.660254], [-15, -8.660254], [-10, -8.660254], [-5, -8.660254], [0, -8.660254], [5, -8.660254], [10, -8.660254], [15, -8.660254], [20, -8.660254], [-17.5, -4.330127], [-12.5, -4.330127], [-7.5, -4.330127], [-2.5, -4.330127], [2.5, -4.330127], [7.5, -4.330127], [12.5, -4.330127], [17.5, -4.330127], [-20, 0], [-15, 0], [-10, 0], [-5, 0], [0, 0], [5, 0], [10, 0], [15, 0], [20, 0], [-17.5, 4.330127], [-12.5, 4.330127], [-7.5, 4.330127], [-2.5, 4.330127], [2.5, 4.330127], [7.5, 4.330127], [12.5, 4.330127], [17.5, 4.330127], [-20, 8.660254], [-15, 8.660254], [-10, 8.660254], [-5, 8.660254], [0, 8.660254], [5, 8.660254], [10, 8.660254], [15, 8.660254], [20, 8.660254], [-17.5, 12.990381], [-12.5, 12.990381], [-7.5, 12.990381], [-2.5, 12.990381], [2.5, 12.990381], [7.5, 12.990381], [12.5, 12.990381], [17.5, 12.990381], [-10, 17.320508], [-5, 17.320508], [0, 17.320508], [5, 17.320508], [10, 17.320508], [-2.5, 21.650635], [2.5, 21.650635]];

COVER_H = 190;
COVER_BOTTOM_R = 85;
COVER_TOP_R = 100;
COVER_INTERIOR = [[0, 3], [82.736842, 3], [97.392857, 188.642857], [98.75, 190], [98.75, 191], [0, 191]];
TWIST_POINTS = 240;

INS_ENVELOPE = [[0, 5], [82.394737, 5], [96.85, 188.1], [98.75, 190], [98.75, 193], [0, 193]];
INS_BELOW_FUNNEL = [[0, 0], [103.75, 0], [103.75, 57.493304], [0, 29.693575]];
INS_SLEEVE = [[0, 4], [80.315789, 4], [95.315789, 194], [0, 194]];
INS_BELOW_SOIL = [[0, 0], [103.75, 0], [103.75, 59.563856], [0, 31.764127]];
INS_BORE = [[0, 6.2], [28, 6.2], [28, 22.170552], [26.4, 23.770552], [26.4, 39.070552], [27.4, 40.070552], [27.4, 41.070552], [0, 41.070552]];
INS_COL_R = 31;
INS_COL_BOTTOM_Z = 5;
INS_SOCKET_TOP_Z = 40.070552;
INS_TOP_Z = 193;
INS_CUT_Z = 23.770552;
INS_PLATE_Z = 6.2;
INS_PLATE_T = 1.2;
POLE_INNER_R = 28;
INS_BOTTOM_SLOT_W = 1.2;
INS_BOTTOM_SLOTS = [-24, -20, -16, -12, -8, -4, 0, 4, 8, 12, 16, 20, 24];
INS_WICK_W = 2;
INS_WICK_H = 6;
INS_WICK_N = 8;
INS_WICK_Z = 10.2;
INS_FLOOR_SLOT_R1 = 34;
INS_FLOOR_SLOT_L = 15;
INS_FLOOR_SLOT_W = 2;
INS_FLOOR_SLOT_Z0 = 33;
INS_SLOPE_DEG = 15;
INS_FLOOR_SLOT_ANGLES = [0, 22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180, 202.5, 225, 247.5, 270, 292.5, 315, 337.5];
INS_NOTCH_R = 26;
INS_NOTCH_DEPTH = 2;
INS_NOTCH_MID_R = 96.993421;
INS_NOTCH_LEN = 7.513158;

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
