# Specyfikacja modelu CAD: Rozeta dzielona do rur — parametryczna (MakerWorld)

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Rozeta dzielona do rur — parametryczna (MakerWorld) |
| Identyfikator modelu  | `pipe-rosette-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

Parametryczna **rozeta dzielona do rur** (maskuje otwór w podłodze/ścianie
wokół rury) do publikacji na MakerWorld (REQ-001). Dwie **identyczne
połówki** (jeden STL drukowany 2×, tyłem na stole) łączone **zatrzaskiem
sprężystym bez śrub** — montaż na istniejącej rurze (REQ-004, REQ-005).
Obrys **okrągły albo sześciokątny** (REQ-002), przód w jednym z trzech
profili: **płaska, ścięta, zaokrąglona** (REQ-003). Ø rury, Ø rozety i
grubości dopasowuje się w Customizerze MakerWorld (plik OpenSCAD
generowany na żądanie); zatrzask i luzy są zablokowane.

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py pipe-rosette --write`):

```yaml
project:
  name: "Rozeta dzielona do rur — parametryczna (MakerWorld)"
  model_id: "pipe-rosette-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  # --- look & size (Customizer; defaults do potwierdzenia) --------------------
  - {id: pipe_diameter, name: "Średnica rury", value: 16.0, unit: mm, tolerance: 0.0,
     description: "Średnica zewnętrzna rury (REQ-004); otwór = rura + 2 × hole_clearance."}
  - {id: rosette_diameter, name: "Średnica rozety", value: 60.0, unit: mm, tolerance: 0.2,
     description: "Obrys okrągły: średnica; sześciokątny: wymiar między ściankami (REQ-002, REQ-004)."}
  - {id: thickness, name: "Grubość rozety", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Wysokość przy otworze (na płaskim pierścieniu wokół rury)."}
  - {id: edge_thickness, name: "Grubość na krawędzi", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Wysokość pionowej krawędzi obrysu dla profilu ściętego i zaokrąglonego."}
  - {id: plateau_width, name: "Płaski pierścień przy rurze", value: 4.0, unit: mm, tolerance: 0.1,
     description: "Szerokość płaskiego pierścienia wokół otworu, od którego opada profil."}
  - {id: outline, name: "Obrys", value: "round", unit: "-", tolerance: 0, choices: [round, hex],
     description: "Kształt obrysu (REQ-002); sześciokąt dzielony przez dwa przeciwległe wierzchołki."}
  - {id: profile, name: "Profil", value: "chamfer", unit: "-", tolerance: 0, choices: [flat, chamfer, rounded],
     description: "Profil przodu (REQ-003): płaska / ścięta / zaokrąglona (ćwierć elipsy)."}
  # --- locked: fits and snap (zablokowane na skalę; do potwierdzenia) -------
  - {id: hole_clearance, name: "Luz otworu (na stronę)", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz promieniowy między rurą a otworem."}
  - {id: edge_chamfer, name: "Faza krawędzi przodu", value: 0.8, unit: mm, tolerance: 0.1,
     description: "Faza 45° górnej krawędzi otworu i obrysu (profil płaski)."}
  - {id: bottom_chamfer, name: "Faza krawędzi tyłu", value: 0.4, unit: mm, tolerance: 0.05,
     description: "Faza 45° dolnej krawędzi obrysu i otworu (przeciw „stopie słonia”)."}
  - {id: snap_beam_thickness, name: "Zatrzask — grubość belki", value: 1.6, unit: mm, tolerance: 0.05,
     description: "Grubość haka sprężystego w kierunku ugięcia (w płaszczyźnie druku)."}
  - {id: snap_beam_length, name: "Zatrzask — długość belki", value: 12.0, unit: mm, tolerance: 0.1,
     description: "Długość haka od linii podziału do czubka."}
  - {id: snap_height, name: "Zatrzask — wysokość", value: 3.0, unit: mm, tolerance: 0.05,
     description: "Wysokość haka od tyłu rozety (stół drukarki)."}
  - {id: snap_barb_depth, name: "Zatrzask — wysokość zęba", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Ząb na końcu haka, na zewnątrz od osi; zaczep = ząb − luz."}
  - {id: snap_barb_length, name: "Zatrzask — długość zęba", value: 1.6, unit: mm, tolerance: 0.05,
     description: "Rampa wejścia na tej długości, potem prostopadła powierzchnia zaczepu."}
  - {id: snap_clearance, name: "Zatrzask — luz boczny", value: 0.2, unit: mm, tolerance: 0.05,
     description: "Luz między hakiem a ściankami okna (na stronę)."}
  - {id: snap_z_clearance, name: "Zatrzask — luz nad hakiem", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Luz między górą haka a sklepieniem okna."}
  - {id: snap_axial_play, name: "Zatrzask — luz osiowy", value: 0.1, unit: mm, tolerance: 0.05,
     description: "Maksymalne rozsunięcie szwu po zatrzaśnięciu (zaczep bliżej szwu o tę wartość)."}
  - {id: min_wall, name: "Minimalna ścianka", value: 1.6, unit: mm, tolerance: 0.1,
     description: "Ścianka wokół okna zatrzasku (do otworu, obrysu, końca okna)."}
  - {id: top_skin, name: "Minimalna warstwa nad oknem", value: 1.2, unit: mm, tolerance: 0.1,
     description: "Materiał między sklepieniem okna (45°) a przodem rozety."}
  - {id: max_snap_strain, name: "Maks. odkształcenie haka", value: 0.02, unit: "-", tolerance: 0.0,
     description: "ε = 1,5·t·δ/L² przy wejściu zęba (PLA/PETG: wielokrotny montaż)."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis (od pionu)", value: 45.0, unit: deg, tolerance: 0.5,
     description: "Druk FDM bez podpór (tył na stole)."}
  - {id: max_part_size, name: "Maks. wymiar części", value: 220.0, unit: mm, tolerance: 0.0,
     description: "Połówka mieści się na stole 220 × 220 mm."}
```

## Geometria

Układ jednej połówki: Z w górę, tył na stole (Z = 0), płaszczyzna podziału
Y = 0, połówka po stronie +Y; druga połówka = ta sama bryła obrócona o 180°
wokół Z.

* **Obrys**: koło o promieniu R = `rosette_diameter`/2 albo sześciokąt o
  apotemie R (wierzchołki na osi X — podział przez dwa przeciwległe
  wierzchołki). Przekroje (s, z), s = promień/apotema:
  faza tyłu `bottom_chamfer` 45°, pionowa krawędź, potem profil:
  * **flat**: pionowa krawędź do `thickness` − `edge_chamfer`, faza 45°;
  * **chamfer**: krawędź do `edge_thickness`, prosta do pierścienia
    s = r_otworu + `plateau_width` na wysokości `thickness`;
  * **rounded**: krawędź do `edge_thickness`, ćwierć elipsy (16 odcinków) do
    pierścienia na wysokości `thickness`.
  Koło: bryła obrotowa; sześciokąt: loft prostokreślny sześciokątów.
* **Otwór**: Ø `pipe_diameter` + 2 × `hole_clearance`, faza 45° przodu
  `edge_chamfer`, tyłu `bottom_chamfer`.
* **Zatrzask** (REQ-005): na ściance podziału +X hak sprężysty (belka
  `snap_beam_thickness` × `snap_beam_length`, wysokość `snap_height` od
  stołu) z zębem na końcu (rampa na `snap_barb_length`, wysokość
  `snap_barb_depth`, prostopadły zaczep, ząb na zewnątrz od osi). Hak ugina
  się w płaszczyźnie druku (warstwy wzdłuż belki). Na ściance −X okno na hak
  drugiej połówki: kanał (luz `snap_clearance`, miejsce na ugięcie do osi) i
  komora za zaczepem (barek zaczepu `snap_axial_play` bliżej szwu niż ząb),
  otwarte od tyłu, sklepienie 45°. Środek haka/okna w odległości
  r_otworu + `min_wall` + ½ szerokości okna od osi.

## Reguły

1. Każda kombinacja obrys × profil jest budowana i walidowana; wariant
   niewykonalny jest odrzucany (`SpecificationError` z
   `derive_dimensions()`), nigdy dopasowywany.
2. Okno zatrzasku mieści się między otworem a obrysem ze ścianką
   `min_wall`; nad sklepieniem okna co najmniej `top_skin` materiału.
3. Odkształcenie haka przy wejściu zęba ε = 1,5·t·δ/L² (δ = ząb − luz,
   L = belka − ząb) ≤ `max_snap_strain`.
4. Złożenie: połówki nie przenikają się, szew zamknięty (styk), rozsunięcie
   o więcej niż `snap_axial_play` blokuje ząb na zaczepie.
5. Druk bez podpór tyłem na stole: nawisy ≤ `max_overhang_angle_deg`
   (sklepienie okna 45°), brak poziomych sufitów; połówka ≤ `max_part_size`.
6. Luzy (`hole_clearance`, `snap_clearance`, `snap_z_clearance`,
   `snap_axial_play`) i Ø rury są zablokowane na skalę — modelu nie wolno
   skalować w slicerze (`print-scale-guard`).
7. Plik OpenSCAD (REQ-001): jeden plik bez bibliotek, generowany na żądanie
   (`cli openscad`, poza `all`/`release`); w Customizerze `outline`,
   `profile`, `pipe_diameter`, `rosette_diameter`, `thickness`,
   `edge_thickness`, `plateau_width` i wybór części; reszta w `[Hidden]`.
   Reguły 1–3 jako `assert()` z komunikatem jak `derive_dimensions()`;
   renderowany plik zgadza się z Build123d (`openscad-report.json`).

## Oczekiwane wyniki

Raport `output/pipe-rosette/reports/validation-report.json` (wartość per
kombinacja): `outline_size`, `profile_heights`, `pipe_hole_diameter`,
`halves_identical`, `assembly_no_interference`, `seam_closes`,
`snap_holds_halves`, `snap_strain`, `printable_without_supports`.
Eksport: STL + STEP połówki dla każdej kombinacji
(`stl/<obrys>-<profil>.stl`, drukować 2×) i STEP złożenia domyślnego.
Na żądanie: `openscad/pipe-rosette.scad` + `README.md` +
`openscad-report.json`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py pipe-rosette` = OK.
* Pipeline `all` kończy się `status: passed`.
