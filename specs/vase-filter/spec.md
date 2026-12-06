# Specyfikacja modelu CAD: Mini filtr powietrzny do wazonu — kolumna przyścienna

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Mini filtr powietrzny do wazonu — kolumna przyścienna |
| Identyfikator modelu  | `vase-shrimp-filter-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Mini filtr powietrzny do wazonu** (REQ-001) dla akwarium z roślinami i
krewetkami (REQ-004), wg koncepcji B (REQ-005): smukła **kolumna
przyścienna** o profilu soczewki. Plecy kolumny to łuk współśrodkowy ze
szkłem Ø153, a czoło jest wypukłe (REQ-002). Kolumna zajmuje ok. 7 %
przekroju wazonu (REQ-006).

Działanie (airlift):
1. Wężyk z pompki wchodzi przez otwór w daszku i biegnie wewnątrz rury
   wznośnej aż do dna stopy.
2. Bąbelki unoszą wodę rurą do okna wylotu w czole głowicy, przy lustrze
   wody; górna część okna odpowietrza rurę.
3. Woda wpływa do kolumny pionowymi szczelinami czoła modułów, przechodzi
   przez **wkład gąbki** (kupny, docięty do wnętrza) w dół i dopiero przy
   dnie stopy wchodzi do rury przez wloty. Gąbka jest barierą dla młodych
   krewetek i podłożem bakterii.

Stopa ma pełne ścianki (strefa podłoża). Kolumna jest **modułowa**: stopa +
`module_count` modułów + głowica, łączone samocentrującym gniazdem 45°.
Wysokość dobiera się liczbą modułów; każda część mieści się na stole, a do
czyszczenia gąbki wystarczy zdjąć głowicę. Wszystkie części z PETG, bez
podpór (REQ-003).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py vase-filter --write`):

```yaml
project:
  name: "Mini filtr powietrzny do wazonu — kolumna przyścienna"
  model_id: "vase-shrimp-filter-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  # --- vase (user; the same vase as vase-lid-001) ----------------------------------
  - {id: vase_outer_diameter, name: "Średnica zewnętrzna szkła", value: 161.0, unit: mm, tolerance: 0.2,
     description: "Zewnętrzna średnica wazonu (REQ-002, jak vase-lid-001)."}
  - {id: vase_wall_thickness, name: "Grubość ścianki szkła", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość szkła (REQ-002) — wnętrze Ø153."}
  - {id: vase_radial_tolerance, name: "Odchyłka promienia szkła", value: 0.4, unit: mm, tolerance: 0.0,
     description: "± promieniowo (jak vase-lid-001); kolumna nie dotyka szkła także w najmniejszym."}
  - {id: lid_collar_depth, name: "Kołnierz pokrywy w wazonie", value: 10.0, unit: mm, tolerance: 0.0,
     description: "Na ile kołnierz pokrywy (vase-lid / aquarium-lid) wchodzi w wazon — szczyt filtra pod nim."}
  # --- vase use (proposed, do potwierdzenia) ----------------------------------------
  - {id: vase_height, name: "Wysokość wnętrza wazonu", value: 300.0, unit: mm, tolerance: 0.0,
     description: "Od dna do krawędzi (szacunek ze zdjęcia — do zmierzenia)."}
  - {id: water_level, name: "Poziom wody", value: 260.0, unit: mm, tolerance: 0.0,
     description: "Projektowy poziom lustra wody od dna = środek wylotu (do potwierdzenia)."}
  - {id: substrate_depth, name: "Grubość podłoża", value: 50.0, unit: mm, tolerance: 0.0,
     description: "Aquasoil/żwir na dnie; stopa filtra ma pełne ścianki w tej strefie (do potwierdzenia)."}
  - {id: top_clearance, name: "Odstęp szczytu od pokrywy", value: 5.0, unit: mm, tolerance: 0.0,
     description: "Minimalny odstęp szczytu filtra od kołnierza pokrywy."}
  # --- airline (purchased; proposed) ------------------------------------------------
  - {id: airline_diameter, name: "Średnica wężyka powietrza", value: 6.0, unit: mm, tolerance: 0.0,
     description: "Zewnętrzna średnica wężyka 4/6 (standard; jak tube_diameter w aquarium-lid) — do potwierdzenia."}
  - {id: airline_clearance, name: "Luz wężyka (na stronę)", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz wężyka w otworze głowicy (szczelina służy też za odpowietrzenie)."}
  # --- column profile (proposed) ----------------------------------------------------
  - {id: back_gap, name: "Odstęp od szkła", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Plecy kolumny = łuk współśrodkowy ze szkłem, odsunięty o tę wartość."}
  - {id: body_width, name: "Szerokość kolumny", value: 60.0, unit: mm, tolerance: 0.1,
     description: "Cięciwa przy szkle (rozstaw narożników przed zaokrągleniem)."}
  - {id: body_depth, name: "Głębokość kolumny", value: 30.0, unit: mm, tolerance: 0.1,
     description: "Od pleców do czoła (front = łuk wypukły — profil soczewki)."}
  - {id: corner_radius, name: "Promień narożników", value: 4.0, unit: mm, tolerance: 0.05,
     description: "Zaokrąglenie narożników soczewki przy szkle."}
  - {id: wall_thickness, name: "Grubość ścianki", value: 2.4, unit: mm, tolerance: 0.05,
     description: "Ścianka osłony (6 obrysów 0,4)."}
  - {id: seat_flat, name: "Płaska półka połączenia", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Połączenie modułów: płaska półka od wewnątrz + skos 45° na reszcie ścianki (samocentrujące)."}
  - {id: riser_bore, name: "Średnica rury airliftu", value: 12.0, unit: mm, tolerance: 0.05,
     description: "Wewnętrzna średnica rury wznośnej (wężyk powietrza w środku)."}
  - {id: riser_wall, name: "Ścianka rury", value: 1.5, unit: mm, tolerance: 0.05,
     description: "Rura przyklejona do czoła kolumny (mostek do ścianki)."}
  - {id: riser_joint_gap, name: "Szczelina rury między modułami", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Rura krótsza o tyle u góry modułu — styk przenosi tylko skos osłony."}
  - {id: min_riser_flow_area, name: "Min. przekrój przepływu rury", value: 60.0, unit: mm2, tolerance: 0.0,
     description: "Pole pierścienia rura − wężyk (≈ Ø8,7 mm) — airlift dla 10–25 l/h z zapasem."}
  # --- stack (proposed) -------------------------------------------------------------
  - {id: foot_height, name: "Wysokość stopy", value: 60.0, unit: mm, tolerance: 0.1,
     description: "Stopa z dnem, pełne ścianki (w podłożu), wloty rury przy dnie."}
  - {id: floor_thickness, name: "Grubość dna stopy", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Dno stopy (na szkle)."}
  - {id: module_height, name: "Wysokość modułu", value: 90.0, unit: mm, tolerance: 0.1,
     description: "Moduł filtracyjny ze szczelinami (rozstaw płaszczyzn styku)."}
  - {id: module_count, name: "Liczba modułów", value: 2, unit: "-", tolerance: 0,
     description: "Moduły między stopą a głowicą — dobiera się do poziomu wody."}
  - {id: head_height, name: "Wysokość głowicy", value: 40.0, unit: mm, tolerance: 0.1,
     description: "Głowica z wylotem przy lustrze wody i daszkiem z otworem wężyka."}
  - {id: cap_thickness, name: "Grubość daszka", value: 2.4, unit: mm, tolerance: 0.05,
     description: "Daszek głowicy (na stole przy druku)."}
  - {id: top_chamfer, name: "Faza daszka", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Faza 45° krawędzi daszka."}
  # --- openings (proposed) ----------------------------------------------------------
  - {id: slot_width, name: "Szerokość szczeliny", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Pionowe szczeliny osłony (ostre końce 45°); barierą dla krewetek jest gąbka za nimi."}
  - {id: slot_pitch, name: "Podziałka szczelin", value: 3.6, unit: mm, tolerance: 0.05,
     description: "Rozstaw szczelin mierzony po łuku czoła."}
  - {id: slot_margin, name: "Margines szczelin", value: 6.0, unit: mm, tolerance: 0.1,
     description: "Odstęp szczelin od płaszczyzn styku modułu (pełne pasy góra/dół)."}
  - {id: slot_field_half_angle_deg, name: "Pole szczelin (pół-kąt)", value: 68.0, unit: deg, tolerance: 0.0,
     description: "Szczeliny na łuku czoła ± ten kąt od osi (z dala od narożników)."}
  - {id: intake_count, name: "Liczba wlotów rury", value: 3, unit: "-", tolerance: 0,
     description: "Okna w rurze przy dnie stopy (tył i boki rury)."}
  - {id: intake_width, name: "Szerokość wlotu", value: 4.0, unit: mm, tolerance: 0.05,
     description: "Okno wlotu w rurze (ostry daszek 45°)."}
  - {id: intake_height, name: "Wysokość wlotu", value: 12.0, unit: mm, tolerance: 0.1,
     description: "Wysokość okna wlotu nad dnem stopy."}
  - {id: outlet_width, name: "Szerokość wylotu", value: 8.0, unit: mm, tolerance: 0.05,
     description: "Okno wylotu w czole głowicy (rura → zbiornik)."}
  - {id: outlet_height, name: "Wysokość wylotu", value: 24.0, unit: mm, tolerance: 0.1,
     description: "Okno wylotu (ostre końce 45°); lustro wody w jego pionowej części, górna część odpowietrza."}
  # --- limits -----------------------------------------------------------------------
  - {id: max_footprint_share, name: "Maks. udział w przekroju", value: 0.08, unit: "-", tolerance: 0.0,
     description: "Profil kolumny / przekrój wnętrza wazonu (REQ-006)."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis", value: 45.0, unit: deg, tolerance: 0.0,
     description: "W orientacji druku: stopa i moduły pionowo, głowica daszkiem do stołu."}
  - {id: max_part_size, name: "Maks. rozmiar części", value: 220.0, unit: mm, tolerance: 0.0,
     description: "Największy wymiar części na stole."}
  - {id: min_bed_contact, name: "Min. styk ze stołem", value: 150.0, unit: mm2, tolerance: 0.0,
     description: "Najmniejsza powierzchnia pierwszej warstwy części (moduły: półka + rura; zalecany brim)."}
```

## Geometria

Układ (w użyciu): Z = 0 na dnie szkła, początek na osi wazonu, kolumna na +X.

* **Profil** (soczewka):
  * plecy: łuk r = 76,5 − `back_gap` = **75,5**;
  * czoło: łuk r = **30,81** wyznaczony przez `body_width` 60 (cięciwa przy
    szkle) i `body_depth` 30;
  * narożniki zaokrąglone `corner_radius`; ścianka `wall_thickness`.
* **Rura airliftu** (otwór Ø`riser_bore`, ścianka `riser_wall`):
  * oś w x = 55,4, przy wewnętrznej ściance czoła, połączona z nią mostkiem;
  * wężyk Ø`airline_diameter` w środku, przekrój przepływu **84,8 mm²**
    (≈ Ø10,4).
* **Połączenie części**:
  * płaska półka `seat_flat` od wewnątrz i skos 45° na reszcie ścianki;
  * fartuch części górnej siedzi w lejku części dolnej, a rura dolnej
    części kończy się `riser_joint_gap` niżej.
* **Stopa** Z 0 … `foot_height`:
  * dno `floor_thickness`, pełne ścianki;
  * `intake_count` okien w rurze (tył i boki, daszek 45°) do
    `floor + intake_height`.
* **Moduł** (× `module_count`):
  * pionowe szczeliny `slot_width` co `slot_pitch` (po łuku czoła),
    ± `slot_field_half_angle_deg` od osi, z pominięciem mostka rury;
  * ostre końce 45°; pełne pasy `slot_margin` przy płaszczyznach styku.
* **Głowica** (`head_height`):
  * okno wylotu `outlet_width` × `outlet_height` (ostre końce 45°)
    wycentrowane na `water_level`; lustro wody w pionowej części okna
    (252–268 mm);
  * daszek `cap_thickness` z fazą `top_chamfer` i otworem wężyka
    Ø(`airline_diameter` + 2 × `airline_clearance`).
* **Druk**: stopa i moduły pionowo, głowica daszkiem do stołu.
* **Gąbka** (kupna): profil wnętrza minus rura z mostkiem; od dna stopy do
  głowicy.

## Reguły

`derive_dimensions()` odrzuca (`SpecificationError`), nigdy nie dopasowuje:

1. `back_gap` > `vase_radial_tolerance` („Column touches the glass”).
2. 0 < `seat_flat` < `wall_thickness`; `corner_radius` > ścianka.
3. Profil mieści się w szkle; rura mieści się w głębokości („Riser does not fit”).
4. Przekrój przepływu rury ≥ `min_riser_flow_area` („Riser too narrow”).
5. Szczyt ≤ `vase_height` − `lid_collar_depth` − `top_clearance` („Column too tall”).
6. Najniższa szczelina ≥ `substrate_depth` („Slots would be buried”).
7. Wloty mieszczą się w stopie.
8. Okno wylotu (wokół `water_level`) mieści się w głowicy między fartuchem a
   daszkiem („does not fit the head”); `outlet_width` < Ø rury.
9. `slot_pitch` ≥ 2 × `slot_width`; pole szczelin z dala od narożników.
10. 1 ≤ `intake_count` ≤ 3.
11. Udział w przekroju ≤ `max_footprint_share` („Column too bulky”).

## Oczekiwane wyniki

* `output/vase-filter/stl/vase-filter-{foot,module,head}.stl` (+ STEP) w
  orientacji druku; moduł drukować `module_count` razy;
  `step/vase-filter-assembly.step` (w wazonie).
* Podglądy: `in-vase`, `front`, `section-head`, `section-foot`,
  `exploded`, `print`.
* Raport `output/vase-filter/reports/validation-report.json`,
  `status: passed`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py vase-filter` = OK.
* Pipeline `all` kończy się `status: passed`.
