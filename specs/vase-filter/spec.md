# Specyfikacja modelu CAD: Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku |
| Identyfikator modelu  | `vase-shrimp-filter-001` |
| Wersja specyfikacji   | `1.0.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Mały filtr powietrzny do wazonu** (REQ-001) dla akwarium z roślinami i
krewetkami (REQ-004), **gotowy po wydruku** (REQ-007): podłącza się wężyk
z pompki do króćca, wkłada gąbkę i filtr działa. Bez klejenia, bez
składania toru powietrza. Filtr ma ok. **6 × 3 cm i 7 cm wysokości**,
stoi na wierzchu podłoża przy szkle (REQ-008), a jego profil to soczewka:
plecy są łukiem współśrodkowym ze szkłem Ø153, czoło jest wypukłe
(REQ-002). Zajmuje ok. 7 % przekroju wazonu (REQ-006).

Trzy drukowane części (P1S, PETG, bez podpór, REQ-003 / REQ-009):

1. **Korpus** to jeden wydruk: kubek z rurą airliftu, **kanałem
   powietrza wtopionym w ściankę rury** i **króćcem na wężyk 4/6** na
   szczycie komina. Tor powietrza nie ma żadnego styku, który mógłby
   przeciekać.
2. **Pokrywka z kratką szczelin**, która wsuwa się w gniazdo korpusu, z
   uchwytem do zdejmowania.
3. **Szablon gąbki** do odrysowania i docięcia wkładu na profil wnętrza.

Działanie (airlift):
1. Powietrze z wężyka płynie kanałem w ściance rury w dół i przez port
   wchodzi do rury tuż nad dnem.
2. Bąbelki unoszą wodę rurą do **wylotu w kominie nad pokrywką**,
   skierowanego **wzdłuż szkła** (REQ-008). Bąble uchodzą wylotem i
   wypływają ku powierzchni.
3. Woda wpływa szczelinami czoła i pokrywki, przechodzi przez **gąbkę** w
   dół i dopiero przy dnie wpada do rury przez wloty (REQ-004). Gąbka jest
   barierą dla młodych krewetek i podłożem bakterii.

Do czyszczenia wystarczy zdjąć pokrywkę i wyjąć gąbkę.

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py vase-filter --write`):

```yaml
project:
  name: "Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku"
  model_id: "vase-shrimp-filter-001"
  spec_version: "1.0.0"
  units: "mm"

parameters:
  # --- vase (user; the same vase as vase-lid-001) ----------------------------------
  - {id: vase_outer_diameter, name: "Średnica zewnętrzna szkła", value: 161.0, unit: mm, tolerance: 0.2,
     description: "Zewnętrzna średnica wazonu (REQ-002, jak vase-lid-001)."}
  - {id: vase_wall_thickness, name: "Grubość ścianki szkła", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Grubość szkła (REQ-002) — wnętrze Ø153."}
  - {id: vase_radial_tolerance, name: "Odchyłka promienia szkła", value: 0.4, unit: mm, tolerance: 0.0,
     description: "± promieniowo (jak vase-lid-001); filtr nie dotyka szkła także w najmniejszym."}
  # --- placement (proposed, do potwierdzenia) ---------------------------------------
  - {id: substrate_depth, name: "Grubość podłoża", value: 50.0, unit: mm, tolerance: 0.0,
     description: "Filtr stoi na wierzchu podłoża (REQ-008) — położenie w złożeniu (do potwierdzenia)."}
  - {id: water_level, name: "Poziom wody", value: 260.0, unit: mm, tolerance: 0.0,
     description: "Lustro wody od dna (do potwierdzenia); filtr cały pod wodą."}
  - {id: min_water_cover, name: "Min. woda nad filtrem", value: 20.0, unit: mm, tolerance: 0.0,
     description: "Najmniejsza warstwa wody nad szczytem króćca."}
  # --- size (user: 6 × 3 cm, 7 cm) ----------------------------------------------------
  - {id: body_width, name: "Szerokość", value: 60.0, unit: mm, tolerance: 0.1,
     description: "Cięciwa przy szkle, przed zaokrągleniem narożników (REQ-008: 6 cm)."}
  - {id: body_depth, name: "Głębokość", value: 30.0, unit: mm, tolerance: 0.1,
     description: "Od pleców do czoła — profil soczewki (REQ-008: 3 cm)."}
  - {id: total_height, name: "Wysokość", value: 70.0, unit: mm, tolerance: 0.1,
     description: "Od spodu do szczytu kominka z wylotem, bez króćca (REQ-008: 7 cm)."}
  # --- body (proposed) ----------------------------------------------------------------
  - {id: back_gap, name: "Odstęp od szkła", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Plecy = łuk współśrodkowy ze szkłem, odsunięty o tę wartość."}
  - {id: corner_radius, name: "Promień narożników", value: 4.0, unit: mm, tolerance: 0.05,
     description: "Zaokrąglenie narożników soczewki przy szkle."}
  - {id: wall_thickness, name: "Grubość ścianki", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Ścianka korpusu (5 obrysów 0,4)."}
  - {id: floor_thickness, name: "Grubość dna", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Dno korpusu (leży na podłożu)."}
  - {id: chimney_height, name: "Wysokość kominka", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Kominek rury nad pokrywką: wylot i króciec."}
  - {id: top_thickness, name: "Grubość szczytu kominka", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Najmniejsza grubość nad stożkowym zakończeniem rury."}
  # --- airlift (proposed) -------------------------------------------------------------
  - {id: riser_bore, name: "Średnica rury airliftu", value: 8.0, unit: mm, tolerance: 0.05,
     description: "Otwór rury wznośnej (bez wężyka w środku); u góry stożek 45°."}
  - {id: riser_wall, name: "Ścianka rury", value: 1.5, unit: mm, tolerance: 0.05,
     description: "Ścianka rury od strony gąbki."}
  - {id: min_riser_flow_area, name: "Min. przekrój rury", value: 40.0, unit: mm2, tolerance: 0.0,
     description: "Przekrój rury (≈ Ø7) — ok. 10–25 l/h dla ~5 l wody."}
  - {id: air_channel_diameter, name: "Średnica kanału powietrza", value: 2.5, unit: mm, tolerance: 0.05,
     description: "Pionowy kanał w mostku rury, od króćca do dna (REQ-007)."}
  - {id: air_channel_wall, name: "Ścianka kanał–rura", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Ścianka między kanałem a rurą."}
  - {id: air_port_width, name: "Szerokość wlotu powietrza", value: 2.0, unit: mm, tolerance: 0.05,
     description: "Poziomy otwór kanał → rura przy dnie (ostre końce 45°)."}
  - {id: air_port_height, name: "Wysokość wlotu powietrza", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Wysokość otworu kanał → rura."}
  # --- barb for the 4/6 airline (purchased hose; proposed) -----------------------------
  - {id: airline_inner_diameter, name: "Średnica wewn. wężyka", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Wężyk 4/6 (standard) — wsuwany na króciec (do potwierdzenia)."}
  - {id: barb_ridge_diameter, name: "Średnica zadziorów króćca", value: 4.8, unit: mm, tolerance: 0.05,
     description: "Zadziory rozciągają wężyk (wcisk 0,4 mm na stronę) — szczelność bez opaski."}
  - {id: barb_shaft_diameter, name: "Średnica trzonu króćca", value: 3.8, unit: mm, tolerance: 0.05,
     description: "Trzon między zadziorami."}
  - {id: barb_length, name: "Długość króćca", value: 9.0, unit: mm, tolerance: 0.1,
     description: "Nad szczytem kominka (kołnierz + 2 zadziory + końcówka)."}
  - {id: barb_ridges, name: "Liczba zadziorów", value: 2, unit: "-", tolerance: 0,
     description: "Zadziory 45°/stożek (druk bez podpór)."}
  # --- lid (proposed) -----------------------------------------------------------------
  - {id: lid_thickness, name: "Grubość pokrywki", value: 2.4, unit: mm, tolerance: 0.05,
     description: "Pokrywka z kratką, równo z krawędzią korpusu."}
  - {id: lid_seat, name: "Półka pokrywki", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Szerokość półki w ściance, na której leży pokrywka."}
  - {id: lid_clearance, name: "Luz pokrywki (na stronę)", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Luz pokrywki w gnieździe i wokół kominka."}
  - {id: lid_slot_width, name: "Szczelina kratki", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Szczeliny w pokrywce (dopływ z góry)."}
  - {id: lid_slot_pitch, name: "Podziałka kratki", value: 3.6, unit: mm, tolerance: 0.05,
     description: "Rozstaw szczelin pokrywki."}
  - {id: lid_slot_margin, name: "Margines kratki", value: 2.5, unit: mm, tolerance: 0.1,
     description: "Pełny brzeg pokrywki wokół kratki."}
  - {id: grip_length, name: "Długość uchwytu", value: 10.0, unit: mm, tolerance: 0.1,
     description: "Listwa na pokrywce do zdejmowania."}
  - {id: grip_height, name: "Wysokość uchwytu", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Wysokość listwy uchwytu nad pokrywką."}
  # --- openings (proposed) ------------------------------------------------------------
  - {id: slot_width, name: "Szerokość szczeliny", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Pionowe szczeliny czoła (ostre końce 45°); barierą dla krewetek jest gąbka."}
  - {id: slot_pitch, name: "Podziałka szczelin", value: 3.6, unit: mm, tolerance: 0.05,
     description: "Rozstaw szczelin po łuku czoła."}
  - {id: slot_margin, name: "Margines szczelin", value: 5.0, unit: mm, tolerance: 0.1,
     description: "Pełny pas nad dnem i pod półką pokrywki."}
  - {id: slot_field_half_angle_deg, name: "Pole szczelin (pół-kąt)", value: 68.0, unit: deg, tolerance: 0.0,
     description: "Szczeliny na łuku czoła ± ten kąt od osi."}
  - {id: intake_count, name: "Liczba wlotów rury", value: 3, unit: "-", tolerance: 0,
     description: "Okna w rurze przy dnie (tył i boki rury) — z gąbki do rury."}
  - {id: intake_width, name: "Szerokość wlotu", value: 3.0, unit: mm, tolerance: 0.05,
     description: "Okno wlotu (ostry daszek 45°)."}
  - {id: intake_height, name: "Wysokość wlotu", value: 8.0, unit: mm, tolerance: 0.1,
     description: "Wysokość okna nad dnem."}
  - {id: outlet_width, name: "Szerokość wylotu", value: 5.0, unit: mm, tolerance: 0.05,
     description: "Wylot w kominku (ostre końce 45°)."}
  - {id: outlet_height, name: "Wysokość wylotu", value: 7.0, unit: mm, tolerance: 0.1,
     description: "Wysokość okna wylotu (nad pokrywką)."}
  - {id: outlet_direction_deg, name: "Kierunek wylotu", value: 90.0, unit: deg, tolerance: 0.0,
     description: "Kąt od +X (od osi wazonu na zewnątrz) — 90° = wzdłuż szkła (REQ-008)."}
  # --- sponge template (REQ-009; proposed) ---------------------------------------------
  - {id: template_thickness, name: "Grubość szablonu", value: 1.6, unit: mm, tolerance: 0.05,
     description: "Płaski szablon do docięcia gąbki."}
  - {id: sponge_oversize, name: "Naddatek gąbki (na stronę)", value: 1.0, unit: mm, tolerance: 0.0,
     description: "Gąbka większa od wnętrza — wciśnięta bez szpar (szablon = wnętrze + naddatek)."}
  # --- limits -------------------------------------------------------------------------
  - {id: max_footprint_share, name: "Maks. udział w przekroju", value: 0.08, unit: "-", tolerance: 0.0,
     description: "Profil filtra / przekrój wnętrza wazonu (REQ-006)."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis", value: 45.0, unit: deg, tolerance: 0.0,
     description: "W orientacji druku (korpus pionowo na dnie, pokrywka i szablon płasko)."}
  - {id: max_part_size, name: "Maks. rozmiar części", value: 256.0, unit: mm, tolerance: 0.0,
     description: "Stół Bambu Lab P1S (REQ-009)."}
  - {id: min_bed_contact, name: "Min. styk ze stołem", value: 150.0, unit: mm2, tolerance: 0.0,
     description: "Najmniejsza powierzchnia pierwszej warstwy części."}
```

## Geometria

Układ części: Z = 0 pod dnem korpusu. W wazonie korpus stoi na
`substrate_depth` (Z w złożeniu = Z części + 50), początek na osi wazonu,
filtr na +X.

* **Profil** (soczewka):
  * plecy: łuk r = 76,5 − `back_gap` = **75,5**;
  * czoło: łuk r = **30,81** wyznaczony przez `body_width` 60 i
    `body_depth` 30;
  * narożniki `corner_radius`, ścianka `wall_thickness`.
* **Korpus** (Z 0 … `total_height` − `chimney_height` = 60):
  * dno `floor_thickness`;
  * gniazdo pokrywki (półka `lid_seat`) na górze;
  * pionowe szczeliny czoła `slot_width` co `slot_pitch` po łuku czoła,
    ± `slot_field_half_angle_deg`, z pominięciem rury: **18 szczelin**,
    ostre końce 45°, Z 7 … 52,6.
* **Rura airliftu**:
  * otwór Ø`riser_bore` (przekrój **50,3 mm²**), ścianka `riser_wall`;
  * oś x = 55,2, przy wewnętrznej ściance czoła;
  * rura rośnie od dna do szczytu komina (Z 70), a otwór zamyka stożek 45°
    (Z 64,8 → 68,8);
  * `intake_count` wlotów (tył i boki) do `floor + intake_height`, ostre
    daszki.
* **Kanał powietrza**:
  * Ø`air_channel_diameter`, w mostku między ścianką czoła a rurą
    (x = 48,75), ścianka ≥ `air_channel_wall`;
  * biegnie od króćca do Z = dno + 1;
  * port `air_port_width` × `air_port_height` do rury nad dnem.
* **Króciec**:
  * wężyk 4/6 (`airline_inner_diameter` 4);
  * `barb_ridges` grzbiety Ø`barb_ridge_diameter` (wcisk 0,4 mm/stronę)
    na trzonie Ø`barb_shaft_diameter`;
  * długość `barb_length` nad kominem, zbieżny koniec;
  * pod grzbietami skos 45°, więc drukuje się bez podpór.
* **Wylot**: okno `outlet_width` × `outlet_height` w kominie, Z 61 … 68
  (nad pokrywką), kierunek `outlet_direction_deg` = 90° (+Y, wzdłuż szkła).
* **Pokrywka**:
  * profil gniazda minus `lid_clearance`, grubość `lid_thickness`;
  * otwór na komin;
  * szczeliny `lid_slot_width` co `lid_slot_pitch`, margines
    `lid_slot_margin`;
  * uchwyt `grip_length` × `grip_height`.
* **Szablon**: profil wnętrza (minus rura) + `sponge_oversize` na wcisk,
  grubość `template_thickness`.
* **Druk**: korpus pionowo na dnie, pokrywka i szablon na płasko.

## Reguły

`derive_dimensions()` odrzuca (`SpecificationError`), nigdy nie dopasowuje:

1. `back_gap` > `vase_radial_tolerance` („Filter touches the glass”).
2. `corner_radius` > ścianka; profil mieści się w szkle i nie jest za płytki.
3. Rura i kanał mieszczą się w głębokości, zostawiając ≥ 3 mm gąbki
   („Riser does not fit”); przekrój ≥ `min_riser_flow_area`.
4. `lid_seat` < ścianka; wysokość gąbki ≥ `intake_height` + 10 („Body too low”).
5. Wylot mieści się w kominie nad pokrywką i pod stożkiem; `outlet_width` < Ø rury.
6. Port powietrza mieści się w kanale i w wysokości wlotów.
7. Króciec uszczelnia: r kanału < r trzonu < r wężyka < r grzbietu, wcisk
   ≤ 0,6 mm/stronę, długość mieści grzbiety, nie szerszy niż komin.
8. Szczyt króćca ≥ `min_water_cover` pod lustrem („Filter not submerged”).
9. `slot_pitch` ≥ 2 × `slot_width` (też w pokrywce); pole szczelin z dala
   od narożników i niepuste.
10. 1 ≤ `intake_count` ≤ 3, `intake_width` < Ø rury.
11. Udział w przekroju ≤ `max_footprint_share` („Filter too bulky”).

## Oczekiwane wyniki

* `output/vase-filter/stl/vase-filter-{body,lid,template}.stl` (+ STEP) w
  orientacji druku; `step/vase-filter-assembly.step` (korpus + pokrywka w
  wazonie).
* Podglądy: `in-vase`, `front`, `section`, `exploded`, `print`.
* Raport `output/vase-filter/reports/validation-report.json`,
  `status: passed`. Wśród checków: `air_channel_open`, `barb_fits_airline`,
  `outlet_open`, `lid_fits`, `template_matches_cavity`,
  `printable_without_supports`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py vase-filter` = OK.
* Pipeline `all` kończy się `status: passed`.
