# Specyfikacja modelu CAD: Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku |
| Identyfikator modelu  | `vase-shrimp-filter-001` |
| Wersja specyfikacji   | `1.11.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Mały filtr powietrzny do wazonu** (REQ-001) dla akwarium z roślinami i
krewetkami (REQ-004), **gotowy po wydruku** (REQ-007): podłącza się wężyk
z pompki do króćca, wkłada gąbkę i filtr działa. Bez klejenia, bez
składania toru powietrza. Filtr ma ok. **6 × 3 cm i 7 cm wysokości**,
stoi na wierzchu podłoża przy szkle (REQ-008) i jest przypięty do szyby
dwiema kupnymi przyssawkami (REQ-016); belka wylotu z dziurkami sięga
15 mm ponad komin (REQ-019). Profil to soczewka:
plecy są łukiem współśrodkowym ze szkłem Ø153, czoło jest wypukłe
(REQ-002). Zajmuje ok. 7 % przekroju wazonu (REQ-006).

Trzy drukowane części (P1S, PETG, bez podpór, REQ-003 / REQ-009):

1. **Korpus** to jeden wydruk: kubek z rurą airliftu, **kanałem
   powietrza wtopionym w ściankę rury** i **króćcem na wężyk 4/6** na
   szczycie komina. Tor powietrza nie ma żadnego styku, który mógłby
   przeciekać.
2. **Pokrywka z kratką szczelin**, która zamyka gąbkę **zatrzaskiem**
   (REQ-010, REQ-013). Jeden koniec wsuwasz pod stały nosek korpusu,
   potem dociskasz pokrywkę, aż klikną dwie sprężynki wycięte w jej
   tylnej krawędzi pod pełnymi listwami na podniesionym grzbiecie tylnej
   ścianki (REQ-015). Do zdejmowania służy listwa uchwytu.
3. **Szablon gąbki** do odrysowania i docięcia wkładu na profil wnętrza.

Działanie (airlift):
1. Powietrze z wężyka płynie kanałem w ściance rury w dół i przez port
   wchodzi do rury tuż nad dnem.
2. Bąbelki unoszą wodę rurą do **dziobka wylotu** nad pokrywką. Dziobek
   wychodzi z komina stromo w górę (70°) w osi filtra, ku szybie
   (REQ-021), i przechodzi w **podłużną belkę wylotu** wzdłuż szkła
   (REQ-008), 15 mm
   nad kominem. W kalenicy belki jest **rząd małych dziurek** (REQ-019),
   które dzielą strumień na wiele drobnych bąbelków wzdłuż szyby.
3. Woda wpływa szczelinami czoła i pokrywki, przechodzi przez **gąbkę** w
   dół i dopiero przy dnie wpada do rury przez wloty (REQ-004). Gąbka jest
   barierą dla młodych krewetek i podłożem bakterii.

Do czyszczenia wystarczy zdjąć pokrywkę i wyjąć gąbkę.

Montaż (REQ-016): łebki dwóch przyssawek wkładasz w dolne dziurki uszu
przy narożnikach pleców i przesuwasz w szczeliny. Filtr stawiasz na
podłożu przy szybie i dociskasz przyssawki do szkła. Żeby wyjąć filtr,
odklejasz przyssawki albo zsuwasz uszy z szyjek.

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py vase-filter --write`):

```yaml
project:
  name: "Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku"
  model_id: "vase-shrimp-filter-001"
  spec_version: "1.11.0"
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
  - {id: barb_shaft_diameter, name: "Średnica trzonu króćca", value: 3.9, unit: mm, tolerance: 0.05,
     description: "Trzon między zadziorami — prawie Ø wewn. wężyka, żeby ścianka była jak najgrubsza (REQ-022)."}
  - {id: barb_length, name: "Długość króćca", value: 9.0, unit: mm, tolerance: 0.1,
     description: "Nad szczytem kominka (stopa + 2 zadziory ze skosem wejściowym + nos) (REQ-022, REQ-023)."}
  - {id: barb_lead_in_deg, name: "Skos wejściowy zadziora", value: 10.0, unit: deg, tolerance: 0.0,
     description: "Kąt od pionu stożka nad każdym zadziorem (od Ø zadziora do Ø trzonu) — łagodne naciąganie wężyka (REQ-023)."}
  - {id: barb_tip_diameter, name: "Średnica nosa króćca", value: 3.0, unit: mm, tolerance: 0.05,
     description: "Koniec króćca: stożkowy nos od Ø trzonu do tej średnicy, wyraźnie mniejszej niż Ø wewn. wężyka (REQ-023)."}
  - {id: barb_channel_diameter, name: "Kanał w króćcu", value: 1.5, unit: mm, tolerance: 0.05,
     description: "Zwężony kanał powietrza w króćcu i stopie (przejście 45° z air_channel_diameter): ścianka trzonu ≥ air_channel_wall (REQ-022)."}
  - {id: barb_foot_diameter, name: "Średnica stopy króćca", value: 6.4, unit: mm, tolerance: 0.05,
     description: "Stożkowa stopa u podstawy króćca na szczycie komina, w miejscu złamania (REQ-022); mieści się do czoła komina."}
  - {id: barb_foot_height, name: "Wysokość stopy króćca", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Stopa zwęża się od barb_foot_diameter do zadziora bez karbu; na niej opiera się koniec wężyka (REQ-022)."}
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
  # --- lid latch (REQ-010; proposed) -----------------------------------------------------
  - {id: latch_nose_overlap, name: "Zachodzenie noska", value: 1.5, unit: mm, tolerance: 0.1,
     description: "Nosek na końcu −Y korpusu zachodzi nad sfazowany koniec pokrywki (klin 45°)."}
  - {id: latch_nose_height, name: "Wysokość noska", value: 1.2, unit: mm, tolerance: 0.1,
     description: "Nosek wystaje ponad krawędź korpusu o tyle."}
  - {id: latch_tab_width, name: "Szerokość sprężynki", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Sprężynka w płaszczyźnie pokrywki przy tylnej krawędzi (REQ-013): szerokość belki promieniowo."}
  - {id: latch_tab_length, name: "Długość sprężynki", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Długość wspornika (po łuku) od nasady do wolnego końca."}
  - {id: latch_tab_slot, name: "Szczelina sprężynki", value: 1.0, unit: mm, tolerance: 0.05,
     description: "Szczelina oddzielająca sprężynkę od pokrywki (i nacięcie krawędzi przy wolnym końcu)."}
  - {id: latch_lip_length, name: "Długość listwy", value: 4.0, unit: mm, tolerance: 0.1,
     description: "Pełna listwa z klinem 45° na tylnej ściance nad wolnym końcem sprężynki."}
  - {id: latch_angle_deg, name: "Położenie zaczepów", value: 12.0, unit: deg, tolerance: 0.0,
     description: "Środki dwóch sprężynek przy tylnej krawędzi pokrywki: ± ten kąt od +X wokół osi wazonu."}
  - {id: latch_hook_overlap, name: "Zachodzenie listwy", value: 0.6, unit: mm, tolerance: 0.05,
     description: "Listwa (grot 45°/45°) zachodzi nad krawędź sprężynki przy jej wolnym końcu."}
  - {id: max_snap_strain, name: "Maks. odkształcenie zaczepu", value: 0.02, unit: "-", tolerance: 0.0,
     description: "PETG, wielokrotne zatrzaskiwanie: ε = 1,5·t·y/L² języczka."}
  # --- openings (proposed) ------------------------------------------------------------
  - {id: slot_width, name: "Prześwit szczeliny", value: 1.5, unit: mm, tolerance: 0.05,
     description: "Poziome szczeliny czoła (REQ-012): prześwit w pionie; barierą dla krewetek jest gąbka."}
  - {id: slot_pitch, name: "Podziałka rzędów", value: 4.0, unit: mm, tolerance: 0.05,
     description: "Odstęp rzędów szczelin w pionie; między nimi ciągłe poziome pasy."}
  - {id: slot_length, name: "Długość szczeliny", value: 8.0, unit: mm, tolerance: 0.1,
     description: "Długość poziomej szczeliny po łuku czoła."}
  - {id: slot_rib, name: "Łącznik pionowy", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Szerokość pionowych łączników między szczelinami (kolumny w jednej linii — kratka)."}
  - {id: slot_angle_deg, name: "Skos szczeliny", value: 45.0, unit: deg, tolerance: 0.0,
     description: "Szczelina przechodzi przez ściankę skośnie w górę na zewnątrz; sufit = nawis 90° − kąt (≤ max_overhang_angle_deg)."}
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
  - {id: spout_bore, name: "Średnica dziobka", value: 7.0, unit: mm, tolerance: 0.1,
     description: "Kanał dziobka wylotu (REQ-011): 38,5 mm² = 77 % przekroju rury."}
  - {id: spout_wall, name: "Ścianka dziobka", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Ścianka dziobka."}
  - {id: spout_mouth_rise, name: "Wylot ponad kominem", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Wierzch belki wylotu z dziurkami tyle ponad szczytem komina (REQ-019)."}
  - {id: outlet_tail_height, name: "Wysokość przejścia", value: 14.0, unit: mm, tolerance: 0.1,
     description: "Pionowe przejście z dziobka Ø spout_bore w podłużną belkę wylotu; ścianki ≤ max_overhang_angle_deg od pionu."}
  - {id: outlet_bar_length, name: "Długość belki wylotu", value: 20.0, unit: mm, tolerance: 0.1,
     description: "Podłużny wylot (REQ-019): długość komory pod dachem, w kierunku outlet_bar_direction_deg."}
  - {id: outlet_bar_width, name: "Szerokość komory belki", value: 3.0, unit: mm, tolerance: 0.05,
     description: "Szerokość komory u podstawy dachu 45°; grzbiet dachu w połowie szerokości wyżej."}
  - {id: outlet_bar_direction_deg, name: "Kierunek belki", value: 90.0, unit: deg, tolerance: 0.0,
     description: "Kierunek długości belki w rzucie (od +X wokół osi wazonu; 90° = stycznie do szyby)."}
  - {id: outlet_bar_offset, name: "Przesunięcie belki", value: 0.0, unit: mm, tolerance: 0.1,
     description: "Środek belki od osi symetrii filtra (y = 0) w rzucie; 0 = belka wycentrowana (REQ-020). Środek leży nad podstawą przejścia w X."}
  - {id: outlet_hole_width, name: "Szerokość dziurki", value: 1.2, unit: mm, tolerance: 0.05,
     description: "Dziurki wycięte pionowo w grzbiecie dachu belki: szerokość wzdłuż belki."}
  - {id: outlet_hole_length, name: "Długość dziurki", value: 3.0, unit: mm, tolerance: 0.05,
     description: "Długość dziurki w poprzek grzbietu (= szerokość komory: otwiera ją na całą szerokość)."}
  - {id: outlet_hole_pitch, name: "Podziałka dziurek", value: 2.2, unit: mm, tolerance: 0.05,
     description: "Rozstaw dziurek wzdłuż belki (mostek = podziałka − szerokość)."}
  - {id: min_outlet_open_share, name: "Min. przekrój dziurek", value: 0.7, unit: "-", tolerance: 0.0,
     description: "Suma przekrojów dziurek / przekrój dziobka — więcej oporu dławi airlift."}
  - {id: airline_outer_diameter, name: "Średnica zewn. wężyka", value: 6.0, unit: mm, tolerance: 0.0,
     description: "Wężyk 4/6 na króćcu — dysza/lejek nie może go dotykać."}
  - {id: spout_angle_deg, name: "Kąt dziobka", value: 70.0, unit: deg, tolerance: 0.0,
     description: "Pochylenie osi dziobka od poziomu (≥ 90° − max_overhang_angle_deg — sufit kanału bez podpór)."}
  - {id: spout_lid_gap, name: "Odstęp dziobka od pokrywki", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Najniższy punkt dziobka nad pokrywką; wylot dziobka ścięty poziomo na wysokości komina."}
  - {id: outlet_direction_deg, name: "Kierunek wylotu", value: 0.0, unit: deg, tolerance: 0.0,
     description: "Kierunek pochylenia dziobka w rzucie, od +X (od osi wazonu na zewnątrz): 0° = w osi filtra, ku szybie — wylot symetryczny (REQ-021). Wcześniej 70° (wzdłuż szkła, REQ-011)."}
  # --- glass mount: 2 purchased suction cups in body ears (REQ-016; typical cup, to confirm) ---
  - {id: suction_cup_diameter, name: "Średnica przyssawki", value: 20.0, unit: mm, tolerance: 0.0,
     description: "Kupna przyssawka akwarystyczna z łebkiem (typowa, do potwierdzenia po zakupie)."}
  - {id: suction_cup_height, name: "Wysokość przyssawki", value: 5.0, unit: mm, tolerance: 0.0,
     description: "Od szyby do początku szyjki (przyssawka dociśnięta)."}
  - {id: suction_neck_diameter, name: "Średnica szyjki", value: 4.0, unit: mm, tolerance: 0.0,
     description: "Szyjka między przyssawką a łebkiem — wchodzi w szczelinę ucha."}
  - {id: suction_neck_length, name: "Długość szyjki", value: 2.0, unit: mm, tolerance: 0.0,
     description: "Między przyssawką a łebkiem; ucho ma grubość szyjka − luz."}
  - {id: suction_head_diameter, name: "Średnica łebka", value: 8.0, unit: mm, tolerance: 0.0,
     description: "Łebek przechodzi przez dolną dziurkę dziurki od klucza i trzyma ucho przy szybie."}
  - {id: suction_clearance, name: "Luz przyssawki", value: 0.3, unit: mm, tolerance: 0.05,
     description: "Luz szyjki i łebka w dziurce ucha (na stronę) i luz grubości ucha na szyjce."}
  - {id: suction_neck_z, name: "Wysokość zawieszenia", value: 26.0, unit: mm, tolerance: 0.5,
     description: "Środek szyjki w górnym końcu szczeliny, nad spodem korpusu (przyssawka wyżej niż podłoże)."}
  - {id: suction_slot_travel, name: "Długość szczeliny szyjki", value: 6.0, unit: mm, tolerance: 0.1,
     description: "Szczelina nad dziurką na łebek: zakres wysokości, na której szyjka może stać."}
  - {id: suction_ear_rim, name: "Brzeg ucha", value: 2.5, unit: mm, tolerance: 0.1,
     description: "Pełny materiał ucha wokół dziurki od klucza (z boków i nad nią)."}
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
  * **kratka czoła** (REQ-012): poziome szczeliny `slot_length` ×
    `slot_width` w rzędach co `slot_pitch`. Pionowe łączniki `slot_rib`
    w kolumnach w jednej linii, pole ± `slot_field_half_angle_deg` po
    łuku czoła, z pominięciem rury. Razem **11 rzędów × 6 kolumn = 66
    szczelin**, 792 mm², Z 7 … 50,5;
  * szczelina przechodzi przez ściankę skośnie w górę na zewnątrz pod
    `slot_angle_deg` = 45°, więc jej sufit to nawis 45°, bez mostu;
  * między rzędami są ciągłe poziome pasy, a między kolumnami pionowe
    łączniki, więc nie ma wolno stojących pasków.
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
* **Króciec** (od v1.10.0 wzmocniony, REQ-022):
  * wężyk 4/6 (`airline_inner_diameter` 4), nakładany na zewnątrz;
  * u podstawy **stopa stożkowa** Ø`barb_foot_diameter` 6,4 →
    Ø`barb_ridge_diameter` na wysokości `barb_foot_height` 2 mm (22° od
    pionu), bez płaskiego kołnierza i karbu, w którym pękał króciec z
    v1.9.0. Na stopie opiera się koniec wężyka;
  * `barb_ridges` grzbiety Ø`barb_ridge_diameter` (wcisk 0,4 mm/stronę)
    na trzonie Ø`barb_shaft_diameter` 3,9;
  * kanał w króćcu zwężony do Ø`barb_channel_diameter` 1,5 (przejście 45°
    z Ø2,5 na Z 68,4…69), więc ścianka trzonu ma 1,2 mm (3 ścieżki dyszy
    0,4) zamiast 0,65 mm;
  * nad każdym grzbietem **skos wejściowy** `barb_lead_in_deg` 10° od
    pionu (od Ø4,8 do Ø3,9 na 2,55 mm), więc wężyk naciąga się łagodnie
    (od v1.11.0, REQ-023);
  * na końcu **stożkowy nos** od Ø3,9 do `barb_tip_diameter` 3,0, wyraźnie
    węższy niż wężyk (Ø4 wewn.); ścianka na samym końcu 0,75 mm;
  * długość `barb_length` 9 mm nad kominem (stopa 2 + 2 × 3,0 + nos 1);
  * pod grzbietami skos 45°, więc drukuje się bez podpór.
* **Dziobek wylotu** (REQ-019, REQ-021):
  * kanał Ø`spout_bore` (38,5 mm², 77 % przekroju rury), ścianka
    `spout_wall`;
  * oś pochylona `spout_angle_deg` = 70° od poziomu, w kierunku
    `outlet_direction_deg` = 0° (w osi filtra, ku szybie). Dziobek,
    przejście i belka są symetryczne względem osi filtra (REQ-021);
  * oś przecina oś rury na Z 59,1, a najniższy punkt dziobka jest
    `spout_lid_gap` nad pokrywką;
  * dziobek kończy się na Z 71 (`spout_mouth_rise` − `outlet_tail_height`
    nad kominem). Od tej wysokości pionowe **przejście** (otoczka wypukła)
    prowadzi do **belki wylotu** (REQ-019);
  * **belka**: wewnątrz `outlet_bar_length` × `outlet_bar_width` (20 × 3),
    ścianka `spout_wall`, oś pod kątem `outlet_bar_direction_deg` = 90°
    (prosto, równolegle do pleców i stycznie do szyby). Środek leży na osi
    symetrii filtra (`outlet_bar_offset` = 0, REQ-020), nad podstawą
    przejścia. Ściany przejścia mają ≤ 43,1° od pionu. Dach jest dwuspadowy
    45° (wewnętrzna kalenica Z ≈ 83,8), a wierzch belki leży
    `spout_mouth_rise` nad szczytem komina (Z 85);
  * **dziurki**: rząd prostokątnych otworów `outlet_hole_width` ×
    `outlet_hole_length` (1,2 × 3) co `outlet_hole_pitch` (2,2), wycięty
    pionowo przez kalenicę. Przy 20 mm mieści się 8 dziurek o łącznym
    przekroju 28,8 mm² (75 % dziobka), z mostkami 1,0 mm. Ścianki dziurek
    są pionowe, a mostki opierają się na dachu 45°, więc nic nie wisi w
    powietrzu;
  * wężyk 4/6 na króćcu (Ø zewn. `airline_outer_diameter` + wcisk) nie
    dotyka dziobka ani belki wylotu.
* **Pokrywka**:
  * profil gniazda minus `lid_clearance`, grubość `lid_thickness`;
  * wycięcie na komin i pod dziobkiem z lejkiem (cień rzutu dziobka;
    pokrywka przechodzi pod nim przy zakładaniu), pas przy wycięciu ≥
    `lid_slot_margin`;
  * szczeliny `lid_slot_width` co `lid_slot_pitch`, margines
    `lid_slot_margin`;
  * uchwyt `grip_length` × `grip_height`.
* **Zatrzask pokrywki** (REQ-010):
  * nosek na końcu −Y: klin 45° (płaszczyzna y − z = k) zachodzący
    `latch_nose_overlap` nad koniec pokrywki, `latch_nose_height` nad
    krawędzią;
  * koniec pokrywki sfazowany 45° pod noskiem, luz `lid_clearance`
    prostopadle;
  * od v1.4.0 (REQ-013) **dwie sprężynki w pokrywce** zamiast języczka
    w ściance. Pas tylnej krawędzi pokrywki o szerokości `latch_tab_width`
    i długości `latch_tab_length`, ze środkiem pod ± `latch_angle_deg`,
    jest odcięty szczeliną łukową `latch_tab_slot` i nacięciem
    promieniowym na wolnym końcu (od strony +X). Sprężynka ugina się w
    płaszczyźnie pokrywki, czyli wzdłuż warstw wydruku;
  * nad wolnym końcem każdej sprężynki na tylnej ściance stoi **pełna
    listwa** długości `latch_lip_length` z grotem 45°/45°. Jej ostrze
    zachodzi `latch_hook_overlap` nad krawędź sprężynki, 0,1 mm nad
    pokrywką; górna ściana listwy biegnie skosem aż do zewnętrznej
    ścianki (Z 62,6);
  * od v1.5.0 (REQ-015) listwy wyrastają z **grzbietu pleców**: tylna
    ścianka od lica gniazda do zewnętrznej (1 mm, poza obrysem pokrywki)
    podniesiona do szczytu listew (Z 62,6) na całym prostym łuku pleców
    (±20,4°). Na pierwszej warstwie nad krawędzią listwy trzymają się na
    ok. 56 mm² zamiast 2 × 4,8 mm².
* **Mocowanie do szyby** (REQ-016):
  * dwie kupne przyssawki Ø`suction_cup_diameter` z łebkiem
    Ø`suction_head_diameter` na szyjce Ø`suction_neck_diameter` ×
    `suction_neck_length` (typowe, do potwierdzenia);
  * osie przyssawek promieniowe pod ±32,7° od +X — najmniejszy kąt, przy
    którym przyssawka mija narożnik korpusu o ≥ 1 mm;
  * uszy: płytki styczne do szkła w szyjce przyssawki (r 70,5, grubość
    szyjka − `suction_clearance` = 1,7 mm), od spodu korpusu (stół) do
    Z 30,8, wtopione w narożnik pleców;
  * w uchu dziurka od klucza: kwadratowy otwór na łebek (8,6 mm, Z
    9,4…18), przejście 45° i szczelina na szyjkę 4,6 mm o długości
    `suction_slot_travel`, zakończona daszkiem 45° na `suction_neck_z`;
    brzeg `suction_ear_rim`.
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
5. Dziobek:
   * `spout_angle_deg` ≥ 90° − `max_overhang_angle_deg` („Spout ceiling
     too flat”);
   * Ø dziobka < Ø rury, zewnętrzna Ø ≤ komin;
   * kanał nie przebija się nad szczyt komina;
   * przejście do belki zaczyna się nad kominem (`spout_mouth_rise` >
     `outlet_tail_height`, „Outlet transition starts inside the
     chimney”) i ma ≥ 2 mm pod dachem („too short under the roof”);
   * `outlet_bar_width` < Ø dziobka („Outlet bar not flat”);
   * ściany przejścia ≤ `max_overhang_angle_deg` od pionu („Outlet
     transition flares too fast”);
   * zasięg ≤ `body_width`/2 − `corner_radius`;
   * dziurki: mostek `outlet_hole_pitch` − `outlet_hole_width` ≥ 1,0 mm
     („Outlet holes too dense”), `outlet_hole_length` ≤ belka + 2
     ścianki − 1 („cut through the bar sides”), co najmniej jedna dziurka
     („too short for one hole”), łączny przekrój ≥
     `min_outlet_open_share` × dziobek („Outlet holes choke the spout”).
6. Port powietrza mieści się w kanale i w wysokości wlotów.
7. Króciec uszczelnia: r kanału < r trzonu < r wężyka < r grzbietu, wcisk
   ≤ 0,6 mm/stronę, długość mieści stopę i grzbiety, nie szerszy niż
   komin. Wzmocnienie (REQ-022):
   * r trzonu − r kanału w króćcu ≥ `air_channel_wall` („Barb wall too
     thin”);
   * skos wejściowy 0…45° od pionu; nos między Ø trzonu a Ø kanału w
     króćcu + 2 × 0,7 mm („Barb tip”); stopa + grzbiety ze skosami + nos
     45° mieszczą się w `barb_length` („Barb too short for its ridges”);
   * stopa to stożek ≤ 45° od pionu od Ø stopy do grzbietu („Barb foot
     must be a cone”) i mieści się do czoła komina („Barb foot overhangs
     the chimney”).
8. Szczyt króćca ≥ `min_water_cover` pod lustrem („Filter not submerged”).
9. Kratka czoła:
   * `slot_angle_deg` ≥ 90° − `max_overhang_angle_deg`;
   * pas między rzędami ≥ 1,0 mm, `slot_rib` ≥ 1,0 mm;
   * pole szczelin z dala od narożników i niepuste.

   W pokrywce `lid_slot_pitch` ≥ 2 × `lid_slot_width`.
10. 1 ≤ `intake_count` ≤ 3, `intake_width` < Ø rury.
11. Udział w przekroju ≤ `max_footprint_share` („Filter too bulky”).
12. Zatrzask:
    * faza noska mieści się w grubości pokrywki;
    * nosek i listwy są niższe od komina;
    * sprężynki (z nacięciem) mieszczą się w łuku pleców („Latch tab does
      not fit the back arc”); listwa < długość sprężynki − 2 × szerokość;
    * ε = 1,5·w·y/a² ≤ `max_snap_strain`, a = `latch_tab_length` −
      `latch_lip_length` — najgorszy punkt pod końcem listwy („Latch tab
      overstrained”);
    * 0 < `latch_hook_overlap` < min(szerokość sprężynki, szczelina).
13. Mocowanie do szyby:
    * szyjka < łebek < przyssawka („Suction cup: neck < head < cup”);
    * ucho = szyjka − luz ≥ 1,2 mm („Suction ear too thin”);
    * przyssawka i dziurka nad podłożem („Suction cup reaches the
      substrate”); ucho poniżej gniazda pokrywki.

## Oczekiwane wyniki

* `output/vase-filter/stl/vase-filter-{body,lid,template}.stl` (+ STEP) w
  orientacji druku; `step/vase-filter-assembly.step` (korpus + pokrywka w
  wazonie).
* Podglądy: `in-vase`, `front`, `section`, `exploded`, `print`.
* Raport `output/vase-filter/reports/validation-report.json`,
  `status: passed`. Wśród checków: `air_channel_open`, `barb_fits_airline`,
  `outlet_open`, `lid_fits`, `lid_latched`, `suction_mount`,
  `template_matches_cavity`,
  `printable_without_supports`.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py vase-filter` = OK.
* Pipeline `all` kończy się `status: passed`.
