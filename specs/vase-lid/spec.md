# Specyfikacja modelu CAD: Pokrywka do szklanego wazonu z plexi

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Pokrywka do szklanego wazonu z plexi |
| Identyfikator modelu  | `vase-lid-001` |
| Wersja specyfikacji   | `1.0.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Pokrywka do szklanego wazonu** (REQ-001): płaski pierścień leżący na
krawędzi szkła z **kołnierzem wchodzącym do wnętrza** wazonu; środek jest
pusty — od spodu, w gnieździe kołnierza, wkleja się (klej/silikon)
**docięty krążek przezroczystej plexi 4 mm** (REQ-004) na pierścieniu o
szerokości oparcia 11 mm (REQ-006). Kołnierz jest **gładki, bez elementów
zatrzaskowych**: centruje pokrywkę z luzem do szkła (REQ-005). Jedna część,
drukowana **wierzchem do stołu, bez podpór** (REQ-004).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py vase-lid --write`):

```yaml
project:
  name: "Pokrywka do szklanego wazonu z plexi"
  model_id: "vase-lid-001"
  spec_version: "1.0.0"
  units: "mm"

parameters:
  # --- from the user (REQ-002..REQ-004) ---------------------------------------
  - {id: vase_outer_diameter, name: "Średnica zewnętrzna szkła", value: 161.0, unit: mm, tolerance: 0.2,
     description: "Zewnętrzna średnica górnej krawędzi wazonu (obrys na papierze w kratkę, potwierdzone); = średnica pokrywki."}
  - {id: vase_wall_thickness, name: "Grubość ścianki szkła", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość szkła przy krawędzi (użytkownik); otwór wazonu = vase_outer_diameter − 2 × ścianka."}
  - {id: flange_width, name: "Szerokość pierścienia", value: 18.0, unit: mm, tolerance: 0.1,
     description: "Szerokość widocznego pierścienia od krawędzi zewnętrznej do otworu na plexi (szkic 1,5 cm + 3 mm oparcia plexi, REQ-006)."}
  - {id: collar_depth, name: "Głębokość kołnierza", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Na ile kołnierz wchodzi do wnętrza wazonu, licząc od krawędzi szkła (szkic: 1 cm)."}
  - {id: plexi_thickness, name: "Grubość plexi", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość krążka plexi (część kupna), wklejanego od spodu w gniazdo kołnierza."}
  # --- proposed (do potwierdzenia) ---------------------------------------------
  - {id: plate_thickness, name: "Grubość pierścienia", value: 2.4, unit: mm, tolerance: 0.05,
     description: "Grubość płaskiego pierścienia (wierzch); plexi leży pod nim, cofnięta o tę wartość."}
  - {id: collar_clearance, name: "Luz kołnierza do szkła (na stronę)", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Luz promieniowy między gładkim kołnierzem a wnętrzem szkła (REQ-005, bez żeberek); centruje pokrywkę."}
  - {id: collar_wall, name: "Grubość kołnierza", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Grubość ścianki kołnierza."}
  - {id: top_edge_chamfer, name: "Faza krawędzi wierzchu", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Faza 45° zewnętrznej krawędzi i krawędzi otworu na wierzchu (na stole przy druku)."}
  - {id: collar_tip_chamfer, name: "Faza końca kołnierza", value: 0.6, unit: mm, tolerance: 0.05,
     description: "Faza 45° zewnętrznej krawędzi końca kołnierza (naprowadzenie do szkła)."}
  - {id: vase_radial_tolerance, name: "Odchyłka promienia szkła", value: 0.4, unit: mm, tolerance: 0.0,
     description: "Owalność/odchyłka wnętrza szkła (± promieniowo, Ø ±0,8): kołnierz wchodzi także w najmniejsze szkło."}
  - {id: plexi_glue_overlap, name: "Zakładka plexi na klej", value: 3.0, unit: mm, tolerance: 0.0,
     description: "Minimalna zakładka krawędzi plexi na pierścieniu pod klej/silikon (REQ-004)."}
  - {id: plexi_edge_clearance, name: "Luz plexi w gnieździe (na stronę)", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz między krawędzią największego krążka plexi a kołnierzem."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis", value: 45.0, unit: deg, tolerance: 0.0,
     description: "Największy nawis od pionu w orientacji druku (wierzch na stole)."}
  - {id: max_part_size, name: "Maks. rozmiar części", value: 220.0, unit: mm, tolerance: 0.0,
     description: "Największy wymiar części na stole drukarki."}
```

## Geometria

Układ druku (= wierzch pokrywki na stole, Z = 0; w użyciu odwrotnie):

* **Pierścień** Z 0 … `plate_thickness`: obrys Ø`vase_outer_diameter`
  (161), otwór Ø = 161 − 2 × `flange_width` = **125** (REQ-001, REQ-006);
  faza `top_edge_chamfer` 45° na krawędzi zewnętrznej i otworu (na stole).
  Spód pierścienia od kołnierza do krawędzi zewnętrznej leży na krawędzi
  szkła (REQ-002).
* **Kołnierz** Z `plate_thickness` … `plate_thickness + collar_depth`
  (2,4 … 12,4): promień zewnętrzny = promień wnętrza szkła (76,5) −
  `collar_clearance` = **75,5**, grubość `collar_wall` → promień wewnętrzny
  **73,5**; faza `collar_tip_chamfer` na zewnętrznej krawędzi końca.
  Kołnierz gładki, bez szczelin i garbów (REQ-005); luz do szkła
  0,6–1,4 mm w zakresie ± `vase_radial_tolerance`.
* **Gniazdo plexi** = wnętrze kołnierza nad pierścieniem, oparcie
  r 62,5 … 73,5 = **11 mm** (REQ-006): krążek o Ø od
  2 × (62,5 + `plexi_glue_overlap`) = **131** do 2 × (73,5 −
  `plexi_edge_clearance`) = **146** mm (zalecany **145**) leży na
  pierścieniu, wklejony; głębokość gniazda = `collar_depth` ≥
  `plexi_thickness`.

## Reguły

`derive_dimensions()` odrzuca (`SpecificationError`), nigdy nie dopasowuje:

1. Pierścień musi sięgać za kołnierz: `flange_width` > ścianka + luz +
   `collar_wall` („Flange too narrow”).
2. `collar_depth` ≥ `plexi_thickness` („Collar too shallow for the plexi”).
3. Zakres plexi niepusty: Ø max ≥ Ø min („No room for the plexi”).
4. Kołnierz wchodzi także w najmniejsze szkło: `collar_clearance` >
   `vase_radial_tolerance` („Collar does not enter the smallest vase”).

## Oczekiwane wyniki

* `output/vase-lid/stl/vase-lid.stl`, `step/vase-lid.step` — jedna bryła,
  orientacja druku.
* Podglądy: `on-vase` (w użyciu, z plexi), `underside` (gładki kołnierz i gniazdo plexi),
  `section` (przekrój na szkle), `print` (na stole).
* Raport `output/vase-lid/reports/validation-report.json`, `status: passed`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py vase-lid` = OK.
* Pipeline `all` kończy się `status: passed`.
