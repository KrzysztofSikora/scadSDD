# Specyfikacja modelu CAD: Doniczka samonawadniająca (system)

> **Ten plik jest źródłem prawdy dla wymagań.** Nie zmieniaj wartości,
> tolerancji ani reguł bez wyraźnego polecenia człowieka. Zobacz
> `.claude/CLAUDE.md` oraz `specs/planter/constraints.md` i
> `specs/planter/decisions.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Self-Watering Planter             |
| Identyfikator modelu  | `self-watering-planter-001`       |
| Wersja specyfikacji   | `3.0.0`                           |
| Jednostki             | milimetry (mm)                    |
| Materiał / proces     | PETG, FDM, dysza 0.4 mm, stół 220×220 mm, bez podpór |

**v3.0.0** (polecenie użytkownika): doniczka składa się z **dokładnie
dwóch** drukowanych części. Osobna płyta dna z v2 została usunięta; dno
jest zintegrowane z wkładem jako zespół płytkich miseczek 45°, z których
każda spływa do własnej kolumny knotowej (druk bez podpór, dno wznosi się
~13 mm zamiast ~50 mm lejka v1). Geometria funkcjonalna jest oddzielona od
dekoracyjnej: wzory zewnętrzne (żeberka, fale, romby) to wymienne moduły,
które nie wpływają na działanie systemu ani dopasowanie wkładu. Patrz
`decisions.md` („v3.0.0”).

## Opis funkcjonalny

Doniczka samonawadniająca do druku 3D, zaprojektowana jako **generyczny
system**: konstrukcja (reguły poniżej) jest wspólna dla wszystkich
doniczek, a każdy **wariant** wybiera wyłącznie:

* **rozmiar** — średnicę zewnętrzną `outer_diameter` i wysokość po
  złożeniu `height`,
* **wzór dekoracyjny** zewnętrznej ścianki zbiornika — moduł z
  `src/cad_project/planter/patterns.py`: `smooth`, `spiral_ribs`, `waves`,
  `diamonds`.

Doniczka składa się z **dwóch części**:

1. **Zbiornik** (zewnętrzna doniczka, zbiornik na wodę) =
   *powłoka funkcjonalna* (dno, ścianka, 45° gniazdo wkładu, wytłoczone
   oznaczenie `<wariant> v<wersja>`) ∪ *warstwa dekoracyjna* (gładkie pasy
   + relief wzoru, wyłącznie w strefie dekoracyjnej na zewnątrz ścianki
   funkcjonalnej) − fazowania krawędzi.
2. **Wkład** (wyjmowany, na ziemię i roślinę) z **zintegrowanym dnem**:
   płytkie miseczki 45° nad kolumnami knotowymi Ø14 (ziemia w kolumnach
   stoi w wodzie i podciąga ją kapilarnie), szczeliny napowietrzające w
   miseczkach, rombowe szczeliny w kolumnach, wbudowana rurka do
   dolewania (fazowany wlot), dwa wycięcia na palce w kołnierzu.

Wkład wisi na gnieździe zbiornika; kolumny kończą się 2 mm nad jego dnem.
Kształt przekroju: wyłącznie okrągły.

## Parametry

Maszynowym źródłem prawdy jest [`specs/planter/parameters.yaml`](parameters.yaml).

### Stałe reguły systemu — funkcjonalne

| Nazwa | ID techniczne | Wartość | Jednostka | Tolerancja |
|---|---|---|---|---|
| Grubość ścianki | `wall_thickness` | 2.0 | mm | ±0.1 |
| Grubość dna zbiornika | `floor_thickness` | 2.0 | mm | ±0.1 |
| Luz promieniowy wkład/zbiornik | `fit_clearance` | 0.5 | mm | ±0.05 |
| Kołnierz wkładu ponad zbiornikiem | `insert_rim_height` | 3.0 | mm | ±0.2 |
| Maks. kąt nawisu (od pionu) | `max_overhang_angle_deg` | 45 | ° | 0 |
| Średnica kolumn knotowych | `wick_column_diameter` | 14.0 | mm | ±0.1 |
| Docelowy rozstaw kolumn | `wick_column_pitch` | 25.0 | mm | 0 |
| Odstęp kolumn od ścianki (i rurki) | `wick_column_wall_margin` | 1.0 | mm | 0 |
| Prześwit kolumn nad dnem | `wick_column_floor_gap` | 2.0 | mm | ±0.2 |
| Wysokość kolumn (do miseczek) | `wick_column_height` | 20.0 | mm | ±0.2 |
| Szczeliny kolumn (romb): szer. × wys. × liczba/kolumnę | `wick_slot_width` / `wick_slot_height` / `wick_slot_count` | 2.0 × 10.0 × 4 | mm / szt. | ±0.1 / ±0.2 / 0 |
| Szczeliny miseczek: szer. × dł. × odsunięcie × liczba/miseczkę | `floor_slot_width` / `floor_slot_length` / `floor_slot_inner_offset` / `floor_slot_count_per_cup` | 2.0 × 5.0 × 1.5 × 6 | mm / szt. | ±0.1 / ±0.2 / ±0.2 / 0 |
| Średnica wewnętrzna rurki do dolewania | `fill_tube_inner_diameter` | 12.0 | mm | ±0.2 |
| Odsunięcie otworu rurki od ścianki | `fill_tube_wall_margin` | 1.0 | mm | ±0.1 |
| Fazowanie wlotu rurki | `fill_tube_mouth_chamfer` | 1.2 | mm | ±0.1 |
| Fazowanie krawędzi widocznych | `edge_chamfer` | 0.6 | mm | ±0.05 |
| Wycięcia na palce: cięciwa × głębokość | `grip_notch_width` / `grip_notch_depth` | 20.0 × 2.0 | mm | ±0.5 / ±0.1 |
| Oznaczenie: wysokość znaków × wytłoczenie | `label_text_height` / `label_emboss_height` | 6.0 × 0.6 | mm | 0 / ±0.05 |
| Min. głębokość ziemi | `min_soil_depth` | 40.0 | mm | 0 |
| Zakres średnicy wariantu | `outer_diameter_min` / `outer_diameter_max` | 80.0 – 200.0 | mm | 0 |
| Zakres wysokości wariantu | `height_min` / `height_max` | 80.0 – 250.0 | mm | 0 |
| Stół drukarki | `printer_bed_size` | 220.0 | mm | 0 |
| Tolerancja walidacji średnicy zewn. | `outer_diameter_tolerance` | – | mm | ±0.3 |
| Tolerancja walidacji wysokości | `height_tolerance` | – | mm | ±0.2 |
| Gęstość PETG | `material_density` | 1.27e-6 | kg/mm³ | 0 |

### Stałe reguły systemu — dekoracyjne

| Nazwa | ID techniczne | Wartość | Jednostka | Tolerancja |
|---|---|---|---|---|
| Głębokość strefy dekoracyjnej | `decor_zone_depth` | 1.5 | mm | 0 |
| Gładkie pasy oprawiające wzór | `texture_band_height` | 4.0 | mm | ±0.2 |

### Warianty

| ID | Średnica zewn. | Wysokość | Wzór |
|---|---|---|---|
| `medium` (domyślny) | 140.0 mm | 130.0 mm | `spiral_ribs`: głębokość 1.2 mm, 24 żeberka, skręt 60° |
| `medium-waves` | 140.0 mm | 130.0 mm | `waves`: głębokość 1.5 mm, 18 fal, bez skrętu |
| `medium-diamonds` | 140.0 mm | 130.0 mm | `diamonds`: głębokość 1.0 mm, 16 + 16 żeberek, skręt ±50° |

Trzy warianty `medium*` mają identyczną geometrię funkcjonalną — wkład
każdego pasuje do zbiornika każdego (sprawdza to test). Nowy wariant =
nowy wpis w `variants`; nowy wzór = nowy moduł w `patterns.py`.

### Dosłowna kopia `parameters.yaml`

Blok poniżej musi być identyczny z `parameters.yaml` (sprawdza to
`tests/planter/test_spec_compliance.py` parserem YAML):

```yaml
project:
  name: "Self-Watering Planter"
  model_id: "self-watering-planter-001"
  spec_version: "3.0.0"
  units: "mm"

parameters:
  - id: wall_thickness
    name: "Grubość ścianki"
    value: 2.0
    unit: mm
    tolerance: 0.1
    description: >
      Grubość ścianek zbiornika i wkładu (5 obrysów przy dyszy 0.4mm).
      Faktura jest dodawana na zewnątrz tej ścianki, nigdy jej nie
      pocienia.

  - id: floor_thickness
    name: "Grubość dna zbiornika"
    value: 2.0
    unit: mm
    tolerance: 0.1
    description: >
      Grubość dna zbiornika na wodę.

  - id: fit_clearance
    name: "Luz promieniowy wkład/zbiornik"
    value: 0.5
    unit: mm
    tolerance: 0.05
    description: >
      Luz promieniowy między zewnętrzną ścianką wkładu a wewnętrzną
      ścianką zbiornika (na stronę).

  - id: insert_rim_height
    name: "Wysokość kołnierza wkładu ponad zbiornikiem"
    value: 3.0
    unit: mm
    tolerance: 0.2
    description: >
      O ile górna krawędź wkładu wystaje ponad górną krawędź zbiornika po
      złożeniu. Wysokość zbiornika = height (wariantu) - insert_rim_height.

  - id: max_overhang_angle_deg
    name: "Maksymalny kąt nawisu"
    value: 45.0
    unit: deg
    tolerance: 0
    description: >
      Maksymalny kąt powierzchni skierowanej w dół, mierzony od pionu,
      drukowalny bez podpór (FDM), w orientacji druku każdej części.
      Gniazdo kołnierza, fazowania i skręt faktury muszą go spełniać.

  - id: wick_column_diameter
    name: "Średnica zewnętrzna kolumn knotowych"
    value: 14.0
    unit: mm
    tolerance: 0.1
    description: >
      Zewnętrzna średnica każdej z kolumn knotowych pod dnem wkładu
      (ścianka wall_thickness, wnętrze Ø10 mm wypełnione ziemią).

  - id: wick_column_pitch
    name: "Docelowy rozstaw kolumn knotowych"
    value: 25.0
    unit: mm
    tolerance: 0
    description: >
      Docelowa odległość między sąsiednimi kolumnami. Kolumny leżą na
      środku i na koncentrycznych pierścieniach (skrajny pierścień przy
      ściance); liczba kolumn na pierścieniu = round(obwód / rozstaw),
      zmniejszana, aż kolumny ominą rurkę do dolewania.

  - id: wick_column_wall_margin
    name: "Odstęp kolumn od ścianki wkładu"
    value: 1.0
    unit: mm
    tolerance: 0
    description: >
      Odległość zewnętrznej powierzchni skrajnych kolumn od wewnętrznej
      powierzchni ścianki wkładu.

  - id: wick_column_floor_gap
    name: "Prześwit kolumny nad dnem zbiornika"
    value: 2.0
    unit: mm
    tolerance: 0.2
    description: >
      Odległość dolnych krawędzi kolumn knotowych od wewnętrznej
      powierzchni dna zbiornika.

  - id: wick_column_height
    name: "Wysokość pionowej części kolumny knotowej"
    value: 20.0
    unit: mm
    tolerance: 0.2
    description: >
      Wysokość pionowej części kolumn knotowych, od ich dolnej krawędzi do
      początku miseczek dna. Nominalny poziom wody = góra kolumn
      (wick_column_floor_gap + wick_column_height nad dnem zbiornika).

  - id: wick_slot_width
    name: "Szerokość szczelin kolumny knotowej"
    value: 2.0
    unit: mm
    tolerance: 0.1
    description: >
      Szerokość (w najszerszym miejscu) rombowych szczelin w ściankach
      kolumn knotowych. Romb zamiast prostokąta: brak poziomego nawisu
      nad szczeliną.

  - id: wick_slot_height
    name: "Wysokość szczelin kolumny knotowej"
    value: 10.0
    unit: mm
    tolerance: 0.2
    description: >
      Wysokość rombowych szczelin w ściance kolumny knotowej.

  - id: wick_slot_count
    name: "Liczba szczelin kolumny knotowej"
    value: 4
    unit: szt.
    tolerance: 0
    description: >
      Liczba szczelin rozmieszczonych równomiernie na obwodzie każdej
      kolumny.

  - id: fill_tube_inner_diameter
    name: "Średnica wewnętrzna rurki do dolewania"
    value: 12.0
    unit: mm
    tolerance: 0.2
    description: >
      Wewnętrzna średnica pionowej rurki do dolewania wody, wbudowanej w
      ściankę wkładu (od górnej krawędzi do dna, przez miseczki do
      zbiornika).
      Ścianka rurki = wall_thickness.

  - id: fill_tube_wall_margin
    name: "Odsunięcie otworu rurki od ścianki wkładu"
    value: 1.0
    unit: mm
    tolerance: 0.1
    description: >
      Odległość otworu rurki do dolewania od wewnętrznej powierzchni
      ścianki wkładu (rurka zachodzi na ściankę, ale nie styka się z nią
      stycznie — unika zdegenerowanych operacji boolowskich w OCCT).

  - id: fill_tube_mouth_chamfer
    name: "Fazowanie wlotu rurki do dolewania"
    value: 1.2
    unit: mm
    tolerance: 0.1
    description: >
      Fazowanie 45 deg górnej krawędzi otworu rurki — ułatwia celowanie
      strumieniem wody.

  - id: floor_slot_width
    name: "Szerokość szczelin w miseczkach dna"
    value: 2.0
    unit: mm
    tolerance: 0.1
    description: >
      Szerokość promieniowych szczelin w ściankach miseczek dna (woda i
      powietrze przechodzą, ziemia nie wysypuje się).

  - id: floor_slot_length
    name: "Długość szczelin w miseczkach dna"
    value: 5.0
    unit: mm
    tolerance: 0.2
    description: >
      Promieniowa długość (w rzucie z góry) szczelin w miseczce, liczona
      od jej kolumny.

  - id: floor_slot_inner_offset
    name: "Odsunięcie szczelin miseczki od kolumny"
    value: 1.5
    unit: mm
    tolerance: 0.2
    description: >
      Odległość wewnętrznego końca szczeliny od zewnętrznej powierzchni
      kolumny, nad którą leży miseczka.

  - id: floor_slot_count_per_cup
    name: "Liczba szczelin na miseczkę"
    value: 6
    unit: szt.
    tolerance: 0
    description: >
      Docelowa liczba promieniowych szczelin w każdej miseczce. Szczeliny,
      które wyszłyby poza obszar własnej miseczki, w ściankę wkładu lub w
      rurkę do dolewania, są pomijane.

  - id: edge_chamfer
    name: "Fazowanie krawędzi widocznych"
    value: 0.6
    unit: mm
    tolerance: 0.05
    description: >
      Fazowanie 45 deg: dolna i górna zewnętrzna krawędź zbiornika (dolna
      kompensuje też "stopę słonia") i górna wewnętrzna krawędź wkładu.

  - id: texture_band_height
    name: "Wysokość gładkich pasów faktury"
    value: 4.0
    unit: mm
    tolerance: 0.2
    description: >
      Gładki pas pełnej średnicy na dole i na górze zbiornika, oprawiający
      wzór (wzór kończy się na pasach; górny pas zaczyna się stożkiem 45
      deg, bez nawisu). Dotyczy każdego wzoru z reliefem.

  - id: grip_notch_width
    name: "Szerokość wycięć na palce w kołnierzu"
    value: 20.0
    unit: mm
    tolerance: 0.5
    description: >
      Cięciwa dwóch łukowych wycięć w kołnierzu wkładu (naprzeciw siebie,
      90 deg od rurki), ułatwiających wyjęcie wkładu.

  - id: grip_notch_depth
    name: "Głębokość wycięć na palce"
    value: 2.0
    unit: mm
    tolerance: 0.1
    description: >
      Głębokość wycięć, mniejsza niż insert_rim_height — gniazdo
      stożkowe pozostaje nienaruszone.

  - id: label_text_height
    name: "Wysokość znaków oznaczenia"
    value: 6.0
    unit: mm
    tolerance: 0
    description: >
      Wysokość tekstu "<wariant> v<spec_version>" wytłoczonego na
      wewnętrznym dnie zbiornika (identyfikowalność wydania).

  - id: label_emboss_height
    name: "Wysokość wytłoczenia oznaczenia"
    value: 0.6
    unit: mm
    tolerance: 0.05
    description: >
      Wysokość wytłoczenia tekstu ponad wewnętrzne dno zbiornika; mniejsza
      niż wick_column_floor_gap.

  - id: min_soil_depth
    name: "Minimalna głębokość ziemi"
    value: 40.0
    unit: mm
    tolerance: 0
    description: >
      Minimalna odległość od najwyższego punktu dna (grzbietu między
      miseczkami) do górnej krawędzi wkładu. Wariant, który jej nie
      spełnia, jest odrzucany.

  - id: outer_diameter_min
    name: "Minimalna średnica zewnętrzna wariantu"
    value: 80.0
    unit: mm
    tolerance: 0
    description: >
      Dolna granica outer_diameter dowolnego wariantu.

  - id: outer_diameter_max
    name: "Maksymalna średnica zewnętrzna wariantu"
    value: 200.0
    unit: mm
    tolerance: 0
    description: >
      Górna granica outer_diameter dowolnego wariantu (stół 220mm minus
      margines na skirt/brim).

  - id: height_min
    name: "Minimalna wysokość wariantu"
    value: 80.0
    unit: mm
    tolerance: 0
    description: >
      Dolna granica height (wysokość po złożeniu) dowolnego wariantu.

  - id: height_max
    name: "Maksymalna wysokość wariantu"
    value: 250.0
    unit: mm
    tolerance: 0
    description: >
      Górna granica height (wysokość po złożeniu) dowolnego wariantu.

  - id: printer_bed_size
    name: "Rozmiar stołu drukarki"
    value: 220.0
    unit: mm
    tolerance: 0
    description: >
      Bok kwadratowego stołu drukarki. Średnica zewnętrzna wariantu musi
      się na nim mieścić.

  - id: decor_zone_depth
    name: "Głębokość strefy dekoracyjnej"
    value: 1.5
    unit: mm
    tolerance: 0
    description: >
      Promieniowa grubość strefy na zewnątrz ścianki funkcjonalnej
      zbiornika, w której żyje wzór dekoracyjny. Ścianka funkcjonalna ma
      zewnętrzny promień outer_diameter/2 - decor_zone_depth niezależnie od
      wzoru, więc zmiana wzoru nie zmienia wnętrza zbiornika ani wkładu.
      Głębokość reliefu każdego wzoru <= decor_zone_depth.

  - id: outer_diameter_tolerance
    name: "Tolerancja średnicy zewnętrznej"
    value: 0.0
    unit: mm
    tolerance: 0.3
    description: >
      Tolerancja walidacji zmierzonej średnicy zewnętrznej zbiornika
      względem outer_diameter wariantu (pole value nieużywane).

  - id: height_tolerance
    name: "Tolerancja wysokości"
    value: 0.0
    unit: mm
    tolerance: 0.2
    description: >
      Tolerancja walidacji zmierzonej wysokości po złożeniu względem
      height wariantu (pole value nieużywane).

  - id: material_density
    name: "Gęstość materiału (PETG)"
    value: 1.27e-6
    unit: kg/mm^3
    tolerance: 0
    description: >
      Gęstość PETG (1.27 g/cm^3), używana wyłącznie do szacunkowej masy
      (przy 100% wypełnieniu).

default_variant: medium

variants:
  - id: medium
    description: "Średnia doniczka, spiralne żeberka."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: spiral_ribs
      depth: 1.2
      count: 24
      twist_deg: 60.0

  - id: medium-waves
    description: "Średnia doniczka, pionowe fale."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: waves
      depth: 1.5
      count: 18
      twist_deg: 0.0

  - id: medium-diamonds
    description: "Średnia doniczka, romby (dwa przeciwne skręty żeberek)."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: diamonds
      depth: 1.0
      count: 16
      twist_deg: 50.0
```

## Geometria

Obie części są budowane w **pozycji złożonej** (wspólna oś Z, Z=0 = spód
zbiornika). Oznaczenia: `D` = outer_diameter, `H` = height, `w` =
wall_thickness, `c` = edge_chamfer, `b` = texture_band_height, `t` =
głębokość wzoru, `z` = decor_zone_depth.

### Geometria funkcjonalna (niezależna od wzoru)

1. `R_wall = D/2 − z` (zewnętrzna powierzchnia ścianki funkcjonalnej),
   `R_in = R_wall − w`, `R_seat = R_in + w/2`, `H_res = H − insert_rim_height`.
2. `R_ins = R_in − fit_clearance`, `R_ins_in = R_ins − w`,
   `Z_seat = H_res − (R_seat − R_ins)`.
3. Rurka do dolewania: promień zewn. `fill_tube_inner_diameter/2 + w`, oś
   na promieniu `R_ins_in − fill_tube_wall_margin −
   fill_tube_inner_diameter/2` (kąt 0°).
4. **Układ kolumn** (`wick_column_layout`): kolumna na osi (jeśli nie
   koliduje z rurką) + `K = round(r_lim / pitch)` koncentrycznych
   pierścieni, `r_lim = R_ins_in − R_col − wick_column_wall_margin`;
   pierścień k na promieniu `r_lim·k/K`, liczba kolumn
   `round(2π·r_k / pitch)`, przesunięta o pół podziałki, zmniejszana, aż
   kolumny ominą rurkę (odstęp `R_col + rurka + margin`).
5. `Z_cb = floor_thickness + wick_column_floor_gap`,
   `Z_cup = Z_cb + wick_column_height` (dno miseczek = nominalny poziom
   wody).
6. **Dno miseczkowe**: dolna powierzchnia = dolna obwiednia stożków 45°
   startujących z promienia `R_col` nad każdą kolumną na `Z_cup`; górna
   (od strony ziemi) = to samo dla stożków z promienia `R_col − w`,
   podniesionych o `w·(√2 − 1)` (grubość normalna `w`). Maksymalne
   wzniesienie liczone próbkowaniem odległości do najbliższej kolumny
   (siatka 0.5 mm): `floor_outer_rise`, `floor_inner_rise`;
   `Z_floor_top = Z_cup + floor_inner_rise`,
   `soil_depth = H − Z_floor_top`.

### Zbiornik

1. Powłoka funkcjonalna: walec `R_wall × H_res` minus wnętrze (dno
   `floor_thickness`, ścianka `R_in` do `H_res − w/2`, fazowanie 45° do
   `R_seat`) + oznaczenie wytłoczone o `label_emboss_height` na dnie.
2. Warstwa dekoracyjna (tylko `R_wall − 0.5 … D/2`, zachodzi 0.5 mm w
   litą ściankę): `smooth` = pełny pierścień do `D/2`; wzór z reliefem =
   pasy pełnej średnicy `0…b` i od `z1 + t` do góry (`z1 = H_res − b − t`,
   przejście stożkiem 45°) + relief modułu od `b` do `z1`, przycięty do
   strefy, z wierzchołkiem 0.02 mm poniżej `D/2`.
3. Fazowanie `c` dolnej i górnej krawędzi zewnętrznej.

### Wkład

1. Bryła zewnętrzna: obwiednia (ścianka `R_ins` od `Z_cup` do `Z_seat`,
   stożek 45° do `R_seat` na `H_res`, kołnierz `R_seat` do `H`) przycięta
   od dołu dnem miseczkowym, + kolumny `R_col` od `Z_cb`.
2. Wnętrze: tuleja `R_ins_in` (fazowanie `c` górnej krawędzi) nad górną
   powierzchnią dna miseczkowego + otwory kolumn `R_col − w` otwarte od
   dołu.
3. Rurka do dolewania przycięta bryłą zewnętrzną (opiera się na dnie),
   otwór na całej wysokości do zbiornika, wlot fazowany 45°.
4. `wick_slot_count` rombowych szczelin w każdej kolumnie (środek na
   `Z_cb + wick_column_height/2`).
5. Szczeliny miseczek: `floor_slot_count_per_cup` promieniowych,
   pionowych szczelin na miseczkę (od `R_col + floor_slot_inner_offset`,
   długość `floor_slot_length`); pomijane, jeśli wyszłyby z obszaru
   własnej miseczki, w ściankę albo w rurkę.
6. Dwa łukowe wycięcia na palce w kołnierzu (90° i 270°).

### Orientacja druku i eksport

* Zbiornik drukuje się na dnie; wkład — pionowo, stojąc na dolnych
  krawędziach kolumn knotowych (miseczki 45° rosną z kolumn).
* STEP: obie części w pozycji złożonej (otwarte razem = złożenie). STL:
  każda część w orientacji druku, leżąca na Z=0.

### Woda i ziemia

Nominalny poziom wody = `Z_cup`. Pojemność wody = wnętrze zbiornika od dna
do `Z_cup` minus kolumny (ścianki + ziemia) i oznaczenie. Objętość ziemi
= wnętrze wkładu nad dnem miseczkowym (z otworami kolumn) minus rurka.
Obie liczby są **mierzone na zbudowanej geometrii**.

## Reguły

1. `outer_diameter_min ≤ D ≤ outer_diameter_max` i `D ≤ printer_bed_size`.
2. `height_min ≤ H ≤ height_max`.
3. Wzór z reliefem: `0 < t ≤ decor_zone_depth`, warunki modułu (np.
   `count ≥ 3`, głębokość żeberka < jego promień, `diamonds` wymaga
   skrętu), kąt helisy na `D/2` liczony na wysokości reliefu
   `≤ max_overhang_angle_deg`.
4. Co najmniej jedna kolumna; kolumny w ściance wkładu i z dala od rurki.
5. `soil_depth ≥ min_soil_depth`; dno miseczkowe poniżej `Z_seat`.
6. `wick_slot_height < wick_column_height`; `label_emboss_height <
   wick_column_floor_gap`; `grip_notch_depth < insert_rim_height`;
   oznaczenie mieści się na dnie.
7. Każda powierzchnia obu części skierowana w dół (poza stołem), w
   orientacji druku, ma kąt od pionu `≤ max_overhang_angle_deg` —
   **mierzone na bryle**.
8. Części w pozycji złożonej nie przenikają się; otwór rurki jest drożny.
9. **Wzór nie zmienia geometrii funkcjonalnej**: zbiornik wewnątrz
   `R_wall − 0.6` jest identyczny z samą powłoką funkcjonalną —
   **mierzone na bryle**, dla każdego wariantu.

## Oczekiwane wyniki (wariant `medium`)

| Wielkość | Wartość oczekiwana |
|---|---|
| Liczba części / brył | 2 / 1 + 1 (zbiornik, wkład) |
| Średnica zewnętrzna zbiornika | 140.0 ± 0.3 mm |
| Wysokość po złożeniu | 130.0 ± 0.2 mm |
| Wysokość zbiornika | 127.0 mm |
| Średnica ścianki funkcjonalnej / wnętrza zbiornika | 137.0 / 133.0 mm |
| Średnica zewn. / wewn. wkładu | 132.0 / 128.0 mm |
| Kolumny knotowe | 19 × Ø14 mm, dół na Z=4.0, miseczki od Z=24.0 |
| Wzniesienie dna (zewn.) | ~13.0 mm |
| Głębokość ziemi | ~90.2 mm |

## Wyjście

`python -m cad_project.planter.cli all --variant <id>` zapisuje do
`output/planter/<id>/`: `step/{reservoir,insert}.step`,
`stl/{reservoir,insert}.stl`, `previews/{reservoir,insert,assembly,
assembly-exploded,assembly-section,section-diagram}.png`,
`reports/validation-report.json`, `logs/build.log`.

`section-diagram.png` to przekrój 2D wycięty z rzeczywistej geometrii
(prawa połowa przez rurkę, lewa przez kolumny), z wodą, ziemią i opisem
działania mechanizmu.

`release` dodatkowo archiwizuje komplet plików w
`output/planter/releases/v<spec_version>/<id>/` z `manifest.json`.

## Definition of Done

* Spec, `parameters.yaml` i kopia w tym pliku są zgodne (test).
* `python -m cad_project.planter.cli all` kończy się kodem 0, raport ma
  `status: passed`, wszystkie `checks` przechodzą.
* Dokładnie dwie części, każda jest pojedynczą poprawną bryłą,
  drukowalną bez podpór w swojej orientacji druku (sprawdzone na bryle);
  części nie przenikają się; wzór nie zmienia geometrii funkcjonalnej.
* `pytest tests/planter`, `ruff check`, `mypy src` przechodzą.
