# Specyfikacja modelu CAD: Pokrywka do szklanego wazonu z plexi

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Pokrywka do szklanego wazonu z plexi |
| Identyfikator modelu  | `vase-lid-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Pokrywka do szklanego wazonu** (REQ-001): płaski pierścień leżący na
krawędzi szkła z **kołnierzem wchodzącym do wnętrza** wazonu; środek jest
pusty — od spodu, w gnieździe kołnierza, wkleja się (klej/silikon)
**docięty krążek przezroczystej plexi 4 mm** (REQ-004). Kołnierz ma luz do
szkła, a **sprężyste żeberka** (języczki z garbem) centrują pokrywkę i
dociskają ją do szkła, wybaczając owalność szkła (REQ-003). Jedna część,
drukowana **wierzchem do stołu, bez podpór** (REQ-004).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py vase-lid --write`):

```yaml
project:
  name: "Pokrywka do szklanego wazonu z plexi"
  model_id: "vase-lid-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  # --- from the user (REQ-002..REQ-004) ---------------------------------------
  - {id: vase_outer_diameter, name: "Średnica zewnętrzna szkła", value: 161.0, unit: mm, tolerance: 0.2,
     description: "Zewnętrzna średnica górnej krawędzi wazonu (obrys na papierze w kratkę, potwierdzone); = średnica pokrywki."}
  - {id: vase_wall_thickness, name: "Grubość ścianki szkła", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość szkła przy krawędzi (użytkownik); otwór wazonu = vase_outer_diameter − 2 × ścianka."}
  - {id: flange_width, name: "Szerokość pierścienia", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Szerokość widocznego pierścienia od krawędzi zewnętrznej do otworu na plexi (szkic: 1,5 cm)."}
  - {id: collar_depth, name: "Głębokość kołnierza", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Na ile kołnierz wchodzi do wnętrza wazonu, licząc od krawędzi szkła (szkic: 1 cm)."}
  - {id: plexi_thickness, name: "Grubość plexi", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość krążka plexi (część kupna), wklejanego od spodu w gniazdo kołnierza."}
  # --- proposed (do potwierdzenia) ---------------------------------------------
  - {id: plate_thickness, name: "Grubość pierścienia", value: 2.4, unit: mm, tolerance: 0.05,
     description: "Grubość płaskiego pierścienia (wierzch); plexi leży pod nim, cofnięta o tę wartość."}
  - {id: collar_clearance, name: "Luz kołnierza do szkła (na stronę)", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Luz promieniowy między gładkim kołnierzem a wnętrzem szkła; kontakt tylko przez żeberka."}
  - {id: collar_wall, name: "Grubość kołnierza", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Grubość ścianki kołnierza poza żeberkami."}
  - {id: top_edge_chamfer, name: "Faza krawędzi wierzchu", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Faza 45° zewnętrznej krawędzi i krawędzi otworu na wierzchu (na stole przy druku)."}
  - {id: collar_tip_chamfer, name: "Faza końca kołnierza", value: 0.6, unit: mm, tolerance: 0.05,
     description: "Faza 45° zewnętrznej krawędzi końca kołnierza (naprowadzenie do szkła)."}
  - {id: rib_count, name: "Liczba żeberek", value: 8, unit: "-", tolerance: 0,
     description: "Liczba sprężystych języczków w kołnierzu, równo rozłożonych."}
  - {id: rib_width, name: "Szerokość żeberka", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Szerokość języczka po obwodzie (między szczelinami)."}
  - {id: rib_thickness, name: "Grubość żeberka", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Grubość języczka w kierunku ugięcia (promieniowo) — 2 obrysy dyszy 0,4."}
  - {id: rib_slot_width, name: "Szerokość szczeliny żeberka", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Szczeliny po obu stronach języczka, otwarte na końcu kołnierza."}
  - {id: rib_interference, name: "Docisk żeberka", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Na ile garb języczka wchodzi w nominalną ściankę szkła (promieniowo)."}
  - {id: vase_radial_tolerance, name: "Odchyłka promienia szkła", value: 0.4, unit: mm, tolerance: 0.0,
     description: "Owalność/odchyłka wnętrza szkła (± promieniowo, Ø ±0,8): żeberka trzymają w całym zakresie."}
  - {id: rib_contact_flat, name: "Płaski odcinek garbu", value: 0.6, unit: mm, tolerance: 0.05,
     description: "Pionowa powierzchnia styku garbu ze szkłem (między skosami 45°)."}
  - {id: plexi_glue_overlap, name: "Zakładka plexi na klej", value: 3.0, unit: mm, tolerance: 0.0,
     description: "Minimalna zakładka krawędzi plexi na pierścieniu pod klej/silikon (REQ-004)."}
  - {id: plexi_edge_clearance, name: "Luz plexi w gnieździe (na stronę)", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz między krawędzią największego krążka plexi a kołnierzem."}
  - {id: max_rib_strain, name: "Dopuszczalne odkształcenie żeberka", value: 0.02, unit: "-", tolerance: 0.0,
     description: "ε = 1,5·t·δ/a² przy najmniejszym szkle (PLA/PETG)."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis", value: 45.0, unit: deg, tolerance: 0.0,
     description: "Największy nawis od pionu w orientacji druku (wierzch na stole)."}
  - {id: max_part_size, name: "Maks. rozmiar części", value: 220.0, unit: mm, tolerance: 0.0,
     description: "Największy wymiar części na stole drukarki."}
```

## Geometria

Układ druku (= wierzch pokrywki na stole, Z = 0; w użyciu odwrotnie):

* **Pierścień** Z 0 … `plate_thickness`: obrys Ø`vase_outer_diameter`
  (161), otwór Ø = 161 − 2 × `flange_width` = **131** (REQ-001, REQ-003);
  faza `top_edge_chamfer` 45° na krawędzi zewnętrznej i otworu (na stole).
  Spód pierścienia od kołnierza do krawędzi zewnętrznej leży na krawędzi
  szkła (REQ-002).
* **Kołnierz** Z `plate_thickness` … `plate_thickness + collar_depth`
  (2,4 … 12,4): promień zewnętrzny = promień wnętrza szkła (76,5) −
  `collar_clearance` = **75,5**, grubość `collar_wall` → promień wewnętrzny
  **73,5**; faza `collar_tip_chamfer` na zewnętrznej krawędzi końca.
* **Gniazdo plexi** = wnętrze kołnierza nad pierścieniem: krążek o Ø od
  2 × (65,5 + `plexi_glue_overlap`) = **137** do 2 × (73,5 −
  `plexi_edge_clearance`) = **146** mm (zalecany **145**) leży na
  pierścieniu, wklejony; głębokość gniazda = `collar_depth` ≥
  `plexi_thickness`.
* **Żeberka** (`rib_count` = 8, równo co 45°): języczek szerokości
  `rib_width` między dwiema szczelinami `rib_slot_width` (otwartymi na
  końcu kołnierza), grubość `rib_thickness` (zewnętrzna powierzchnia =
  powierzchnia kołnierza), zamocowany w pierścieniu. Na końcu garb do
  promienia 76,5 + `rib_interference` = **77,0**: naprowadzenie 45° od
  końca, płaski odcinek `rib_contact_flat`, skos 45° w stronę pierścienia
  (nawis 45° w druku).

## Reguły

`derive_dimensions()` odrzuca (`SpecificationError`), nigdy nie dopasowuje:

1. Pierścień musi sięgać za kołnierz: `flange_width` > ścianka + luz +
   `collar_wall` („Flange too narrow”).
2. `collar_depth` ≥ `plexi_thickness` („Collar too shallow for the plexi”).
3. Zakres plexi niepusty: Ø max ≥ Ø min („No room for the plexi”).
4. `rib_thickness` < `collar_wall` i żeberka + szczeliny mieszczą się na
   obwodzie („Ribs do not fit”).
5. Żeberko trzyma także przy największym szkle: `rib_interference` >
   `vase_radial_tolerance` („Ribs lose grip”).
6. Odkształcenie przy najmniejszym szkle ε = 1,5·t·δ/a² ≤ `max_rib_strain`,
   δ = `rib_interference` + `vase_radial_tolerance`, a = odległość środka
   styku od pierścienia („Rib strain”).
7. Garb mieści się na języczku: naprowadzenie + styk + skos ≤
   `collar_depth` − 1 mm („Rib bump does not fit”).

## Oczekiwane wyniki

* `output/vase-lid/stl/vase-lid.stl`, `step/vase-lid.step` — jedna bryła,
  orientacja druku.
* Podglądy: `top` (w użyciu, z plexi), `bottom` (kołnierz i żeberka),
  `section` (przekrój na szkle), `print` (na stole).
* Raport `output/vase-lid/reports/validation-report.json`, `status: passed`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py vase-lid` = OK.
* Pipeline `all` kończy się `status: passed`.
