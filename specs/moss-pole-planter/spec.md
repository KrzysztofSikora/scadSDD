# Specyfikacja modelu CAD: Doniczka z tyczką mchową — system skręcany

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Doniczka z tyczką mchową — system skręcany |
| Identyfikator modelu  | `moss-pole-planter-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

Doniczka z modułową, skręcaną tyczką mchową i zbiornikiem wody na szczycie
(REQ-001, REQ-002). Zasada działania jak w znanych tyczkach modułowych,
wygląd własny: ażurowe segmenty z rombowymi oknami, stożkowa doniczka,
płaska podstawka z żeberkami.

Części (każda ≤ `max_part_size` = 220 mm, zapas względem P1S — REQ-004):

| Część | Sztuk | Orientacja druku |
|---|---|---|
| Doniczka z gniazdem gwintowanym w dnie (REQ-006, REQ-007, REQ-008) | 1 | dnem na stole |
| Podstawka z żeberkami (REQ-008) | 1 | dnem na stole |
| Segment tyczki Ø60 × 200 (REQ-003) | `segment_count` (dowolnie więcej) | pionowo, przewężeniem w dół |
| Zbiornik z lejkowym dnem i otworkami kroplującymi (REQ-005) | 1 | pionowo, przewężeniem w dół |
| Pokrywka z otworem napowietrzającym | 1 | do góry nogami (dysk na stole) |

Woda wlana do zbiornika kapie przez otworki w lejkowym dnie do wnętrza
tyczki wypełnionej mchem (REQ-005); pokrywka ma otwór napowietrzający, żeby
podciśnienie nie zatrzymało kapania. Nadmiar wody z doniczki wypływa
otworami w dnie do podstawki (REQ-008).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py moss-pole-planter --write`):

```yaml
project:
  name: "Doniczka z tyczką mchową — system skręcany"
  model_id: "moss-pole-planter-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  # --- user requirements ---------------------------------------------------
  - {id: pole_outer_diameter, name: "Średnica tyczki", value: 60.0, unit: mm, tolerance: 0.2,
     description: "Średnica zewnętrzna segmentów i zbiornika (REQ-003)."}
  - {id: segment_length, name: "Długość segmentu", value: 200.0, unit: mm, tolerance: 0.2,
     description: "Wysokość wydruku jednego segmentu, z przewężeniem gwintowanym (REQ-003)."}
  - {id: pot_top_diameter, name: "Średnica doniczki (góra)", value: 200.0, unit: mm, tolerance: 0.3,
     description: "Średnica zewnętrzna doniczki przy krawędzi (REQ-006)."}
  - {id: pot_height, name: "Wysokość doniczki", value: 190.0, unit: mm, tolerance: 0.2,
     description: "Wysokość doniczki (REQ-006)."}
  - {id: max_part_size, name: "Maks. wymiar części", value: 220.0, unit: mm, tolerance: 0.0,
     description: "Każda część mieści się w 220 × 220 × 220 mm — zapas względem P1S 256 mm (REQ-004)."}
  # --- proposals (decisions.md, do potwierdzenia) ----------------------------
  - {id: pole_wall, name: "Ścianka tyczki", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Grubość ścianki segmentu, zbiornika i przewężenia."}
  - {id: thread_pitch, name: "Skok gwintu", value: 5.0, unit: mm, tolerance: 0.0,
     description: "Gwint jednozwojny prawoskrętny, wspólny dla wszystkich złączy."}
  - {id: thread_depth, name: "Wysokość zęba gwintu", value: 1.6, unit: mm, tolerance: 0.0,
     description: "Promieniowa wysokość zęba."}
  - {id: thread_flank_angle_deg, name: "Kąt flanki od poziomu", value: 50.0, unit: deg, tolerance: 0.0,
     description: "Flanki 50° od poziomu = 40° od pionu: druk pionowy bez podpór."}
  - {id: thread_apex_width, name: "Szerokość wierzchołka zęba", value: 0.6, unit: mm, tolerance: 0.0,
     description: "Płaski wierzchołek zęba (osiowo)."}
  - {id: thread_clearance, name: "Luz gwintu (promieniowo)", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Gwint wewnętrzny = zewnętrzny przesunięty promieniowo o luz."}
  - {id: thread_engagement, name: "Długość gwintu zewnętrznego", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Długość przewężenia z gwintem zewnętrznym (3 zwoje)."}
  - {id: window_size, name: "Okno (romb) — przekątna", value: 12.0, unit: mm, tolerance: 0.1,
     description: "Romb o bokach 45°: szerokość = wysokość = przekątna."}
  - {id: windows_per_row, name: "Okien w rzędzie", value: 8, unit: "-", tolerance: 0,
     description: "Liczba okien na obwodzie w jednym rzędzie; rzędy przesunięte o pół podziałki."}
  - {id: window_row_pitch, name: "Podziałka rzędów okien", value: 11.0, unit: mm, tolerance: 0.1,
     description: "Odległość pionowa między kolejnymi (przesuniętymi) rzędami."}
  - {id: window_margin, name: "Margines bez okien", value: 5.0, unit: mm, tolerance: 0.1,
     description: "Pas pełnej ścianki przy strefach gwintu."}
  - {id: reservoir_length, name: "Długość zbiornika", value: 200.0, unit: mm, tolerance: 0.2,
     description: "Wysokość wydruku zbiornika (z przewężeniem)."}
  - {id: drip_hole_diameter, name: "Średnica otworka kroplującego", value: 1.2, unit: mm, tolerance: 0.1,
     description: "Otworki w lejkowym dnie zbiornika."}
  - {id: drip_hole_count, name: "Liczba otworków kroplujących", value: 3, unit: "-", tolerance: 0,
     description: "Jeden w osi, reszta na okręgu r = 5 mm."}
  - {id: vent_hole_diameter, name: "Otwór napowietrzający pokrywki", value: 1.5, unit: mm, tolerance: 0.1,
     description: "Wpuszcza powietrze, żeby woda mogła kapać."}
  - {id: lid_thickness, name: "Grubość pokrywki", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Płaski dysk pokrywki (drukowany na stole)."}
  - {id: pot_bottom_diameter, name: "Średnica doniczki (dół)", value: 170.0, unit: mm, tolerance: 0.3,
     description: "Doniczka lekko stożkowa."}
  - {id: pot_wall, name: "Ścianka doniczki", value: 2.5, unit: mm, tolerance: 0.1,
     description: "Grubość ścianki doniczki."}
  - {id: pot_floor, name: "Dno doniczki", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Grubość dna doniczki."}
  - {id: drain_hole_diameter, name: "Średnica otworów odpływowych", value: 8.0, unit: mm, tolerance: 0.1,
     description: "Otwory w dnie doniczki (+ jeden w osi gniazda)."}
  - {id: drain_hole_count, name: "Liczba otworów odpływowych", value: 8, unit: "-", tolerance: 0,
     description: "Na okręgu drain_hole_radius."}
  - {id: drain_hole_radius, name: "Promień okręgu otworów odpływowych", value: 60.0, unit: mm, tolerance: 0.1,
     description: "Położenie otworów odpływowych."}
  - {id: socket_wall, name: "Ścianka gniazda", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Ścianka gniazda w dnie doniczki, na zewnątrz dna rowka gwintu."}
  - {id: saucer_outer_diameter, name: "Średnica podstawki", value: 215.0, unit: mm, tolerance: 0.3,
     description: "Podstawka pod doniczkę."}
  - {id: saucer_rim_height, name: "Wysokość rantu podstawki", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Wysokość podstawki."}
  - {id: saucer_wall, name: "Ścianka i dno podstawki", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Grubość ścianki i dna podstawki."}
  - {id: saucer_rib_height, name: "Wysokość żeberek podstawki", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Żeberka unoszą doniczkę — odpływ i przewiew pod dnem."}
  - {id: saucer_rib_count, name: "Liczba żeberek", value: 3, unit: "-", tolerance: 0,
     description: "Promieniowe żeberka podstawki."}
  - {id: segment_count, name: "Segmentów w zestawie", value: 4, unit: "-", tolerance: 0,
     description: "Liczba segmentów w złożeniu (rendery, wysokość); system dowolnie rozszerzalny."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis (od pionu)", value: 45.0, unit: deg, tolerance: 0.5,
     description: "Druk FDM bez podpór (REQ-010)."}
```

## Geometria

* **Złącze (REQ-009)** — jeden gwint w całym systemie: jednozwojny,
  prawoskrętny, skok `thread_pitch`, ząb trapezowy o wysokości
  `thread_depth`, wierzchołek `thread_apex_width`, flanki
  `thread_flank_angle_deg` od poziomu. Gwint zewnętrzny na przewężeniu o
  długości `thread_engagement` u dołu segmentu, zbiornika i pokrywki;
  wewnętrzny u góry segmentu, zbiornika i w gnieździe doniczki = ten sam
  profil przesunięty promieniowo o `thread_clearance`. Dno rowka gwintu
  wewnętrznego = średnica wewnętrzna tyczki, więc otwór gwintowany nie
  zwęża przelotu mchu.
* **Przewężenie** — ścianka `pole_wall`, przejście do pełnej średnicy
  fazą 45° (od zewnątrz i od wewnątrz); u góry wejście gwintu z fazą
  1 mm × 45°; strefa gwintu wewnętrznego ma 1 mm zapasu osiowego poniżej
  końca przewężenia.
* **Segment** — rura Ø`pole_outer_diameter`, ścianka `pole_wall`,
  wysokość `segment_length`. Okna: romby (boki 45°) o przekątnej
  `window_size`, `windows_per_row` na obwodzie, rzędy co
  `window_row_pitch` przesunięte o pół podziałki; pas `window_margin`
  bez okien przy strefach gwintu.
* **Zbiornik** — jak segment (długość `reservoir_length`) bez okien; dno
  = lejek 45° wierzchołkiem w dół, ścianka `pole_wall`·√2 w pionie;
  `drip_hole_count` otworków Ø`drip_hole_diameter` (jeden w osi, reszta
  na okręgu r = 5 mm).
* **Pokrywka** — przewężenie z gwintem zewnętrznym + dysk
  Ø`pole_outer_diameter` grubości `lid_thickness`; otwór Ø`vent_hole_diameter`.
* **Doniczka** — stożek Ø`pot_bottom_diameter` → Ø`pot_top_diameter`,
  wysokość `pot_height`, ścianka `pot_wall`, dno `pot_floor`. W osi dna
  gniazdo: tuleja ze ścianką `socket_wall` na zewnątrz dna rowka gwintu,
  wysokość = strefa gwintu + faza wejścia. Odpływ: `drain_hole_count`
  otworów Ø`drain_hole_diameter` na okręgu `drain_hole_radius` + jeden w
  osi gniazda.
* **Podstawka** — Ø`saucer_outer_diameter`, rant `saucer_rim_height`,
  ścianka i dno `saucer_wall`, `saucer_rib_count` promieniowych żeberek
  wysokości `saucer_rib_height`, na których stoi doniczka.

## Reguły

1. Każda część mieści się w `max_part_size` w każdym kierunku (REQ-004).
2. Druk bez podpór (REQ-010): nawisy ≤ `max_overhang_angle_deg` od pionu,
   brak poziomych sufitów — także w gwincie (flanki 40° od pionu).
3. Złożenie nie ma kolizji; najmniejsza szczelina gwintu =
   `thread_clearance` × sin(`thread_flank_angle_deg`).
4. Zbiornik bez okien; otworki kroplujące przelotowe.
5. Wariant niewykonalny jest odrzucany (`SpecificationError` z
   `derive_dimensions()`), nigdy dopasowywany.
6. `thread_clearance` jest zablokowany na skalę: modelu nie wolno
   skalować w slicerze (skill `print-scale-guard`).

## Oczekiwane wyniki

Raport `output/moss-pole-planter/reports/validation-report.json`, checki
zmierzone na bryłach: `pole_outer_diameter`, `segment_length`,
`pot_top_diameter`, `pot_height`, `parts_fit_with_margin`,
`drip_holes_open`, `reservoir_water_volume`, `pot_drain_holes_open`,
`pot_socket_thread_fits`, `saucer_catches_pot`, `assembly_no_interference`,
`thread_fit_clearance`, `all_parts_printable_without_supports`,
`parts_single_valid_solid`. Eksport: STEP + STL każdej części w orientacji
druku i STEP złożenia.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py moss-pole-planter` = OK.
* Pipeline `all` kończy się `status: passed`.
