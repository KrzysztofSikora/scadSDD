# Ograniczenia — Self-Watering Planter

## Inżynieryjne / procesowe

* **Dokładnie dwie drukowane części** (zbiornik, wkład). Żadna funkcja
  systemu nie może wymagać trzeciego elementu (v2 miała osobną płytę dna
  — usunięta w v3.0.0 na polecenie użytkownika).
* **Druk FDM bez podpór**, PETG, dysza 0.4 mm. Zbiornik drukuje się na
  dnie. Wkład (v4) drukuje się pionowo, **stojąc na pierścieniu kolumny
  knotowej Ø50** z jej szczelinowym dnem (~1470 mm² styku przy ~126 mm
  wysokości); lejek rośnie z kolumny (dla D = 80 mm kolumna Ø36). **Zalecany
  brim 5–8 mm** w slicerze (i ewentualnie
  wolniejsze pierwsze warstwy).
* **Lejek (v5)**: gładki stożek 15° z obu stron — spód jest nawisem 75° i
  **wymaga podpór w slicerze** (np. podpory drzewiaste tylko „touching
  buildplate”/pod lejkiem; dostęp do nich od spodu wkładu, po druku do
  wyłamania). Świadomy wybór użytkownika (REQ-021); jedyne podpory w
  systemie — walidacja (`insert_supports_only_under_funnel`) pilnuje, by
  nigdzie indziej nie było nawisów > 45°.
* **Kolumna knotowa skaluje się z doniczką** (`Ø = min(50, D − 44)`),
  żeby rurka do dolewania zawsze się zmieściła; małe doniczki mają węższy
  knot (Ø36 dla D = 80 mm). Krótki knot (10 mm) = płytki zbiornik
  (~147 ml dla `medium`) — częstsze dolewanie. Pliki STL są eksportowane od razu w
  orientacji druku; pliki STEP — w pozycji złożonej.
* **Kąt nawisu ≤ 45° od pionu** dla każdej powierzchni skierowanej w
  dół, w orientacji druku — poza gładkim spodem lejka (v5, podpory). Stąd: dno z wielu płytkich miseczek 45°
  (v3; w v4 zastąpione lejkiem plisowanym), stożkowe gniazdo kołnierza,
  rombowe szczeliny w kolumnach, stożek 45° na początku górnego pasa
  wzoru, ograniczenie skrętu wzorów (kąt helisy).
* Otwór rurki do dolewania przechodzi przez nachyloną ściankę lejka — eliptyczny otwór z lekkim mostkiem u góry; przy Ø12 drukuje
  się bez podpór (ścianka otworu jest pionowa, skan tego nie ocenia).
* Dolne fazowanie zbiornika kompensuje „stopę słonia”.
* **Geometria funkcjonalna nie zależy od wzoru.** Ścianka funkcjonalna
  zbiornika ma stały promień `D/2 − decor_zone_depth`; wzór żyje tylko w
  strefie dekoracyjnej (1.5 mm na zewnątrz). Głębszy wzór wymaga zmiany
  `decor_zone_depth` — a to zmienia wnętrze dla **wszystkich** wzorów
  (nowa wersja specyfikacji), nigdy dla jednego.
* Dno knota zatrzymuje ziemię (szczeliny 1.2 mm), ale szczeliny 2 mm w
  lejku i w ściankach kolumny mogą przepuszczać drobną frakcję ziemi do
  zbiornika (świadomy wybór użytkownika na rzecz napowietrzenia).
* Oznaczenie na dnie zbiornika jest wytłoczone do góry (bez nawisu),
  pod kolumnami (2 mm prześwitu > 0.6 mm wytłoczenia). Krój pisma to
  domyślna czcionka systemowa Build123d/OCCT.
* **Organic Bowl (v5.1.0)**: dolna część misy to łuk kuli — ściana
  zewnętrzna do 33.2° od pionu (limit 45°), więc drukuje się bez podpór;
  na Bambu Lab P1S z 0.4 mm dyszą zalecane ≥ 3 obrysy. Kula „jak na
  zdjęciu” z małą podstawą (spód zaokrąglony do ~70°) wymagałaby podpór —
  odrzucona; zamiast tego podstawa Ø150 jako cięciwa kuli (stabilniejsza
  niż cylinder Ø140). Od v5.2.0 bez zewnętrznego rantu: ścianka dochodzi do
  otworu i kończy się zaokrągleniem R2; od środka ścianka grubieje do
  interfejsu wkładu (R_in + gniazdo 45°) stożkiem 40° — bez nawisów
  (luz sprawdzany przed budową i na bryłach).
  Skóra misy to loft (B-spline) — budowa ~60 s, skan nawisów ~65 s; bryła
  jest zszywana z powierzchni (booleany ze skórą: minuty i do 8 GB RAM),
  kontrole wnętrza liczone na wnęce (z analitycznym dowodem, że skóra jest
  poza badanym obszarem).
  **Misa nie ma wytłoczonego oznaczenia na dnie** (booleany tekstu z
  powierzchnią B-spline w OCCT nierzetelne/wolne). Objętość zbiornika
  misy w raporcie jest przybliżona (±~1%, całkowanie OCCT na B-spline);
  STL eksportowany z **bezwzględną** tolerancją cięciwy 0.05 mm / 0.15 rad
  (binarny, ~10 MB); build123d domyślnie stosuje tolerancję względną.
* Stół 220×220 mm, z marginesem → średnica wariantu ≤ 200 mm.
* Doniczka nie jest pojemnikiem ciśnieniowym ani na wodę pitną. PETG
  drukowany warstwowo może przeciekać: zalecane 3+ obrysy (ścianka 2 mm
  = 5 obrysów) i ewentualne uszczelnienie wnętrza zbiornika.

## Ograniczenia walidacji automatycznej

* **Skan nawisów** (`max_overhang_angle_deg` w
  `src/cad_project/planter/validation.py`) próbkuje normalne na siatce
  7×7 parametrów (u, v) każdej ściany; to próbkowanie, nie analiza
  dokładna. Ściany leżące na stole (najniższe Z) są pomijane. Skan działa
  na części w orientacji druku (`print_oriented()` w `model.py`).
* **Średnica zewnętrzna** jest mierzona jako maksymalna odległość od osi
  punktów próbkowanych na krawędziach bryły (17 punktów na krawędź) —
  wierzchołki żeberek to krzywe krawędzie, nie wierzchołki.
* **Pojemność wody / objętość ziemi** są liczone operacjami boolowskimi
  na zbudowanej geometrii, nie ze wzoru. Pojemność dotyczy poziomu
  nominalnego (dno miseczek, `Z_cup`), nie maksymalnego napełnienia.
* **Wzniesienie lejka** (i głębokość ziemi) jest liczone analitycznie z
  geometrii plis; **spadek** dolin jest dodatkowo mierzony na bryle sondą
  (`funnel_radial_slope`).
* Liczby kolumn, szczelin i wycięć pochodzą z jawnych metadanych cech
  (`InsertFeatures`),
  nie z analizy topologii — analogicznie do liczby otworów w
  `bracket-001`.
* Rendery planter używają `render_scene_png` (`src/cad_project/rendering.py`):
  sortowanie malarskie po trójkątach (długie trójkąty dzielone do 5 mm)
  wzdłuż kierunku widoku. To przybliżenie (brak z-bufora) — przy bardzo
  gęstych, przecinających się powierzchniach mogą zdarzyć się drobne
  błędy kolejności. Rendery są informacyjne i nie wpływają na STEP/STL
  ani na walidację. `render_preview_png` (pozostałe modele) bez zmian.
* Znane ograniczenie OCCT obchodzone w kodzie: jednorazowe `fuse` wielu
  stykających się stożków gubi objętość (−6%), więc stożki są łączone
  sekwencyjnie; dwie przeciwnie skręcone kopie tej samej powierzchni
  walcowej (romby) albo pokrywające się walce obrotowe i skręcone
  psują operacje boolowskie, więc drugi zestaw żeberek nie ma rdzenia, a
  pasy cofają się 0.3 mm pod rdzeń reliefu.
* **Petal Crown (v5.3.0)**: powierzchnia płatków to jedna ściana B-spline
  stopnia 1 (siatka biegunów: krok 0.6 mm w pionie, 96 punktów na płatek;
  każda komórka to płat dwuliniowy między pionowymi kolumnami, więc spadek
  nie przekracza spadku kolumn). Bryła ma 10 ścian, budowa kilka sekund,
  STEP ~12 MB (wersja „ściana na trójkąt” dawała 630 MB). Objętość
  zbiornika w raporcie jest przybliżona (+~1.7%, domyślne całkowanie OCCT
  na 480 przęsłach B-spline; dokładna ≈ 355 840 mm³).
  Operacje boolowskie z tą skórą są w OCCT zawodne (cięcia pudełkiem
  dają pusty wynik) albo trwają minuty — kontrole wnętrza liczone na
  wnęce z analitycznym dowodem (jak misa), diagram przekroju rysowany z
  tych samych funkcji co bryła; na renderze 3D przekroju złożenia
  (`assembly-section.png`) zbiornik nie jest widoczny.
  Nawis liczony na próbkach `r(θ, z)` przed budową (zewnątrz 39.8°,
  wewnątrz 40.0°) i skanem bryły. Korona płatków wystaje 12 mm ponad
  zbiornik; wkład wyjmuje się, chwytając rant między płatkami (lico
  korony 4.8 mm od rantu). Bez wytłoczonego oznaczenia na dnie (jak misa).
* **Rose (v5.4.0)**: ta sama budowa co Petal Crown, gęstsza siatka
  (240 punktów na płatek, krok 0.5 mm; STEP ~36 MB, STL ~38 MB — dokładna
  siatka 2 trójkąty na komórkę, `ensure_exact_mesh()`). Nawis zewnątrz 44.0° —
  blisko limitu 45°; decydują rogi płatków (krawędź schodząca do
  schowanego rogu). Prążki 0.2 mm co ~2.7 mm u czubka płatka — przy dyszy
  0.4 mm i warstwie 0.2 mm będą widoczne, ale delikatne.
* **Rose Bloom (v5.5.0)**: kubek (dokładne ściany) złączony z 15 płatkami
  B-spline w OCCT general fuse, warstwa po warstwie (~35 s; pełny pipeline
  ~5 min). Złączenie jednym wywołaniem dawało powłokę nieorientowalną przy
  prawie stycznych kontaktach brzegu B z licem C — stąd warstwy kolejno i
  tolerancja 1e-3 mm. Kontrola nawisu w `derive` jest próbkowana (siatka
  4× gęstsza); dopasowana powierzchnia przy zaokrąglonym narożniku może
  odbiegać o ~0.4°, więc rozstrzyga kontrola na bryle (wynik 45.0°, blisko
  limitu — decydują boczne paski podwiniętych brzegów płatków A).
  Zamknięte kieszenie po złączeniu są wypełniane (bryła = powłoka
  zewnętrzna). Brzegi płatków 2 mm (5 obrysów 0.4 mm), nasada 1.2 mm.
  Bez wytłoczonego oznaczenia na dnie (jak misa). Tekstura (v5.6.0):
  żyłki 0.2 mm (jedna warstwa 0.2 mm — subtelne; Silk PLA podkreśla
  połysk na grzbietach). Złączenie teksturowanych płatków w OCCT jest
  niewiarygodne, więc **STL zbiornika = siatka złączona w manifold3d**
  (kubek + płatki z żyłkami), a **STEP i wszystkie pomiary B-rep = model
  z gładkimi płatkami** (różnica ≤ 0.2 mm na zewnątrz, tylko na odsłoniętych
  częściach płatków). Kontrola nawisu siatki ma naddatek 3° na fasetowanie
  (siatka 0.05 mm / 0.15 rad) i dopuszcza ≤ 1 mm² takich trójkątów.
  Budowa z teksturą ~2–3 min, STL ~40 MB (~820 tys. trójkątów).
* Sprawdzenia, które z założenia nie dotyczą wariantu, raport wymienia w
  `not_applicable_checks` (z powodem) — np. `pattern_confined_to_decor_zone`
  dla form `organic_bowl`, `petal_crown`, `rose` i `rose_bloom`, które nie przyjmują wzorów.
  `tools/check_requirements.py` pomija je w tym raporcie, ale sprawdzenie
  musi przejść w co najmniej jednym innym.
