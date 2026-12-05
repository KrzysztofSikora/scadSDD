# Log decyzji projektowych — Doniczka z tyczką mchową — system skręcany

## v0.1.0 — nowy model (2026-12-04)

**Wymagania użytkownika:** REQ-001…REQ-010 (`requirements.yaml`): tyczka +
doniczka, tyczka Ø60, segment 200 mm, P1S z zapasem (≤ 220 mm), kapanie
przez otworki, doniczka Ø200 × 190, gniazdo z gwintem w dnie, otwory +
podstawka, złącze A (gwint na segmencie), druk bez podpór.

**Złącze (design-options):** rozważone A — gwint wprost na segmencie,
B — osobna tuleja łącząca, C — bagnet. Wybór użytkownika: **A** (najmniej
części, jedna geometria gwintu wszędzie).

**Własny wygląd:** rombowe okna w przesuniętych rzędach, stożkowa doniczka,
płaska podstawka z żeberkami — bez kopiowania wyglądu produktu ze zrzutów.

### Propozycje Claude'a — DO POTWIERDZENIA przez użytkownika

| Parametr | Wartość | Uzasadnienie |
|---|---|---|
| `pole_wall` | 2,0 mm | 5 obrysów 0,4; sztywność rury Ø60 |
| `thread_pitch` / `thread_depth` | 5 / 1,6 mm | gruby gwint, odporny na błąd FDM, 3 zwoje na 15 mm |
| `thread_flank_angle_deg` | 50° | nawis 40° od pionu — druk bez podpór (REQ-010) |
| `thread_apex_width` | 0,6 mm | ≥ 1,5 szerokości linii — wierzchołek się drukuje |
| `thread_clearance` | 0,3 mm | typowy luz FDM dla gwintów 0,4 mm dyszą; zablokowany na skalę |
| `thread_engagement` | 15 mm | 3 zwoje |
| okna (`window_*`) | romb 12, 8/rząd, co 11, margines 5 | mostki ≥ 2 × ścianka, boki 45° bez podpór |
| `reservoir_length` | 200 mm | jak segment; ~352 ml (zmierzone) |
| `drip_hole_diameter` / `count` | 1,2 mm / 3 | wolne kapanie; do korekty po teście |
| `vent_hole_diameter` | 1,5 mm | napowietrzenie zbiornika |
| `lid_thickness` | 3 mm | |
| `pot_bottom_diameter` | 170 mm | stożek 4,6° — łatwe wyjęcie bryły ziemi |
| `pot_wall` / `pot_floor` | 2,5 / 3 mm | |
| `drain_hole_*` | 8 × Ø8 na r = 60 + 1 w osi | |
| `socket_wall` | 3 mm | |
| `saucer_*` | Ø215, rant 15, ścianka 2, 3 żeberka × 3 mm | doniczka na żeberkach — odpływ spod dna |
| `segment_count` | 4 | złożenie ~0,95 m; system dowolnie rozszerzalny |

### Decyzje techniczne

* Gwint wewnętrzny = odjęcie narzędzia (gwint zewnętrzny o wierzchołku na
  dnie rowka i stopie na średnicy wierzchołków gwintu wewnętrznego +
  rdzeń), bo `bd_warehouse` gwint wewnętrzny daje nawis 88°. Szerokość
  stopy narzędzia jest przyłożona dokładnie na średnicy wierzchołków
  (`interference` poniżej) — inaczej flanki się przechylają i szczelina
  spada z 0,23 do 0,08 mm (zmierzone).
* Powierzchnia przewężenia i rdzeń narzędzia +0,02 mm za dnem rowka —
  wspólne ściany dawały mikrościanki z nawisem 88° (`occt-pitfalls`).
* Rendery przekroju tną płaszczyzną obróconą o 10° — szwy brył obrotowych
  leżą na XZ i cięcie dokładnie tam zawodzi w OCCT.

## 2026-12-04 — v1.0.0 — Osłonka + wiszący wkład (system jak v5.1.0) zamiast doniczki z podstawką; lejek 15° z fałdami 45° pod spodem, kolumna-gniazdo tyczki do wody, bez rurki

**Wymagania**: REQ-011, REQ-012, REQ-013, REQ-014, REQ-015 (`requirements.yaml`)

**Problem**: użytkownik: „rozwiń i zaprojektuj doniczkę oraz osłonkę tak,
żeby nie trzeba było podstawki, zainspiruj się systemem który jest w 5.1.0,
rurka przelewowa nie będzie potrzebna, chodzi tylko o system
osłonka–doniczka”. Doniczka v0.1.0 miała otwory w dnie i osobną podstawkę
(REQ-008 → zastąpione przez REQ-011).

**Rozważone opcje** (design-options, przekroje koncepcyjne z liczbami dla
osłonki Ø200 × 190): A — lejek 15° gładki od ziemi, fałdy 45° od spodu,
bez podpór (szkic: 2,51 l ziemi, 579 ml wody); B — lejek 15° gładki z obu
stron jak v5.1.0, podpory pod lejkiem — łamie REQ-010 (2,51 l, 698 ml);
C — lejek 45° gładki, bez podpór (2,21 l, 698 ml). **Wybór użytkownika:
A.** Drugie pytanie: Ø200 × 190 (REQ-006) dotyczy **osłonki** (REQ-015).

**Decyzja**:

* Osłonka: stożek Ø170 → Ø200, wysokość 190, ścianka 2,5, pełne dno 3,
  faza 45° gniazda przy krawędzi (interfejs jak v5.1.0).
* Wkład: równoległy do osłonki z luzem 0,5 mm, ścianka 2, stożek 45° na
  gnieździe, kołnierz 3 mm ponad krawędzią, wycięcia na palce.
* Lejek: gładki stożek 15° od strony ziemi, 32 fałdy od spodu (płaskie
  trójkąty 45° przez wierzchołek na osi; spadek dolin 9,77° liczony
  bisekcją tak, by grzbiety były równoległe do stożka ziemi — odwrotnie
  niż w v4, gdzie zadawano dolinę), 16 szczelin 2 × 15 mm w dolinach.
* Kolumna = gniazdo tyczki: Ø62, dno 2 mm nad dnem osłonki, doliny 33 mm
  wyżej (poziom wody 38 mm), dno kolumny 1,2 mm z 13 szczelinami 1,2 mm,
  8 rombowych szczelin 2 × 6 w ściance, u góry gwint złącza (ten sam co
  w segmentach). Dół segmentu stoi na wysokości 27,7 mm, czyli ~10 mm w
  wodzie — mech w tyczce jest knotem. Woda z kroplującego zbiornika
  spływa tyczką do osłonki.
* Bez rurki (REQ-013): dolewanie do zbiornika na tyczce.

Wyniki zmierzone na bryłach: ziemia **2,83 l** (do 10 mm pod krawędzią),
woda w osłonce **760 ml** (do dolin), luz poniżej gniazda 0,498 mm, spadek
lejka 15,0°, nawisy ≤ 45° na wszystkich częściach. (Szkic koncepcyjny
liczył wodę do 33 mm i uproszczoną ściankę — stąd różnice względem
579 ml / 2,51 l.)

**Zmienione parametry / konsekwencje**: usunięte `pot_*`, `drain_hole_*`,
`saucer_*`; `pot_top_diameter`/`pot_height`/`pot_bottom_diameter`/
`pot_wall`/`pot_floor` → `cover_*` (te same wartości); dodane
`fit_clearance`, `insert_wall`, `insert_rim_height`,
`wick_column_floor_gap`, `wick_column_height`, `wick_bottom_*`,
`wick_slot_*`, `funnel_soil_slope_deg`, `funnel_pleat_count`,
`floor_slot_*`, `grip_notch_*`. `fit_clearance` zablokowany na skalę.
Segmenty, zbiornik, pokrywka i gwint bez zmian. Kontrole
`pot_drain_holes_open`, `saucer_catches_pot`, `pot_socket_thread_fits`
zastąpione przez `cover_holds_drainage`, `insert_seated_in_cover`,
`insert_socket_thread_fits`, `wick_reaches_water`, `funnel_soil_side_slope`,
`soil_volume`.

**Wartości do potwierdzenia przez użytkownika**: `fit_clearance` 0,5 mm,
`insert_wall` 2 mm, `insert_rim_height` 3 mm (jak v5.1.0);
`wick_column_floor_gap` 2 mm, `wick_column_height` 33 mm (poziom wody 38 mm,
~760 ml); `wick_bottom_*` 1,2 / 1,2 / 4 mm, `wick_slot_*` 2 × 6 mm × 8 (jak
v5.1.0); `funnel_pleat_count` 32; `floor_slot_*` 16 × 2 × 15 mm, odsunięcie
3 mm; `grip_notch_*` 20 × 2 mm; `cover_bottom_diameter` 170, `cover_wall`
2,5, `cover_floor` 3 (przejęte z doniczki v0.1.0).

## 2026-12-04 — v2.0.0 — Lejek wkładu gładki z obu stron jak w v5.1.0 (bez fałd), podpory tylko pod lejkiem

**Wymagania**: REQ-016, REQ-017, REQ-018 (`requirements.yaml`)

**Problem**: użytkownik: „popraw insert aby nie był tak żebrowany jeśli
chodzi o dno, ma być tak jak w 5.1.0, zrób kolejnego release a nie
nadpisuj to samo”, oraz „miałeś zrobić nową wersję a napisałeś poprzednią”
— manifest wydania v1.0.0 wskazywał poprzedni commit (`dbe3ac7`) z
`dirty: true`, bo wydanie powstało przed commitem, a pipeline nadpisuje
śledzone pliki w `output/`.

**Rozważone opcje**: przedstawione przy v1.0.0 (design-options): A — fałdy
pod spodem, B — gładki z obu stron na podporach (jak v5.1.0, opisany jako
łamiący „bez podpór”), C — 45°. Teraz użytkownik wybrał wprost wariant
z v5.1.0 = **B**.

**Decyzja**:

* Lejek gładki z obu stron, spadek 15° (bez zmiany wartości), grubość
  normalna 2 mm; spód = stożek od kolumny na poziomie wody 38 mm. 16
  szczelin równo od 0°.
* REQ-010 (bez podpór) → REQ-017: bez podpór poza spodem lejka; nowa
  kontrola `insert_supports_only_under_funnel` (jak w doniczce v5.0.0+) i
  `funnel_smooth_underside` (spadek spodu i stała grubość mierzone sondami;
  oczekiwana grubość pionowa uwzględnia błąd sondy Ø0,2 mm na stoku:
  2·0,1·tan 15° = 0,054 mm).
* Wersjonowanie (REQ-018): `releases._git_state` liczy `dirty` bez
  generowanego `output/`; kolejność: commit kodu → wydanie → commit
  archiwum wydania, więc manifest wskazuje commit z kodem tej wersji.
  Wydanie v1.0.0 zostaje nietknięte (niezmienne).

Wyniki zmierzone: ziemia **2,89 l** (v1: 2,83), woda w osłonce **761 ml**,
spód lejka 15,0°, powierzchnia na podporach ~20 500 mm²; dół tyczki na
24,8 mm (~13 mm w wodzie).

**Zmienione parametry / konsekwencje**: usunięte `funnel_pleat_count`;
`funnel_soil_slope_deg` = spadek obu stron. Bez zmian: osłonka, kolumna,
szczeliny, segmenty, zbiornik, pokrywka, gwint.

**Wartości do potwierdzenia przez użytkownika**: brak nowych (spadek 15°
jak v5.1.0); pozostają do potwierdzenia wartości z v1.0.0.

## 2026-12-04 — v2.1.0 — Osłonka twist: 12 spiralnych grzbietów 3 mm, skręt 90°, obrys Ø206; wnętrze i wkład bez zmian

**Wymagania**: REQ-019, REQ-020 (`requirements.yaml`)

**Problem**: użytkownik chce osłonkę „w klimacie twist” przy zmianie
wyłącznie osłonki — wkład, tyczka, zbiornik i pokrywka bez zmian, wszystko
ma nadal pasować.

**Rozważone opcje** (skill `design-options`, prototyp w scratchpadzie):
* **A (wybrana przez użytkownika: „grzbiety 3 mm, Ø206”)** — relief tylko
  na zewnątrz: wnętrze, gniazdo i luz do wkładu identyczne jak v2.0.0;
  obrys rośnie o 2 × 3 mm do Ø206 (≤ 220 mm). Ścianka w dolinach =
  `cover_wall`, na grzbietach 5,5 mm; nawis prototypu 13,4° (bez podpór).
* B — twist „wcięty” w ściankę (obrys Ø200 zachowany): wymagałby grubszej
  ścianki albo mniejszego wnętrza, czyli zmiany luzu/wkładu — łamie zakres
  „tylko osłonka”.

**Decyzja**: A. Zewnętrzna skóra = loft 25 przekrojów (periodyczny spline,
240 punktów) po r(θ, z) = stożek + h·(1 + cos(N·(θ − φ(z))))/2, minus
wnętrze osłonki z v2.0.0 (ta sama bryła obrotowa). Walidacja na przekrojach
poziomych w 10% i 90% wysokości: liczba grzbietów, ich wysokość i skręt
modulo podziałka; najcieńsza ścianka.

**Zmienione parametry / konsekwencje**: nowe `twist_rib_count` = 12,
`twist_rib_height` = 3,0 mm (tol. 0,1), `twist_angle_deg` = 90° (tol. 0,5);
check `cover_top_diameter` zastąpiony `cover_outline_diameter`
(206 mm), nowe `cover_twist_ribs`, `cover_min_wall`. Zmierzone: 12
grzbietów, wysokość 2,993 mm, skręt 12,03° mod 30° (oczekiwane 12,00°),
ścianka min 2,503 mm, nawis osłonki 12,7°, obrys 206,0 mm. Wkład, segment,
zbiornik i pokrywka identyczne z wydaniem v2.0.0 (test
`test_only_cover_changed_since_v2`). REQ-015 → REQ-020 (wymiar osłonki z
grzbietami), REQ-019 nowe. Wersja minor (geometria osłonki się zmienia,
interfejsy nie).

**Wartości do potwierdzenia przez użytkownika**: 12 grzbietów, skręt 90°
(dobrane do wyglądu — liczba i skręt nie wpływają na pasowanie);
wysokość 3 mm wybrana przez użytkownika.

## 2026-12-04 — v3.0.0 — Trzon podziemny ze zwężeniem i sitko: mech tylko nad ziemią (wariant B), podłoże w trzonie jako knot

**Wymagania**: REQ-021, REQ-022 (`requirements.yaml`)

**Problem**: w v2.x dolny segment z oknami stał w ziemi (~150 mm ażuru),
a dolne ~13 mm mechu stale w wodzie w kolumnie (mech jako knot, v1.0.0).
Research (BravePot: osobny odpływ tyczki; semi-hydro / Hunker / soil.ninja:
dół tyczki bez mechu lub z keramzytem; poradniki sphagnum: mech stale
mokry rozkłada się w 8–16 mies., „nigdy nie stawiać w warstwie wody”;
ModuGrow: pełny odcinek podziemny, PETG pod ziemią) potwierdził ryzyko
gnicia mechu i korzeni.

**Rozważone opcje** (przedstawione użytkownikowi): A — pełny segment
podziemny; B — dno mechu nad wodą z przegrodą/podłożem poniżej; C — tylko
instrukcja (keramzyt w dolnym segmencie). **Wybór użytkownika: B + zwężenie
(zrzut trzonu z podstawą) + sitko**, „żeby mech nie wpadał poniżej poziomu
ziemi”.

**Decyzja**: nowa część **trzon podziemny** (ten sam gwint co segmenty:
wkręca się w gniazdo wkładu, ma gniazdo dla segmentu 1) zwężony w ziemi do
Ø32 i rozszerzony do Ø60 tuż pod powierzchnią ziemi + **wkładane sitko**
(płaski krążek, druk na płasko, bez nawisów) leżące na stożku 45° pod
gwintem trzonu i dociskane od góry segmentem 1. Górna powierzchnia sitka =
poziom ziemi = dno komory mechu (140 mm nad wodą). Pod sitkiem trzon
wypełnia się podłożem: dół trzonu stoi w wodzie kolumny, okna knota w
dolnej części trzonu łączą podłoże z ziemią — zachowana funkcja knota z
REQ-012 (jak v5.1.0), bez mechu w wodzie. Sitko płaskie i wyjmowane
zamiast wbudowanej przegrody: wbudowana pozioma przegroda byłaby sufitem
(podpory), a lejek wierzchołkiem w dół zaczynałby się „w powietrzu”;
wyjmowane sitko pozwala też wymienić mech i podłoże. Major: nowe części i
zmiana składu tyczki (segment 1 wkręca się w trzon, nie we wkład).

**Zmienione parametry / konsekwencje**: nowe `soil_surface_below_rim` 15,
`stem_outer_diameter` 32, `stem_windows_per_row` 4, `stem_window_rows` 2,
`sieve_thickness` 2, `sieve_hole_diameter` 3, `sieve_hole_pitch` 5;
średnica sitka = wierzchołki gwintu trzonu − `fit_clearance` (51,8 mm).
Zmierzone: trzon 171,0 mm, Ø32 w ziemi, nawis 45°, bez sufitów; sitko 73
otwory (19 nad otworem trzonu), luz do gwintu 0,5 mm, podniesienie ≤ 2,5 mm;
ziemia 3,16 l (było 2,89 l — węższy trzon); okna knota od 62,7 mm (nad
gniazdem 40,1 mm). Osłonka, wkład, segment, zbiornik, pokrywka bez zmian
(test `test_only_cover_changed_since_v2` nadal przechodzi). Nowe checki:
`stem_outer_diameter`, `stem_socket_thread_fits`, `moss_above_soil`,
`sieve_fits_and_retained`, `sieve_holes_open`, `stem_wick_windows_open`.

**Wartości do potwierdzenia przez użytkownika**: poziom ziemi 15 mm pod
kołnierzem wkładu, Ø32 trzonu, 2 × 4 okna knota, sitko 2 mm z otworami
Ø3 co 5 mm (dobrane pod długie włókna sphagnum — drobny/cięty mech może
przechodzić). Zalecenie z researchu (nie geometria): części w ziemi i w
stałej wilgoci drukować z PETG.

## 2026-12-04 — v4.0.0 — Okna segmentów w kształcie skręconych liści; trzon bez otworów, bez knota

**Wymagania**: REQ-023, REQ-024 (`requirements.yaml`)

**Problem**: (1) rombowe okna segmentów wyglądały zbyt technicznie —
użytkownik chce „bardziej premium, finezyjny” kształt; (2) użytkownik chce
trzon podziemny bez otworów.

**Research**: modułowe tyczki na rynku i w repozytoriach druku używają
wzorów liściowych (LEAF Moss Pole — „drukowalny bez podpór dzięki
kształtowi liścia”, Venoe „Leafy”), plastra miodu (Mythos3Design,
j_mak) i Voronoi (Verdex, der Factory, Colleen Jordan — ten ostatni wymaga
podpór). Otwory w pionowej ściance FDM bez podpór: kształt łezki/rombu,
górny czubek nie bardziej płaski niż 45°.

**Rozważone opcje** (pytanie do użytkownika): A — liście skręcone
(pochylone jak twist osłonki); B — wydłużony plaster miodu z ostrymi
końcami; C — liście proste. **Wybór: A**. Trzon: „pełny, bez knota”
(zalecane) albo pełny trzon + kieszenie knotowe w lejku. **Wybór: pełny,
bez knota** — REQ-012 (knot) zastąpione REQ-024.

**Decyzja**: okno = liść: podstawa półkole Ø7, boki b·cos(π·t/2) do
ostrego czubka (półkąt 18,4°), długość 20, pochylenie 20° w kierunku
skrętu twistu (czubek + pochylenie = 38,4° ≤ 45°); 7 okien w rzędzie co
13 mm, rzędy przesunięte o pół podziałki — wartości dobrane skryptem tak,
żeby najwęższy mostek do każdego sąsiada ≥ 2 × ścianka (4,4 mm). Kontur
budowany z dwóch splajnów i łuku (gładki: ~290 ścian segmentu zamiast
~7400 przy wielokącie — walidacja 77 s zamiast 14 min). Trzon bez okien;
check `stem_wick_windows_open` zastąpiony `stem_solid_wall`,
`wick_reaches_water` zastąpiony `pole_drains_to_cover`.

**Zmienione parametry / konsekwencje**: `window_size` → `window_length`
20, `window_width` 7, `window_tilt_deg` 20; `windows_per_row` 8 → 7;
`window_row_pitch` 11 → 13; usunięte `stem_windows_per_row`,
`stem_window_rows`. Zmierzone: 77 okien na segment (11 rzędów × 7, było
13 × 8 = 104 romby), wszystkie przelotowe, nawis ścianek okien 38,3°,
segment drukowalny bez podpór; trzon: 72/72 sondy w pełną ściankę.
Ziemia 3,16 l, woda w osłonce 761 ml (bez zmian). Konsekwencja wyboru
„bez knota”: osłonka nie nawadnia już ziemi od dołu — ziemię podlewa się
z góry, woda zebrana w osłonce paruje (nawilża) i trzeba ją okresowo
wylewać, jeśli się zbiera. Osłonka, wkład, sitko, zbiornik i pokrywka bez
zmian.

**Wartości do potwierdzenia przez użytkownika**: liść 20 × 7 mm,
pochylenie 20°, 7 okien w rzędzie co 13 mm (dobrane pod wygląd i
drukowalność).

## 2026-12-04 — v4.1.0 — Parametryczny plik OpenSCAD dla MakerWorld (bez zmiany geometrii)

**Wymagania**: REQ-025 (`requirements.yaml`)

**Problem**: użytkownik chce publikować model na MakerWorld jako
parametryczny („Customize”). MakerWorld (Parametric Model Maker) uruchamia
po swojej stronie skrypt OpenSCAD, a model jest w Build123d — STL nie da się
zrobić parametrycznym.

**Research**: Parametric Model Maker wykonuje wgrany plik `.scad`; zmienne
z początku pliku (sekcje `/* [..] */`, komentarze z zakresem) stają się
kontrolkami Customizera; dostępne są tylko biblioteki zainstalowane na
MakerWorld (głównie BOSL2); wersja OpenSCAD po ich stronie nie jest
oficjalnie udokumentowana (źródła: forum Bambu Lab, all3dp, nieoficjalna
dokumentacja PMM).

**Rozważone opcje** (pytanie do użytkownika): parametry w Customizerze —
„bezpieczne” (wygląd + liczba segmentów + wysokość osłonki), „wszystkie”
(łącznie z gwintami i luzami), „tylko wygląd”. **Wybór: tylko wygląd.**
Zakres: tylko ten model albo wszystkie modele. **Wybór: tylko moss pole.**

**Decyzja**:
* Jeden samodzielny plik `.scad`, bez bibliotek (bez zależności od wersji
  BOSL2 na MakerWorld), zgodny z OpenSCAD 2021.01. Gwint napisany w
  OpenSCAD jako helisa z tym samym profilem i fazą co `bd_warehouse.Thread`
  (końce „fade” na 90°), więc części ze STL i z Customizera pasują do siebie.
* Plik jest **generowany** (`src/cad_project/moss_pole_planter/openscad.py`)
  z tych samych funkcji co model: profile obrotowe przeniesione do
  publicznych funkcji `model.py` (refaktor bez zmiany geometrii), liczby
  zablokowane w `[Hidden]`. W pliku liczone są tylko: kontur liścia i
  rozkład okien, twist osłonki, reguły wykonalności (`assert()`).
* Nowa reguła w `derive_dimensions()` i w pliku: nawis grzbietów twist ≤
  45° (górne oszacowanie atan(pochylenie + h·n·φ'/2); obecnie 12,8°, zmierzony
  12,7°) — przy dużym skręcie Customizer mógłby inaczej dać osłonkę z
  podporami.
* Walidacja `openscad_matches_model`: OpenSCAD renderuje każdą część,
  porównanie z Build123d — objętość ≤ 0,5 %, pole ≤ 1 %, gabaryt ≤ 0,15 mm,
  rozbieżność przynależności punktów ≤ 2 % (1500 losowych w gabarycie + 600
  w każdej strefie gwintu; błędna faza/skręt gwintu dałby ~50 %). Granice
  wynikają z przybliżenia siatki OpenSCAD (okręgi $fn 180, małe otwory
  $fn 48, 72 odcinki helisy na zwój, osłonka z 72 przekrojów liniowych
  zamiast loftu splajnami), nie z dopasowania do wyniku.
  `openscad_refuses_infeasible_look`: 4 niewykonalne wyglądy kończą się
  `assert()` z tym samym komunikatem co w Pythonie, bez STL.
* **Na żądanie** (polecenie użytkownika: „scad ma być generowany na żądanie,
  nie psuj flow”): komenda `python -m cad_project.moss_pole_planter.cli
  openscad` zapisuje `.scad` + README i raport porównania
  `openscad/openscad-report.json`; `all`, `validate` i `release` działają jak
  w v4.0.0 (bez OpenSCAD, bez dodatkowych minut). Porównanie wymaga
  zainstalowanego `openscad` (`--no-check` tylko zapisuje plik).

**Zmienione parametry / konsekwencje**: brak zmian wartości i geometrii
(STL/STEP bajtowo identyczne z v4.0.0). Katalog `openscad/` powstaje
tylko na żądanie i nie wchodzi do archiwum wydania.

**Wartości do potwierdzenia przez użytkownika**: zakresy suwaków
Customizera (tylko granice interfejsu — wykonalność sprawdzają `assert()`):
długość liścia 12–30 mm, szerokość 3–12 mm, pochylenie −35…35°, 3–12 liści
w rzędzie, odstęp rzędów 8–30 mm, 3–24 grzbiety, wysokość grzbietu
0,5–10 mm, skręt −360…360°.
