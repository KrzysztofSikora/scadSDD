# Changelog

Format oparty na [Keep a Changelog](https://keepachangelog.com/), wersje wg
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Dodano

- **Nowy model `flower-wave-vase-001` v0.1.0 — „Wazon Fala Kwiatu”**
  wg grafiki użytkownika (źródło prawdy): wysokość 220, Ø160 po szczytach
  krawędzi, podstawa Ø110, 8 zaokrąglonych fal skręconych o 60° z
  wygięciem S, falująca krawędź (12 mm), stała ścianka 2,8 mm po
  normalnej, pełne płaskie dno 3 mm. Jedna część, druk bez podpór
  (nawis 42,2°), Bambu Lab P1S. Pojemność ≈ 2,2 l, ≈ 355 g PLA.
  CLI `python -m cad_project.flower_wave_vase.cli`, `make wave-*`.
  Wartości odczytane z rzutów są do potwierdzenia (`decisions.md`).
- **`self-watering-planter-001` v5.6.0 — `rose-bloom` z teksturą**:
  delikatne żyłki 0,2 mm, po 40 na płatek, biegną od nasady do brzegu na
  zewnętrznej stronie płatków. Tekstura tylko dokłada materiału i wygasa
  przy nasadzie, brzegach oraz tam, gdzie płatek przykrywa sąsiedni.
  STL do druku jest łączony na siatce (manifold3d, szczelny, 1 bryła),
  a STEP pozostaje gładki. Kształt, wkład i pozostałe warianty bez zmian
  (REQ-032).
- **`self-watering-planter-001` v5.5.0 — wariant `rose-bloom`**: osłonka
  jak rozwijająca się róża wg grafiki koncepcyjnej. Gładki kubek pod
  istniejący wkład (okrągły otwór, płaskie zamknięte dno) otaczają 3
  warstwy po 5 prawdziwych płatków 3D o grubości 2 mm. Płatki pochodzą z
  jednego parametrycznego generatora, a subtelne różnice między nimi
  wyznacza stały seed. Całość to jedna bryła bez zamkniętych kieszeni.
  Wymiary Ø193 × 152 mm, druk bez podpór (nawis maks. 45°). Tekstura jest
  przygotowana, ale wyłączona do akceptacji kształtu. Wkład i pozostałe
  warianty bez zmian (REQ-031).
- **`self-watering-planter-001` v5.4.0 — wariant `rose`**: osłonka jak
  róża. Płatki zachodzą spiralnie: krawędź każdego płatka leży na
  sąsiednim, a krawędzie biegną ukośnie. Płatki są wypukłe, z brzegiem
  odchylonym na zewnątrz i subtelnymi prążkami od nasady. Szerokość Ø166,
  korona do 141 mm, druk bez podpór (nawis maks. 44°). Wkład i pozostałe
  warianty bez zmian (REQ-030).
- **`self-watering-planter-001` v5.3.0 — wariant `petal-crown`**: nowa
  osłonka w kształcie kwiatu. Kielich ma 3 rzędy po 5 zachodzących płatków
  z żyłkami, rzędy są przesunięte o pół płatka. Górny rząd tworzy koronę
  płatków 12 mm ponad zbiornikiem, wokół rantu wkładu. Szerokość Ø160,
  druk bez podpór (nawis maks. 40°). Wkład i pozostałe warianty bez zmian
  (REQ-029).
- **`vase-shrimp-filter-001` v1.11.0 — króciec bardziej zwężany**: nad
  każdym zadziorem łagodny skos 10° od pionu (było 12°), a na końcu
  stożkowy nos do Ø3,0 zamiast fazki 0,4 mm, więc wężyk łatwiej się
  naciąga. Króciec 9 mm zamiast 8 (REQ-023).
- **`vase-shrimp-filter-001` v1.10.0 — wzmocniony króciec**: wydrukowany
  króciec ułamał się po warstwie przy nakładaniu wężyka. Teraz ma stożkową
  stopę Ø6,4 × 2 mm zamiast płaskiego kołnierza z karbem, trzpień Ø3,9,
  kanał w króćcu zwężony do Ø1,5 (ścianka 1,2 mm zamiast 0,65) i długość
  8 mm. Najsłabszy przekrój wytrzymuje ok. 1,7× większy moment od wężyka,
  a podstawa ok. 6× (REQ-022).
- **`vase-shrimp-filter-001` v1.9.0 — wylot symetryczny**: dziobek wychodzi
  z komina w osi filtra, pochylony 70° ku szybie, a nie bokiem wzdłuż
  szkła. Przejście i belka z dziurkami są symetryczne; wodę wzdłuż szyby
  rozprowadza belka. Pasek pokrywki ma 3,68 mm (REQ-021, zastępuje REQ-011).
- **`vase-shrimp-filter-001` v1.8.0 — belka wylotu prosto i na środku**:
  belka z dziurkami jest równoległa do pleców (90° zamiast 80°) i
  symetryczna względem osi filtra (przesunięcie 0 zamiast 2 mm). Pasek
  pokrywki przy wycięciu ma 3,43 mm (było 2,51) (REQ-020).
- **`vase-shrimp-filter-001` v1.7.0 — podłużny wylot z dziurkami**: dziobek
  przechodzi pionowym przejściem w belkę 20 × 3 mm wzdłuż szkła, z dachem
  45° i rzędem 8 dziurek 1,2 × 3 mm (co 2,2 mm) w kalenicy, 15 mm nad
  kominem. Wiele małych strumieni daje drobniejsze bąbelki; druk bez
  podpór. Sitko z żeber z v1.6.0 usunięte (REQ-019).
- **`vase-shrimp-filter-001` v1.6.0 — sitko z żeber wewnątrz lejka**:
  zamiast kratki żeberek V w poprzek wylotu (ostrza zaczynały się mostem
  w powietrzu) jest 8 żeber 1,2 mm wzdłuż osi dyszy, wyrastających ze
  stożka lejka. Druk bez podpór, środek Ø7 wolny, wolny przekrój 75,8 mm²
  (REQ-017).
- **`vase-shrimp-filter-001` v1.5.0 — mocniejsze listwy i mocowanie do
  szyby**: listwy zatrzasku wyrastają z grzbietu tylnej ścianki
  podniesionego o 2,6 mm na całym łuku pleców, więc na linii warstw jest
  56 mm² zamiast 9,6 mm² (REQ-015). Dwa uszy z dziurką od klucza przy
  narożnikach pleców na kupne przyssawki Ø20 z łebkiem; wymiary
  przyssawki do potwierdzenia. Nowy check `suction_mount` (REQ-016).
- **`vase-shrimp-filter-001` v1.4.0 — solidny zatrzask i wyższa dysza z
  sitkiem**: języczek w tylnej ściance (złamał się na warstwach) zastąpiły
  dwie sprężynki wycięte w tylnej krawędzi pokrywki. Uginają się w płaszczyźnie
  pokrywki, wzdłuż warstw (ε 1,5 %), i zaskakują pod pełne listwy 45°/45°
  na tylnej ściance. Nosek bez zmian. Dysza jest stroma (70°) i kończy
  się lejkiem Ø11 ściętym poziomo 12 mm nad kominem (Z 82), z trzema
  żeberkami V w wylocie (wolne pole 51 mm² ≥ 38,5 mm² dziobka). Nowe checki:
  miejsce na wężyk przy króćcu, szczeliny sitka (REQ-013, REQ-014).
- **`vase-shrimp-filter-001` v1.3.0 — kratka czoła łatwa w druku**:
  zamiast 18 pionowych szczelin (wolno stojące paski 2,4 × 46 mm) jest 66
  poziomych szczelin 8 × 1,5 mm w 11 rzędach z pionowymi łącznikami 2 mm.
  Szczeliny przechodzą przez ściankę skośnie pod 45°, więc nie mają
  mostów. Otwarcie 792 mm² (REQ-012).
- **`vase-shrimp-filter-001` v1.2.0 — dziobek wylotu**: zamiast okienka
  w kominie (22,5 mm², 45 % rury) dziobek Ø7 (38,5 mm², 77 %) skośnie w
  górę pod 45°, wzdłuż szkła (70°), z wylotem ściętym poziomo na wysokości
  komina. Bąble wychodzą od razu w górę. Pokrywka ma wycięcie pod
  dziobkiem. Druk bez podpór (REQ-011).
- **`vase-shrimp-filter-001` v1.1.0 — zatrzask pokrywki**: pokrywka
  zamyka gąbkę. Koniec −Y wchodzi pod stały nosek (klin 45°), a strona +Y
  zatrzaskuje się na sprężystym języczku w tylnej ściance korpusu (grot
  0,7 mm, ε 1,1 %). Nowy check `lid_latched`. Druk bez podpór bez zmian
  (REQ-010).
- **`vase-shrimp-filter-001` v1.0.0 — mały filtr na podłoże, gotowy po
  wydruku**: jeden korpus 60×30×70 mm z rurą airliftu Ø8, kanałem
  powietrza Ø2,5 wtopionym w mostek rury i króćcem na wężyk 4/6 (zero
  styków w torze powietrza); wylot w kominie nad pokrywką, wzdłuż szkła;
  18 szczelin czoła; pokrywka z kratką; szablon do docięcia gąbki. Druk na
  P1S z PETG bez podpór. Zastępuje kolumnę modułową v0.1.0 (REQ-005 →
  REQ-008).
- **`vase-shrimp-filter-001` v0.1.0 — mini filtr powietrzny do wazonu**:
  nowy model. Kolumna przyścienna o profilu soczewki 60×30 (plecy
  współśrodkowe ze szkłem Ø153, 7,1 % przekroju), airlift Ø12 z wężykiem
  4/6 do dna, ażurowe moduły (16 szczelin 1,2 mm na moduł) z wkładem
  gąbki, wylot przy lustrze wody. Części: stopa + 2 moduły + głowica,
  gniazdo 45°, druk z PETG bez podpór. Wysokości do potwierdzenia.
- **`vase-lid-001` v1.0.0 — kołnierz bez zatrzasku, szersze oparcie plexi**:
  usunięte sprężyste żeberka z garbami (kołnierz gładki, luz 1,0 mm do
  szkła); pierścień 15 → 18 mm, czyli oparcie plexi 8 → 11 mm, otwór
  Ø131 → Ø125, plexi Ø131–146 (zalecana Ø145). Nowy check `collar_fits_vase`
  zamiast `ribs_grip_vase`/`rib_strain`.
- **`moss-pole-planter-001` v4.1.0 — plik OpenSCAD dla MakerWorld**:
  `output/moss-pole-planter/openscad/moss-pole-planter.scad` (+ README),
  parametryczny w Customizerze tylko co do wyglądu (okna-liście, twist
  osłonki); gwinty i luzy zablokowane, reguły wykonalności jako `assert()`.
  Generowany na żądanie (`cli openscad`), porównywany z Build123d;
  pipeline `all`/`release` bez zmian. Geometria bez zmian.
- **`moss-pole-planter-001` v4.0.0 — okna-liście i pełny trzon**: okna
  segmentów w kształcie skręconych liści (20 × 7 mm, pochylone 20° jak
  twist osłonki, nawis 38°, bez podpór) zamiast rombów; trzon podziemny bez
  otworów, bez knota (ziemia podlewana z góry, osłonka zbiera odpływ).
  Kontur okien ze splajnów — walidacja 77 s.
- **`moss-pole-planter-001` v3.0.0 — mech tylko nad ziemią**: nowy trzon
  podziemny (Ø60 → Ø32 w ziemi → Ø60, okna knota w dolnej części, gniazdo
  segmentu) i wkładane sitko na poziomie ziemi. Mech zaczyna się 140 mm nad
  wodą i nie dotyka ziemi; pod sitkiem podłoże jako knot (jak v5.1.0).
  Ziemia 3,16 l. Osłonka, wkład, segmenty, zbiornik i pokrywka bez zmian.
- **`moss-pole-planter-001` v2.1.0 — osłonka twist**: 12 spiralnych
  grzbietów 3 mm skręconych o 90° na wysokości osłonki (obrys Ø206);
  wnętrze osłonki, wkład, segmenty, zbiornik i pokrywka bez zmian
  (porównane z wydaniem v2.0.0). Nowe checki `cover_twist_ribs`,
  `cover_min_wall`, `cover_outline_diameter`.
- **`moss-pole-planter-001` v2.0.0 — dno wkładu jak w doniczce v5.1.0**:
  lejek 15° gładki z obu stron zamiast fałd, spód na podporach w slicerze
  (jedyne podpory, kontrola `insert_supports_only_under_funnel`). Ziemia
  2,89 l, woda 761 ml. Wydanie v1.0.0 bez zmian.
- **Wydania: flaga `dirty` w manifeście ignoruje generowany `output/`**
  (`releases._git_state`) — wydanie robione po commicie kodu wskazuje ten
  commit z `dirty: false`.
- **`moss-pole-planter-001` v1.0.0 — osłonka + wiszący wkład zamiast
  doniczki z podstawką** (system jak doniczka v5.1.0): osłonka Ø200 × 190 z
  pełnym dnem, wkład na gnieździe 45° z lejkiem 15° (gładki od ziemi, 32
  fałdy 45° od spodu, bez podpór) i kolumną-gniazdem tyczki sięgającą wody
  (mech w tyczce jako knot), bez rurki. Ziemia 2,83 l, woda w osłonce
  760 ml (zmierzone). Segmenty, zbiornik i pokrywka bez zmian.
- **Nowy model `moss-pole-planter-001` — doniczka z tyczką mchową, system
  skręcany v0.1.0**: doniczka Ø200 × 190 z gniazdem gwintowanym w dnie,
  podstawka, segmenty Ø60 × 200 (ażur rombowy), zbiornik z lejkowym dnem i
  otworkami kroplującymi, pokrywka. Jeden gwint (skok 5, flanki 40° od
  pionu) we wszystkich złączach; druk bez podpór, każda część ≤ 220 mm.
  `python -m cad_project.moss_pole_planter.cli all`, `make moss-all`.
- **Nowy model `pipe-cover-001` — zaślepka rury (dzielona rozeta) v0.1.0**:
  Ø60, stożek 10 → 3 mm, otwór sześciokątny 24,2 + 2 × 0,3 mm (narożniki
  na linii podziału), dwie identyczne połówki (jeden STL) z drukowanym
  zatrzaskiem; druk bez podpór. `python -m cad_project.pipe_cover.cli all`,
  `make pipe-cover-all`.

## [0.9.1] — 2026-12-03

### Zmieniono

- **Doniczka v5.2.0 — Organic Bowl bez rantu** (robocze 5.1.1): usunięty zewnętrzny pas
  rantu i zaokrąglenie „szyjki”; kulista ścianka dochodzi płynnie (C1) do
  otworu i kończy się zaokrągloną krawędzią R2; od środka ścianka grubieje
  do niezmienionego interfejsu wkładu. Tekstura: 48 spiralnych żłobień
  × 0.8 mm, głębokość podąża za promieniem misy, wygasa tuż pod krawędzią.
- Bryła misy zszywana z powierzchni zamiast booleanów ze skórą B-spline
  (szybciej, bez braków pamięci); kontrole wnętrza misy liczone na wnęce.

### Dodano

- Skill `print-scale-guard` + `tools/check_print_scale.py` (`make scale-check
  MODEL=… SCALE=…`): wymiary, które nie mogą się skalować (luz między
  częściami, części kupne, otwory pod łączniki), z dopuszczalnym zakresem
  skali wydruku liczonym z tolerancji w specyfikacji; `--lint` w
  `make process-check`. Przyczyna: wydruk doniczki w 21,95% zmniejszył luz
  0,5 → 0,11 mm i wkład nie wchodził.

### Poprawiono

- „Pikseloza” STL misy: `export_stl_file(absolute=True)` — bezwzględna
  tolerancja cięciwy (build123d stosuje względną: kilka mm na misie);
  binarny STL, test porównuje siatkę z projektowaną powierzchnią.

## [0.9.0] — 2026-12-02

### Dodano

- **Doniczka v5.1.0 — osłonka „Organic Bowl”** (wariant `organic-bowl`):
  nowa forma zbiornika (`src/cad_project/planter/forms.py`) — kulista
  misa (łuk kuli od płaskiej podstawy Ø150, brzusiec Ø180, zaokrąglenie w
  gładki rant) ze spiralnymi żłobieniami; stabilniejsza niż cylinder;
  pełna zgodność z niezmienionym wkładem (luz 0.50 mm), druk bez podpór
  (ściany ≤ 33.2°), pełne dno. Parametry: kształt, promień zaokrąglenia
  rantu, głębokość/liczba/skręt żłobień, grubość ścianki.
- Kontrole dla każdej formy: `rim_seat_matches_insert`,
  `insert_clearance_min` (odległość OCCT), `reservoir_floor_closed`;
  gęstszy skan nawisów dla dużych ścian.
- Raport walidacji: `not_applicable_checks` (sprawdzenie celowo nie
  uruchomione dla wariantu, z powodem); `tools/check_requirements.py`
  odróżnia je od brakujących.

### Poprawiono

- Przekrój 2D (`section-diagram.png`) wycinany przecięciem z bryłą
  pomocniczą — poprawny także dla ścian B-spline (cały brzusiec misy).

## [0.8.0] — 2026-12-02

- v5.0.0 doniczki oznaczona jako **wzór bazowy** — tag
  `planter-v5.0.0-wzor`.


### Zmieniono

- **Doniczka v5.0.0**: lejek (dno wkładu) gładki **z obu stron** — stożek
  15°, spód drukowany na podporach w slicerze (REQ-021, jedyne podpory w
  systemie). Fałdy pod spodem usunięte; reszta bez zmian. Ziemia ~1.40 l,
  woda ~148 ml. Kontrola `insert_supports_only_under_funnel` zastępuje
  `insert_printable_without_supports`.

## [0.7.0] — 2026-12-02

### Zmieniono

- **Doniczka v4.0.0**: **jeden knot** (kolumna 10 mm, Ø skalowana z
  doniczką: Ø50 dla `medium`, Ø36 dla D = 80) pod lejkiem **gładkim od
  strony ziemi** (~15°), z fałdami 45° tylko od spodu — druk bez podpór.
  Ziemia ~1.37 l, woda ~147 ml. Otwory poprzeczne w dolinach fałd.
  Rozwiązuje konflikty REQ-015 i REQ-017; nowe REQ-018, REQ-019.
- Kolumna knotowa zamknięta od dołu dnem ze szczelinami 1.2 mm — ziemia
  nie wypada do zbiornika (REQ-020); nowa kontrola
  `wick_column_bottom_closed`.
- Nowa kontrola walidacji `funnel_radial_slope` (spadek mierzony na bryle).
- `geom_utils.convex_hull_solid` (dokładne wielościany — sektory plis).

## [0.6.0] — 2026-12-02

### Dodano — uporządkowany, deterministyczny proces

- Skille (`.claude/skills/`): `requirements-ledger`, `design-options`,
  `spec-bump`, `new-model-scaffold`, `printability-check`,
  `occt-pitfalls`, `render-review`, `release-and-commit`; polecenie
  `/change-request` łączące je w jedną kolejność.
- Narzędzia (`tools/`, exit code = wynik): `spec_sync.py` (kopia YAML w
  spec.md), `spec_bump.py` (semver + szablon decyzji), `check_requirements.py`
  (rejestr wymagań, blokada przy konflikcie), `scaffold_model.py`
  (szkielet modelu bez wymyślonych wartości), `render_compare.py`
  (porównanie renderów z wydaniem); `make process-check`.
- Wspólne moduły: `geom_utils.py` (bezpieczne `safe_fuse`, `as_part`,
  `revolve_profile`, `check_single_valid_solid`) i `printability.py`
  (nawisy, poziome sufity, powierzchnia na stole) — doniczka korzysta z nich.
- `specs/planter/requirements.yaml` — 15 wymagań doniczki z
  powiązaniem do testów/kontroli; REQ-015 („jeden knot”) oznaczone jako
  otwarty konflikt z v3.0.0 (do decyzji użytkownika).
- Testy: `tests/test_geom_utils.py`, `tests/test_process_tools.py`.

## [0.5.0] — 2026-12-02

### Zmieniono

- **Doniczka v3.0.0**: dokładnie **dwie** drukowane części. Osobna płyta
  dna (v2) usunięta — dno zintegrowane z wkładem jako zespół płytkich
  miseczek 45° nad 19 kolumnami knotowymi (druk bez podpór, wkład stoi
  na kolumnach; dno wznosi się ~13 mm). Ziemia ~1.30 l.
- Geometria funkcjonalna oddzielona od dekoracyjnej: stała ścianka
  funkcjonalna, wzór tylko w strefie dekoracyjnej 1.5 mm; walidacja
  sprawdza na bryle, że wzór nie zmienia wnętrza.

### Dodano

- Moduły wzorów `src/cad_project/planter/patterns.py`: `smooth`,
  `spiral_ribs`, `waves`, `diamonds`; warianty `medium-waves`,
  `medium-diamonds`.
- Rendery: obie części osobno, złożenie, widok rozstrzelony, przekrój 3D
  oraz przekrój 2D mechanizmu samonawadniania cięty z rzeczywistej
  geometrii (`planter/diagrams.py`); wspólna funkcja `render_scene_png`.

## [0.4.0] — 2026-12-02

### Zmieniono

- **Doniczka v2.0.0** (`specs/planter/`, zmiana konstrukcji): lejek 45°
  zastąpiony osobną, płaską **płytą dna** z kolumną knotową i żebrami
  usztywniającymi — 3 części (zbiornik, wkład, płyta dna). Ziemi ~1.34 l
  zamiast ~1.0 l (+34%) przy tej samej wysokości.
- Detale wykończenia: fazowania 45° krawędzi (kompensacja „stopy słonia”),
  gładkie pasy faktury na dole i górze, wycięcia na palce w kołnierzu,
  fazowany wlot rurki do dolewania, kluczowanie płyty dna wycięciem na
  rurkę, wytłoczone oznaczenie `<wariant> v<wersja>` na dnie zbiornika.
- STL eksportowane w orientacji druku (płyta dna odwrócona), STEP w
  pozycji złożonej; skan nawisów działa na orientacji druku.

## [0.3.0] — 2026-12-02

### Dodano

- Trzeci, niezależny model: **doniczka samonawadniająca**
  (`self-watering-planter-001`) jako generyczny system — stałe reguły
  konstrukcji, warianty zmieniają tylko rozmiar i fakturę.
  - Dwie części drukowane bez podpór: zbiornik (faktura `smooth` /
    `spiral_ribs`, gniazdo 45°) i wkład (lejek 45°, kolumna knotowa z
    rombowymi szczelinami, szczeliny wentylacyjne, rurka do dolewania Ø12).
  - Specyfikacja `specs/planter/`, kod `src/cad_project/planter/`, testy
    `tests/planter/` (42 testy), wyjście `output/planter/<wariant>/`.
  - Walidacja mierzy na bryle: brak nawisów > 45°, brak kolizji części,
    średnicę, wysokość, pojemność wody i objętość ziemi.
  - Wariant startowy `medium` (Ø140×130, spiralne żeberka).
- **Wersjonowanie**: wspólny moduł `src/cad_project/releases.py` i komendy
  `release` / `releases` w CLI wszystkich trzech modeli — niezmienne
  archiwum zwalidowanych plików w `…/releases/v<spec_version>/` z
  `manifest.json` (SHA-256, commit git).
- Makefile: `release`, `releases`, `rifle-release`, `rifle-releases`,
  `planter-*` (z `VARIANT=`).

## [0.2.0] — 2026-07-28

### Dodano

- Drugi, niezależny model: **magnetyczny uchwyt na lufę karabinu do sejfu**
  (`magnetic-rifle-mount-001`), dwuczęściowy (base + arm), regulowany w
  zakresie 80–140mm, z rzeczywistym, drukowalnym gwintem trapezowym
  (biblioteka `bd_warehouse`, nowa zależność).
  - Specyfikacja: `specs/rifle-mount/{spec.md,parameters.yaml,constraints.md,decisions.md}`.
  - Kod: `src/cad_project/rifle_mount/{parameters,model,validation,cli}.py`
    — reużywa generyczne `measurements.py`/`exports.py`/`rendering.py`.
  - Wyjście: osobne drzewo `output/rifle-mount/{step,stl,previews,reports,logs}/`.
  - Testy: `tests/rifle_mount/` (31 testów, fixture sesyjna w `conftest.py`
    ze względu na ~20-30s czas budowania per część).
  - Makefile: `rifle-build`, `rifle-validate`, `rifle-render`, `rifle-all`,
    `rifle-clean`, `rifle-view`.
- Opcjonalny viewer **FreeCAD**: `scripts/view.sh` (+ `make view` /
  `make rifle-view`), wykrywa instalację natywną lub Flatpak
  (`org.freecad.FreeCAD`); nie jest zależnością pipeline'u.
- `.claude/CLAUDE.md` zaktualizowany o tabelę wielu modeli w repozytorium.

### Zmieniono

- `pyproject.toml`: dodano zależność `bd_warehouse`, zaktualizowano opis
  projektu (wiele modeli), wersja pakietu 0.1.0 → 0.2.0.

## [0.1.0] — 2026-07-28

### Dodano

- Specyfikacja: `specs/spec.md`, `specs/parameters.yaml` (maszynowe źródło
  parametrów), `specs/constraints.md`, `specs/decisions.md`.
- Parametryczny model uchwytu montażowego (`src/cad_project/model.py`)
  zbudowany w Build123d: podstawa 100×40×5 mm, cztery otwory montażowe
  Ø5 mm (odsunięcie 8 mm od krawędzi), zaokrąglenie krawędzi zewnętrznych
  R3 mm.
- Pomiary geometrii (`measurements.py`): bounding box, objętość,
  powierzchnia, liczba brył, poprawność bryły, opcjonalna masa.
- Eksplicytna walidacja regułowa (`validation.py`) z raportem JSON
  (`output/reports/validation-report.json`).
- Eksport STEP/STL (`exports.py`), deterministyczny (stały znacznik czasu w
  STEP).
- Headless renderowanie podglądu PNG w rzucie izometrycznym
  (`rendering.py`) — matplotlib + ręczne cieniowanie, bez zależności od
  VTK/GUI; błędy renderera raportowane niezależnie od eksportu STEP/STL.
- CLI (`cli.py`): `build`, `export`, `render`, `validate`, `all`, `clean`.
- Skrypty powłoki (`scripts/*.sh`) i `Makefile`.
- Zestaw testów pytest (34 testy): wymiary, geometria/determinizm/błędy,
  eksporty/renderowanie, zgodność specyfikacji.
- Konfiguracja Claude Code: `.claude/CLAUDE.md`, polecenia
  (`/generate-model`, `/build-model`, `/validate-model`, `/review-model`),
  skille (`spec-reader`, `cad-generator`, `cad-validator`, `cad-reviewer`).
- `docs/mcp-roadmap.md` — plan na przyszłość dla serwera MCP.
