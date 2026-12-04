# Ograniczenia — Doniczka z tyczką mchową — system skręcany

## Proces (FDM, Bambu Lab P1S)

* Każda część ≤ 220 mm (REQ-004) — zapas ~36 mm do pola roboczego 256 mm.
* Druk bez podpór (REQ-010). Gwint ma flanki 50° od poziomu (40° od
  pionu), więc gwint zewnętrzny (przewężeniem w dół) i wewnętrzny (u góry
  tej samej części) drukują się pionowo bez podpór.
* Pokrywka drukuje się do góry nogami (dysk na stole, gwint do góry).
* Segment stoi na stole przewężeniem (pierścień ~320 mm²) — przy wysokim
  wydruku zalecany brim (to zalecenie slicera, nie wymóg geometrii).
* **Nie skalować w slicerze.** Luz gwintu `thread_clearance` (0,3 mm) nie
  skaluje się z błędem FDM — `tools/check_print_scale.py moss-pole-planter`.

## Walidacja automatyczna — znane ograniczenia

* Złożenie jest ustawione w pozycji obliczonej (faza helisy z położenia
  osiowego), ~0,7 mm przed oporem fazy przewężenia — sprawdza brak kolizji
  i zazębienie, nie siłę dokręcenia.
* `thread_fit_clearance` mierzy najmniejszą odległość brył w złączu
  segment/segment; pozostałe złącza mają identyczną geometrię gwintu.
* Szczelność zbiornika (warstwy FDM) i tempo kapania nie są mierzalne w
  modelu — zależą od druku i mchu; średnica otworków jest propozycją do
  potwierdzenia wydrukiem.
* Powierzchnia przewężenia i rdzeń narzędzia gwintu wewnętrznego są
  przesunięte o 0,02 mm za dno rowka (unikanie wspólnych ścian w OCCT —
  `occt-pitfalls`); efektywny luz u dna rowka 0,28 mm zamiast 0,30.
