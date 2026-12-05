# Specyfikacja modelu CAD: Doniczka z tyczką mchową — system skręcany

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Doniczka z tyczką mchową — system skręcany |
| Identyfikator modelu  | `moss-pole-planter-001` |
| Wersja specyfikacji   | `4.1.0`                           |
| Jednostki             | milimetry (mm)                    |

**v4.1.0** (polecenie użytkownika): **parametryczny plik OpenSCAD dla
MakerWorld** w katalogu `openscad/` obok STL (Parametric Model Maker),
generowany na żądanie komendą `openscad`. W
Customizerze tylko wygląd: okna-liście segmentów i twist osłonki; gwinty,
luzy, ścianki i wymiary są zablokowane. Geometria bez zmian. Patrz
`decisions.md` („v4.1.0”), REQ-025.

**v4.0.0** (polecenie użytkownika + research): **okna segmentów w
kształcie skręconych liści** (zaokrąglona podstawa, ostry czubek do góry,
pochylenie `window_tilt_deg` w kierunku twistu osłonki — drukowalne bez
podpór) zamiast rombów; **trzon podziemny bez otworów** i **bez knota**:
ziemię podlewa się z góry, osłonka zbiera odpływ z tyczki i ziemi. Patrz
`decisions.md` („v4.0.0”), REQ-023, REQ-024.

**v3.0.0** (polecenie użytkownika, wariant B + research): **mech tylko
nad ziemią**. Między wkładem a pierwszym segmentem nowy **trzon podziemny**
— zwężony do Ø`stem_outer_diameter` w ziemi, z oknami knota w dolnej
części, rozszerzony do Ø60 pod powierzchnią ziemi — oraz wkładane
**sitko** na poziomie ziemi. Poniżej sitka trzon wypełnia się podłożem
(knot jak w v5.1.0), mech zaczyna się na sitku. Osłonka, wkład, segmenty,
zbiornik i pokrywka bez zmian. Patrz `decisions.md` („v3.0.0”), REQ-021,
REQ-022.

**v2.1.0** (polecenie użytkownika): **osłonka twist** — na zewnątrz
`twist_rib_count` łagodnych grzbietów wysokości `twist_rib_height`
skręconych spiralnie o `twist_angle_deg` na wysokości osłonki (obrys
Ø206). Wnętrze osłonki, gniazdo, luz i wszystkie pozostałe części bez
zmian. Patrz `decisions.md` („v2.1.0”), REQ-019, REQ-020.

**v2.0.0** (polecenie użytkownika): dno wkładu **bez fałd — jak w
doniczce v5.1.0**: lejek 15° gładki z obu stron, spód drukowany na
podporach w slicerze (jedyne podpory w systemie). Reszta bez zmian. Patrz
`decisions.md` („v2.0.0”), REQ-016 – REQ-018.

**v1.0.0** (polecenie użytkownika): doniczka = **osłonka + wiszący wkład**
(system jak doniczka samonawadniająca v5.1.0) zamiast doniczki z
podstawką; dno wkładu = lejek 15° gładki od strony ziemi z fałdami 45° od
spodu (bez podpór); gniazdo tyczki przechodzi w kolumnę sięgającą wody w
osłonce; bez rurki. Patrz `decisions.md` („v1.0.0”), REQ-011 – REQ-015.

## Opis funkcjonalny

Doniczka z modułową, skręcaną tyczką mchową i zbiornikiem wody na szczycie
(REQ-001, REQ-002). Zasada działania jak w znanych tyczkach modułowych,
wygląd własny: ażurowe segmenty z oknami-liśćmi, stożkowa osłonka
twist (spiralne grzbiety) z wiszącym wkładem (bez podstawki — REQ-011).

Części (każda ≤ `max_part_size` = 220 mm, zapas względem P1S — REQ-004):

| Część | Sztuk | Orientacja druku |
|---|---|---|
| Osłonka twist Ø200 (obrys Ø206 z grzbietami) × 190, pełne dno (REQ-011, REQ-019, REQ-020) | 1 | dnem na stole |
| Wkład wiszący w osłonce: gładki lejek, kolumna-gniazdo tyczki z gwintem (REQ-007, REQ-012, REQ-016) | 1 | pionowo, na dnie kolumny; podpory w slicerze tylko pod lejkiem (REQ-017) |
| Trzon podziemny Ø60 → Ø32 → Ø60, pełny (bez otworów), gniazdo segmentu (REQ-022, REQ-024) | 1 | pionowo, przewężeniem w dół |
| Sitko — płaski krążek z otworami, wkładany w trzon (REQ-021) | 1 | na płasko |
| Segment tyczki Ø60 × 200 (REQ-003) | `segment_count` (dowolnie więcej) | pionowo, przewężeniem w dół |
| Zbiornik z lejkowym dnem i otworkami kroplującymi (REQ-005) | 1 | pionowo, przewężeniem w dół |
| Pokrywka z otworem napowietrzającym | 1 | do góry nogami (dysk na stole) |

Woda wlana do zbiornika kapie przez otworki w lejkowym dnie do wnętrza
tyczki wypełnionej mchem (REQ-005); pokrywka ma otwór napowietrzający, żeby
podciśnienie nie zatrzymało kapania. Mech wypełnia tyczkę tylko nad
sitkiem na poziomie ziemi (REQ-021): nie stoi w wodzie i nie dotyka
ziemi. Nadmiar wody z mchu spływa przez sitko pustym, pełnościennym
trzonem i kolumną-gniazdem wkładu do osłonki; nadmiar z ziemi spływa
szczelinami lejka. Osłonka ma pełne dno i zbiera wodę (REQ-011); od
v4.0.0 nie ma knota — ziemię podlewa się z góry, a tyczka ma osobny
odpływ (REQ-024). Nie ma
rurki do dolewania (REQ-013) — dolewa się do zbiornika na szczycie tyczki.

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py moss-pole-planter --write`):

```yaml
project:
  name: "Doniczka z tyczką mchową — system skręcany"
  model_id: "moss-pole-planter-001"
  spec_version: "4.1.0"
  units: "mm"

parameters:
  # --- user requirements ---------------------------------------------------
  - {id: pole_outer_diameter, name: "Średnica tyczki", value: 60.0, unit: mm, tolerance: 0.2,
     description: "Średnica zewnętrzna segmentów i zbiornika (REQ-003)."}
  - {id: segment_length, name: "Długość segmentu", value: 200.0, unit: mm, tolerance: 0.2,
     description: "Wysokość wydruku jednego segmentu, z przewężeniem gwintowanym (REQ-003)."}
  - {id: cover_top_diameter, name: "Średnica osłonki (góra)", value: 200.0, unit: mm, tolerance: 0.3,
     description: "Średnica zewnętrzna osłonki przy krawędzi (REQ-015)."}
  - {id: cover_height, name: "Wysokość osłonki", value: 190.0, unit: mm, tolerance: 0.2,
     description: "Wysokość osłonki; kołnierz wkładu wystaje ponad nią o insert_rim_height (REQ-015)."}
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
  - {id: window_length, name: "Okno-liść — długość", value: 20.0, unit: mm, tolerance: 0.1,
     description: "Okno w kształcie liścia (REQ-023): zaokrąglona podstawa (półkole Ø window_width) + ostry czubek do góry."}
  - {id: window_width, name: "Okno-liść — szerokość", value: 7.0, unit: mm, tolerance: 0.1,
     description: "Największa szerokość liścia."}
  - {id: window_tilt_deg, name: "Okno-liść — pochylenie", value: 20.0, unit: deg, tolerance: 0.5,
     description: "Pochylenie osi liścia od pionu, w kierunku skrętu twistu osłonki; czubek + pochylenie ≤ max_overhang_angle_deg."}
  - {id: windows_per_row, name: "Okien w rzędzie", value: 7, unit: "-", tolerance: 0,
     description: "Liczba okien na obwodzie w jednym rzędzie; rzędy przesunięte o pół podziałki."}
  - {id: window_row_pitch, name: "Podziałka rzędów okien", value: 13.0, unit: mm, tolerance: 0.1,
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
  - {id: cover_bottom_diameter, name: "Średnica osłonki (dół)", value: 170.0, unit: mm, tolerance: 0.3,
     description: "Osłonka lekko stożkowa."}
  - {id: cover_wall, name: "Ścianka osłonki", value: 2.5, unit: mm, tolerance: 0.1,
     description: "Grubość ścianki osłonki; przy krawędzi faza 45° gniazda do połowy ścianki."}
  - {id: cover_floor, name: "Dno osłonki", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Pełne dno osłonki — zbiera wodę z wkładu, bez podstawki (REQ-011)."}
  - {id: twist_rib_count, name: "Grzbiety twist", value: 12, unit: "-", tolerance: 0,
     description: "Spiralne grzbiety na zewnątrz osłonki (REQ-019)."}
  - {id: twist_rib_height, name: "Wysokość grzbietu twist", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Grzbiet wystaje ponad stożek bazowy; obrys = cover_top_diameter + 2 × wysokość (REQ-020)."}
  - {id: twist_angle_deg, name: "Skręt grzbietów", value: 90.0, unit: deg, tolerance: 0.5,
     description: "Obrót grzbietów od dna do krawędzi osłonki."}
  - {id: fit_clearance, name: "Luz wkład–osłonka", value: 0.5, unit: mm, tolerance: 0.05,
     description: "Luz promieniowy między wkładem a osłonką poniżej gniazda (jak doniczka v5.1.0)."}
  - {id: insert_wall, name: "Ścianka wkładu", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Grubość ścianki i lejka wkładu (normalna)."}
  - {id: insert_rim_height, name: "Kołnierz wkładu ponad osłonką", value: 3.0, unit: mm, tolerance: 0.2,
     description: "Wkład wisi na gnieździe 45° osłonki; kołnierz wystaje ponad krawędź."}
  - {id: socket_wall, name: "Ścianka gniazda", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Ścianka kolumny-gniazda tyczki na zewnątrz dna rowka gwintu."}
  - {id: wick_column_floor_gap, name: "Kolumna nad dnem osłonki", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Odstęp dna kolumny od dna osłonki (jak v5.1.0)."}
  - {id: wick_column_height, name: "Wysokość kolumny do dolin lejka", value: 33.0, unit: mm, tolerance: 0.1,
     description: "Od dna kolumny do spodu lejka przy kolumnie = nominalny poziom wody w osłonce."}
  - {id: wick_bottom_thickness, name: "Dno kolumny", value: 1.2, unit: mm, tolerance: 0.1,
     description: "Dno kolumny ze szczelinami — mech nie wypada do wody (jak v5.1.0)."}
  - {id: wick_bottom_slot_width, name: "Szczeliny w dnie kolumny", value: 1.2, unit: mm, tolerance: 0.1,
     description: "Szerokość równoległych szczelin w dnie kolumny."}
  - {id: wick_bottom_slot_pitch, name: "Podziałka szczelin dna kolumny", value: 4.0, unit: mm, tolerance: 0.1,
     description: "Odstęp osi szczelin w dnie kolumny."}
  - {id: wick_slot_width, name: "Szczelina w ściance kolumny — szerokość", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Rombowe szczeliny w ściance kolumny, w strefie wody."}
  - {id: wick_slot_height, name: "Szczelina w ściance kolumny — wysokość", value: 6.0, unit: mm, tolerance: 0.1,
     description: "Wysokość rombowej szczeliny."}
  - {id: wick_slot_count, name: "Liczba szczelin w ściance kolumny", value: 8, unit: "-", tolerance: 0,
     description: "Jeden rząd na obwodzie kolumny."}
  - {id: funnel_soil_slope_deg, name: "Spadek lejka", value: 15.0, unit: deg, tolerance: 0.5,
     description: "Lejek gładki z obu stron, jak doniczka v5.1.0 (REQ-016); spód na podporach w slicerze (REQ-017)."}
  - {id: floor_slot_count, name: "Szczeliny w lejku", value: 16, unit: "-", tolerance: 0,
     description: "Pionowe promieniowe szczeliny rozłożone równo od 0°: odpływ nadmiaru wody do osłonki, napowietrzenie."}
  - {id: floor_slot_width, name: "Szerokość szczeliny w lejku", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Szerokość szczeliny w lejku."}
  - {id: floor_slot_length, name: "Długość szczeliny w lejku", value: 15.0, unit: mm, tolerance: 0.1,
     description: "Długość promieniowa szczeliny."}
  - {id: floor_slot_inner_offset, name: "Odsunięcie szczeliny od kolumny", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Odstęp początku szczeliny od kolumny."}
  - {id: grip_notch_width, name: "Wycięcie na palce — szerokość", value: 20.0, unit: mm, tolerance: 0.2,
     description: "Dwa łukowe wycięcia w kołnierzu wkładu (90° i 270°) do wyjmowania."}
  - {id: grip_notch_depth, name: "Wycięcie na palce — głębokość", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Mniejsza niż insert_rim_height."}
  - {id: soil_surface_below_rim, name: "Poziom ziemi pod krawędzią wkładu", value: 15.0, unit: mm, tolerance: 0.5,
     description: "Nominalna powierzchnia ziemi; tu zaczyna się mech (sitko) — poniżej tylko podłoże (REQ-021)."}
  - {id: stem_outer_diameter, name: "Średnica trzonu podziemnego", value: 32.0, unit: mm, tolerance: 0.2,
     description: "Zwężony odcinek tyczki w ziemi (REQ-022); rozszerza się 45° do pole_outer_diameter pod poziomem ziemi."}
  - {id: sieve_thickness, name: "Grubość sitka", value: 2.0, unit: mm, tolerance: 0.1,
     description: "Płaskie sitko wkładane w trzon (druk na płasko), oparte na stożku pod gwintem, dociskane segmentem."}
  - {id: sieve_hole_diameter, name: "Otwory sitka", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Przepuszczają wodę, zatrzymują długie włókna sphagnum."}
  - {id: sieve_hole_pitch, name: "Podziałka otworów sitka", value: 5.0, unit: mm, tolerance: 0.1,
     description: "Siatka heksagonalna otworów."}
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
  wysokość `segment_length`. Okna-liście (REQ-023): długość
  `window_length`, szerokość `window_width`; podstawa = półkole
  Ø`window_width`, boki b·cos(π·t/2) (b = `window_width`/2) zbiegające
  się w ostry czubek u góry o półkącie atan(b·π/2 / (`window_length` − b));
  oś pochylona o `window_tilt_deg` od pionu w kierunku skrętu twistu
  osłonki. Czubek + pochylenie ≤ `max_overhang_angle_deg` (podstawa to
  „podłoga” otworu — bez ograniczenia). `windows_per_row` na obwodzie,
  rzędy co `window_row_pitch` przesunięte o pół podziałki; mostek do
  każdego sąsiada ≥ 2 × `pole_wall`; pas `window_margin` bez okien przy
  strefach gwintu.
* **Zbiornik** — jak segment (długość `reservoir_length`) bez okien; dno
  = lejek 45° wierzchołkiem w dół, ścianka `pole_wall`·√2 w pionie;
  `drip_hole_count` otworków Ø`drip_hole_diameter` (jeden w osi, reszta
  na okręgu r = 5 mm).
* **Pokrywka** — przewężenie z gwintem zewnętrznym + dysk
  Ø`pole_outer_diameter` grubości `lid_thickness`; otwór Ø`vent_hole_diameter`.
* **Osłonka** (REQ-011, REQ-019, REQ-020) — stożek Ø`cover_bottom_diameter` →
  Ø`cover_top_diameter`, wysokość `cover_height`, ścianka `cover_wall`,
  pełne dno `cover_floor`. Przy krawędzi od środka faza 45° do połowy
  ścianki = gniazdo wkładu (jak v5.1.0). Twist (REQ-019): na zewnątrz
  stożka relief promieniowy `twist_rib_height`·(1 + cos(N·(θ − φ(z))))/2,
  N = `twist_rib_count`, φ(z) = `twist_angle_deg`·z/`cover_height` —
  w dolinach ścianka = `cover_wall`, na grzbietach `cover_wall` +
  `twist_rib_height`; obrys = `cover_top_diameter` + 2·`twist_rib_height`.
  Wnętrze (stożek, gniazdo, dno) identyczne jak w v2.0.0, więc wkład i
  luz bez zmian. Grzbiety skręcone o ≤ 90° na 190 mm mają nawis ≤
  `max_overhang_angle_deg` — druk bez podpór.
* **Wkład** (REQ-024) — w pozycji złożonej: ścianka zewnętrzna =
  wnętrze osłonki − `fit_clearance` (równoległa do stożka), grubość
  `insert_wall`; przy krawędzi stożek 45° leżący na gnieździe osłonki i
  kołnierz wystający o `insert_rim_height`; dwa łukowe wycięcia na palce
  (`grip_notch_*`, 90° i 270°).
* **Lejek** (REQ-016) — gładki z obu stron jak doniczka v5.1.0: spód =
  stożek od kolumny na poziomie wody, spadek `funnel_soil_slope_deg`;
  strona ziemi równoległa, grubość normalna `insert_wall`. Spód lejka
  (nawis `90° − funnel_soil_slope_deg` = 75°) drukuje się na podporach w
  slicerze — jedyne podpory w systemie (REQ-017). `floor_slot_count`
  pionowych szczelin `floor_slot_width × floor_slot_length`, równo od 0°,
  od `floor_slot_inner_offset` za kolumną — odpływ do osłonki.
* **Trzon podziemny** (REQ-022) — u dołu przewężenie z gwintem
  zewnętrznym i fazą 45° do Ø`pole_outer_diameter` (oparcie na fazie
  gniazda wkładu), potem zwężenie 45° do Ø`stem_outer_diameter`, prosty
  trzon, rozszerzenie 45° z powrotem do Ø`pole_outer_diameter` tuż pod
  powierzchnią ziemi i gniazdo z gwintem wewnętrznym dla segmentu 1.
  Ścianki wewnętrzne równoległe do zewnętrznych (grubość normalna
  `pole_wall`). Ścianka w ziemi pełna, bez otworów (REQ-024); otwór
  trzonu jest drogą odpływu z mchu do kolumny i osłonki. Długość trzonu wynika z poziomu ziemi
  (`soil_surface_below_rim` pod kołnierzem wkładu).
* **Sitko** (REQ-021) — krążek grubości `sieve_thickness`, promień =
  promień wierzchołków gwintu wewnętrznego trzonu − `fit_clearance`, z
  otworami Ø`sieve_hole_diameter` w siatce heksagonalnej co
  `sieve_hole_pitch`. Wkłada się go od góry przez gwint; leży na stożku 45°
  pod strefą gwintu, a spód wkręconego segmentu 1 ogranicza jego
  podniesienie do `sieve_thickness` + luz osiowy. Górna powierzchnia
  sitka = poziom ziemi = dno komory mechu.
* **Kolumna = gniazdo tyczki** (REQ-007, REQ-024) — w osi, promień
  zewnętrzny = dno rowka gwintu + `socket_wall`, od
  `wick_column_floor_gap` nad dnem osłonki do stożka ziemi; spód lejka
  przy kolumnie na wysokości `wick_column_height` nad jej dnem = nominalny
  poziom wody. Wnętrze: dno `wick_bottom_thickness` z równoległymi
  szczelinami (`wick_bottom_slot_width` co `wick_bottom_slot_pitch`),
  otwór = średnica wewnętrzna tyczki, rampa 45°, u góry gwint wewnętrzny
  złącza z fazą wejścia. `wick_slot_count` rombowych szczelin
  `wick_slot_width × wick_slot_height` w ściance, w strefie wody (wkład bez
  zmian od v2.0.0). Od v4.0.0 kolumna jest tylko odpływem tyczki do
  osłonki — bez knota (REQ-024).

## Reguły

1. Każda część mieści się w `max_part_size` w każdym kierunku (REQ-004).
2. Druk bez podpór (REQ-017): nawisy ≤ `max_overhang_angle_deg` od pionu,
   brak poziomych sufitów — także w gwincie (flanki 40° od pionu). Jedyny
   wyjątek: gładki spód lejka wkładu (podpory w slicerze, jak v5.1.0).
3. Złożenie nie ma kolizji; najmniejsza szczelina gwintu =
   `thread_clearance` × sin(`thread_flank_angle_deg`).
4. Zbiornik bez okien; otworki kroplujące przelotowe.
5. Wariant niewykonalny jest odrzucany (`SpecificationError` z
   `derive_dimensions()`), nigdy dopasowywany.
6. `thread_clearance` i `fit_clearance` są zablokowane na skalę: modelu
   nie wolno skalować w slicerze (skill `print-scale-guard`).
7. Wkład: styk na gnieździe bez kolizji, luz poniżej gniazda ≥
   `fit_clearance`; spadek lejka z obu stron zmierzony na bryle =
   `funnel_soil_slope_deg` ± tolerancja, grubość stała; otwór trzonu
   przelotowy do kolumny (odpływ tyczki); szczeliny lejka i dna kolumny
   przelotowe; osłonka bez otworów; brak rurki.
8. Mech tylko nad ziemią (REQ-021): górna powierzchnia sitka = poziom
   ziemi ± tolerancja, segment 1 nad sitkiem; sitko przechodzi przez gwint
   gniazda trzonu, leży na stożku i jest dociskane segmentem; trzon w ziemi
   ma średnicę `stem_outer_diameter` (REQ-022).
9. Okna-liście (REQ-023): każde przelotowe, nawis ścianek okien ≤
   `max_overhang_angle_deg` (zmierzony na bryle); trzon w ziemi bez
   otworów (REQ-024).
10. Osłonka twist: nachylenie grzbietu atan(pochylenie ścianki +
    `twist_rib_height` · `twist_rib_count` · `twist_angle_deg` [rad] /
    (2 · `cover_height`)) ≤ `max_overhang_angle_deg` (górne oszacowanie
    nawisu grzbietu).
11. Plik OpenSCAD (REQ-025): jeden plik `.scad` bez bibliotek, generowany
    ze specyfikacji. W Customizerze wyłącznie: `window_length`,
    `window_width`, `window_tilt_deg`, `windows_per_row`,
    `window_row_pitch`, `twist_rib_count`, `twist_rib_height`,
    `twist_angle_deg` oraz wybór części; reszta w sekcji `[Hidden]`. Reguły
    wykonalności wyglądu (pkt 5, 9, 10, mostek okien, `max_part_size`)
    jako `assert()` z komunikatem jak `derive_dimensions()`. Domyślny
    wygląd renderowany w OpenSCAD zgadza się z modelem Build123d. Plik
    powstaje na żądanie komendą `openscad` — nie jest częścią `all` ani
    `release`.

## Oczekiwane wyniki

Raport `output/moss-pole-planter/reports/validation-report.json`, checki
zmierzone na bryłach: `pole_outer_diameter`, `segment_length`,
`cover_outline_diameter`, `cover_height`, `cover_twist_ribs`,
`cover_min_wall`, `parts_fit_with_margin`,
`drip_holes_open`, `reservoir_water_volume`, `insert_seated_in_cover`,
`funnel_soil_side_slope`, `funnel_smooth_underside`,
`insert_supports_only_under_funnel`, `pole_drains_to_cover` (z wodą w osłonce, ml),
`segment_leaf_windows`, `stem_solid_wall`,
`cover_holds_drainage`, `insert_socket_thread_fits`, `soil_volume`,
`stem_outer_diameter`, `stem_socket_thread_fits`, `moss_above_soil`,
`sieve_fits_and_retained`, `sieve_holes_open`,
`assembly_no_interference`,
`thread_fit_clearance`, `all_parts_printable_without_supports`,
`parts_single_valid_solid`. Eksport: STEP + STL każdej części w orientacji
druku (osłonka, wkład, trzon, sitko, segment, zbiornik, pokrywka) i STEP złożenia.
Na żądanie (`cli openscad`, poza `all`/`release`):
`openscad/moss-pole-planter.scad` + `README.md` (MakerWorld) i
`openscad/openscad-report.json` z porównaniem z Build123d.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py moss-pole-planter` = OK.
* Pipeline `all` kończy się `status: passed`.
