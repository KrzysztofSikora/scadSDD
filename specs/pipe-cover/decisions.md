# Log decyzji projektowych — Zaślepka rury — dzielona rozeta

## 2026-12-03 — v0.1.0 — nowy model: dzielona rozeta na zawór

**Wymagania**: REQ-001…REQ-005 (`requirements.yaml`).

**Problem**: zaślepka rury przy zaworze grzejnika, nakładana bez demontażu
instalacji (szkic: pierścień Ø60 × 10 z otworem sześciokątnym, linia
podziału przez narożniki, profil boczny ze skosami).

**Rozważone opcje** (pytania do użytkownika): otwór 24,2 / 18,85 / stopniowany
→ 24,2; okrągły/sześciokątny → sześciokątny, 24,2 między ściankami;
łączenie zatrzask/magnesy/klej → zatrzask; profil stożek/fazy/fazowany
otwór → stożek 10 → 3 mm; luz 0,2/0,3/0,5 → 0,3 mm.

**Decyzja**: dwie **identyczne** połówki (obrót o 180°) — jeden plik STL;
zatrzask jako płaski języczek uginany w płaszczyźnie stołu z bocznym
zaczepem (wszystko pionowe → druk bez podpór), gniazda z daszkiem 45°.

**Zmienione parametry / konsekwencje**: wszystkie parametry nowe.

**Wartości do potwierdzenia przez użytkownika** (zaproponowane przez
Claude): identyczne połówki; zatrzask — `snap_radius` 19 (pierwsza propozycja 22 odrzucona przez
`derive_dimensions()`: 0,42 mm materiału nad gniazdem < 1,0), języczek
10 × 1,6 × 3 mm, zaczep 0,5 mm, luz zatrzasku 0,2 mm; `min_roof_cover`
1,0 mm; nawis 45°, stół 220 mm (jak w doniczce).
