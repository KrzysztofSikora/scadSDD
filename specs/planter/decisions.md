# Log decyzji projektowych — Self-Watering Planter

## 2026-12-02 — Trzeci, niezależny model

**Decyzja**: nowa specyfikacja `specs/planter/`, kod
`src/cad_project/planter/`, testy `tests/planter/`, wyjście
`output/planter/<wariant>/`. Reużyte współdzielone moduły
`measurements.py`, `exports.py`, `rendering.py`; modele `bracket-001` i
`magnetic-rifle-mount-001` nie są modyfikowane (poza dodaniem komendy
`release`, patrz niżej).

## 2026-12-02 — Generyczny system zamiast jednej doniczki

**Decyzja**: konstrukcja jest stała, wariant wybiera tylko
`outer_diameter`, `height` i fakturę. Wszystkie inne wymiary wylicza
`derive_dimensions()`.

**Uzasadnienie**: wyraźne życzenie użytkownika („system ten sam, zmieniać
tylko rozmiar i fakturę”). Dzięki temu nowy wariant to kilka linii YAML,
a reguły drukowalności i dopasowania są sprawdzane raz dla wszystkich.

**Konsekwencja**: `parameters.yaml` ma dodatkowe sekcje `variants` i
`default_variant`; wariant niewykonalny (np. za niski dla swojej
średnicy) jest odrzucany `SpecificationError`, nigdy „naprawiany”.

## 2026-12-02 — Reguły systemu (zatwierdzone przez użytkownika)

Zatwierdzone wprost: ścianka 2.0 mm, luz promieniowy 0.5 mm, lejek 45° +
kolumna knotowa (średnica 25% wkładu, min. 25 mm, 2 mm nad dnem),
szczeliny 2 mm w lejku, rombowe szczeliny 2×10 mm w kolumnie, rurka do
dolewania Ø12 mm wbudowana w ściankę, PETG, stół 220×220, zakresy
D 80–200 mm i H 80–250 mm, tylko przekrój okrągły, faktury `smooth` (baza)
i `spiral_ribs` (domyślna głębokość 1.2 mm), wariant startowy `medium`
Ø140×130.

**Wartości dobrane przy implementacji — do potwierdzenia przez
użytkownika** (nie były częścią zatwierdzonej listy):

| Parametr | Wartość | Uzasadnienie |
|---|---|---|
| `wick_column_height` | 20 mm | nominalna głębokość wody 22 mm → ~290 ml dla `medium` |
| `insert_rim_height` | 3 mm | kołnierz wystarczająco wysoki, by chwycić wkład palcami |
| `min_soil_wall_height` | 10 mm | wkład musi mieć choć krótką pionową ściankę nad lejkiem |
| `texture_depth_max` | 3 mm | powyżej żeberka stają się kruche i łapią brud |
| `funnel_slot_length` / `count` / `inner_offset` | 15 mm / 12 / 3 mm | wentylacja lejka bez osłabienia go |
| `wick_slot_count` | 8 | równomierny dopływ wody do kolumny |
| `fill_tube_wall_margin` | 1 mm | unika stycznych (zdegenerowanych) operacji boolowskich |
| żeberka `count` / `twist_deg` (`medium`) | 24 / 60° | podziałka ~18 mm; kąt helisy ~30° (< 45°) |

## 2026-12-02 — Wyprowadzenie wymiarów

Oznaczenia jak w `spec.md` („Geometria”).

```
R_core = D/2 − t                 R_in   = R_core − w
R_seat = R_in + w/2              R_ins  = R_in − fit_clearance
H_res  = H − insert_rim_height
R_col  = max(ratio · 2·R_ins, wick_column_min_diameter) / 2
Z_cb   = floor_thickness + wick_column_floor_gap
Z_fb   = Z_cb + wick_column_height
Z_ft   = Z_fb + (R_ins − R_col) / tan(45°)
Z_seat = H_res − (R_seat − R_ins)
soil_wall = Z_seat − Z_ft  ≥ min_soil_wall_height
```

`medium` (D=140, H=130, t=1.2): R_core=68.8, R_in=66.8, R_seat=67.8,
R_ins=66.3, H_res=127, R_col=16.575, Z_cb=4, Z_fb=24, Z_ft=73.725,
Z_seat=125.5, soil_wall=51.775 mm.

Wynika z tego minimalna wysokość wariantu dla danej średnicy (lejek 45°
„zjada” wysokość proporcjonalnie do średnicy), np. dla D=200 (gładka)
H ≥ ~111 mm. Komunikat `SpecificationError` podaje dokładną minimalną
wysokość.

## 2026-12-02 — Gniazdo wkładu: stożek 45° zamiast płaskiego kołnierza

**Problem**: płaski kołnierz wystający poza ściankę wkładu (o luz +
ściankę zbiornika, 2.5 mm) to poziomy nawis — wymagałby podpór.

**Decyzja**: wewnętrzna krawędź zbiornika ma fazowanie 45° o szerokości
`w/2`; wkład rozszerza się stożkiem 45° od `R_ins` do `R_seat` dokładnie
po tej samej płaszczyźnie stożkowej i powyżej ma pionowy kołnierz
`R_seat`. Wkład opiera się na stożku (samocentrowanie), nie ma żadnej
poziomej powierzchni skierowanej w dół. Na górze zbiornika zostaje
widoczny pierścień `R_seat…R_core` (1 mm).

## 2026-12-02 — Ścianka lejka: przesunięcie o w·√2

Wnętrze lejka jest równoległe do zewnętrza i odsunięte prostopadle o
`w`, czyli poziomo o `w·√2`; punkty przecięcia z pionowymi ściankami
(kolumna, ścianka wkładu) są przez to podniesione o `w·(√2 − 1)`. Dzięki
temu lejek ma tę samą grubość (2 mm) co reszta wkładu.

## 2026-12-02 — Rurka do dolewania przycięta obwiednią

Rurka jest walcem przyciętym obwiednią wkładu: kończy się dokładnie na
zewnętrznej powierzchni lejka, więc stoi na lejku i nie ma „wiszącego”
dolnego końca. Otwór Ø12 przechodzi przez lejek do zbiornika. Oś rurki
jest odsunięta tak, by otwór był 1 mm (`fill_tube_wall_margin`) od
wewnętrznej powierzchni ścianki — styczność dawała w prototypie ryzyko
zdegenerowanych operacji boolowskich.

## 2026-12-02 — Faktura spiralna: wyciągnięcie ze skrętem

`Solid.extrude_linear_with_rotation` przekroju „rdzeń + koła żeberek”.
Kąt helisy na zewnętrznym promieniu musi być ≤ 45° (warunek wstępny);
zmierzony najgorszy nawis zbiornika `medium` to ~18° (boki żeberek).
Skręt liczony na całej wysokości zbiornika, żeberka zaczynają się na
stole.

## 2026-12-02 — Wersjonowanie: archiwum plików

**Decyzja** (wybór użytkownika: „tylko archiwum plików”, bez tagów git):
wspólny moduł `src/cad_project/releases.py` i komenda `release` w CLI
każdego modelu. `release` uruchamia pełny pipeline i — tylko przy
`status: passed` — kopiuje STEP/STL/PNG/raport do
`<output modelu>/releases/v<spec_version>[/<wariant>]/` z
`manifest.json` (SHA-256 plików, commit git i flaga „dirty”, data).
Wydanie jest niezmienne: istniejący katalog wersji nigdy nie jest
nadpisywany, nowa geometria wymaga podbicia `spec_version`. `clean` nie
usuwa wydań.

Lokalizacje: `output/releases/` (bracket — jego wyjście jest w korzeniu
`output/`), `output/rifle-mount/releases/`, `output/planter/releases/`.

## 2026-12-02 — v2.0.0 — płaskie dno (opcja A) i detale „premium”

**Problem** (zgłoszony przez użytkownika): lejek 45° z v1 zabierał
~50 mm wysokości (⅓ doniczki `medium`) — pod nim powstawała pusta
przestrzeń, ani ziemia, ani woda.

**Rozważone** (przekroje porównawcze pokazane użytkownikowi): A — osobna
płaska płyta dna (3 części), B — kilka płytkich mini-lejków (2 części),
C — wyższy poziom wody pod lejkiem. **Wybór użytkownika: A**, z
poleceniem „zadbaj o detale, to ma być produkt premium”.

**Decyzja konstrukcyjna**:
* Wkład staje się tuleją z otwartym dnem i pierścieniową półką na dole
  (półka leży na stole przy druku — zero nawisów).
* Płyta dna drukowana płasko (do góry nogami) jest wkładana od góry,
  zanim nasypie się ziemię, i opiera się na półce. Kolumna knotowa i
  żebra są pod płytą — w druku rosną pionowo do góry.
* Kolumna nadal kończy się 2 mm nad dnem zbiornika (zatwierdzone w v1).
  Spód płyty leży na `Z_cb + wick_column_height`, więc kolumna ma tę samą
  wysokość co w v1; nominalny poziom wody to spód wkładu (2 mm szczeliny
  powietrznej pod płytą). Woda `medium`: ~263 ml (v1: ~291 ml — o 2 mm
  niższy poziom), ziemia: ~1340 ml (v1: ~997 ml, **+34%**).
* Usunięto parametry lejka (`funnel_slot_*`) i `min_soil_wall_height`;
  zastąpiono je `floor_*` i `min_soil_depth`.

**Wyprowadzenie wymiarów (v2)**:

```
R_core = D/2 − t           R_in   = R_core − w        R_seat = R_in + w/2
R_ins  = R_in − fit_clearance                         R_ins_in = R_ins − w
R_ledge = R_ins_in − floor_ledge_width
R_plate = R_ins_in − floor_plate_clearance
R_rib   = R_ledge − floor_plate_clearance   (żebra przechodzą przez otwór półki)
R_col   = max(ratio · 2·R_ins, wick_column_min_diameter) / 2
H_res = H − insert_rim_height
Z_cb = floor_thickness + wick_column_floor_gap
Z_pb = Z_cb + wick_column_height         Z_ib = Z_pb − floor_ledge_thickness
Z_pt = Z_pb + floor_plate_thickness      soil_depth = H − Z_pt ≥ min_soil_depth
żeberka faktury: od b do z1 = H_res − b − t
```

`medium`: R_ins_in=64.3, R_ledge=60.3, R_plate=64.0, R_rib=60.0,
Z_ib=22, Z_pb=24, Z_pt=26.4, soil_depth=103.6, żeberka 4.0…121.8 mm
(kąt helisy 31.9°).

Skutek uboczny: v1 odrzucała szerokie, niskie warianty (lejek „zjadał”
wysokość proporcjonalnie do średnicy, np. Ø200 wymagało H ≥ ~111 mm).
W v2 minimalna wysokość nie zależy od średnicy (≈ 26.4 + 40 mm ziemi).

**Detale „premium”** — wartości dobrane przy implementacji, **do
potwierdzenia przez użytkownika**:

| Detal | Parametr(y) | Wartość | Po co |
|---|---|---|---|
| Fazowania 45° krawędzi widocznych | `edge_chamfer` | 0.6 mm | estetyka, brak ostrych krawędzi, kompensacja „stopy słonia” (części pasują bez obróbki) |
| Gładkie pasy pełnej średnicy na dole i górze | `texture_band_height` | 4 mm | „oprawienie” faktury, równa krawędź stawiania i trzymania; górny pas zaczyna się stożkiem 45° |
| Płyta dna | `floor_plate_thickness` / `floor_plate_clearance` | 2.4 / 0.3 mm | sztywność, łatwe włożenie |
| Półka wkładu | `floor_ledge_width` / `floor_ledge_thickness` | 4 / 2 mm | obwodowe podparcie płyty; szczelina powietrzna nad wodą |
| Żebra pod płytą | `floor_rib_count` / `_thickness` / `_height` | 6 / 2 / 5 mm | przenoszą ciężar mokrej ziemi (~1.5 kg dla `medium`) |
| Szczeliny w płycie | `floor_slot_*` | 2×15 mm, pierścienie co 4 mm, co 15° | drenaż i napowietrzenie; omijają żebra i rurkę |
| Kluczowanie płyty | `fill_tube_clearance` | 0.5 mm | wycięcie wokół rurki — płyta wchodzi tylko w jednej orientacji i nie obraca się |
| Fazowany wlot rurki | `fill_tube_mouth_chamfer` | 1.2 mm | łatwiejsze trafienie strumieniem wody |
| Wycięcia na palce w kołnierzu | `grip_notch_width` / `_depth` | 20 / 2 mm | wygodne wyjęcie wkładu; gniazdo stożkowe nienaruszone |
| Oznaczenie wydania na dnie zbiornika | `label_text_height` / `label_emboss_height` | 6 / 0.6 mm | identyfikowalność: `medium v2.0.0` łączy wydruk z wydaniem w `releases/` |
| Min. głębokość ziemi | `min_soil_depth` | 40 mm | minimum dla ziół/sukulentów |

**Orientacja druku i eksport**: STL od razu w orientacji druku (płyta
dna odwrócona), STEP w pozycji złożonej — otwarcie trzech plików STEP
razem daje złożenie. Skan nawisów działa na częściach w orientacji druku;
test pilnuje, że płyta w pozycji złożonej **nie** przeszłaby skanu (czyli
że orientacja ma znaczenie i jest sprawdzana).

## 2026-12-02 — v3.0.0 — dokładnie dwie części, dno miseczkowe, moduły wzorów

**Wymaganie** (polecenie użytkownika): model ma składać się z dokładnie
dwóch części — zewnętrznej doniczki (zbiornik) i wyjmowanego wkładu ze
**zintegrowanym** dnem i mechanizmem pobierania wody; płyta dna nie może
być trzecim elementem. Zachować jeden system samonawadniania, oddzielić
geometrię funkcjonalną od dekoracyjnej, wzory (żebra, fale, romby) jako
wymienne moduły bez wpływu na działanie i dopasowanie, zachować wymiary,
tolerancje i możliwie dużą pojemność ziemi, druk bez zbędnych podpór.

**Problem**: dno zintegrowane z wkładem drukowanym pionowo musi „wyrosnąć”
z tego, co stoi na stole (kolumny knotowe). Płaskie dno = poziomy nawis
(podpory); pojedynczy lejek 45° (v1) = ~50 mm straconej wysokości.

**Decyzja — dno miseczkowe**: wiele kolumn knotowych (Ø14, rozstaw
~25 mm, 19 dla `medium`), każda zakończona płytką miseczką 45°. Dno jest
dolną obwiednią tych stożków: wznosi się tylko o odległość do najbliższej
kolumny minus jej promień — **~13 mm** zamiast ~50 mm. Wkład stoi przy
druku na kolumnach, wszystkie powierzchnie skierowane w dół mają 45°.
Wynik dla `medium`: ziemia **~1.30 l** (v1: ~1.00 l, v2 z osobną płytą:
~1.34 l), woda ~249 ml, głębokość ziemi ~90 mm.

**Rozważone i odrzucone**: druk wkładu do góry nogami z płaskim dnem
(dno byłoby mostem Ø128 mm); płaskie dno z wewnętrznymi żebrami od stołu
(żebra przez całą wysokość ziemi); klik/zatrzask płyty (nadal dwa
elementy dna).

**Układ kolumn**: kolumna na osi + koncentryczne pierścienie (skrajny
przy ściance), liczba na pierścieniu z obwodu/rozstawu, przesunięcie o
pół podziałki i redukcja liczby, aż rurka do dolewania zmieści się
między kolumnami. Rozważono siatkę heksagonalną — przy ściance i rurce
zostawiała luki z wzniesieniem do ~37 mm; pierścienie dają ~13 mm.

**Geometria funkcjonalna vs dekoracyjna**:
* `FunctionalDimensions` zależy tylko od `outer_diameter` i `height`
  (test: identyczne dla wszystkich wariantów `medium*`).
* Ścianka funkcjonalna ma stały promień `D/2 − decor_zone_depth`
  (1.5 mm strefy). W v1/v2 wnętrze zależało od głębokości wzoru (`R_core =
  D/2 − t`), więc zmiana wzoru zmieniała wkład — naruszałoby to nowe
  wymaganie. Koszt: wnętrze `medium` mniejsze o 0.3 mm w promieniu niż
  w v2 (głębokość wzoru była 1.2 mm).
* Wzory to moduły (`patterns.py`, interfejs `DecorPattern`: `check()` +
  `relief()`); framework przycina relief do strefy i dokleja gładkie pasy.
  Walidacja sprawdza na bryle, że wnętrze zbiornika jest identyczne z
  samą powłoką funkcjonalną (`pattern_confined_to_decor_zone`).
* Dodano wzory `waves` i `diamonds` oraz warianty `medium-waves`,
  `medium-diamonds` (ten sam rozmiar co `medium`) jako dowód
  wymienności.

**Parametry** — usunięte (płyta dna v2): `floor_plate_*`, `floor_ledge_*`,
`floor_rib_*`, `floor_slot_ring_gap`, `floor_slot_angular_pitch_deg`,
`fill_tube_clearance`, `wick_column_diameter_ratio`,
`wick_column_min_diameter`, `texture_depth_max`. Dodane:
`wick_column_diameter`, `wick_column_pitch`, `wick_column_wall_margin`,
`floor_slot_count_per_cup`, `decor_zone_depth`. Zmienione:
`wick_slot_count` 8 → 4 (na kolumnę Ø14), `floor_slot_length` 15 → 5 i
`floor_slot_inner_offset` 3 → 1.5 (szczeliny w małych miseczkach).
Zachowane bez zmian: ścianka, dno, luzy, gniazdo, kołnierz, rurka,
prześwit i wysokość kolumn, fazowania, wycięcia, oznaczenie, zakresy.

**Wartości dobrane przy implementacji — do potwierdzenia przez
użytkownika**: `wick_column_diameter` 14 mm (otwór Ø10 na ziemię),
`wick_column_pitch` 25 mm, `wick_column_wall_margin` 1 mm,
`decor_zone_depth` 1.5 mm, szczeliny miseczek 2×5 mm ×6, warianty
`medium-waves` (1.5 mm, 18 fal) i `medium-diamonds` (1.0 mm, 16+16,
±50°).

**Rendery**: dodano wspólną, opcjonalną funkcję `render_scene_png`
(`rendering.py`) — wiele części w kolorach, sortowanie po trójkątach;
`render_preview_png` bez zmian (pozostałe modele nienaruszone). Przekrój
mechanizmu (`planter/diagrams.py`) jest cięty z rzeczywistych brył (woda,
ziemia, obie części), nie rysowany ręcznie.

## 2026-12-02 — v4.0.0 — jeden knot pod plisowanym lejkiem o delikatnym kącie

**Wymagania**: REQ-015, REQ-016 (`requirements.yaml`)

**Problem**: v3.0.0 miała 19 kolumn knotowych, choć użytkownik wymagał
jednego knota (REQ-015, z opcji A) — Claude rozwiązał wtedy konflikt sam,
zamiast zapytać. Jednocześnie lejek 45° z v1 marnował ~50 mm wysokości, a
gładki lejek o delikatnym kącie (o co prosił użytkownik) nie drukuje się
bez podpór w żadnej orientacji (nawis 75–80° od pionu, REQ-005).

**Rozważone opcje** (pokazane użytkownikowi z liczbami dla Ø140×130):
A — lejek plisowany ~10° (bez podpór, ~1.25 l ziemi); B — gładki lejek 15°
z podporami (~1.26 l); C — gładki lejek 45° z kolumną Ø50 (1.13 l).
**Wybór użytkownika: A** („A, zrób lejek plisowany”).

**Decyzja**: jedna centralna kolumna knotowa Ø50 + lejek plisowany. Doliny
fałd opadają ku kolumnie pod `funnel_radial_slope_deg` = 10°; 32 fałdy;
amplituda fałdy rośnie liniowo z promieniem (`k·r`), więc każda ścianka
jest płaskim trójkątem przez wierzchołek na osi, nachylonym dokładnie
`90° − max_overhang_angle_deg` = 45° (współczynnik `k` liczony bisekcją w
`pleat_amplitude_coefficient()`). Przestrzeń pod lejkiem = suma 32
wypukłych sektorów (`geom_utils.convex_hull_solid`), łączonych
sekwencyjnie. Grubość lejka w pionie = `w / cos 45°`. Otwory poprzeczne
(2×15 mm) w co drugiej dolinie, pomijane przy rurce. Wkład drukuje się
pionowo, stojąc na pierścieniu kolumny (Ø50).

Wynik `medium`: ziemia **1.28 l** (v1: 1.00, v2: 1.34, v3: 1.30), woda
267 ml, lejek wznosi się 7.3 mm w dolinach i 13.5 mm na grzbietach przy
ściance, spadek zmierzony na bryle 10.0°, nawisy ≤ 45°.

**Zmienione parametry / konsekwencje**: usunięte `wick_column_pitch`,
`floor_slot_count_per_cup`; dodane `funnel_radial_slope_deg` (10°, ±0.5),
`funnel_pleat_count` (32), `floor_slot_valley_step` (2); zmienione
`wick_column_diameter` 14 → 50, `wick_slot_count` 4 → 8,
`floor_slot_length` 5 → 15, `floor_slot_inner_offset` 1.5 → 3. Geometria
zbiornika i wzory dekoracyjne bez zmian. **Skutek uboczny**: stała
kolumna Ø50 wymaga `D ≥ 2·(r_kolumny + 22)` = 94 mm — warianty 80–93 mm są
odrzucane; zapisane jako otwarty konflikt REQ-017 z zatwierdzonym zakresem
80–200 mm (decyzja użytkownika).

**Wartości do potwierdzenia przez użytkownika**: `funnel_radial_slope_deg`
10°, `funnel_pleat_count` 32, `floor_slot_valley_step` 2,
`wick_column_diameter_max` 50 mm, `wick_column_diameter_min` 25 mm,
`wick_slot_height` 6 mm.

### v4.0.0 — uzupełnienie przed pierwszym wydaniem

v4.0.0 nie zostało wydane (wstrzymane przez REQ-017), więc poniższe
zmiany weszły do tej samej wersji zamiast do v5.0.0:

* **Gładka podłoga od góry (REQ-018)** — użytkownik: „podłoga … jest
  pokarbowana, zrób gładką”. Gładki lejek o delikatnym kącie nie drukuje
  się bez podpór; opcje (gładka od góry z fałdami pod spodem / całkiem
  gładka z podporami / gładka 45°) pokazane użytkownikowi, wybór: **gładka
  od góry**. Od strony ziemi stożek równoległy do grzbietów fałd (spadek
  `atan(tan 10° + k)` ≈ 15.2°), grubość normalna `w` nad grzbietami; fałdy
  zostają tylko od spodu jako żebrowanie do druku.
* **Krótszy knot (REQ-019)** — wybór użytkownika: 10 mm (było 20 mm).
  Konsekwencja: woda ~147 ml (było ~267 ml), ziemia ~1.37 l (było
  ~1.28 l). `wick_slot_height` 10 → 6 mm (szczelina musi zostawić
  ściankę nad i pod sobą w 10 mm kolumny).
* **REQ-017 rozstrzygnięte — knot skaluje się** (wybór użytkownika):
  `wick_column_diameter` → `wick_column_diameter_max` (50 mm) +
  `wick_column_diameter_min` (25 mm); faktyczna średnica = największa,
  przy której rurka mieści się obok kolumny (`Ø = min(50, D − 44)`). Cały
  zakres 80–200 mm znowu działa (Ø36 dla D = 80 mm).
* **Dno knota (REQ-020)** — użytkownik: „czy ten knot jest zatkany? nie
  powinna ziemia wpaść do osłonki”. Kolumna była otwarta od dołu (Ø46),
  2 mm nad dnem zbiornika — ziemia wysypywałaby się do wody. Opcje: dno ze
  szczelinami / dno pełne / bez zmian (włóknina). Wybór: **dno z wąskimi
  szczelinami**; szczeliny w lejku i ściankach kolumny **zostają 2 mm**
  (wybór użytkownika: lepsze napowietrzenie). Dno 1.2 mm z 11 szczelinami
  1.2 mm co 4 mm (udział otworów ~27%), leży przy druku na stole —
  powierzchnia styku wkładu ze stołem rośnie z ~300 do ~1470 mm².
  Do potwierdzenia: `wick_bottom_thickness` 1.2 mm,
  `wick_bottom_slot_width` 1.2 mm, `wick_bottom_slot_pitch` 4 mm.

## 2026-12-02 — v5.0.0 — lejek gładki z obu stron (podpory pod lejkiem)

**Wymagania**: REQ-021 (`requirements.yaml`)

**Problem**: w v4.0.0 lejek był gładki tylko od strony ziemi, a od spodu
miał fałdy (żebrowanie do druku bez podpór). Użytkownik: „ten lejek
powinien być z obu stron gładki, popraw tylko to, nic innego nie zmieniaj
… chodzi o to dno”.

**Rozważone opcje**: przedstawione wcześniej (przy v4): gładka od góry z
fałdami pod spodem / całkiem gładka z podporami / gładka 45°. Teraz
użytkownik wybrał wprost **całkiem gładką** (odpowiednik opcji „z
podporami”).

**Decyzja**: lejek = gładki stożek z obu stron, spadek 15° (tyle, ile
miała dotąd gładka strona od ziemi — 15.2°), grubość normalna
`wall_thickness`. Spód lejka jest nawisem 75° i drukuje się na podporach
w slicerze — jedyne podpory w systemie. Kontrola
`insert_printable_without_supports` zastąpiona przez
`insert_supports_only_under_funnel`: każdy inny nawis > 45° nadal jest
błędem. Otwory w lejku: 16, w tych samych kątach co w v4.

**Zmienione parametry / konsekwencje**: `funnel_radial_slope_deg` 10 → 15
(teraz spadek gładkiego stożka, nie dolin), usunięte `funnel_pleat_count`
i `floor_slot_valley_step`, dodane `floor_slot_count` (16). Bez zmian:
knot (10 mm, Ø skalowana, dno ze szczelinami), szczeliny, rurka, zbiornik,
wzory. `medium`: ziemia 1.40 l (v4: 1.37), woda 148 ml, lejek wznosi się
11 mm przy ściance. REQ-016 (plisy) → zastąpione przez REQ-021; REQ-005
doprecyzowane (podpory tylko pod lejkiem).

**Wartości do potwierdzenia przez użytkownika**: `funnel_radial_slope_deg`
15° (zachowany kąt gładkiej strony z v4).

## 2026-12-02 — v5.0.0 jako wzór bazowy

**Decyzja** (polecenie użytkownika: „zrób z wersji 5 bazę, otaguj ją jako
wzór”): v5.0.0 jest **wzorem bazowym** doniczki — punktem odniesienia dla
kolejnych wariantów i zmian. Oznaczona tagiem git `planter-v5.0.0-wzor`
(wydanie: `output/planter/releases/v5.0.0/medium/`). Nowe zmiany zaczynają
od tego stanu, a ich rendery porównuje się z nim:
`python tools/render_compare.py planter --variant medium --against 5.0.0`.
Wcześniejszy wybór „wersjonowanie bez tagów git” (REQ-006) dotyczył
wydań; tag wzoru jest dodatkowym, jawnym poleceniem użytkownika.

## 2026-12-02 — v5.1.0 — wariant osłonki Organic Bowl

**Wymagania**: REQ-022, REQ-023, REQ-024, REQ-025, REQ-026 (`requirements.yaml`)

**Problem**: użytkownik chce nowego wariantu zewnętrznej osłonki „Organic
Bowl” (obła misa boho ze spiralną fakturą, obraz referencyjny), w pełni
zgodnego z niezmienionym wkładem, drukowalnego bez podpór (Bambu Lab P1S),
z pełnym dnem i parametryzowanego — bez nadpisywania wariantów v5.

**Rozważone opcje**: (1) nowy moduł wzoru (`patterns.py`) — odrzucone:
wzory żyją w strefie 1.5 mm cylindra i nie zmienią sylwetki; (2) **nowa
forma zbiornika** (`forms.py`) obok `cylinder` — wybrane: sylwetka misy +
własne żłobienia, wspólny interfejs z wkładem.

**Decyzja**: forma `organic_bowl`. Profil zewnętrzny = dwa przejścia
kosinusowe (podstawa → brzusiec → pas rantu) z pionowymi stycznymi we
wszystkich trzech punktach (płynne przejścia, płaska podstawa, gładki
rant). Żłobienia spiralne `depth·okno(z)·(1 − cos N(θ − φ(z)))/2`, z
wygaszeniem przy podstawie i rancie. Wnętrze = profil przesunięty o
(żłobienie + ścianka) wzdłuż normalnej; pas rantu (6 mm) identyczny z
cylindrem (ten sam promień wewnętrzny i gniazdo 45°), więc wkład pasuje
bez zmian. Warunki sprawdzane przed budową (`derive_bowl`): spadki ≤ 45°
na siatce 0.25 mm × 1440 (zewnątrz ze żłobieniami, wewnątrz), luz do
obwiedni wkładu ≥ `fit_clearance` na całej wysokości, dno szersze niż
kolumna, brzusiec ≤ 200 mm i stół.

Wariant `organic-bowl` (D brzuśca 180, podstawa 126, brzusiec na 50 mm,
pas rantu 6 mm, ścianka 2 mm, 36 żłobień × 0.6 mm, skręt 60°, wygaszenie
10 mm): najbardziej stroma ściana zewnętrzna 43.1° (wewnętrzna 25.5°),
luz do wkładu zmierzony na bryłach 0.500 mm (minimum przy rancie), dno
Ø122 wewnątrz, woda ~127 ml, ziemia bez zmian (wkład ten sam).

Budowa: **jeden loft** skóry ze żłobieniami − jeden loft wnętrza (okręgi
na profilu + pas rantu) − fazowania; ~30–60 s. **Bez wytłoczonego
oznaczenia na dnie** (odstępstwo od detalu z REQ-007 tylko dla tej formy):
każda próba dodania tekstu do bryły z lofta B-spline była w OCCT
wielominutowa albo dawała pozornie złą objętość — dzielenie skóry na
lofty, napis wtopiony w dno, `glue`, fuzzy fuse, weryfikacja punktami
(~5 s/punkt). Oznaczenie wydania niosą nazwa wariantu, raport i manifest.
Ustalono przy tym, że objętość OCCT dla takich brył jest ~1% niedokładna
(klasyfikacja 600 punktów: geometria poprawna) — dopisane do skilla
`occt-pitfalls`; eksport STL misy z tolerancją 0.01 mm (domyślne 0.001 mm
→ dziesiątki minut).

**Wersja**: najpierw oznaczona jako 5.0.1 (prośba użytkownika), po czym —
na polecenie użytkownika „zrób wersjonowanie zgodnie ze standardami” —
poprawiona na **5.1.0** zgodnie z SemVer i regułami skilla `spec-bump`:
nowy wariant bez zmiany istniejących = MINOR. 5.0.1 nigdy nie zostało
wydane. Istniejące warianty bez zmian (test porównuje `medium` z
wydaniem v5.0.0); wzór bazowy `planter-v5.0.0-wzor` nienaruszony.

**Zmienione parametry / konsekwencje**: nowe pole wariantu `form`
(domyślnie `cylinder`); nowe kontrole `rim_seat_matches_insert`,
`insert_clearance_min`, `reservoir_floor_closed` (dla każdej formy);
`pattern_confined_to_decor_zone` tylko dla cylindra; skan nawisów gęstszy
dla dużych ścian (`printability._samples`).

**Do potwierdzenia przez użytkownika**: brak oznaczenia na dnie misy;
wymiary misy (brzusiec
180, podstawa 126, wysokość brzuśca 50, pas rantu 6), żłobienia (36 ×
0.6 mm, 60°, wygaszenie 10 mm), kolor renderu [0.17, 0.17, 0.18].

### Korekta przed wydaniem — przekrój kulisty (v5.1.0, nadal niewydane)

**Wymagania**: REQ-022, REQ-024, REQ-027.

**Problem**: użytkownik (zdjęcie referencyjne kulistej misy): „chciałbym,
żeby było bardziej jak bowl, czyli taki przekrój osłonki jak na zdjęciu”.
Profil kosinusowy miał wklęsłą „szyjkę” pod rantem i wąską podstawę.

**Rozważone opcje** (szkice koncepcyjne, rant Ø137 i wkład stałe, luz
0.5 mm we wszystkich): A — kula Ø170, podstawa Ø125, nawis 44.4°; B —
pełna misa Ø180, podstawa Ø137; C — kula jak na zdjęciu, podstawa Ø90,
spód do 70° (**wymaga podpór**, łamie REQ-024). Użytkownik: „A, ale żeby
się nie przewracała”; żłobienia spiralne zostają. Kąty przewrócenia
napełnionej doniczki (CoM z brył `medium`: wkład, ziemia 0.4–1.2 g/cm³,
woda; ziemia 0.8 → z_CoM ≈ 65 mm): podstawa Ø125 → 43.6°, Ø140 (jak
cylinder) → 46.9°, Ø150 → 48.7°. Użytkownik: „najbardziej stabilna …
podstawa, której nie widać z boku, płaska”.

**Decyzja**: dół misy = **łuk kuli** ze środkiem na wysokości brzuśca;
płaska podstawa Ø150 jest cięciwą tej kuli (kula Ø181.7 ≈ brzusiec Ø180
na 50 mm), więc z boku widać kulę, a nie stopkę; ściana opuszcza stół pod
33.2° (bez podpór). Nad brzuścem wypukły łuk i wklęsłe zaokrąglenie R10
w pas rantu (styczne; bez kosinusowej „szyjki”). Brzusiec Ø180 zamiast
Ø170 z opcji A: przy Ø170 ta sama podstawa wymusza brzusiec na 40 mm i
długi, płaski bok — Ø180 daje kulę z brzuścem na ~40% wysokości, jak na
zdjęciu. Nowy parametr formy `rim_fillet_radius` (10 mm). Podstawa ≥
`outer_diameter` sprawdzana testem (REQ-027).

**Konsekwencje**: woda ~205 ml (szersze dno; było ~128 ml), ziemia bez
zmian, ściany 33.2° / 30.7°, luz 0.50 mm. Wersja bez zmian (5.1.0 nie
było wydane ani commitowane).

## 2026-12-03 — v5.1.1 — Organic Bowl: usunięty zewnętrzny rant/kołnierz, ścianka do otworu z zaokrągloną krawędzią, tekstura do krawędzi (48 żłobień), gładki STL (bezwzględna tolerancja siatki)

**Wymagania**: REQ-028 (zastępuje REQ-022), REQ-023, REQ-024 (`requirements.yaml`)

**Problem**: użytkownik (zrzut z Bambu Studio, kursor na górnym pasie):
„zrób 5.1.1, zredukuj ten kołnierz” — całkowicie usunąć górny cylindryczny
rant i gładki pas nad teksturą; ścianki płynnie do otworu, bez uskoków i
nagłych zmian krzywizny; tekstura do krawędzi, subtelnie wygasająca;
bardziej szczegółowa, organiczna tekstura; górna krawędź delikatnie
zaokrąglona, bez rantu; druk bez podpór; wkład bez zmian; „żeby nie było
pikselozy”.

**Analiza**: (1) „Pikseloza” w slicerze to siatka STL, nie powierzchnia:
build123d przekazuje tolerancję STL do OCCT jako **względną** (1% krawędzi
→ kilka mm na obwodzie misy; mediana krawędzi trójkąta 2.9 mm, max 17 mm,
5–6 trójkątów na żłobienie). Sama powierzchnia B-spline odwzorowuje
żłobienia z błędem ~0.01 mm. (2) Pas rantu był interfejsem wkładu — ale
interfejsem jest wnętrze (R_in + gniazdo 45°), nie zewnętrzny pas.

**Decyzja**: zewnętrzny profil = łuk kuli (dół, bez zmian) + wypukły łuk
od brzuśca **do samego otworu**, wewnętrznie styczny do zaokrąglenia
krawędzi R2 (`lip_radius`), kończącego się na płaskiej górze pod 70° od
pionu na Ø140 (`top_diameter` ≥ Ø137 dotychczasowej ścianki, więc górna
powierzchnia wokół gniazda nie węższa). Brak pionowego pasa i wklęsłego
zaokrąglenia. Wnętrze: przesunięty profil, przy otworze C1-przejście w
niezmieniony interfejs (R_in od z=125 mm + gniazdo 45°) — stożkiem 40°
(bez nawisu) tam, gdzie przesunięty profil kończy się poza R_in; ścianka
przy otworze grubieje do ~4.5 mm (sztywna krawędź), nigdzie nie jest
cieńsza niż 2 mm (nowa kontrola w `derive_bowl`). Tekstura: 48 żłobień
(było 36) × 0.8 mm przy brzuścu, głębokość proporcjonalna do promienia
(zbiega się jak na kuli), wygaszenie 6 mm tuż pod zaokrągleniem (było:
koniec 2 mm pod pasem rantu 6 mm). STL: bezwzględna tolerancja 0.05 mm /
0.15 rad, binarny (~10 MB); test porównuje siatkę z analityczną
powierzchnią.

**Budowa**: bryła **zszyta** z 8 powierzchni (podstawa, fazowanie, skóra
loft 64 przekroje × 288 punktów, góra, gniazdo, pas R_in, ścianka
wewnętrzna, dno) zamiast `loft − wnęka`: boolean wnęki ze skórą przy tej
rozdzielczości brał minuty i > 4 GB RAM (OOM), zszycie < 1 s. Kontrole
wnętrza (dno, gniazdo, kolizja z wkładem) liczone jako `obszar − wnęka`
z analitycznym dowodem, że skóra leży poza obszarem (boolean ze skórą:
48 s i 7.7 GB na kontrolę). Kontrola gniazda dla misy obejmuje sam
interfejs (pas R_in + gniazdo, od z=125), nie 6-mm pas cylindra.

**Wersja**: 5.1.1 na wyraźne polecenie użytkownika. Uwaga: wg reguł
`spec_bump` PATCH to korekta bez zmiany zamierzonej geometrii; tu zmienia
się geometria wariantu `organic-bowl` (bez zmian interfejsu i innych
wariantów), więc ściśle wg SemVer byłoby to 5.2.0 — do potwierdzenia.

**Zmienione parametry / konsekwencje**: forma `organic_bowl`: usunięte
`rim_band_height`, `rim_fillet_radius`; nowe `top_diameter` (140),
`lip_radius` (2), `groove_top_fade_height` (6); `groove_count` 36 → 48,
`groove_depth` 0.6 → 0.8. Etykieta wersji na dnie wariantów cylindrycznych
„v5.1.1”. `exports.export_stl_file(absolute=True)`.

**Wartości do potwierdzenia przez użytkownika**: 48 żłobień × 0.8 mm,
zaokrąglenie krawędzi R2, górna średnica Ø140, wersja 5.1.1 vs 5.2.0
(rozstrzygnięte: 5.2.0, wpis niżej).

## 2026-12-03 — v5.2.0 — numer wersji: niewydane 5.1.1 → 5.2.0

**Wymagania**: REQ-028 (`requirements.yaml`)

**Problem**: zmiana z wpisu „v5.1.1” (wyżej) zmienia geometrię wariantu
`organic-bowl`, a reguła PATCH dopuszcza tylko korekty bez zmiany
zamierzonej geometrii.

**Rozważone opcje**: zostawić 5.1.1 (wyraźne polecenie) albo 5.2.0 (SemVer:
zmiana bez łamania interfejsu i innych wariantów = MINOR).

**Decyzja**: użytkownik: „zrób 5.2.x” → **5.2.0**. Wersja 5.1.1 nigdy nie
została wydana (brak archiwum `releases/v5.1.1`), więc nic niezmiennego nie
jest nadpisywane; geometria i parametry identyczne z wpisem „v5.1.1”.

**Zmienione parametry / konsekwencje**: tylko `spec_version`; etykieta
wersji na dnie wariantów cylindrycznych „v5.2.0”. Wydanie: `v5.2.0`.

**Wartości do potwierdzenia przez użytkownika**: 48 żłobień × 0.8 mm,
zaokrąglenie krawędzi R2, górna średnica Ø140 (z wpisu „v5.1.1”).

## 2026-12-09 — v5.3.0 — Nowy wariant osłonki Petal Crown (forma petal_crown): płatki w 3 rzędach i korona wokół rantu wkładu

**Wymagania**: REQ-029 (`requirements.yaml`)

**Problem**: użytkownik przysłał zdjęcie różowej doniczki w kształcie
kwiatu (kielich z zachodzących płatków) i poprosił o kolejny model doniczki
na bazie istniejącego systemu: „wkładu nie modyfikuj, tylko osłonkę”.

**Rozważone opcje** (skill `design-options`, szkic koncepcyjny przekrojów):

* **A: płaski rant** — płatki tylko jako relief na ściance, otwór równy jak
  w Organic Bowl. Prostsza geometria, łatwy dostęp do wkładu, mniej
  „kwiatowa” góra.
* **B: korona płatków** — górny rząd płatków wystaje ponad zbiornik i
  otacza rant wkładu (jak na zdjęciu); wkład wyjmuje się za rant między
  płatkami.
* Liczba płatków w rzędzie: 5 (duże, jak na zdjęciu) albo 6 (drobniejsze).

**Decyzja**: użytkownik: **„B: korona płatków”**, **„5 w rzędzie”**. Nowa
forma `petal_crown` (moduł formy w `forms.py`, wariant `petal-crown`):

* profil kielicha `R0(z) = R_top − (R_top − R_base)(1 − z/H_res)^n`
  (Ø116 → Ø150, `n` = 5) — szeroki u góry, węższy u podstawy;
* płatki: 3 rzędy po 5, przesunięte o pół płatka; łuk górnej krawędzi
  płatka 22 mm, czubki rzędów na z = 62 / 100.5 / 139 mm; niższy rząd stoi
  o `petal_relief` 1.6 mm dalej, więc każda krawędź płatka jest stopniem
  w górę (bez nawisu); wybrzuszenie płatka 2 mm z 9 żyłkami głębokości
  0.35 mm;
* korona: nad zbiornikiem (z 127 mm) tylko górny rząd, 12 mm wysokości,
  rozchylenie 5 mm; wcięcia między czubkami do z = 128 mm (1 mm nad
  zbiornikiem) — dookoła rantu wkładu zawsze jest pełny pierścień;
* wnętrze, gniazdo 45° i pas `R_in` identyczne jak w cylindrze; wkład
  i `FunctionalDimensions` bez zmian (REQ-023).

Bryła: powierzchnia płatków to **B-spline stopnia 1** przez siatkę próbek
`r(θ, z)` (płaty dwuliniowe między pionowymi kolumnami), zszyta z płaskim
dnem/górą i analitycznym interfejsem wkładu — bez booleanów ze skórą.
10 ścian, budowa kilka sekund, STEP ~12 MB. Odrzucony pierwszy wariant
implementacji: „jedna płaska ściana na trójkąt” (250 tys. ścian) — STEP
630 MB, nie do archiwum wydań w repozytorium (LFS). Powierzchnia jest
jednowartościowa `r(θ, z)`, więc nawis jest sprawdzany na próbkach przed
budową (`derive_petal`) i na bryle.

**Zmienione parametry / konsekwencje**: nowy wariant `petal-crown` (nowe
pola formy `petal_crown`); istniejące warianty bez zmian (poza etykietą
wersji „v5.3.0” na dnie wariantów cylindrycznych). Wynik: szerokość Ø160
(czubki dolnego rzędu), wysokość 139 mm, nawis zewnątrz 39.8°, wewnątrz
40.0° (limit 45°), luz do wkładu ≥ 0.5 mm, wewnętrzne lico korony r 73.3
mm — 4.8 mm od lica rantu (r 68.5), dno wewnątrz r 56.9 mm; woda 119 ml,
ziemia 1398 ml (jak w pozostałych wariantach — wspólny wkład).

**Wartości do potwierdzenia przez użytkownika**: wszystkie liczby kształtu
zaproponował Claude — Ø116/Ø150, `base_curve` 5, korona 12 mm / rozchylenie
5 mm / wcięcie 1 mm nad zbiornikiem, rzędy od z = 62 mm, łuk 22 mm, relief
1.6 mm, wybrzuszenie 2 mm, 9 żyłek × 0.35 mm, kolor różowy.


## 2026-12-09 — v5.4.0 — Nowy wariant osłonki Rose (forma rose): realistyczne płatki róży zachodzące spiralnie, z odchylonym brzegiem i prążkami

**Wymagania**: REQ-030 (`requirements.yaml`)

**Problem**: użytkownik przysłał zdjęcie doniczki-róży i poprosił o kolejną
wersję z „bardziej realistycznymi płatkami róż … bardzo realistyczne, a
zarazem subtelne”. Petal Crown (v5.3.0) ma płatki ułożone symetrycznie w
rzędach, bez zachodzenia w rzędzie. Na zdjęciu widać za to:

* płatki zachodzące spiralnie, z ukośnymi krawędziami;
* brzegi odchylone na zewnątrz;
* wybrzuszenie pełniejsze przy wolnej krawędzi;
* drobne prążki rozchodzące się od nasady płatka.

**Rozważone opcje**: zmiana wariantu `petal-crown` (wydany jako v5.3.0,
niezmienny) albo **nowy wariant obok** — wybrany nowy wariant `rose` (nowa
forma `rose`), bez zmiany istniejących wariantów; to nowy wariant w
istniejącym systemie (skill `design-options` go nie wymaga).

**Decyzja**: forma `rose` = kielich, rzędy, wnętrze i interfejs wkładu jak
w `petal_crown` (ten sam kod budowy i kontroli), inna rzeźba płatka:

* **spiralne zachodzenie** — w rzędzie lewa krawędź każdego płatka jest
  uniesiona o `petal_edge_lip` 0.9 mm (rampa `petal_edge_width` 0.8 mm),
  prawa chowa się pod sąsiada (do zera na `petal_tuck_width` 0.45 szerokości).
  Granice płatków są pochylone: `petal_lean` 0.35 mm łuku na 1 mm wysokości,
  aż do górnej krawędzi zbiornika. Pochylenie jest skierowane tak, że idąc
  w górę przy stałym kącie każdy uskok przechodzi się z wysokiego na niski
  (stopień do góry, bez nawisu);
* **górna krawędź asymetryczna** — nad uniesioną krawędzią okrągłe
  ramię, do schowanego rogu parabola. Okrągły łuk z pochyłymi granicami
  dawał w tym rogu nawis 82°, bo ponowne wejście w płatek od spodu;
* **wybrzuszenie** `petal_bulge` 2.2 mm, profil pełniejszy przy wolnej
  krawędzi (`c(u)`, wykładniki 0.7/1.3, szczyt przy u = −0.3);
* **odchylony brzeg** — `tip_flare` 2.0 mm w ostatnich `tip_flare_length`
  8 mm pod krawędzią, najmocniej w środku płatka, zanika w rogach (`1 − u²`);
* **prążki** — `striation_count` 34 na płatek, głębokość `striation_depth`
  0.2 mm (subtelne), wachlarz zbiegający się 3 odstępy rzędów pod czubkiem.
  Prążki wygasają przy bokach i pod krawędzią i nigdy nie wcinają się
  w ściankę;
* rzędy co `petal_relief` 3.4 mm (> uniesienie + wybrzuszenie = 3.1 mm,
  inaczej rząd wewnętrzny przebijałby przez zewnętrzny); kielich Ø116 →
  Ø148, korona 14 mm, wcięcia 2 mm nad zbiornikiem.

**Zmienione parametry / konsekwencje**: nowy wariant `rose` (nowe pola formy
`rose`); istniejące warianty bez zmian (poza etykietą wersji „v5.4.0” na dnie
wariantów cylindrycznych). Wynik:

* szerokość Ø165.9, wysokość 141 mm;
* nawis zewnątrz 44.0°, wewnątrz 40.0° (limit 45°);
* luz do wkładu 0.5 mm, lico korony r 72 mm (3.5 mm od rantu);
* siatka B-spline 240 punktów na płatek, krok 0.5 mm — STEP ~36 MB.
* STL: OCCT `BRepMesh` dzielił każdą komórkę siatki na ~60 trójkątów
  (eksport >10 min). Ściany płatków są więc blokami po 48 kolumn z dołączoną
  dokładną triangulacją (2 trójkąty na komórkę, `Poly_Triangulation` +
  wielokąty krawędzi) — STL odwzorowuje siatkę 1:1, jest szczelny, eksport
  ~6 s, plik ~38 MB. `BoundBox` w build123d czyści siatki
  (`BRepTools.Clean`), więc `ensure_exact_mesh()` dołącza je tuż przed
  eksportem STL i renderem.

Wcześniejsza próba z podstawą Ø112 / krzywizną 4 kolidowała z wkładem
(odrzucona przez `derive_petal`) — kielich jak w Petal Crown.

**Wartości do potwierdzenia przez użytkownika**: wszystkie liczby rzeźby
zaproponował Claude — `petal_lean` 0.35, uniesienie krawędzi 0.9 mm,
schowanie 0.45, wybrzuszenie 2.2 mm, odchylenie 2.0 mm / 8 mm, 34 prążki ×
0.2 mm, rzędy co 3.4 mm, łuk 26 mm, korona 14 mm, kolor różowy.


## 2026-12-10 — v5.5.0 — Nowy wariant rose-bloom: kubek pod istniejący wkład + 3 warstwy x 5 prawdziwych płatków 3D (forma rose_bloom)

**Wymagania**: REQ-031 (`requirements.yaml`)

**Problem**: Użytkownik przysłał grafikę koncepcyjną, arkusz wymiarów płatka
i specyfikację „Rose Planter”: wyraźne płatki jak na grafice, każdy płatek
jako prawdziwy zakrzywiony arkusz 3D o realnej grubości (wprost: nie
deformacja promieniowa walca, nie wyciągnięty profil 2D — a tak działały
formy `petal_crown` i `rose`), 3 warstwy po 5 płatków, deterministyczna
asymetria, tekstura dopiero po akceptacji kształtu — i „pod insert, który
już wcześniej jest zaprojektowany”.

**Rozważone opcje**:

* A — przebudować wariant `rose` (v5.4.0, wydany) na nową technikę:
  zmienia wydaną geometrię wariantu, który użytkownik zaakceptował.
* B — **nowy wariant `rose-bloom` z nową formą `rose_bloom`** (wybrany):
  wydane warianty bez zmian, nowa technika w osobnym module.
* C — płatki jako osobne części do sklejenia: łamie „dokładnie dwie
  części” systemu i „jedna bryła” ze specyfikacji użytkownika.

Wybór B przez Claude (użytkownik nie wskazał wprost, czy zastąpić `rose`)
— **do potwierdzenia**; zamiana na A to tylko zmiana `form` wariantu `rose`.

**Decyzja**:

* Bryła = gładki kubek funkcjonalny (dokładne ściany szyte: płaskie dno,
  stopka 45°, obrotowy profil R0(z), płaski okrągły rant → gniazdo, wnęka
  wkładu jak w `petal_crown`) + 15 płatków-arkuszy, złączone w JEDNĄ bryłę
  (OCCT general fuse warstwa po warstwie A→B→C, tolerancja 1e-3 mm).
  Wnętrze, gniazdo, luz 0.5 mm i dno — wspólna kontrola
  `check_cup_insert_fit` z formą `petal_crown`; wkład bajtowo identyczny.
* Płatek: powierzchnia (u, v) — szerokość od `petal_base_width` do
  `petal_width` (wykładnik), łuk górnej krawędzi (`rim_arch_depth`) + fala
  (`rim_wave_*`), wygięcie na zewnątrz `flare_angle` z krzywizną pionową,
  miseczkowanie w poprzek, skręt, asymetria, zawinięcie brzegu, zaokrąglone
  narożniki (przycięcie po u), nasada wtopiona 0.3 mm w kubek i wyrastająca
  na 10 mm; grubość wzdłuż normalnej (nasada 1.2 → 2.0 mm). Ściany
  zewnętrzna/wewnętrzna = B-spline st. 3 dopasowane izoparametrycznie,
  4 paski linijkowe na brzegach. Podwinięty brzeg opiera się na kubku
  (miękkie ograniczenie), nigdy w niego nie wnika.
* Warstwy mają różne `radial_offset` (A 1.0, B 0.85, C 0.7 mm): przy tym
  samym odsunięciu podwinięte brzegi A i C leżały na tej samej powierzchni
  i złączenie dawało krawędzie nierozmaitościowe.
* Płatek stojący na stole jest przedłużony 1 mm w dół i przycięty dokładną
  płaszczyzną z = 0 (stopa współpłaszczyznowa z dnem kubka).
* Zamknięte kieszenie (2 × ~2.9 mm³ między zachodzącymi nasadami płatków C
  a kubkiem) są wypełniane — bryła ma jedną powłokę (spec: „brak
  zamkniętych kieszeni”).
* `overlap_ratio` = minimalne zachodzenie sąsiednich płatków w warstwie
  (szerokość na rancie / podziałka − 1), sprawdzane w `derive`.
* Tekstura: parametry w YAML, `texture_enabled: true` jest odrzucane
  (`SpecificationError`) do czasu akceptacji kształtu.
* Kontrola nawisów w `derive` na siatce 4× gęstszej niż dopasowanie, z
  normalnymi obu ścian i obu brzegów skręconych pasków; ostateczną jest
  kontrola na bryle (`reservoir_printable_without_supports`).

**Zmienione parametry / konsekwencje**: nowy wariant `rose-bloom` (forma
`rose_bloom`) w `parameters.yaml`; pozostałe warianty bez zmian geometrii
(tylko etykieta wersji). Wymiary: Ø~193 × 152.5 mm (referencja użytkownika
Ø150 × 120 była „orientacyjna”; pierwszeństwo ma wnęka wkładu Ø133 + ścianka +
płatki). Złączenie ~35 s, pełny pipeline ~5 min. Druk: najgorszy nawis
45.0° (próbkowanie bryły), bez podpór wg analizy — do potwierdzenia
wydrukiem (brzegi płatków 2 mm, Silk PLA+).

**Wartości do potwierdzenia przez użytkownika**: wszystkie liczby płatków
zaproponował Claude — wysokości 70/106/126, szerokości 125/128/130 (nasada
50/56/60), wygięcie 21/20/17°, łuk 28/32/34, grubość 2.0 (nasada 1.2),
krzywizna pionowa 3.5, miseczkowanie 9, skręt 2°, asymetria 0.1, zawinięcie
1.5, zaokrąglenie 10, fala 2.0, odsunięcia 1.0/0.85/0.7, warstwy B +36° /
+10 mm, C +22 mm, rozrzut (seed 7): wysokość/szerokość ±4 %, faza ±25°,
skręt ±1°, wygięcie ±8 %, krzywizna ±10 %; podstawa Ø116, góra Ø148,
krzywizna 5; kolor różowy; wybór „nowy wariant zamiast zastąpienia rose”.

## 2026-12-10 — v5.6.0 — Rose Bloom: tekstura płatków — żyłki od nasady do brzegu na zewnętrznej powierzchni (kształt zaakceptowany)

**Wymagania**: REQ-032 (`requirements.yaml`)

**Problem**: Użytkownik obejrzał kształt Rose Bloom v5.5.0 (wydany) i
poprosił o teksturę („dodaj teksture”) — w v5.5.0 przygotowaną w
parametrach, ale wyłączoną do akceptacji kształtu.

**Rozważone opcje**: bez osobnego wyboru — specyfikacja użytkownika
określiła parametry (`texture_amplitude`, `texture_frequency`,
`texture_resolution`); rodzaj tekstury dobrany do róży (żyłki płatka) jak
prążki zaakceptowane w wariancie `rose`.

**Decyzja**:

* Żyłki na zewnętrznej ścianie płatka, wzdłuż linii stałego `u` (od nasady
  do brzegu, wachlarzowo z szerokością płatka), profil podniesionego
  kosinusa: `d = A·(1 − cos(π·f·(u + 1)))/2`, tylko na zewnątrz wzdłuż
  normalnej (płatek nigdy nie jest cieńszy); ściana wewnętrzna gładka.
* Wygaszanie: 8 mm nad nasadą, przy bocznych brzegach (`|u| > 0.85`), 3 mm
  pod górną krawędzią oraz tam, gdzie płatek leży na kubku (podniesienie
  od 0 do 2 mm) — te strefy przykrywa sąsiedni płatek.
* `texture_resolution` = kolumny siatki na żyłkę (≥ 4); kolumny =
  max(`surface_resolution`, ⌈f·res⌉ + 1). Warunek `0 < A ≤ thickness/4`.
* **Budowa (wybór użytkownika, opcja „STL z teksturą”)**: złączanie
  teksturowanych płatków w OCCT okazało się niewiarygodne — w kolejnych
  próbach: krawędzie nierozmaitościowe, ściana płatka nie do zsiatkowania
  (maleńkie otwory po płytkim przecięciu falistych ścian), zgubiona główna
  bryła (wynik = same kieszenie), 2–9 brył przy złączeniu „wszystko naraz”
  / „płatek po płatku”. Rozważone: (1) STL z teksturą łączony na siatce
  (manifold3d), model B-rep/STEP gładki — **wybrane**; (2) bez tekstury w
  modelu (faktura w slicerze); (3) dalsze strojenie OCCT. Model
  dokładny (`part`, STEP, wszystkie pomiary i kontrole B-rep) = kubek ∪
  gładkie płatki (stabilne złączenie v5.5.0); siatka do druku
  (`print_mesh`, STL, rendery zbiornika) = kubek i płatki z żyłkami, każdy
  zsiatkowany osobno (0.05 mm / 0.15 rad) i złączone w manifold3d
  (gwarantowana rozmaitość), kieszenie usunięte. Nowe kontrole raportu:
  `reservoir_print_mesh_watertight`, `reservoir_print_mesh_printable`
  (trójkąty bardziej strome niż 45° + 3° fasetowania ≤ 1 mm² — wynik ~0,1
  mm²; dokładna kontrola nawisu tekstury: próbkowana siatka płatków w
  `derive`, 44.4°), `reservoir_print_mesh_matches_model`.
* Nowe zależności: `manifold3d` (Apache-2.0), `scipy` (była już używana
  przez `geom_utils`, teraz jawnie). Nowy moduł generyczny
  `src/cad_project/mesh_union.py`; `render_scene_png` przyjmuje też gotową
  siatkę trójkątów.

**Zmienione parametry / konsekwencje**: `texture_enabled` false → true,
`texture_amplitude` 0.12 → 0.2 mm, `texture_resolution` 4 → 6
(`texture_frequency` 40 bez zmian); siatka płatka 241 kolumn. STL
zbiornika `rose-bloom` ma żyłki, STEP jest gładki (świadomie: STEP do
edycji CAD, STL do druku). Budowa ~2–3 min (płatki z teksturą ~65 s).
Wkład, pozostałe warianty i kształt płatków bez zmian.

**Wartości do potwierdzenia przez użytkownika**: amplituda 0.2 mm,
40 żyłek na płatek, 6 kolumn na żyłkę, wygaszanie 8 / 3 / 2 mm i 0.15
szerokości przy brzegach, tolerancja siatki 0.05 mm / 0.15 rad, naddatek
3° i 1 mm² w kontroli nawisu siatki — zaproponował Claude.
