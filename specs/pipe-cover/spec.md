# Specyfikacja modelu CAD: Zaślepka rury — dzielona rozeta

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Zaślepka rury — dzielona rozeta |
| Identyfikator modelu  | `pipe-cover-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

Dekoracyjna zaślepka (rozeta) nakładana na rurę przy zaworze grzejnika,
na sześciokątny element zaworu, bez demontażu instalacji: pierścień
dzielony na **dwie identyczne połówki** (jeden plik STL drukowany dwa
razy), łączone drukowanym zatrzaskiem. Tylna strona płaska (do ściany i do
stołu drukarki), przód stożkowy. Wymagania: `requirements.yaml`
(REQ-001…REQ-005).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py pipe-cover --write`):

```yaml
project:
  name: "Zaślepka rury — dzielona rozeta"
  model_id: "pipe-cover-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  - id: outer_diameter
    name: "Średnica zewnętrzna rozety"
    value: 60.0
    unit: mm
    tolerance: 0.2
    description: Średnica zewnętrzna złożonej rozety (szkic użytkownika).

  - id: height_at_hole
    name: "Wysokość przy otworze"
    value: 10.0
    unit: mm
    tolerance: 0.1
    description: >
      Grubość rozety przy otworze (szkic: 10 mm). Od narożników otworu
      powierzchnia czołowa opada stożkowo do height_at_edge.

  - id: height_at_edge
    name: "Wysokość na krawędzi zewnętrznej"
    value: 3.0
    unit: mm
    tolerance: 0.1
    description: Grubość pionowej krawędzi na obwodzie Ø60 (koniec stożka).

  - id: hex_across_flats
    name: "Sześciokąt na zaworze — wymiar między ściankami"
    value: 24.2
    unit: mm
    tolerance: 0.1
    description: >
      Zmierzony suwmiarką wymiar elementu zaworu, na który nakłada się
      rozetę (między ściankami). Otwór = ten wymiar + 2 × hex_clearance.

  - id: hex_clearance
    name: "Luz otworu sześciokątnego (na stronę)"
    value: 0.3
    unit: mm
    tolerance: 0.05
    description: Luz między ścianką otworu a sześciokątem zaworu, na stronę.

  - id: snap_radius
    name: "Położenie zatrzasku (odległość od osi)"
    value: 19.0
    unit: mm
    tolerance: 0.1
    description: Odległość osi języczka zatrzasku od osi rozety, wzdłuż linii podziału.

  - id: snap_tongue_length
    name: "Długość języczka zatrzasku"
    value: 10.0
    unit: mm
    tolerance: 0.1
    description: Długość sprężystego języczka wystającego z płaszczyzny podziału.

  - id: snap_tongue_thickness
    name: "Grubość języczka (kierunek ugięcia)"
    value: 1.6
    unit: mm
    tolerance: 0.05
    description: Grubość języczka w kierunku ugięcia (w płaszczyźnie stołu).

  - id: snap_tongue_height
    name: "Wysokość języczka"
    value: 3.0
    unit: mm
    tolerance: 0.1
    description: Wysokość języczka od tylnej (przyściennej) powierzchni.

  - id: snap_hook_depth
    name: "Wysokość zaczepu"
    value: 0.5
    unit: mm
    tolerance: 0.05
    description: Wysokość zaczepu na boku języczka, wchodzącego w wycięcie drugiej połówki.

  - id: snap_clearance
    name: "Luz zatrzasku (na stronę)"
    value: 0.2
    unit: mm
    tolerance: 0.05
    description: Luz między języczkiem z zaczepem a gniazdem drugiej połówki.

  - id: min_roof_cover
    name: "Minimalna grubość materiału nad gniazdem zatrzasku"
    value: 1.0
    unit: mm
    tolerance: 0.0
    description: Najmniejsza grubość materiału między daszkiem gniazda a powierzchnią stożka.

  - id: max_overhang_angle_deg
    name: "Maksymalny kąt nawisu (od pionu)"
    value: 45.0
    unit: deg
    tolerance: 0.5
    description: Druk FDM bez podpór, tylną płaską stroną na stole.

  - id: bed_size
    name: "Rozmiar stołu drukarki"
    value: 220.0
    unit: mm
    tolerance: 0.0
    description: Bok kwadratowego stołu drukarki.
```

## Geometria

Układ: oś rozety = Z, tylna płaszczyzna Z=0 (ściana/stół), przód w +Z.

1. **Bryła obrotowa**: profil (r, z) `(0,0) → (R,0) → (R,h_e) → (R_c,h_h) →
   (0,h_h)`, gdzie `R = outer_diameter/2`, `h_e = height_at_edge`,
   `h_h = height_at_hole`, `R_c` = promień opisany otworu. Między płaskimi
   ściankami otworu a jego narożnikami czoło jest płaskie (h_h), dalej
   stożek do krawędzi.
2. **Otwór sześciokątny** na wylot: wymiar między ściankami
   `F = hex_across_flats + 2·hex_clearance`, `R_c = F/√3`; narożniki na osi
   ±Y.
3. **Podział** płaszczyzną X=0 (przez dwa narożniki otworu — szkic).
   Połówka modelowana to X ≥ 0; druga to ta sama część obrócona o 180°
   wokół Z.
4. **Zatrzask** (każda połówka ma oba elementy, więc połówki są
   identyczne):
   * **języczek** na odcinku podziału Y>0: prostopadłościan wystający w −X
     o długości `snap_tongue_length`, grubości `snap_tongue_thickness`
     (w osi Y, kierunek ugięcia), wysokości `snap_tongue_height` od Z=0,
     oś w `Y = snap_radius`; na boku od strony krawędzi zewnętrznej
     (+Y) przy końcu **zaczep** wysokości `snap_hook_depth`: rampa
     wejściowa 2 mm, płaski grzbiet 0,4 mm, ścianka oporowa 60°.
     Wszystko to graniastosłupy w osi Z — bez nawisów.
   * **gniazdo** na odcinku podziału Y<0 (miejsce języczka drugiej
     połówki): kanał w +X od Z=0, szerszy o `snap_clearance` z każdej
     strony i o `snap_hook_depth` od strony osi (miejsce na ugięcie),
     plus **wycięcie** na zaczep w ściance od strony krawędzi; oba z
     dwuspadowym daszkiem 45° (bez poziomego sufitu).

## Reguły

* `derive_dimensions()` odrzuca (`SpecificationError`) każdą kombinację
  niewykonalną: otwór nie mieszczący się w rozecie, `h_e ≥ h_h`, zatrzask
  poza pierścieniem albo kolidujący z otworem, zaczep nie wystający poza
  luz (`snap_hook_depth ≤ snap_clearance` = brak trzymania), materiał nad
  daszkiem gniazda cieńszy niż `min_roof_cover`.
* Nawisy ≤ `max_overhang_angle_deg`, brak poziomych sufitów
  (`printability.py`), połówka mieści się na stole `bed_size`.
* Wymiary nieskalowalne (luz otworu, luz zatrzasku) — skala wydruku
  100% (`tools/check_print_scale.py pipe-cover`).

## Oczekiwane wyniki

| Wielkość | Wartość |
|---|---|
| Złożona rozeta: obrys | Ø60 × 10 mm |
| Krawędź zewnętrzna | 3 mm |
| Otwór między ściankami | 24,8 mm (24,2 + 2 × 0,3) |
| Połówki | 2 identyczne, 1 plik STL |
| Kolizja połówek po złożeniu | 0 |
| Luz języczek–gniazdo | ≥ 0,2 mm |

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py pipe-cover` = OK.
* Pipeline `all` kończy się `status: passed`; STEP/STL połówki i
  podglądy w `output/pipe-cover/`.
* `tools/check_print_scale.py --lint` = OK.
