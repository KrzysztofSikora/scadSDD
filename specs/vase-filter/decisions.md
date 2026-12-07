# Log decyzji projektowych — Mini filtr powietrzny do wazonu — kolumna przyścienna

## 2026-12-06 — v0.1.0 — Nowy model: mini filtr powietrzny, kolumna przyścienna

**Wymagania:** REQ-001..REQ-006 (`requirements.yaml`).

**Research** (źródła w rozmowie):
* filtry gąbkowe/HMF są najbezpieczniejsze dla krewetek;
* wylot airliftu najlepiej przy powierzchni;
* małe rury airliftu podnoszą wodę wydajnie przy dużym zanurzeniu;
* PETG zamiast PLA w wodzie;
* osłony wlotu: gąbka ~0,5 mm (drukowane szczeliny same nie wystarczą).

**Opcje (design-options):**
* A — łukowy filtr matowy HMF (9 % przekroju);
* **B — smukła kolumna przyścienna** (wybór użytkownika);
* C — płyta pod podłożem (zła z korzeniami i aquasoilem).

**Decyzje konstrukcyjne (Claude):**
* Profil 48×22 ze szkicu nie mieści rury Ø15 z gąbką, więc profil
  powiększony do 60×30 (7,1 % przekroju).
* Rura przy czole, a nie przy szkle: okno wylotu przechodzi wprost przez
  czoło, bez kanału z sufitem.
* Wężyk w rurze do dna stopy: maksymalne zanurzenie, brak osobnego kanału
  powietrza.
* Kolumna modułowa: części ≤ 220 mm na stół, a nieznana wysokość wazonu
  przekłada się tylko na liczbę modułów.
* Połączenie: półka + skos 45° (samocentrujące, bez podpór, bez luzu, który
  trzeba by dobierać).
* Głowica drukowana daszkiem do stołu, więc daszek nie jest mostem.

**Wartości do potwierdzenia** (propozycje Claude, wysokości nie zostały
podane):
* wysokości: `vase_height` 300, `water_level` 260, `substrate_depth` 50,
  `top_clearance` 5;
* wężyk: `airline_diameter` 6 (4/6), `airline_clearance` 0,5;
* profil: `back_gap` 1,0, `body_width` 60, `body_depth` 30, `corner_radius`
  4, `wall_thickness` 2,4, `seat_flat` 1,2;
* rura: `riser_bore` 12, `riser_wall` 1,5, `riser_joint_gap` 0,3,
  `min_riser_flow_area` 60;
* stos: `foot_height` 60, `floor_thickness` 2, `module_height` 90,
  `module_count` 2, `head_height` 40, `cap_thickness` 2,4, `top_chamfer` 1;
* szczeliny: `slot_width` 1,2, `slot_pitch` 3,6, `slot_margin` 6,
  `slot_field_half_angle_deg` 68;
* wloty: `intake_count` 3, `intake_width` 4, `intake_height` 12;
* wylot: `outlet_width` 8, `outlet_height` 24;
* limity: `max_footprint_share` 0,08, `min_bed_contact` 150.

`lid_collar_depth` 10 wzięty z vase-lid-001 (szkic użytkownika „1 cm”).

## 2026-12-06 — v1.0.0 — Mały filtr na podłożu, gotowy po wydruku: jeden korpus z kanałem powietrza i króćcem, pokrywka z kratką, szablon gąbki

**Wymagania**: REQ-007, REQ-008, REQ-009 (`requirements.yaml`)

**Problem**: v0.1.0 (kolumna z modułami, wężyk wsuwany w rurę) wymagała
składania, a powietrze uciekałoby na stykach modułów. Użytkownik: „ten
filtr chcę taki, żeby był gotowy po wydruku, podłączam wężyk z tlenem i
wkładam gąbkę”, „ma być mały”, „ma być położony na podłożu”.

**Rozważone opcje** (design-options):
* **A — korpus + głowica, minimum styków** (wybór użytkownika);
* B — kolumna modułowa z wężykiem w rurze (v0.1.0), odrzucona przez styki
  w torze powietrza.

Odpowiedzi użytkownika:
* drukarka Bambu Lab P1S, filtr mały;
* szablon gąbki: tak;
* stoi na podłożu;
* rozmiar 6 × 3 cm, wys. 7 cm;
* wylot wzdłuż szkła.

**Decyzja**:
* Korpus jest jednym wydrukiem z kanałem powietrza w mostku rury i
  króćcem na szczycie komina. Tor powietrza ma zero styków, a jedynym
  połączeniem jest wężyk na króćcu.
* Głowicę z opcji A sprowadzono do płaskiej pokrywki z kratką, bo przy
  7 cm wysokości osobna głowica nie ma sensu, a komin z wylotem jest
  częścią korpusu.
* Rura zamknięta stożkiem 45° (bez sufitu). Wylot w kominie nad
  pokrywką, kierunek +Y.
* Szczeliny z ostrymi końcami 45°, grzbiety króćca ze skosem 45°, więc
  wszystko drukuje się bez podpór.
* Szablon gąbki jako trzecia część.

**Zmienione parametry / konsekwencje**:
* Usunięte: `vase_height`, `lid_collar_depth`, `top_clearance`,
  `airline_diameter`, `airline_clearance`, `seat_flat`,
  `riser_joint_gap`, `foot_height`, `module_height`, `module_count`,
  `head_height`, `cap_thickness`, `top_chamfer`.
* Nowe:
  * rozmiar: `total_height`, `chimney_height`, `top_thickness`;
  * kanał powietrza: `air_channel_*`, `air_port_*`;
  * króciec: `airline_inner_diameter`, `barb_*`;
  * pokrywka: `lid_*`, `grip_*`;
  * otwory: `outlet_direction_deg`;
  * szablon: `template_thickness`, `sponge_oversize`;
  * zanurzenie: `min_water_cover`.
* Rura Ø12 → Ø8 (50,3 mm², bez wężyka w środku), ścianka 2,4 → 2,0.
* REQ-005 (kolumna modułowa) zastąpione przez REQ-008.

**Wartości do potwierdzenia przez użytkownika** (propozycje Claude):
* położenie: `substrate_depth` 50, `water_level` 260, `min_water_cover` 20;
* wężyk 4/6: `airline_inner_diameter` 4, `barb_ridge_diameter` 4,8,
  `barb_shaft_diameter` 3,8, `barb_length` 9, `barb_ridges` 2;
* korpus: `back_gap` 1,0, `corner_radius` 4, `wall_thickness` 2,0,
  `floor_thickness` 2,0, `chimney_height` 10, `top_thickness` 1,2;
* airlift: `riser_bore` 8, `riser_wall` 1,5, `min_riser_flow_area` 40,
  `air_channel_diameter` 2,5, `air_channel_wall` 1,2, port 2,0 × 3,0;
* pokrywka: `lid_thickness` 2,4, `lid_seat` 1,0, `lid_clearance` 0,3,
  szczeliny 1,2 / 3,6 / margines 2,5, uchwyt 10 × 3;
* otwory:
  * szczeliny 1,2 / 3,6 / margines 5 / ±68°;
  * wloty 3 × (3 × 8);
  * wylot 5 × 7;
* szablon: `template_thickness` 1,6, `sponge_oversize` 1,0.

## 2026-12-06 — v1.1.0 — Zatrzask pokrywki: nosek na końcu + sprężysty zaczep w tylnej ściance

**Wymagania**: REQ-010 (`requirements.yaml`)

**Problem**: pokrywka v1.0.0 leżała w gnieździe bez blokady, więc gąbka
(wciśnięta z naddatkiem) mogła ją podnieść. Użytkownik: „brakuje zatrzasku,
jak to ma się niby zamknąć, chodzi mi o element zamykający gąbkę”.

**Rozważone opcje** (design-options, szkic `latch-options.png`):
* A — 2 sprężyste zaczepy (klik);
* B — wcisk na żeberkach (bez kliku, zależny od dokładności druku);
* **C — nosek + 1 zaczep** (wybór użytkownika).

**Decyzja**:
* **Nosek przeniesiony z komina na koniec −Y korpusu.** Pokrywka obejmuje
  komin z obu stron (wycięcie), więc nie da się jej wsunąć pod nosek na
  kominie, a przy przechylaniu przednie fragmenty wchodziłyby w półkę.
  Nosek na samym końcu soczewki jest jedynym miejscem, gdzie cała pokrywka
  leży po jednej stronie osi obrotu.
* Nosek to klin 45° wystający 1,2 mm nad krawędź korpusu. Koniec pokrywki
  ma pod nim fazę 45° z luzem 0,3 mm prostopadle, czyli 0,42 mm w pionie.
* **Zaczep sprężysty jest w tylnej ściance korpusu, a nie w pokrywce.**
  Pokrywka ma 2,4 mm grubości, więc języczek w jej płaszczyźnie byłby za
  słaby. Języczek wiszący pod pokrywką wymagałby druku do góry nogami bez
  listwy uchwytu. Języczek w ściance (2 mm, 6 × 14 mm, wycięty dwiema
  pionowymi szczelinami 0,6 mm) drukuje się pionowo z korpusem bez podpór.
* Haczyk to grot 45°/45° zachodzący 0,7 mm nad krawędź pokrywki.
  * Przy zakładaniu ugięcie wynosi 0,7 mm, odkształcenie ε = 1,5·t·y/L² =
    1,07 % (limit PETG 2 %).
  * Zdejmowanie: pociągnąć za listwę. Grot 45° sam odgina języczek przy
    sile szacunkowo ok. 10 N na haczyku, czyli ok. 15 N na listwie.
  * Nacisk gąbki to ok. 1–2 N, więc pokrywka nie odskoczy.
* Zakładanie: koniec −Y wsunąć pod nosek, a stronę +Y docisnąć do kliku.

**Zmienione parametry / konsekwencje**:
* Nowe: `latch_nose_overlap`, `latch_nose_height`, `latch_angle_deg`,
  `latch_tongue_width`, `latch_tongue_length`, `latch_slit_width`,
  `latch_hook_overlap`, `max_snap_strain`.
* Nowy check `lid_latched`.
* Gąbka i szablon bez zmian. Języczek leży w ściance, a nie we wnętrzu.

**Wartości do potwierdzenia przez użytkownika** (propozycje Claude):
* nosek: 1,5 mm zachodzenia, 1,2 mm nad krawędzią;
* zaczep: 12° od +X, języczek 6 × 14 mm, szczeliny 0,6 mm, haczyk 0,7 mm;
* `max_snap_strain` 2 %.

## 2026-12-06 — v1.2.0 — Wylot: dziobek 45° w górę wzdłuż szkła zamiast okna w kominie

**Wymagania**: REQ-011 (`requirements.yaml`)

**Problem**: wylot był okienkiem 5 × 7 w boku komina. Użytkownik: „na
razie to jest dziura tylko”, ma być designerski, a bąbelki mają ładnie iść
do góry. Pomiar: okienko miało 22,5 mm², czyli 45 % przekroju rury
(50,3 mm²), więc dławiło airlift.

**Rozważone opcje** (design-options, szkic `outlet-options.png`):
* **B — dziobek 45° w górę wzdłuż szkła**, Ø7, 77 % (wybór użytkownika);
* C — otwarty komin z kielichem pionowo, 100 %, kolizja z króćcem i
  zmiana REQ-008;
* D — grzebień 5 szczelin, 104 %.

**Decyzja**:
* Dziobek Ø7 / ścianka 1,2, oś 45° od poziomu. Wylot ścięty poziomo na
  wysokości komina (Z 70), więc nic nie wystaje ponad komin obok króćca.
* Najniższy punkt dziobka jest 0,5 mm nad pokrywką.
* **Kierunek 90° → 70°** (decyzja Claude, do potwierdzenia). Pokrywka
  musi mieć wycięcie pod dziobkiem, bo inaczej nie da się jej założyć.
  Przy 90° to wycięcie przecina przednią krawędź pokrywki, która rozpada
  się na dwie części. Szerokość pasa przy wycięciu:

  | Kierunek | Pas |
  |---|---|
  | 90° | 0 mm (dwie części) |
  | 85° | 0,2 mm |
  | 80° | 1,2 mm |
  | 75° | 2,3 mm |
  | **70°** | **3,4 mm** (≥ pełny brzeg 2,5) |

  70° to nadal kierunek wzdłuż szkła, z 20° pochyleniem ku szybie.
  Koniec dziobka jest 16 mm od szkła.
* Wycięcie w pokrywce jest przykryte od góry dziobkiem (odstęp 0,5 mm),
  pod nim leży gąbka.

**Zmienione parametry / konsekwencje**:
* Usunięte: `outlet_width`, `outlet_height`.
* Nowe: `spout_bore`, `spout_wall`, `spout_angle_deg`, `spout_lid_gap`.
* `outlet_direction_deg` 90 → 70.
* Check `outlet_open` sonduje teraz oś dziobka. `lid_fits` sprawdza pas
  przy wycięciu.

**Wartości do potwierdzenia przez użytkownika**: Ø7, ścianka 1,2, 45°,
odstęp 0,5 mm, kierunek 70°.

## 2026-12-06 — v1.3.0 — Otwory czoła: poziome szczeliny skośne 45° z pionowymi łącznikami zamiast pionowych szczelin

**Wymagania**: REQ-012 (`requirements.yaml`)

**Problem**: pionowe szczeliny czoła (18 × 1,2 mm) zostawiały 17 wolno
stojących pasków 2,4 × 46 mm. Do wydrukowania górnego pasa nic ich nie
łączyło i psuły się w trakcie druku. Użytkownik: „otwory poziome zrób…
żeby nie było tak dużo plastiku bez połączenia”.

**Rozważone opcje** (design-options, szkic `holes-options.png`):
* A — żaluzje poziome (skos 45° w ściance), ok. 940 mm²;
* B — kratka z rombów, ok. 1010 mm²;
* C — okienka z daszkiem 45°, ok. 720 mm².

Wybór użytkownika: „zrób poziome, ale poprzeczne łączniki wstaw”, czyli
A z łącznikami.

**Decyzja**:
* Poziome szczeliny 8 × 1,5 mm w rzędach co 4,0 mm.
* Pionowe łączniki 2,0 mm ustawione w kolumnach w jednej linii, więc
  ścianka tworzy kratkę.
* Każda szczelina przechodzi przez ściankę skośnie (45° w górę na
  zewnątrz). Jej sufit to nawis 45°, bez mostu, co spełnia check
  drukowalności (zero poziomych sufitów).
* Pas między rzędami ma 2,5 mm w pionie, czyli 1,77 mm prostopadle do
  skosu.
* Wynik: 11 rzędów × 6 kolumn = 66 szczelin, 792 mm² w licu (wcześniej
  972 mm²). Szkic zakładał ok. 940 mm², ale liczył też ucięte szczeliny
  przy krawędziach pola, a model wstawia tylko pełne.
* Barierą dla krewetek pozostaje gąbka.

**Zmienione parametry / konsekwencje**:
* `slot_width` 1,2 → 1,5 (prześwit w pionie), `slot_pitch` 3,6 → 4,0
  (podziałka rzędów).
* Nowe: `slot_length`, `slot_rib`, `slot_angle_deg`.

**Wartości do potwierdzenia przez użytkownika**: szczelina 8 × 1,5 mm,
rzędy co 4 mm, łącznik 2 mm, skos 45°.

## 2026-12-06 — v1.4.0 — Solidny zatrzask (sprężynki w pokrywce + listwy) i wyższa dysza 70° z lejkiem i żeberkami

**Wymagania**: REQ-013, REQ-014 (`requirements.yaml`)

**Problem**:
* Na wydruku złamał się górny koniec języczka zatrzasku (v1.1.0), wzdłuż
  linii warstw. Język stał pionowo w ściance, więc przy zatrzaskiwaniu
  zginał się w poprzek warstw, a podniesiony o 1 mm koniec z haczykiem
  trzymał się na kilku warstwach.
* Użytkownik chce też wyższej dyszy „z jakimś sitkiem, żeby się ładnie
  bąbelki lały”.

**Rozważone opcje** (skill `design-options`, szkic
`v14-options.png`):
* Zatrzask:
  * **A: sprężynki w pokrywce** — wybór użytkownika („sprężynki w
    pokrywce (Recommended)”). Pokrywka drukuje się na płasko, więc
    sprężynka ugina się wzdłuż warstw. Na korpusie zostają tylko pełne
    listwy, bez szczelin w ściance.
  * B: wzmocniony języczek: 10 × 2 mm, haczyk 0,5 mm, ok. 14 N. Nadal
    wygina się w poprzek warstw, czyli tam, gdzie pękł.
* Sitko:
  * 1: kratka z żeberek V (Recommended);
  * 2: stożek z otworkami Ø1,1 (zarasta, większy opór).

  Użytkownik odpowiedział: „zrób szerszy lejek z żeberkami”, czyli
  żeberka V w poszerzonym lejku.
* W pytaniu przyjęto stromszą dyszę (70° zamiast 45°), wylot 12 mm wyżej
  i pokrywkę w jednym kawałku.
* Uwaga: w pytaniu napisałem, że żeberka drukują się „bez mostów”. To
  nieścisłe: ostrze V zaczyna się krótkim mostem (≤ 11,7 mm). Ściany 45°
  są bez podpór.

**Decyzja**:
* **Zatrzask**:
  * Dwie sprężynki wycięte w tylnej krawędzi pokrywki, ze środkiem pod
    ±12° od +X: pas 2,0 mm (promieniowo) × 15 mm (po łuku), r 72,2…74,2.
  * Odcina je szczelina łukowa 1,0 mm i nacięcie promieniowe 1,0 mm na
    wolnym końcu (od strony +X, 6,1°). Sztywny koniec jest przy 17,9°.
  * Nad wolnymi końcami (6,1…9,2°) na tylnej ściance stoją pełne listwy
    4 mm. Ich profil (r, z) jest obrócony wokół osi wazonu, z grotem
    45°/45°: ostrze w r 73,6 (krawędź pokrywki − 0,6) na Z 60,7, czyli
    0,1 mm nad pokrywką.
  * Dolna ściana listwy (45°) trzyma, a górna (45°, do zewnętrznej
    ścianki, Z 62,6) wciska sprężynkę przy zakładaniu.
  * Nosek na końcu −Y bez zmian (REQ-010). Języczek, szczeliny w
    ściance i pierścień nad krawędzią usunięte.
  * Odkształcenie liczone konserwatywnie w najgorszym punkcie, pod końcem
    listwy od strony nasady: ε = 1,5·w·y/a² przy a = 15 − 4 = 11 mm, czyli
    ε = 1,5·2·0,6/121 = **1,49 %** ≤ 2 %.
  * Siła zdejmowania na sprężynkę (szacunek): k = 3EI/a³ przy
    I = 2,4·2³/12 = 1,6 mm⁴ i E ≈ 2 GPa daje 7,2 N/mm. Stąd
    F ≈ k·y·1,86 (klin 45°, μ 0,3) ≈ **8 N**, razem z dwóch ok. 16 N.
  * Podstawa listwy ma 1,2 × 4 mm na linii warstw nad krawędzią. Przy
    8 N naprężenie zginające wynosi ok. 12 MPa, poniżej typowej
    wytrzymałości międzywarstwowej PETG.
* **Dysza**:
  * Oś pod 70° (było 45°), w tym samym kierunku 70° wzdłuż szkła.
  * Wylot ścięty poziomo 12 mm nad kominem (Z 82; było Z 70).
  * Na końcu stożkowy lejek: kanał 7 → 11 mm na 5 mm długości osi, dalej
    walec. Lejek kończy się pod całym wylotem, więc przekrój wylotu jest
    pełną elipsą. Spód lejka ma 70 − 21,8 = 48° od poziomu (≥ 45°).
  * W wylocie 3 żeberka V (1,6 mm, 45°) co 3 mm, wzdłuż kierunku wylotu,
    z wierzchem równo z wylotem. Wolne pole 51 mm² ≥ 38,5 mm² dziobka.
  * Wycięcie pokrywki pod dziobkiem liczone jest teraz jako dokładny cień
    rzutu dziobka z lejkiem: obwiednia elips przekrojów, powiększonych o
    luz. Pas pokrywki przy wycięciu wynosi 2,58 mm (≥ 2,5).
  * Nowy pomiar: naciągnięty wężyk 4/6 (Ø 6 + 2 × 0,4) przy króćcu nie
    dotyka dziobka ani lejka.

**Zmienione parametry / konsekwencje**:
* Usunięte: `latch_tongue_width`, `latch_tongue_length`, `latch_slit_width`.
* Nowe: `latch_tab_width` 2,0, `latch_tab_length` 15,0, `latch_tab_slot`
  1,0, `latch_lip_length` 4,0, `spout_mouth_rise` 12, `spout_flare` 2,0,
  `spout_flare_length` 5,0, `sieve_rib_width` 1,6, `sieve_rib_pitch` 3,0,
  `airline_outer_diameter` 6,0 (zakupiony, zablokowany na skalę).
* `latch_hook_overlap` 0,7 → 0,6, `spout_angle_deg` 45 → 70;
  `latch_angle_deg` 12 oznacza teraz środki sprężynek (±).
* Wysokość korpusu bez króćca: 70 → 82 mm (wylot dyszy); komin bez zmian
  na 70.
* Checki:
  * `size` mierzy wylot dyszy;
  * `outlet_open` sprawdza kanał do sitka, szczeliny sitka i materiał
    żeberek;
  * `barb_fits_airline` sprawdza miejsce na wężyk;
  * `lid_latched` sprawdza nosek + listwy, a poza nimi zero kolizji i
    otwarte nacięcia sprężynek.

**Wartości do potwierdzenia przez użytkownika**:
* Sprężynka 2 × 15 mm, szczelina 1,0 mm, listwa 4 mm, zachodzenie
  0,6 mm.
* Dysza 70°, wylot +12 mm, lejek +2 mm na 5 mm, żeberka 1,6 mm co 3 mm.

## 2026-12-06 — v1.5.0 — Grzbiet pleców pod listwami zatrzasku i uszy na przyssawki

**Wymagania**: REQ-015, REQ-016 (`requirements.yaml`)

**Problem**:
* Użytkownik: „nadlej więcej materiału w tych zapinkach przy filtrze, bo
  urwie się po warstwie”. Listwa v1.4.0 trzymała się na pierwszej
  warstwie nad krawędzią tylko na 1,2 × 4 mm. Przy zdejmowaniu (ok. 8 N)
  to ok. 12 MPa.
* Prośba o sposób mocowania filtra w podłożu albo do szyby.

**Rozważone opcje** (skill `design-options`, szkic `v15-options.png`):
* Listwy:
  * **A: grzbiet pleców** — wybór użytkownika;
  * B: mniejsze zachodzenie 0,4 mm (ok. 5 N, ok. 8 MPa, słabsze trzymanie).
* Mocowanie:
  * **M1: przyssawki** — wybór użytkownika;
  * M2: stopka-gniazdo zakopana w podłożu (osobna część, filtr 6 mm niżej);
  * M1 + M2.
* Wymiary przyssawki: użytkownik wybrał „przyjmij typową” (Ø20, łebek Ø8,
  szyjka Ø4 × 2, 5 mm od szyby do szyjki).

**Decyzja**:
* **Grzbiet (REQ-015)**:
  * Tylna ścianka od lica gniazda do zewnętrznej (r 74,5…75,5, poza
    obrysem pokrywki z luzem 0,3) podniesiona do szczytu listew (Z 62,6)
    na całym prostym łuku pleców ±20,4°. To kąt z istniejących wymiarów,
    bez nowego parametru.
  * Listwy bez zmian, zrośnięte z grzbietem.
  * Pomiar przekroju na Z 60,05: 56,4 mm² (było 9,6). Naprężenie
    szacunkowo ok. 3 MPa. Grzbiet nie przeszkadza pokrywce przy
    zakładaniu, bo jest poza jej obrysem.
* **Przyssawki (REQ-016)**:
  * Osie promieniowe pod ±32,7° — najmniejszy kąt, przy którym
    przyssawka Ø20 mija zaokrąglenie narożnika o 1 mm (konwencja
    geometryczna).
  * Ucho to płytka styczna do szkła w szyjce, r 70,5, grubość 2 − 0,3
    = 1,7 mm, od stołu do Z 30,8, wtopiona w narożnik pleców (bez
    wchodzenia do gąbki).
  * W uchu dziurka od klucza: otwór 8,6 mm na łebek, przejście 45°,
    szczelina 4,6 mm o długości 6 mm, daszek 45° na Z 26. Przyssawka
    sięga Z 16…36 nad spodem filtra, czyli nad podłożem.
  * Druk pionowo, bez podpór (daszki 45°, płytka od stołu).

**Zmienione parametry / konsekwencje**:
* Nowe: `suction_cup_diameter` 20, `suction_cup_height` 5,
  `suction_neck_diameter` 4, `suction_neck_length` 2,
  `suction_head_diameter` 8 (kupne, zablokowane na skalę),
  `suction_clearance` 0,3 (luz, zablokowany), `suction_neck_z` 26,
  `suction_slot_travel` 6, `suction_ear_rim` 2,5.
* Szerokość korpusu z uszami 88,5 mm; check `size` mierzy soczewkę bez
  uszu (58,2 mm).
* Nowy check `suction_mount`. `lid_latched` mierzy przekrój na linii
  warstw (> 2 × same listwy).

**Wartości do potwierdzenia przez użytkownika**:
* Wymiary przyssawki: Ø20, łebek Ø8, szyjka Ø4 × 2, 5 mm do szyjki —
  zmierzyć kupione przyssawki.
* Wysokość zawieszenia Z 26, szczelina 6 mm, brzeg ucha 2,5 mm.

## 2026-12-06 — v1.6.0 — Sitko jako żebra wzdłuż osi wewnątrz lejka zamiast kratki

**Wymagania**: REQ-017 (`requirements.yaml`)

**Problem**:
* Użytkownik: „to sitko na wylocie chyba się popsuje w drukowaniu, bo tam
  będą podpory potrzebne; zaprojektuj to nie jak kratkę, tylko jak żebra
  wewnątrz tej rurki”.
* Słusznie: każde żeberko V z v1.4.0 zaczynało się ostrzem rozpiętym w
  powietrzu przez wylot, czyli mostem do 11,7 mm. Check
  `printable_without_supports` tego nie wykrył, bo szuka poziomych
  sufitów, a ostrze to krawędź.

**Rozważone opcje**: konstrukcję wskazał użytkownik (żebra wewnątrz
rurki), więc bez osobnego wyboru opcji. Do potwierdzenia zostały liczba
i grubość żeber.

**Decyzja**:
* 8 żeber 1,2 mm wzdłuż osi dyszy, od ścianki lejka do Ø7 (`spout_bore`),
  rozłożonych co 45°, bez żebra dokładnie u góry ani u dołu.
* Żebro zaczyna się tam, gdzie stożek lejka odchodzi od Ø7. Jego dolna
  krawędź leży na ściance stożka (rośnie razem z lejkiem 0 → 2 mm), a
  wolna krawędź jest równoległa do osi (70°).
* Boki żeber to płaszczyzny zawierające oś, więc mają ≥ 70° od poziomu.
  Wierzch żeber jest równo z poziomym wylotem.
* Środek Ø7 jest wolny na całej długości. Szczeliny między żebrami mają
  1,55 mm przy Ø7 i 3,1 mm przy ściance. Wolny przekrój 95 − 8·1,2·2
  = 75,8 mm² (było 51 z kratką).
* `outlet_open` mierzy teraz drożność Ø7 przez cały wylot, materiał na
  każdym żebrze i wolną przestrzeń między żebrami.

**Zmienione parametry / konsekwencje**:
* Usunięte: `sieve_rib_width`, `sieve_rib_pitch`.
* Nowe: `sieve_fin_count` 8, `sieve_fin_thickness` 1,2.
* Lokalny układ dziobka ma teraz stały kierunek x (poziomo, w poprzek
  wylotu), żeby kąty żeber były jednoznaczne.

**Wartości do potwierdzenia przez użytkownika**: 8 żeber × 1,2 mm.

## 2026-12-06 — v1.7.0 — Podłużny wylot: belka z rzędem dziurek zamiast lejka z żebrami

**Wymagania**: REQ-019 (zastępuje REQ-018, który zastąpił REQ-014 i REQ-017)

**Problem**:
* Użytkownik chciał płaskiego, szerokiego wylotu („szyna długa i wąska”),
  żeby bąbelki były drobne. Wybrał opcję „A: rybi ogon”, czyli pionowe
  przejście ze szczeliną 26 × 1,5 mm na górze (REQ-018).
* Przy wdrożeniu szczelina 26 mm się nie zmieściła. W kierunku króćca
  przejście wchodzi na wężyk 4/6 (oś 6,45 mm od rury), a w drugą stronę
  zostawia mniej niż `lid_slot_margin` 2,5 mm paska pokrywki. Z 45
  sprawdzonych układów zmieścił się tylko 20 × 2,0 pod 80°.
* Zanim zapadła decyzja o szczelinie, użytkownik zmienił wymaganie: „zrób
  podłużny wylot z dziurkami, tak żeby było dużo małych bąbelków”
  (REQ-019).

**Rozważone opcje**:
* Rybi ogon ze szczeliną 26 × 1,5 (wybór użytkownika do REQ-018):
  niewykonalny przez kolizję z wężykiem i pokrywką.
* Szczelina 20 × 2,0: mieści się, ale jest krótsza i szersza od żądanej.
* Belka z rzędem dziurek (REQ-019, wskazana przez użytkownika): ta sama
  obwiednia co szczelina 20 mm, ale strumień dzieli się na 8 małych.

**Decyzja**:
* Dziobek 70° kończy się na Z 71 (`spout_mouth_rise` 15 −
  `outlet_tail_height` 14 nad kominem).
* Dalej pionowe przejście (otoczka wypukła przekroju dziobka i belki), ze
  ścianami ≤ 37° od pionu.
* Belka wewnątrz 20 × 3 mm, oś pod 80° (wzdłuż szkła), środek 2 mm od osi
  dziobka. Dach dwuspadowy 45°, a wierzch belki na Z 85.
* W kalenicy rząd 8 dziurek 1,2 × 3 mm co 2,2 mm (mostki 1,0 mm), łącznie
  28,8 mm² = 75 % przekroju dziobka (`min_outlet_open_share` 0,7).
* Ścianki dziurek są pionowe, a mostki stoją na dachu 45°, więc nie ma
  mostów w powietrzu ani poziomych sufitów.
* Pasek pokrywki przy wycięciu ma 2,51 mm (≥ 2,5), a wężyk na króćcu nie
  dotyka belki.
* `outlet_open` sprawdza: drożność dziobka do podstawy przejścia, komorę
  belki, każdą dziurkę, materiał w każdym mostku i przekrój dziurek.

**Zmienione parametry / konsekwencje**:
* Usunięte: `spout_flare`, `spout_flare_length`, `sieve_fin_count`,
  `sieve_fin_thickness`.
* Nowe: `outlet_tail_height` 14, `outlet_bar_length` 20,
  `outlet_bar_width` 3,0, `outlet_bar_direction_deg` 80,
  `outlet_bar_offset` 2,0, `outlet_hole_width` 1,2,
  `outlet_hole_length` 3,0, `outlet_hole_pitch` 2,2,
  `min_outlet_open_share` 0,7.
* `spout_mouth_rise` 12 → 15 (wierzch belki).
* Dziurki dają 75 % przekroju dziobka, więc mogą lekko dławić przepływ.
  Dłuższa belka (więcej dziurek) wymaga przesunięcia króćca, czyli nowej
  wersji.

**Wartości do potwierdzenia przez użytkownika**:
* Belka 20 × 3 mm pod 80° (długość ograniczona wężykiem i pokrywką).
* 8 dziurek 1,2 × 3 mm co 2,2 mm, wierzch 15 mm nad kominem.
* `min_outlet_open_share` 0,7.

## 2026-12-06 — v1.8.0 — Belka wylotu wyprostowana (90°) i wycentrowana na osi filtra

**Wymagania**: REQ-020 (`requirements.yaml`)

**Problem**: użytkownik: „wyprostuj ten element, żeby był wycentrowany,
bo jest lekko pod kątem”. Belka z v1.7.0 stała pod 80° (10° skosu względem
pleców), a jej środek był przesunięty o 2 mm od osi dziobka, czyli ok.
6 mm od osi filtra.

**Rozważone opcje**: zmiana parametrów na polecenie użytkownika, bez
zmiany konstrukcji, więc bez osobnego wyboru opcji. Sprawdzone warianty:
* 90°, środek na osi filtra (y = 0): wszystkie checki przechodzą, pasek
  pokrywki 3,43 mm, ściany przejścia 43,1° od pionu (limit 45°);
* 90°, środek nad osią dziobka (y = 4,06): pasek pokrywki 2,05 mm <
  `lid_slot_margin` 2,5, więc odrzucony.

**Decyzja**:
* `outlet_bar_direction_deg` 80 → 90: belka równoległa do pleców.
* `outlet_bar_offset` zmienia znaczenie: to odległość środka belki od osi
  symetrii filtra (y = 0) w rzucie, a nie przesunięcie od osi dziobka.
  Wartość 2,0 → 0,0. Środek belki leży w X nad podstawą przejścia.
* Wymiary belki i dziurek bez zmian.

**Zmienione parametry / konsekwencje**:
* Ściany przejścia są bardziej pochylone (43,1° od pionu zamiast 37°), ale
  nadal w limicie 45°, a druk jest bez podpór.
* Pasek pokrywki przy wycięciu ma 3,43 mm zamiast 2,51.
* Test sprawdza symetrię zbudowanej belki względem y = 0.

**Wartości do potwierdzenia przez użytkownika**: brak nowych (nadal
aktualne te z v1.7.0).

## 2026-12-06 — v1.9.0 — Wylot symetryczny: dziobek w osi filtra, pochylony ku szybie

**Wymagania**: REQ-021 (`requirements.yaml`)

**Problem**: użytkownik po v1.8.0: „dalej jest krzywo”. Belka stała już
prosto, ale dziobek wychodził z komina bokiem (`outlet_direction_deg`
70°, wzdłuż szkła, REQ-011), więc przejście od dziobka do belki było
niesymetryczne, co widać z przodu.

**Rozważone opcje** (skill `design-options`, rendery A/B z przodu, z boku
i w izometrii):
* A: zostawić dziobek wzdłuż szkła (70°).
* B: dziobek w osi filtra, pochylony ku szybie (`outlet_direction_deg`
  0°). Całość nad kominem jest symetryczna, wszystkie checki przechodzą,
  a pasek pokrywki ma 3,68 mm. Zmienia REQ-011, bo dziobek nie idzie już
  wzdłuż szkła, ale wodę wzdłuż szyby rozprowadza belka (REQ-008 dalej
  spełnione).
* Dziobek pionowy (90°) lub bardziej stromy (80°) odpada:
  `derive_dimensions` odrzuca je („Spout ceiling too flat” / „Chimney too
  low for the spout”), a pionowe przejście nad rurą weszłoby na wężyk.

**Decyzja**: wybór użytkownika „B: symetryczny”. Nowe REQ-021 zastępuje
REQ-011.

**Zmienione parametry / konsekwencje**:
* `outlet_direction_deg` 70 → 0.
* W kodzie: komora przejścia obejmuje teraz przekrój kanału dziobka także
  na wysokości cięcia (Z 71). Przy dziobku ku szybie belka (3 mm) jest
  węższa od kanału (7 mm) w kierunku pochylenia, więc bez tego zostawał
  poziomy sufit (90°) na Z 71. Dla v1.8.0 geometria praktycznie bez zmian.
* Nowy test: objętość korpusu nad kominem jest jednakowa po obu stronach
  osi filtra (różnica < 0,1 %).

**Wartości do potwierdzenia przez użytkownika**: brak nowych.

## 2026-12-07 — v1.10.0 — Wzmocniony króciec: stopa stożkowa, grubszy trzpień, węższy kanał (ścianka ≥ 1,2 mm)

**Wymagania**: REQ-022 (`requirements.yaml`)

**Problem**: wydruk v1.9.0 (zdjęcie użytkownika, 2026-12-07): „ułamał się
element, do którego jest mocowana rurka”. Króciec pękł po warstwie tuż
nad płaskim kołnierzem przy szczycie komina. Trzpień Ø3,8 z kanałem Ø2,5
miał ściankę 0,65 mm (przekrój 6,4 mm²), a ostry stopień kołnierz → trzpień
był karbem na linii warstw.

**Rozważone opcje** (skill `design-options`, szkic przekrojów):
* A: wzmocniony króciec (wężyk na zewnątrz): ok. 2× mocniej.
* B: tuleja, czyli wężyk wsuwany do środka (wewn. Ø5,8, zewn. Ø8,4): ok.
  10× sztywniej na zginanie, ale z pasowaniem do potwierdzenia.
* Wybór użytkownika: „wzmocniony króciec, zrób bardzo solidne
  wzmocnienie”.

**Decyzja** (maksimum przy wężyku 4/6 nakładanym na zewnątrz):
* Stopa stożkowa Ø6,4 → Ø4,8 na 2 mm (22° od pionu) zamiast płaskiego
  kołnierza: brak karbu, przekrój u podstawy ok. 30 mm² (ok. 6× moment).
  Ø6,4 to maksimum do czoła komina (3,25 mm od osi kanału).
* Trzpień Ø3,9 (wężyk Ø4 wewn., więcej się nie da).
* Kanał w króćcu Ø1,5 (2,5 → 1,5 stożkiem 45° pod szczytem komina), więc
  ścianka 1,2 mm = 3 ścieżki dyszy 0,4: trzpień jest pełny z obrysów, bez
  wypełnienia. Przekrój 10,2 mm² zamiast 6,4.
* Króciec 8 mm zamiast 9, z czego 2 mm to stopa, więc ramię siły na
  trzonie spada z ok. 8 do 6 mm.
* Najsłabszy przekrój (trzpień nad stopą): wskaźnik wytrzymałości 5,7 mm³
  zamiast 4,4 przy ramieniu 6 zamiast 8 mm, czyli ok. 1,7× większa siła
  boczna do złamania, a do tego brak karbu.
* Kanał Ø1,5 ma 1,8 mm² przekroju. Przy typowej pompce 1–2 l/min spadek
  ciśnienia na 10 mm długości jest pomijalny wobec ciśnienia pompki.

**Zmienione parametry / konsekwencje**:
* `barb_shaft_diameter` 3,8 → 3,9, `barb_length` 9 → 8.
* Nowe: `barb_channel_diameter` 1,5, `barb_foot_diameter` 6,4,
  `barb_foot_height` 2,0.
* Usunięta stała `_BARB_COLLAR_MM` (kołnierz zastąpiła stopa).
* `barb_fits_airline` mierzy teraz pełną ściankę trzonu i pełną stopę, a
  zadziory i miejsce na wężyk dopiero nad stopą. `air_channel_open`
  sonduje zwężony kanał.
* Nowe reguły: „Barb wall too thin”, „Barb foot must be a cone”, „Barb
  foot overhangs the chimney”.

**Wartości do potwierdzenia przez użytkownika**:
* kanał w króćcu Ø1,5 (czy pompka daje dość powietrza);
* stopa 2 mm (krótsza część na wężyk: 6 mm z 2 zadziorami).

## 2026-12-07 — v1.11.0 — Króciec bardziej zwężany: skosy wejściowe 10° i nos Ø3,0

**Wymagania**: REQ-023 (`requirements.yaml`)

**Problem**: użytkownik: „zrób bardziej zwężany ten dzióbek, żeby
łatwiej było naciągnąć wężyk”. W v1.10.0 skos nad zadziorem miał 12° od
pionu (2 zadziory na 5 mm), a koniec tylko fazkę 0,4 mm do Ø3,1.

**Rozważone opcje**: zmiana kształtu na polecenie użytkownika, bez
osobnego wyboru opcji. Kompromis: łagodniejszy skos wymaga dłuższego
króćca (dłuższe ramię siły). Inny wariant, czyli nos kosztem zadziorów
przy 8 mm, zrobiłby skosy bardziej stromymi (19°), więc naciąganie byłoby
trudniejsze.

**Decyzja**:
* Nowy `barb_lead_in_deg` 10°: każdy zadzior to flara 45° (0,45 mm) plus
  skos wejściowy 2,55 mm, razem 3,0 mm.
* Nowy `barb_tip_diameter` 3,0: stożkowy nos od Ø3,9 (24° od pionu, tu
  wężyk jeszcze nie dotyka, bo ma Ø4 wewn.).
* `barb_length` 8 → 9 (stopa 2 + 2 × 3,0 + nos 1).
* Najcieńsza ścianka na końcu nosa ≥ 0,7 mm (`_MIN_TIP_WALL_MM`, 2 ścieżki
  dyszy 0,4), przy Ø3,0 jest 0,75 mm.
* Wytrzymałość: ramię siły na trzonie 7 mm zamiast 6, czyli ok. 1,5× v1.9.0
  zamiast 1,7× (bez karbu). Stopa bez zmian.

**Zmienione parametry / konsekwencje**:
* Nowe: `barb_lead_in_deg` 10, `barb_tip_diameter` 3,0;
  `barb_length` 8 → 9.
* Nowe reguły: „Barb tip”, „Barb lead-in”, a reguła „Barb too short for its
  ridges” liczy teraz skosy i nos.
* Test mierzy promień nosa i kąt skosu na zbudowanym króćcu.

**Wartości do potwierdzenia przez użytkownika**: skos 10°, nos Ø3,0,
króciec 9 mm, minimalna ścianka nosa 0,7 mm.
