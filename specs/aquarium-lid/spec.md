# Specyfikacja modelu CAD: Pokrywa akwariowa do wazonu — modułowa, oprawa GU10

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Pokrywa akwariowa do wazonu — modułowa, oprawa GU10 |
| Identyfikator modelu  | `vase-aquarium-lid-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Profesjonalne zamknięcie wazonu jak w akwarium** (REQ-001) dla tego samego
wazonu co `vase-lid-001` (Ø161 / ścianka 4 mm, REQ-002), w **systemie
modułowym na bagnet** (REQ-003):

* **baza** zostaje na wazonie — pierścień na krawędzi szkła, kołnierz ze
  sprężystymi żeberkami, od spodu wklejona plexi 4 mm (bariera wilgoci pod
  oświetleniem), 3 występy bagnetu na zewnętrznej ściance, wycięcie na rurkę
  powietrza/filtra (REQ-004);
* **klosz z oprawką GU10** zakładany i blokowany obrotem (30°): słupki pod
  kupną ceramiczną oprawkę, otwór dławika kabla w dachu, dwa rzędy szczelin
  wentylacyjnych (ciąg kominowy), przepust rurki w ściance, fartuch
  zachodzący na szkło z zewnątrz (REQ-003, REQ-004).

Tylko **żarówka LED** (≤ ok. 7 W), oprawka ceramiczna; druk obu części
**do góry nogami, bez podpór**, z PETG/ASA (REQ-005). Kolejne moduły
(np. ślepa nakładka) to nowe wersje specyfikacji.

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py aquarium-lid --write`):

```yaml
project:
  name: "Pokrywa akwariowa do wazonu — modułowa, oprawa GU10"
  model_id: "vase-aquarium-lid-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  # --- vase and plexi (user; the same vase as vase-lid-001) --------------------
  - {id: vase_outer_diameter, name: "Średnica zewnętrzna szkła", value: 161.0, unit: mm, tolerance: 0.2,
     description: "Zewnętrzna średnica krawędzi wazonu (REQ-002) = średnica bazy."}
  - {id: vase_wall_thickness, name: "Grubość ścianki szkła", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość szkła przy krawędzi (REQ-002)."}
  - {id: plexi_thickness, name: "Grubość plexi", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Krążek plexi wklejany od spodu w bazę — bariera wilgoci pod oprawą (REQ-004)."}
  # --- base (ring on the rim, collar with spring ribs; proposed) ----------------
  - {id: flange_width, name: "Szerokość pierścienia bazy", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Od krawędzi zewnętrznej do otworu świetlnego (jak vase-lid-001)."}
  - {id: base_thickness, name: "Grubość bazy", value: 6.0, unit: mm, tolerance: 0.05,
     description: "Grubość pierścienia bazy nad krawędzią szkła (mieści występy bagnetu)."}
  - {id: collar_depth, name: "Głębokość kołnierza", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Na ile kołnierz bazy wchodzi w szkło (jak vase-lid-001)."}
  - {id: collar_clearance, name: "Luz kołnierza do szkła (na stronę)", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Luz promieniowy gładkiego kołnierza; kontakt tylko przez żeberka."}
  - {id: collar_wall, name: "Grubość kołnierza", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Ścianka kołnierza poza żeberkami."}
  - {id: rib_count, name: "Liczba żeberek", value: 8, unit: "-", tolerance: 0,
     description: "Sprężyste języczki w kołnierzu."}
  - {id: rib_width, name: "Szerokość żeberka", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Szerokość języczka po obwodzie."}
  - {id: rib_thickness, name: "Grubość żeberka", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Grubość języczka w kierunku ugięcia."}
  - {id: rib_slot_width, name: "Szczelina żeberka", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Szczeliny po obu stronach języczka, otwarte na końcu kołnierza."}
  - {id: rib_interference, name: "Docisk żeberka", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Na ile garb wchodzi w nominalną ściankę szkła."}
  - {id: vase_radial_tolerance, name: "Odchyłka promienia szkła", value: 0.4, unit: mm, tolerance: 0.0,
     description: "± promieniowo; żeberka trzymają w całym zakresie."}
  - {id: rib_contact_flat, name: "Płaski odcinek garbu", value: 0.6, unit: mm, tolerance: 0.05,
     description: "Pionowa powierzchnia styku garbu ze szkłem."}
  - {id: plexi_glue_overlap, name: "Zakładka plexi na klej", value: 3.0, unit: mm, tolerance: 0.0,
     description: "Minimalna zakładka plexi na pierścieniu pod klej/silikon."}
  - {id: plexi_edge_clearance, name: "Luz plexi w gnieździe (na stronę)", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz między największym krążkiem plexi a kołnierzem."}
  - {id: top_edge_chamfer, name: "Faza krawędzi", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Faza 45° krawędzi bazy przy stole (wierzch bazy) i krawędzi otworu."}
  - {id: collar_tip_chamfer, name: "Faza końca kołnierza", value: 0.6, unit: mm, tolerance: 0.05,
     description: "Naprowadzenie kołnierza do szkła."}
  # --- bayonet (base lugs ↔ hood L-slots; proposed) -----------------------------
  - {id: lug_count, name: "Liczba występów bagnetu", value: 3, unit: "-", tolerance: 0,
     description: "Występy na zewnętrznej ściance bazy, co 120°."}
  - {id: lug_arc_deg, name: "Długość występu", value: 20.0, unit: deg, tolerance: 0.0,
     description: "Kąt obwodowy występu."}
  - {id: lug_radial, name: "Wysokość występu", value: 1.5, unit: mm, tolerance: 0.05,
     description: "Na ile występ wystaje z bazy (zaczep w rowku osłony)."}
  - {id: lug_flat, name: "Płaski odcinek występu", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Pionowa część profilu występu między skosami 45° (druk bez podpór)."}
  - {id: lug_bottom_z, name: "Wysokość występu nad szkłem", value: 0.8, unit: mm, tolerance: 0.05,
     description: "Dolna krawędź występu nad krawędzią szkła."}
  - {id: bayonet_turn_deg, name: "Obrót bagnetu", value: 30.0, unit: deg, tolerance: 0.0,
     description: "Kąt obrotu osłony od wejścia do zablokowania."}
  - {id: bayonet_clearance, name: "Luz bagnetu", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Luz występu w rowku (promieniowo, osiowo) i obwodowo w wejściu."}
  # --- hood with the GU10 holder (proposed) --------------------------------------
  - {id: hood_wall, name: "Ścianka osłony", value: 3.0, unit: mm, tolerance: 0.05,
     description: "Grubość ścianki bocznej klosza."}
  - {id: hood_top, name: "Grubość dachu osłony", value: 2.4, unit: mm, tolerance: 0.05,
     description: "Grubość górnej ścianki klosza."}
  - {id: skirt_clearance, name: "Luz fartucha do bazy (na stronę)", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Luz promieniowy między fartuchem osłony a bazą."}
  - {id: skirt_drop, name: "Fartuch poniżej krawędzi szkła", value: 6.0, unit: mm, tolerance: 0.1,
     description: "Na ile fartuch osłony zachodzi na szkło z zewnątrz."}
  - {id: seat_width, name: "Półka oparcia osłony", value: 2.8, unit: mm, tolerance: 0.05,
     description: "Pierścień wewnątrz osłony leżący na wierzchu bazy (skos 45° od góry)."}
  - {id: hood_top_chamfer, name: "Faza krawędzi dachu", value: 1.5, unit: mm, tolerance: 0.05,
     description: "Faza 45° zewnętrznej krawędzi dachu (na stole przy druku)."}
  - {id: bulb_diameter, name: "Średnica żarówki GU10", value: 50.2, unit: mm, tolerance: 0.0,
     description: "Obrys żarówki LED GU10 (IEC-size, maks.) — część kupna."}
  - {id: bulb_length, name: "Długość żarówki GU10", value: 57.0, unit: mm, tolerance: 0.0,
     description: "Długość całkowita żarówki z trzonkiem (maks.) — część kupna."}
  - {id: holder_diameter, name: "Średnica oprawki GU10", value: 28.0, unit: mm, tolerance: 0.0,
     description: "Korpus ceramicznej oprawki (do potwierdzenia po zakupie)."}
  - {id: holder_height, name: "Wysokość oprawki GU10", value: 20.0, unit: mm, tolerance: 0.0,
     description: "Wysokość korpusu oprawki (do potwierdzenia po zakupie)."}
  - {id: holder_hole_spacing, name: "Rozstaw otworów oprawki", value: 18.0, unit: mm, tolerance: 0.1,
     description: "Rozstaw osi otworów montażowych oprawki (do potwierdzenia po zakupie)."}
  - {id: holder_screw_hole, name: "Otwór pod wkręt oprawki", value: 2.5, unit: mm, tolerance: 0.05,
     description: "Otwór w słupku pod wkręt samogwintujący M3 (do potwierdzenia)."}
  - {id: holder_boss_diameter, name: "Średnica słupka", value: 7.0, unit: mm, tolerance: 0.05,
     description: "Słupki mocujące oprawkę pod dachem."}
  - {id: holder_boss_height, name: "Wysokość słupka", value: 6.0, unit: mm, tolerance: 0.05,
     description: "Odstęp oprawki od dachu (miejsce na przewody)."}
  - {id: bulb_gap, name: "Odstęp żarówki od bazy", value: 6.0, unit: mm, tolerance: 0.1,
     description: "Czoło żarówki nad wierzchem bazy (nad plexi)."}
  - {id: bulb_min_clearance, name: "Min. odstęp żarówki od tworzywa", value: 10.0, unit: mm, tolerance: 0.0,
     description: "Najmniejszy odstęp korpusu żarówki od ścian osłony i bazy (ciepło)."}
  - {id: cable_gland_hole, name: "Otwór dławika kabla", value: 12.5, unit: mm, tolerance: 0.1,
     description: "Otwór w dachu pod dławik M12 kabla lampy (do potwierdzenia)."}
  - {id: cable_gland_radius, name: "Położenie dławika", value: 40.0, unit: mm, tolerance: 0.1,
     description: "Odległość osi dławika od osi klosza."}
  - {id: vent_count, name: "Liczba szczelin wentylacyjnych", value: 24, unit: "-", tolerance: 0,
     description: "Szczeliny w każdym z dwóch rzędów (dolny i górny — ciąg kominowy)."}
  - {id: vent_width, name: "Szerokość szczeliny", value: 2.5, unit: mm, tolerance: 0.05,
     description: "Szerokość szczeliny wentylacyjnej (końce ostre 45°)."}
  - {id: vent_length, name: "Długość szczeliny", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Długość szczeliny wentylacyjnej (pionowo)."}
  # --- air tube (user: przepust rurki; proposed values) --------------------------
  - {id: tube_diameter, name: "Średnica rurki powietrza", value: 6.0, unit: mm, tolerance: 0.0,
     description: "Zewnętrzna średnica wężyka powietrza/filtra (do potwierdzenia)."}
  - {id: tube_clearance, name: "Luz rurki (na stronę)", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz rurki w otworach bazy i osłony."}
  - {id: tube_radius, name: "Położenie otworu rurki w bazie", value: 68.5, unit: mm, tolerance: 0.1,
     description: "Odległość osi otworu rurki od osi — otwór łączy się z otworem świetlnym (wycięcie); w plexi wyciąć półkole."}
  - {id: tube_angle_deg, name: "Kąt przepustu rurki", value: 67.5, unit: deg, tolerance: 0.0,
     description: "Położenie przepustu (między żeberkami i występami bagnetu)."}
  # --- limits ---------------------------------------------------------------------
  - {id: max_rib_strain, name: "Dopuszczalne odkształcenie żeberka", value: 0.02, unit: "-", tolerance: 0.0,
     description: "ε = 1,5·t·δ/a² przy najmniejszym szkle."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis", value: 45.0, unit: deg, tolerance: 0.0,
     description: "Największy nawis od pionu w orientacji druku (obie części do góry nogami)."}
  - {id: max_part_size, name: "Maks. rozmiar części", value: 220.0, unit: mm, tolerance: 0.0,
     description: "Największy wymiar części na stole."}
```

## Geometria

Układ użytkowy: Z = 0 na krawędzi szkła, klosz w położeniu zablokowanym.

* **Baza**: pierścień Z 0 … `base_thickness` (6), Ø161, otwór świetlny
  Ø131 (161 − 2 × `flange_width`); kołnierz Z −10 … 0, r 73,5 … 75,5;
  8 języczków z garbem do r 77,0 (jak `vase-lid-001`); plexi od spodu
  Ø137–146 (zalecane 145, w plexi wyciąć półkole Ø7 przy rurce).
  Występy bagnetu: 3 × 20° co 120°, wysokość 1,5 mm, profil 45°/płaski
  0,5/45°, Z 0,8 … 4,3. Wycięcie rurki: Ø7 na r 68,5 przy 67,5°
  (łączy się z otworem świetlnym).
* **Klosz**: fartuch r 80,8 … 83,8 (Ø167,6), od Z −6 (zachodzi na szkło)
  do dachu Z 97,4 (wnętrze do Z 95), faza dachu 1,5; półka oparcia 45°
  r 78 … 80,8 na wierzchu bazy (Z 6). Rowki L bagnetu: wejście od dołu
  fartucha przy kącie występ + 30°, przebieg 45°/45° (występ powiększony
  o `bayonet_clearance`), luz osiowy c·√2 = 0,42 mm.
* **Oprawa**: słupki Ø7 × 6 (otwór Ø2,5 pod wkręt M3) w rozstawie 18 mm
  pod dachem; obrys oprawki Ø28 × 20, żarówki Ø50,2 × 57 (czoło 6 mm nad
  bazą, 12 mm nad plexi); dławik Ø12,5 w dachu na r 40.
* **Wentylacja**: 2 × 24 szczeliny 2,5 × 10 mm z końcami 45°, rzędy na
  Z 23,6 i 87,8. **Rurka**: otwór łezkowy Ø7 w ściance przy 67,5°,
  oś Z 12,8.

## Reguły

`derive_dimensions()` odrzuca (`SpecificationError`), nigdy nie dopasowuje:

1. „Flange too narrow”, 2. „Collar too shallow for the plexi”,
   3. „No room for the plexi”, 4. „Ribs do not fit”, 5. „Ribs lose grip”,
   6. „Rib strain” > `max_rib_strain`, 7. „Rib bump does not fit” — jak
   `vase-lid-001`.
8. „Bayonet lug does not fit in the base” — występ musi leżeć w Z 0 …
   `base_thickness` − 0,5.
9. „Bayonet slots overlap” — `lug_count` × (łuk + obrót + zapas) ≤ 360°.
10. „Hood wall too thin for the bayonet groove” — ≥ 1,2 mm za rowkiem.
11. „Bulb too close to plastic” — ≥ `bulb_min_clearance` do ścianki i plexi.
12. „GU10 holder wider than the bulb envelope”, „Holder bosses do not fit”,
    „Cable gland hole does not fit”.
13. „Tube hole does not fit in the base”, „Vents do not fit”,
    „Hood larger than max_part_size”.

## Oczekiwane wyniki

* `output/aquarium-lid/stl/{base,hood}.stl`, `step/{base,hood}.step`
  (orientacja druku, do góry nogami), `step/assembly.step` (złożenie).
* Podglądy: `on-vase`, `exploded`, `section` (z obrysem żarówki i oprawki),
  `hood-inside`, `base`.
* Raport `output/aquarium-lid/reports/validation-report.json`, `status: passed`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py aquarium-lid` = OK.
* Pipeline `all` kończy się `status: passed`.
