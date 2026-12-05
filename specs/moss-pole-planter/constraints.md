# Ograniczenia — Doniczka z tyczką mchową — system skręcany

## Proces (FDM, Bambu Lab P1S)

* Każda część ≤ 220 mm (REQ-004) — zapas ~36 mm do pola roboczego 256 mm.
* Druk bez podpór (REQ-010). Gwint ma flanki 50° od poziomu (40° od
  pionu), więc gwint zewnętrzny (przewężeniem w dół) i wewnętrzny (u góry
  tej samej części) drukują się pionowo bez podpór.
* Pokrywka drukuje się do góry nogami (dysk na stole, gwint do góry).
* Wkład drukuje się pionowo, stojąc na dnie kolumny (~2300 mm² styku),
  z **podporami w slicerze pod gładkim spodem lejka** (nawis 75°, jak
  doniczka v5.1.0 — REQ-017). Zalecane podpory „tylko od stołu” lub drzewo:
  pod lejkiem jest pusta przestrzeń osłonki, kolumna stoi w środku.
  Kontrola `insert_supports_only_under_funnel` odrzuca każdy inny nawis.
* **Nie skalować w slicerze.** Luz gwintu `thread_clearance` (0,3 mm) i
  luz wkład–osłonka `fit_clearance` (0,5 mm) nie skalują się z błędem FDM
  — `tools/check_print_scale.py moss-pole-planter`.

### Osłonka twist (v2.1.0)

* Grzbiety skręcone o `twist_angle_deg` na `cover_height` mają nawis
  ~13° od pionu — druk bez podpór, dnem na stole. Na grzbietach ścianka
  5,5 mm (slicer wypełni ją infillem lub ścieżkami — bez wpływu na
  szczelność dna).
* Skóra jest loftem B-spline; boole na niej są ~10× wolniejsze niż na
  bryłach obrotowych. Checki pasowania (wkład, woda, dno, kolizje) liczą
  się na prawdziwej osłonce przyciętej 0,05 mm wewnątrz dolin twistu
  (`cover_fit_core`) — wnętrze, gniazdo i dno są te same, twist dodaje
  materiał tylko na zewnątrz; skórę mierzą `cover_twist_ribs`,
  `cover_min_wall`, `cover_outline_diameter` i drukowalność (cała bryła).

### Trzon podziemny i sitko (v3.0.0)

* Trzon drukuje się pionowo, przewężeniem w dół: zwężenie i rozszerzenie to
  stożki 45° (na granicy `max_overhang_angle_deg`), okna rombowe 45°.
* Sitko drukuje się na płasko (otwory pionowe). Otwory Ø3 zatrzymują długie
  włókna sphagnum; drobny mech może przechodzić — trafia do trzonu z
  podłożem, nie do wody (dno kolumny ma szczeliny 1,2 mm).
* Części w ziemi i w stałej wilgoci (wkład, trzon, sitko, osłonka): PETG
  (PLA degraduje w stałej wilgoci — zalecenie z researchu, nie mierzone).
* Od v4.0.0 trzon jest pełny i bez knota: ziemia nie jest nawadniana z
  osłonki; osłonka zbiera odpływ i może wymagać okresowego opróżnienia.
* Okna-liście: czubek + pochylenie = 38,4° od pionu (limit 45°); ostre
  czubki drukują się najlepiej przy wysokości warstwy ≤ 0,2 mm.
* Mech w tyczce zaleca się wymieniać co 12–18 miesięcy (rozkład sphagnum);
  sitko i trzon wyjmuje się po odkręceniu segmentu 1.

## Woda

* Bez rurki przelewowej: osłonka mieści ~760 ml do poziomu spodu lejka przy kolumnie
  (zmierzone, v2.0.0: ~761 ml), zbiornik na tyczce ~352 ml, więc jedno pełne napełnienie
  zbiornika nie przeleje osłonki. Woda powyżej spodu lejka wchodzi szczelinami
  do ziemi (podlewanie od dołu); przelanie osłonki jest możliwe tylko przy
  wielokrotnym dolewaniu bez zużycia — do obserwacji w użyciu.

## Walidacja automatyczna — znane ograniczenia

* Złożenie jest ustawione w pozycji obliczonej (faza helisy z położenia
  osiowego), ~0,7 mm przed oporem fazy przewężenia — sprawdza brak kolizji
  i zazębienie, nie siłę dokręcenia.
* Styk wkładu na gnieździe osłonki to wspólna powierzchnia stożka 45°
  (szczelina 0, objętość przenikania 0) — w druku decyduje o nim błąd FDM;
  luz poniżej gniazda mierzony osobno.
* `thread_fit_clearance` mierzy najmniejszą odległość brył w złączu
  segment/segment; pozostałe złącza mają identyczną geometrię gwintu.
* Szczelność zbiornika (warstwy FDM) i tempo kapania nie są mierzalne w
  modelu — zależą od druku i mchu; średnica otworków jest propozycją do
  potwierdzenia wydrukiem.
* Powierzchnia przewężenia i rdzeń narzędzia gwintu wewnętrznego są
  przesunięte o 0,02 mm za dno rowka (unikanie wspólnych ścian w OCCT —
  `occt-pitfalls`); efektywny luz u dna rowka 0,28 mm zamiast 0,30.

## Plik OpenSCAD (MakerWorld, REQ-025)

* Plik `.scad` jest drugą implementacją geometrii (OpenSCAD), generowaną
  ze specyfikacji; zgodność z Build123d sprawdza walidacja tylko dla
  **domyślnego** wyglądu i (w testach) jednego innego wyglądu segmentu. Inne
  kombinacje z Customizera są pilnowane regułami `assert()`, nie pomiarem
  drukowalności na bryle.
* Lokalna walidacja używa OpenSCAD 2021.01 (CGAL); MakerWorld używa
  nowszej wersji (sprawdzone składniowo tylko pod 2021.01 — plik nie używa
  funkcji spoza tej wersji).
* Siatka OpenSCAD jest przybliżeniem (okręgi $fn 180) — różnice objętości
  do ~0,5 % względem STL z Build123d.

