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
| Wersja specyfikacji   | `5.6.0`                           |
| Jednostki             | milimetry (mm)                    |
| Materiał / proces     | PETG, FDM, dysza 0.4 mm, stół 220×220 mm, bez podpór |

**v5.6.0** (polecenie użytkownika): Rose Bloom z **teksturą płatków** —
delikatne żyłki od nasady do brzegu na zewnętrznej ścianie płatka (tylko
dokładają materiału); STL do druku z teksturą łączony na siatce, STEP
gładki. Patrz „Formy zbiornika” i `decisions.md` („v5.6.0”).

**v5.5.0** (polecenie użytkownika): nowa **forma osłonki** „Rose Bloom”
(wariant `rose-bloom`) — gładki kubek funkcjonalny pod istniejący wkład
(okrągły otwór, gładka ścianka, płaskie zamknięte dno) otoczony 3
warstwami po 5 prawdziwych płatków-arkuszy 3D o realnej grubości z jednego
parametrycznego modułu płatka; jedna bryła. Wkład i istniejące warianty bez
zmian (poza etykietą wersji na dnie). Patrz „Formy zbiornika” i
`decisions.md` („v5.5.0”).

**v5.4.0** (polecenie użytkownika): nowa **forma osłonki** „Rose”
(wariant `rose`) — realistyczne, subtelne płatki róży: zachodzące
spiralnie (uniesiona krawędź płatka na sąsiednim, ukośne krawędzie),
wypukłe, z brzegiem odchylonym na zewnątrz i drobnymi prążkami. Wkład i
istniejące warianty bez zmian (poza etykietą wersji na dnie). Patrz
„Formy zbiornika” i `decisions.md` („v5.4.0”).

**v5.3.0** (polecenie użytkownika): nowa **forma osłonki** „Petal Crown”
(wariant `petal-crown`) — kielich kwiatu z 3 rzędów po 5 zachodzących
płatków z żyłkami; górny rząd tworzy koronę płatków ponad zbiornikiem
wokół rantu wkładu. Wkład bez zmian, istniejące warianty bez zmian (poza
etykietą wersji na dnie). Patrz „Formy zbiornika” i `decisions.md`
(„v5.3.0”).

**v5.1.0** (polecenie użytkownika): nowa **forma osłonki** „Organic Bowl”
(wariant `organic-bowl`) — kulista misa (jak na zdjęciu referencyjnym:
wypukła od płaskiej podstawy do rantu) ze spiralnymi żłobieniami, w
pełni zgodna z niezmienionym wkładem. Istniejące warianty bez zmian.
Patrz „Formy zbiornika” niżej i `decisions.md` („v5.1.0”).

**v5.2.0** (polecenie użytkownika; robocze 5.1.1, niewydane): osłonka `organic-bowl` **bez
zewnętrznego rantu** — kulista ścianka płynnie do otworu z zaokrągloną
krawędzią, spiralna tekstura (48 żłobień) do samej krawędzi, gładki STL.
Wkład i pozostałe warianty bez zmian (poza etykietą wersji na dnie).

**v5.0.0** (polecenie użytkownika): lejek (dno wkładu) jest **gładki z
obu stron** — gładki stożek 15°; spód lejka drukuje się na podporach w
slicerze (jedyne podpory w systemie). Reszta bez zmian. Patrz
`decisions.md` („v5.0.0”), REQ-021.

**v4.0.0** (wybory użytkownika): **jeden knot** (kolumna 10 mm wysoka,
Ø skalowana z doniczką, maks. 50 mm) pod lejkiem o delikatnym kącie —
**gładkim od strony ziemi** (stożek ~15°), z fałdami 45° tylko od spodu,
więc drukuje się bez podpór i traci tylko kilka mm wysokości (v3 miała 19
knotów). Patrz `decisions.md` („v4.0.0”) i `requirements.yaml`
(REQ-015 – REQ-019).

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
2. **Wkład** (wyjmowany, na ziemię i roślinę) ze **zintegrowanym lejkiem**:
   gładki z obu stron stożek o delikatnym spadku do **jednej**
   centralnej kolumny knotowej (Ø50 dla `medium`, zamkniętej od dołu dnem
   z wąskimi szczelinami 1.2 mm; ziemia w kolumnie stoi w wodzie i podciąga
   ją kapilarnie, ale nie wypada do zbiornika), spód lejka drukowany na
   podporach, otwory poprzeczne w lejku, rombowe szczeliny w
   kolumnie, wbudowana rurka do dolewania (fazowany wlot), dwa wycięcia na
   palce w kołnierzu.

Wkład wisi na gnieździe zbiornika; kolumna kończy się 2 mm nad jego dnem.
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
| Średnica kolumny knotowej (jedna): maks. / min. | `wick_column_diameter_max` / `wick_column_diameter_min` | 50.0 / 25.0 | mm | ±0.1 / 0 |
| Odstęp kolumny od rurki | `wick_column_wall_margin` | 1.0 | mm | 0 |
| Spadek lejka (gładki z obu stron) | `funnel_radial_slope_deg` | 15.0 | ° | ±0.5 |
| Prześwit kolumny nad dnem | `wick_column_floor_gap` | 2.0 | mm | ±0.2 |
| Wysokość kolumny (do dolin lejka) | `wick_column_height` | 10.0 | mm | ±0.2 |
| Dno kolumny: grubość × szczeliny (szer., rozstaw) | `wick_bottom_thickness` / `wick_bottom_slot_width` / `wick_bottom_slot_pitch` | 1.2 × 1.2 co 4.0 | mm | ±0.1 / ±0.1 / 0 |
| Szczeliny kolumny (romb): szer. × wys. × liczba | `wick_slot_width` / `wick_slot_height` / `wick_slot_count` | 2.0 × 6.0 × 8 | mm / szt. | ±0.1 / ±0.2 / 0 |
| Otwory poprzeczne lejka: szer. × dł. × odsunięcie × liczba | `floor_slot_width` / `floor_slot_length` / `floor_slot_inner_offset` / `floor_slot_count` | 2.0 × 15.0 × 3.0 × 16 | mm / szt. | ±0.1 / ±0.2 / ±0.2 / 0 |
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
| `organic-bowl` | 140.0 mm (interfejs wkładu); brzusiec 180.0 mm | 130.0 mm | forma `organic_bowl` — patrz niżej |
| `petal-crown` | 140.0 mm (interfejs wkładu); kielich Ø116 → Ø150, płatki do Ø160 | 130.0 mm; korona płatków do 139 mm | forma `petal_crown` — patrz niżej |
| `rose` | 140.0 mm (interfejs wkładu); kielich Ø116 → Ø148, płatki do Ø166 | 130.0 mm; korona płatków do 141 mm | forma `rose` — patrz niżej |
| `rose-bloom` | 140.0 mm (interfejs wkładu); kubek Ø116 → Ø148, płatki do Ø~193 | 130.0 mm; płatki warstwy C do ~152 mm | forma `rose_bloom` — patrz niżej |

Cały zakres średnic 80–200 mm działa: kolumna knotowa skaluje się z
doniczką, `Ø = min(50, D − 44)` (np. Ø36 dla D = 80 mm) — REQ-017.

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
  spec_version: "5.6.0"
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

  - id: wick_column_diameter_max
    name: "Maksymalna średnica kolumny knotowej"
    value: 50.0
    unit: mm
    tolerance: 0.1
    description: >
      Górna granica zewnętrznej średnicy jedynej, centralnej kolumny
      knotowej. Faktyczna średnica = min(ta wartość, największa średnica,
      przy której rurka do dolewania mieści się obok kolumny z odstępem
      wick_column_wall_margin) — dla D=140 mm to 50 mm, dla D=80 mm 36 mm.

  - id: wick_column_diameter_min
    name: "Minimalna średnica kolumny knotowej"
    value: 25.0
    unit: mm
    tolerance: 0
    description: >
      Dolna granica średnicy kolumny knotowej; wariant, w którym kolumna
      musiałaby być węższa, jest odrzucany.

  - id: wick_column_wall_margin
    name: "Odstęp kolumn od ścianki wkładu"
    value: 1.0
    unit: mm
    tolerance: 0
    description: >
      Minimalny odstęp między kolumną knotową a rurką do dolewania.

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
    value: 10.0
    unit: mm
    tolerance: 0.2
    description: >
      Wysokość kolumny knotowej od jej dolnej krawędzi do dolin lejka (od
      spodu) przy kolumnie. Nominalny poziom wody = góra kolumny
      (wick_column_floor_gap + wick_column_height nad dnem zbiornika).
      Skrócona z 20 do 10 mm na polecenie użytkownika (REQ-019).

  - id: wick_bottom_thickness
    name: "Grubość dna kolumny knotowej"
    value: 1.2
    unit: mm
    tolerance: 0.1
    description: >
      Grubość dna zamykającego kolumnę knotową od dołu (6 warstw po
      0.2 mm). Dno leży przy druku na stole — bez podpór — i zatrzymuje
      ziemię w kolumnie (REQ-020).

  - id: wick_bottom_slot_width
    name: "Szerokość szczelin w dnie kolumny"
    value: 1.2
    unit: mm
    tolerance: 0.1
    description: >
      Szerokość równoległych szczelin w dnie kolumny knotowej (3 ścieżki
      dyszy 0.4 mm): woda wpływa od dołu, ziemia nie wypada do zbiornika.

  - id: wick_bottom_slot_pitch
    name: "Rozstaw szczelin w dnie kolumny"
    value: 4.0
    unit: mm
    tolerance: 0
    description: >
      Odległość między osiami sąsiednich szczelin w dnie kolumny (żeberka
      między szczelinami = rozstaw − szerokość).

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
    value: 6.0
    unit: mm
    tolerance: 0.2
    description: >
      Wysokość rombowych szczelin w ściance kolumny knotowej.

  - id: wick_slot_count
    name: "Liczba szczelin kolumny knotowej"
    value: 8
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
      ściankę wkładu (od górnej krawędzi przez lejek do zbiornika).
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

  - id: funnel_radial_slope_deg
    name: "Spadek lejka (gładki stożek z obu stron)"
    value: 15.0
    unit: deg
    tolerance: 0.5
    description: >
      Kąt (od poziomu), pod jakim lejek — gładki stożek z OBU stron, o
      grubości normalnej wall_thickness — opada ku kolumnie knotowej.
      Delikatny kąt = mało straconej wysokości, ale spód lejka jest
      nawisem (90° − ten kąt) i wymaga podpór w slicerze (REQ-021).

  - id: floor_slot_count
    name: "Liczba otworów poprzecznych w lejku"
    value: 16
    unit: szt.
    tolerance: 0
    description: >
      Liczba promieniowych otworów w lejku, rozmieszczonych równomiernie
      (pierwszy na kącie 0°); otwory kolidujące z rurką do dolewania są
      pomijane.

  - id: floor_slot_width
    name: "Szerokość otworów poprzecznych w lejku"
    value: 2.0
    unit: mm
    tolerance: 0.1
    description: >
      Szerokość promieniowych otworów (szczelin) w lejku — woda i powietrze
      przechodzą.

  - id: floor_slot_length
    name: "Długość otworów poprzecznych w lejku"
    value: 15.0
    unit: mm
    tolerance: 0.2
    description: >
      Promieniowa długość (w rzucie z góry) otworu w lejku.

  - id: floor_slot_inner_offset
    name: "Odsunięcie otworów lejka od kolumny"
    value: 3.0
    unit: mm
    tolerance: 0.2
    description: >
      Odległość wewnętrznego końca otworu od zewnętrznej powierzchni
      kolumny knotowej.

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
      Minimalna odległość od najwyższego punktu lejka (przy ściance) do
      górnej krawędzi wkładu. Wariant, który jej nie spełnia, jest
      odrzucany.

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

  - id: organic-bowl
    description: "Organic Bowl — kulista misa bez rantu (płaska podstawa = cięciwa kuli, zaokrąglona krawędź otworu) ze spiralnymi żłobieniami (czarny PETG)."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: smooth
    form:
      type: organic_bowl
      base_diameter: 150.0
      belly_diameter: 180.0
      belly_height: 50.0
      top_diameter: 140.0
      lip_radius: 2.0
      wall_thickness: 2.0
      groove_count: 48
      groove_depth: 0.8
      groove_twist_deg: 60.0
      groove_fade_height: 10.0
      groove_top_fade_height: 6.0
      render_color: [0.17, 0.17, 0.18]

  - id: petal-crown
    description: "Petal Crown — kielich kwiatu: 3 rzędy po 5 zachodzących, wypukłych płatków z żyłkami (rzędy przesunięte o pół płatka); górny rząd tworzy koronę płatków 12 mm ponad zbiornikiem wokół rantu wkładu; płaska podstawa."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: smooth
    form:
      type: petal_crown
      base_diameter: 116.0
      top_diameter: 150.0
      base_curve: 5.0
      wall_thickness: 2.0
      crown_height: 12.0
      crown_flare: 5.0
      crown_dip_height: 1.0
      petal_count: 5
      petal_rows: 3
      petal_first_row_height: 62.0
      petal_arch_height: 22.0
      petal_relief: 1.6
      petal_bulge: 2.0
      petal_bulge_fade: 12.0
      vein_count: 9
      vein_depth: 0.35
      render_color: [0.93, 0.55, 0.78]
  - id: rose
    description: "Rose — doniczka jak róża: 3 rzędy po 5 płatków zachodzących spiralnie (uniesiona krawędź płatka nad sąsiadem, ukośne krawędzie), płatki wypukłe, z brzegiem odchylonym na zewnątrz i subtelnymi prążkami rozchodzącymi się od nasady; górny rząd tworzy koronę wokół rantu wkładu; płaska podstawa."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: smooth
    form:
      type: rose
      base_diameter: 116.0
      top_diameter: 148.0
      base_curve: 5.0
      wall_thickness: 2.0
      crown_height: 14.0
      crown_flare: 4.0
      crown_dip_height: 2.0
      petal_count: 5
      petal_rows: 3
      petal_first_row_height: 58.0
      petal_arch_height: 26.0
      petal_relief: 3.4
      petal_bulge: 2.2
      petal_bulge_fade: 14.0
      petal_lean: 0.35
      petal_edge_lip: 0.9
      petal_edge_width: 0.8
      petal_tuck_width: 0.45
      tip_flare: 2.0
      tip_flare_length: 8.0
      striation_count: 34
      striation_depth: 0.2
      render_color: [0.95, 0.52, 0.72]
  - id: rose-bloom
    description: "Rose Bloom — osłonka jak rozwijająca się róża: gładki korpus funkcjonalny z okrągłym rantem pod wkład, otoczony 3 warstwami po 5 prawdziwych płatków (cienkie, zakrzywione arkusze o rzeczywistej grubości, z jednego parametrycznego modułu płatka), warstwy obrócone o pół podziałki, płatki zachodzą na siebie, górna warstwa wystaje ponad rant; subtelne, deterministyczne różnice między płatkami (seed); płaska podstawa."
    outer_diameter: 140.0
    height: 130.0
    texture:
      type: smooth
    form:
      type: rose_bloom
      base_diameter: 116.0
      top_diameter: 148.0
      base_curve: 5.0
      wall_thickness: 2.0
      surface_resolution: 25
      petal:
        petal_thickness: 2.0
        petal_root_thickness: 1.2
        vertical_curvature: 3.5
        horizontal_curvature: 9.0
        radial_offset: 1.0
        width_profile_exponent: 1.6
        rim_wave_amplitude: 2.0
        rim_wave_frequency: 1.0
        rim_wave_phase: 0.0
        petal_twist: 2.0
        petal_asymmetry: 0.1
        edge_rounding: 10.0
        edge_curl: 1.5
        overlap_ratio: 0.05
      layers:
        - name: A
          count: 5
          angle_offset: 0.0
          base_height: 0.0
          radial_offset: 1.0
          petal_height: 70.0
          petal_width: 125.0
          petal_base_width: 50.0
          flare_angle: 21.0
          rim_arch_depth: 28.0
        - name: B
          count: 5
          angle_offset: 36.0
          base_height: 10.0
          radial_offset: 0.85
          petal_height: 106.0
          petal_width: 128.0
          petal_base_width: 56.0
          flare_angle: 20.0
          rim_arch_depth: 32.0
        - name: C
          count: 5
          angle_offset: 0.0
          base_height: 22.0
          radial_offset: 0.7
          petal_height: 126.0
          petal_width: 130.0
          petal_base_width: 60.0
          flare_angle: 17.0
          rim_arch_depth: 34.0
      variation:
        seed: 7
        height: 0.04
        width: 0.04
        wave_phase: 25.0
        twist: 1.0
        flare: 0.08
        curvature: 0.1
      texture:
        texture_enabled: true
        texture_amplitude: 0.2
        texture_frequency: 40.0
        texture_resolution: 6.0
      render_color: [0.95, 0.42, 0.68]
```

## Formy zbiornika (v5.1.0, v5.3.0, v5.4.0)

Wariant może mieć pole `form` (domyślnie `cylinder` — zbiornik jak dotąd).
Forma zmienia wyłącznie sylwetkę zewnętrznej osłonki; `outer_diameter`
nadal wyznacza wkład i cały interfejs (`FunctionalDimensions` identyczne).

**`organic_bowl`** — parametry: `base_diameter`, `belly_diameter`,
`belly_height`, `top_diameter`, `lip_radius`, `wall_thickness` (=
`wall_thickness` systemu), `groove_count`, `groove_depth` (intensywność
faktury), `groove_twist_deg`, `groove_fade_height`,
`groove_top_fade_height`, opcjonalnie `render_color`.

* Profil zewnętrzny `r(z)` — kulisty, wypukły od podstawy **aż do otworu**,
  bez zewnętrznego rantu/kołnierza (od v5.2.0), styczny (C1) w całości:
  * od podstawy do brzuśca: **łuk kuli** o promieniu
    `ρ_d = (z_b² + (R_belly − R_b)²) / (2(R_belly − R_b))` ze środkiem na
    wysokości brzuśca — płaska podstawa jest cięciwą kuli (nie widać
    stopki), ściana opuszcza stół pod kątem `asin(z_b/ρ_d)` od pionu;
  * od brzuśca do otworu: wypukły łuk (styczna pionowa na brzuścu),
    wewnętrznie styczny do **zaokrąglenia krawędzi** o promieniu
    `lip_radius`, które dochodzi do płaskiej górnej powierzchni pod kątem
    70° od pionu dokładnie na `top_diameter`/2 (bez dodatkowego rantu);
  * spód: fazowanie 45° `edge_chamfer` (stopa słonia).
* Żłobienia: `r − A(z)·(1 − cos(N(θ − φ(z))))/2`, `φ(z) =
  groove_twist·z/H_res`, `A(z) = groove_depth·okno(z)·r(z)/R_belly`
  (głębokość podąża za promieniem misy — drobniejsze przy podstawie i
  otworze); `okno` = smoothstep: narasta przez `groove_fade_height` nad
  gładką podstawą i **wygasa przez `groove_top_fade_height` tuż pod
  zaokrągloną krawędzią**.
* Wnętrze: profil przesunięty o `(A + w)·√(1 + r'(z)²)` wzdłuż normalnej;
  przy otworze ścianka płynnie (C1) przechodzi w **niezmieniony interfejs
  wkładu**: nigdy bliżej wkładu niż `R_in`, a tam, gdzie przesunięty profil
  kończy się dalej, ściąga go stożek 40° (bez nawisu) do `R_in` na 1 mm pod
  gniazdem 45° — ścianka przy otworze grubieje, nigdy nie jest cieńsza niż
  `w`. Dno płaskie na `floor_thickness`, pełne.
* Bryła zbiornika jest **zszyta** z powierzchni (podstawa, fazowanie,
  skóra z teksturą, górna powierzchnia, gniazdo, pas `R_in`, ścianka
  wewnętrzna, dno) — bez operacji boolowskich na skórze B-spline.
* STL misy: siatka z **bezwzględną** tolerancją cięciwy 0.05 mm / 0.15 rad
  (domyślna tolerancja build123d jest względna — na misie kilka mm, czyli
  „pikseloza” żłobień w slicerze).
* Bez wytłoczonego oznaczenia na dnie (ograniczenie OCCT — patrz
  `constraints.md`); wersję identyfikują wariant, raport i manifest.
* Stabilność: podstawa nie węższa niż `outer_diameter` (ślad cylindra) —
  wkład, ziemia i woda są wspólne, więc odporność na przewrócenie jest co
  najmniej taka jak doniczki cylindrycznej.
* Warunki: `top_diameter ≥ 2·R_ścianki` cylindra (górna powierzchnia wokół
  gniazda nie węższa niż dotąd); spadki zewnątrz (ze żłobieniami) i wewnątrz `≤
  max_overhang_angle_deg`; ścianka nigdy cieńsza niż `w`; luz do obwiedni wkładu `≥ fit_clearance` na
  całej wysokości; dno szersze niż kolumna; brzusiec ≤ `outer_diameter_max`
  i stół; wzory dekoracyjne
  (`texture`) tylko `smooth`.

**`petal_crown`** (v5.3.0) — parametry: `base_diameter`, `top_diameter`,
`base_curve`, `wall_thickness` (= `wall_thickness` systemu),
`crown_height`, `crown_flare`, `crown_dip_height`, `petal_count`,
`petal_rows`, `petal_first_row_height`, `petal_arch_height`,
`petal_relief`, `petal_bulge`, `petal_bulge_fade`, `vein_count`,
`vein_depth`, opcjonalnie `render_color`.

* Kielich: `R0(z) = R_top − (R_top − R_base)(1 − z/H_res)^n` dla `z ≤ H_res`
  (`n` = `base_curve`), nad zbiornikiem korona `R0 = R_top +
  crown_flare·s²`, `s = (z − H_res)/crown_height`.
* Powierzchnia zewnętrzna `r(θ, z) = R0(z) + relief(θ, z)`, relief ≥ 0 =
  maksimum po rzędach z `smoothstep((z_k(θ) − z)/0.8 mm)·wysokość_k`:
  * rząd `k` (od dołu): `petal_count` płatków przesuniętych o pół płatka
    względem sąsiedniego rzędu; górna krawędź płatka to łuk
    `z_k(θ) = tip_k − arch·(1 − √(1 − u²))`, `u ∈ [−1, 1]` w poprzek płatka;
  * czubki rzędów równomiernie od `petal_first_row_height` do
    `H_res + crown_height` (czubki górnego rzędu = szczyt korony);
    łuk górnego rzędu = `crown_height − crown_dip_height`, więc wcięcia
    korony kończą się `crown_dip_height` nad zbiornikiem;
  * wysokość płatka = `(rows − 1 − k)·petal_relief` + wybrzuszenie
    `(petal_bulge − vein_depth·żyłka(u))·√(1 − u²)`, narastające przez
    `petal_bulge_fade` poniżej krawędzi; `vein_count` żyłek
    `(1 − cos(π·N·(u + 1)))/2`. Niższy rząd stoi dalej, więc każda
    krawędź płatka jest stopniem skierowanym w górę (bez nawisu).
* Korona: nad `H_res` istnieje tylko górny rząd; jej lico wewnętrzne
  `R0 − w` musi być poza licem rantu wkładu (`≥ R_ścianki`) — wkład
  wyjmuje się, chwytając rant między płatkami. Na wysokości `H_res`
  płaski pierścień od gniazda do lica korony.
* Wnętrze: przesunięty profil kielicha (`R0 − w`), przy otworze stożek
  40° do niezmienionego interfejsu wkładu (pas `R_in` + gniazdo 45°), jak
  w `organic_bowl`; ścianka nigdy cieńsza niż `w`. Dno płaskie, pełne.
* Bryła: powierzchnie płatków, fazowania, paska rantu i lica korony to
  B-spline stopnia 1 przez siatkę próbek `r(θ, z)` (96 punktów na płatek,
  krok 0.6 mm; nad zbiornikiem 24 rzędy do krawędzi korony), zszyte z
  płaskim dnem, płaską górą na `H_res` i analitycznym interfejsem wkładu —
  bez booleanów ze skórą; bez wytłoczonego oznaczenia na dnie.
* Warunki (`SpecificationError`, nigdy dopasowanie): `w` = systemowa,
  `base_diameter < top_diameter`, `base_curve ≥ 1`, lico korony poza rantem
  wkładu, `0 < crown_dip_height < crown_height`, `petal_count ≥ 3`,
  `petal_rows ≥ 2`, czubki rzędów (poza górnym) między dnem a `H_res`,
  `0 ≤ vein_depth ≤ petal_bulge`; spadki (zewnątrz z płatkami, wewnątrz,
  lico korony) `≤ max_overhang_angle_deg`; szerokość ≤ `outer_diameter_max`
  i stół; luz do obwiedni wkładu `≥ fit_clearance`; dno szersze niż
  kolumna; wzory dekoracyjne (`texture`) tylko `smooth`.

**`rose`** (v5.4.0) — pola `petal_crown` bez `vein_count`/`vein_depth`,
plus `petal_lean`, `petal_edge_lip`, `petal_edge_width`, `petal_tuck_width`,
`tip_flare`, `tip_flare_length`, `striation_count`, `striation_depth`.
Kielich, rzędy, korona, wnętrze, interfejs wkładu i budowa bryły jak w
`petal_crown`; inna rzeźba płatka (rząd `k`, `u ∈ [−1, 1]` w poprzek płatka):

* granice płatków pochylone: `θ_b(z) = θ_0 + petal_lean·(min(z, H_res) −
  tip_k)/R_top` — idąc w górę przy stałym kącie `u` maleje, więc każdy
  uskok krawędzi przechodzi się z wysokiego na niski (stopień skierowany w
  górę); nad zbiornikiem granice pionowe;
* górna krawędź: `tip − arch·(1 − √(1 − u²))` dla `u < 0` (okrągłe ramię
  nad uniesioną krawędzią), `tip − arch·u²` dla `u ≥ 0` (parabola do
  schowanego rogu — skończone nachylenie, bez ponownego wejścia w płatek od
  spodu);
* wysokość płatka = `(rows − 1 − k)·petal_relief + max(0, (lip + bulge·c(u)·w
  + flare)·tuck − prążki)`:
  * `lip = petal_edge_lip·smoothstep((u + 1)·łuk/2 / petal_edge_width)` —
    widoczna krawędź płatka leżąca na sąsiednim;
  * `tuck = smoothstep((1 − u)/petal_tuck_width)` — prawa strona chowa się
    pod następny płatek;
  * `c(u) ∝ ((1+u)/2)^0.7·((1−u)/2)^1.3` (szczyt 1 przy `u = −0.3`);
    `w` jak w `petal_crown`;
  * `flare = tip_flare·(1 − u²)·(1 − smoothstep((z_top − z)/tip_flare_length))`
    — brzeg odchylony na zewnątrz, najmocniej w środku płatka;
  * prążki: `striation_depth·(1 − cos(π·N·ψ))/2`, `ψ = u·(tip − z_f)/(z −
    z_f)`, `z_f` = 3 odstępy rzędów pod czubkiem (wachlarz), wygaszone przy
    bokach (`|u| > 0.85`) i razem z `w`.
* Warunki dodatkowe: `petal_lean > 0`, `petal_relief > petal_edge_lip +
  petal_bulge`, `0 ≤ striation_depth ≤ petal_bulge`, `0 < petal_tuck_width
  ≤ 1`, `petal_edge_width > 0`, `tip_flare_length > 0`; nawis próbkowany
  jak w `petal_crown`. Siatka bryły: 240 punktów na płatek, krok 0.5 mm.

**`rose_bloom`** (v5.5.0) — kubek: `base_diameter`, `top_diameter`,
`base_curve`, `wall_thickness` (= ścianka systemu), `surface_resolution`
(kolumny siatki płatka, ≥ 9). Profil zewnętrzny kubka R0(z) jak w
`petal_crown` (bez rzeźby), stały nad `H_res`; płaski okrągły rant od R0(H_res)
do gniazda; wnętrze, gniazdo, luz i dno jak w `petal_crown` (wspólne
sprawdzenie dopasowania do wkładu). Płatki: `petal` (wartości domyślne) +
`layers` (`name`, `count`, `angle_offset`, `base_height` i dowolne pola
płatka nadpisane per warstwa), `variation` (seed + amplitudy), `texture`.
Płatek (`u ∈ [−1, 1]` w poprzek, `v ∈ [0, 1]` od nasady do brzegu):

* `a = u − petal_asymmetry·(1 − u²)`; górna krawędź `top(u) = petal_height −
  rim_arch_depth·a² − rim_wave_amplitude·(1 − cos(2π·rim_wave_frequency·u +
  rim_wave_phase))/2`; `z = base_height + v·top`;
* połowa szerokości `(petal_base_width + (petal_width − petal_base_width)·
  v^width_profile_exponent)/2`, łuk po okręgu o promieniu linii środkowej;
* odsunięcie od kubka: od −0.3 mm (nasada wtopiona) do `radial_offset` na
  pierwszych 10 mm (smoothstep), grubość wzdłuż normalnej od
  `petal_root_thickness` do `petal_thickness`;
* wygięcie `bend = D·s^k + horizontal_curvature·(1 − u²)·s − u·half·
  tan(petal_twist)·s + edge_curl·c(|u|)·s³`, `s` = wysokość nad nasadą /
  `petal_height`, `D = tan(flare_angle)·petal_height/k`,
  `k = vertical_curvature`; `r = R0(z) + odsunięcie + soft⁺(bend)` —
  podwinięty brzeg leży na kubku, nie wnika w niego;
* narożniki zaokrąglone `edge_rounding` (przycięcie po `u`).
* Warunki: `count ≥ 3`, `petal_base_width < petal_width`, `petal_height >
  10`, `petal_root_thickness ≤ petal_thickness`, `vertical_curvature ≥ 1`,
  `0 ≤ flare_angle < 90`, `0 ≤ petal_asymmetry < 0.5`, łuk + fala <
  `petal_height − 10`, `0 ≤ base_height < H_res`; czubki warstw rosnące,
  ostatnia ponad `H_res`; zachodzenie sąsiednich płatków ≥ `overlap_ratio`;
  nawis (obie ściany i brzegi, siatka 4× gęstsza) ≤
  `max_overhang_angle_deg`; szerokość ≤ `outer_diameter_max` i stół;
  ścianka pod nasadą płatków ≥ 0.4 mm; płatki nie wchodzą w otwór nad
  rantem; tekstura (v5.6.0): `0 < texture_amplitude ≤ petal_thickness/4`,
  `texture_frequency ≥ 1`, `texture_resolution ≥ 4`.
* Tekstura (`texture_enabled`): żyłki na zewnętrznej ścianie wzdłuż linii
  stałego `u`, `d = texture_amplitude·(1 − cos(π·texture_frequency·(u +
  1)))/2` wzdłuż normalnej na zewnątrz (ściana wewnętrzna gładka),
  wygaszone 8 mm nad nasadą, przy `|u| > 0.85`, 3 mm pod górną krawędzią i
  tam, gdzie płatek leży na kubku (podniesienie 0–2 mm); kolumny siatki =
  max(`surface_resolution`, ⌈texture_frequency·texture_resolution⌉ + 1).
  Model dokładny (STEP, pomiary) ma płatki gładkie; STL do druku = kubek ∪
  płatki z teksturą złączone na siatce (manifold3d), sprawdzany kontrolami
  `reservoir_print_mesh_*` (jedna zamknięta bryła; trójkąty bardziej strome
  niż `max_overhang_angle_deg` + 3° ≤ 1 mm²; zgodność z modelem).
* Bryła: kubek (dokładne ściany szyte) ∪ płatki (B-spline st. 3,
  izoparametrycznie, + 4 paski linijkowe), złączenie warstwa po warstwie
  (tolerancja 1e-3 mm), zamknięte kieszenie wypełnione (jedna powłoka);
  płatek stojący na stole przycięty dokładną płaszczyzną z = 0.

## Geometria

Obie części są budowane w **pozycji złożonej** (wspólna oś Z, Z=0 = spód
zbiornika). Oznaczenia: `D` = outer_diameter, `H` = height, `w` =
wall_thickness, `c` = edge_chamfer, `b` = texture_band_height, `t` =
głębokość wzoru, `z` = decor_zone_depth.

## Geometria funkcjonalna (niezależna od wzoru)

1. `R_wall = D/2 − z` (zewnętrzna powierzchnia ścianki funkcjonalnej),
   `R_in = R_wall − w`, `R_seat = R_in + w/2`, `H_res = H − insert_rim_height`.
2. `R_ins = R_in − fit_clearance`, `R_ins_in = R_ins − w`,
   `Z_seat = H_res − (R_seat − R_ins)`.
3. Rurka do dolewania: promień zewn. `fill_tube_inner_diameter/2 + w`, oś
   na promieniu `R_ins_in − fill_tube_wall_margin −
   fill_tube_inner_diameter/2` (kąt 0°).
4. **Kolumna knotowa**: jedna, na osi, `R_col = min(wick_column_diameter_max/2,
   rurka_oś − rurka_promień − wick_column_wall_margin)` (czyli
   `Ø = min(50, D − 44)` mm); odrzucenie, gdy `2·R_col <
   wick_column_diameter_min`.
5. `Z_cb = floor_thickness + wick_column_floor_gap`,
   `Z_cup = Z_cb + wick_column_height` (dolina lejka przy kolumnie =
   nominalny poziom wody).
6. **Lejek** (gładki z obu stron, REQ-021): spód = stożek od wierzchu
   kolumny `Z_cup` ze spadkiem `m = tan(funnel_radial_slope_deg)`:
   `z_u(r) = Z_cup + m·(r − R_col)`; strona ziemi równoległa,
   `t_v = w / cos(funnel_radial_slope_deg)` wyżej (grubość normalna `w`).
   `floor_outer_rise = m·(R_ins − R_col)`,
   `Z_floor_top = Z_cup + t_v + m·(R_ins_in − R_col)`,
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
   stożek 45° do `R_seat` na `H_res`, kołnierz `R_seat` do `H`) minus
   przestrzeń pod gładkim spodem lejka, + kolumna `R_col` od `Z_cb`,
   przycięta gładkim stożkiem od strony ziemi.
2. Wnętrze: tuleja `R_ins_in` (fazowanie `c` górnej krawędzi) nad gładkim
   stożkiem od strony ziemi + otwór kolumny `R_col − w` od dna kolumny w górę.
3. Rurka do dolewania przycięta bryłą zewnętrzną (opiera się na lejku),
   otwór na całej wysokości do zbiornika, wlot fazowany 45°.
4. `wick_slot_count` rombowych szczelin w kolumnie (środek na
   `Z_cb + wick_column_height/2`).
5. Otwory poprzeczne: `floor_slot_count` pionowych, promieniowych szczelin
   rozmieszczonych równomiernie od 0°, od `R_col + floor_slot_inner_offset`,
   długość `floor_slot_length`; pomijane przy rurce.
6. Dwa łukowe wycięcia na palce w kołnierzu (90° i 270°).

### Orientacja druku i eksport

* Zbiornik drukuje się na dnie bez podpór; wkład — pionowo, stojąc na
  dnie kolumny knotowej, z **podporami w slicerze pod gładkim spodem
  lejka** (nawis `90° − funnel_radial_slope_deg` = 75°).
* STEP: obie części w pozycji złożonej (otwarte razem = złożenie). STL:
  każda część w orientacji druku, leżąca na Z=0.

### Woda i ziemia

Nominalny poziom wody = `Z_cup`. Pojemność wody = wnętrze zbiornika od dna
do `Z_cup` minus kolumna (ścianka + ziemia) i oznaczenie. Objętość ziemi
= wnętrze wkładu nad lejkiem (z otworem kolumny) minus rurka.
Obie liczby są **mierzone na zbudowanej geometrii**.

## Reguły

1. `outer_diameter_min ≤ D ≤ outer_diameter_max` i `D ≤ printer_bed_size`.
2. `height_min ≤ H ≤ height_max`.
3. Wzór z reliefem: `0 < t ≤ decor_zone_depth`, warunki modułu (np.
   `count ≥ 3`, głębokość żeberka < jego promień, `diamonds` wymaga
   skrętu), kąt helisy na `D/2` liczony na wysokości reliefu
   `≤ max_overhang_angle_deg`.
4. Dokładnie jedna kolumna knotowa, mieści się we wkładzie i omija rurkę;
   `0 < funnel_radial_slope_deg < max_overhang_angle_deg`; spadek lejka
   zmierzony na bryle `= funnel_radial_slope_deg ± 0.5°`.
5. `soil_depth ≥ min_soil_depth`; lejek poniżej `Z_seat`.
6. `wick_slot_height < wick_column_height`; `label_emboss_height <
   wick_column_floor_gap`; `grip_notch_depth < insert_rim_height`;
   oznaczenie mieści się na dnie.
7. Każda powierzchnia obu części skierowana w dół (poza stołem), w
   orientacji druku, ma kąt od pionu `≤ max_overhang_angle_deg` —
   **mierzone na bryle** — z jednym wyjątkiem: gładki spód lejka wkładu
   (podpory, REQ-021).
8. Części w pozycji złożonej nie przenikają się; otwór rurki jest drożny.
9. **Każda forma zbiornika**: rant i gniazdo identyczne z interfejsem
   wkładu (`rim_seat_matches_insert`), luz do wkładu poniżej gniazda
   `≥ fit_clearance` (`insert_clearance_min`), pełne dno
   (`reservoir_floor_closed`) — **mierzone na bryłach**.
10. **Wzór nie zmienia geometrii funkcjonalnej**: zbiornik wewnątrz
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
| Kolumna knotowa | 1 × Ø50 mm, 10 mm: dół na Z=4.0, doliny lejka od Z=14.0 |
| Lejek | gładki stożek 15° z obu stron, wzniesienie 11.0 mm przy ściance; spód na podporach |
| Głębokość ziemi (najwyższy punkt lejka) | ~103.5 mm |
| Ziemia / woda (zmierzone) | ~1.40 l / ~148 ml |

### Wariant `organic-bowl` (zmierzone)

| Wielkość | Wartość |
|---|---|
| Średnica brzuśca / podstawy / otworu (góra, po zaokrągleniu R2) | 180.0 / 150.0 / 140.0 mm |
| Najbardziej stroma ściana zewn. / wewn. | 33.2° / 40.0° (stożek do gniazda) |
| Kąt przewrócenia (napełniona, ziemia ~0.8 g/cm³) | ~48.7° (cylinder `medium`: ~46.9°) |
| Najmniejszy luz do wkładu | 0.50 mm (pas R_in pod gniazdem) |
| Żłobienia | 48 × 0.8 mm (przy brzuścu), skręt 60°, wygaszenie 6 mm pod krawędzią |
| STL zbiornika | binarny, cięciwa ≤ 0.05 mm (bezwzględnie) |
| Woda / ziemia | ~205 ml / ~1.40 l (wkład bez zmian) |

## Wyjście

`python -m cad_project.planter.cli all --variant <id>` zapisuje do
`output/planter/<id>/`: `step/{reservoir,insert}.step`,
`stl/{reservoir,insert}.stl`, `previews/{reservoir,insert,assembly,
assembly-exploded,assembly-section,section-diagram}.png`,
`reports/validation-report.json`, `logs/build.log`.

`section-diagram.png` to przekrój 2D wycięty z rzeczywistej geometrii
(prawa połowa przez rurkę, lewa przez otwór w lejku), z wodą,
ziemią i opisem
działania mechanizmu.

`release` dodatkowo archiwizuje komplet plików w
`output/planter/releases/v<spec_version>/<id>/` z `manifest.json`.

## Definition of Done

* Spec, `parameters.yaml` i kopia w tym pliku są zgodne (test).
* `python -m cad_project.planter.cli all` kończy się kodem 0, raport ma
  `status: passed`, wszystkie `checks` przechodzą.
* Dokładnie dwie części, każda jest pojedynczą poprawną bryłą,
  drukowalną w swojej orientacji druku bez podpór, poza spodem lejka
  wkładu (sprawdzone na bryle);
  części nie przenikają się; wzór nie zmienia geometrii funkcjonalnej.
* `pytest tests/planter`, `ruff check`, `mypy src` przechodzą.
