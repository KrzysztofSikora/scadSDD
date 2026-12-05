# Log decyzji projektowych — Rozeta dzielona do rur — parametryczna (MakerWorld)

## 2026-12-05 — v0.1.0 — Nowy model: rozeta dzielona z zatrzaskiem sprężystym

**Wymagania**: REQ-001 – REQ-005 (`requirements.yaml`).

**Problem**: użytkownik chce nowy przedmiot na MakerWorld — parametryczną
rozetę do rur w wersji okrągłej i sześciokątnej, „premium, żeby zatrzaski
działały” (grafika: dwie równe połówki, zatrzask bez śrub, montaż na
istniejącej rurze, trzy profile, wymiary Ø rury / Ø rozety / grubość).

**Rozważone opcje zatrzasku** (design-options, szkic koncepcyjny wysłany
użytkownikowi):
* **A — hak sprężysty w płaszczyźnie druku** (hak + okno, „klik”, trzyma na
  rozciąganie; warstwy wzdłuż belki, okno otwarte od tyłu z sklepieniem 45°);
* B — kołek prostokątny z garbikiem (wcisk, trzyma tarciem, luzuje się po
  kilku montażach);
* C — jaskółczy ogon wsuwany wzdłuż osi rury (sztywny, ale trudny przy rurze
  tuż przy podłodze/ścianie).
**Wybór użytkownika: A.** Dodatkowo: „okrągła/sześciokątna” = **obrys**
rozety (otwór zawsze okrągły); **wszystkie trzy profile**; osobny nowy model
(istniejący `pipe-cover-001` — rozeta na zawór — bez zmian).

**Decyzja**:
* Jedna połówka z hakiem na ściance +X i oknem na ściance −X — druga
  połówka to ta sama bryła obrócona o 180° (jeden STL, drukowany 2×).
* Hak: belka 1,6 × 12 mm, wysokość 3 mm od stołu, ząb 0,8 mm (rampa 1,6 mm,
  prostopadły zaczep), luz boczny 0,2 → zaczep 0,6 mm, ugięcie przy wejściu
  0,6 mm, ε = 1,5·1,6·0,6/10,4² = 1,33 % (limit 2 %). Pierwsza propozycja
  belki 10 mm dawała 2,04 % — wydłużona do 12 mm (zmiana własnej
  propozycji, nie tolerancji).
* Okno: kanał (miejsce na ugięcie do osi) + komora za zaczepem; zaczep
  0,1 mm bliżej szwu niż ząb (szew rozsuwa się najwyżej o 0,1 mm, a ząb
  zawsze wchodzi mimo błędu FDM); otwarte od tyłu, sklepienie 45° (druk bez
  mostków); demontaż przez okno od tyłu.
* Sześciokąt dzielony przez wierzchołki (dłuższa ścianka podziału, szew
  narożnik–narożnik); profil sześciokąta = loft prostokreślny sześciokątów
  (fazy i zaokrąglenie fasetowane), koło = bryła obrotowa.
* Reguły wykonalności (okno między otworem a obrysem, grubość nad oknem,
  odkształcenie haka, fazy) w `derive_dimensions()` i jako `assert()` w
  pliku OpenSCAD z tymi samymi komunikatami.
* Plik OpenSCAD generowany **na żądanie** (`cli openscad`), jak w
  moss-pole-planter v4.1.0; porównanie z Build123d: 6 kombinacji + 2 inne
  rozmiary, objętość ≤ 0,5 %, pole ≤ 1 %, gabaryt ≤ 0,1 mm, rozbieżność
  punktów ≤ 2 % (losowe + strefa haka i okna); 4 niewykonalne ustawienia
  odrzucane przez oba modele. Wynik: objętość ±0,02 %, rozbieżność 0.
* Generyczne narzędzia OpenSCAD wydzielone do `src/cad_project/openscad_tools.py`
  (używane też przez moss-pole-planter — bez zmiany zachowania).

**Zmienione parametry / konsekwencje**: nowy model, 6 STL (połówka na
kombinację). Zmierzone (domyślne): obrys Ø60 / sześciokąt 60 × 69,28,
otwór Ø17, wysokość 10, nawis maks. 45° (sklepienie okna), brak sufitów,
kolizja 0, szew 0, przy rozsunięciu 0,15 mm kolizja zęba 0,18 mm³.

**Wartości do potwierdzenia przez użytkownika**: domyślne Ø rury 16 mm,
Ø rozety 60 mm, grubość 10 mm przy rurze i 3 mm na krawędzi (jak szkic
użytkownika dla pipe-cover-001), płaski pierścień 4 mm, profil domyślny
„ścięta”, obrys domyślny „okrągły”; luz otworu 0,5 mm/stronę; fazy 0,8 /
0,4 mm; wszystkie wymiary zatrzasku powyżej; min. ścianka 1,6 mm, warstwa
nad oknem 1,2 mm, limit odkształcenia 2 %; zakresy suwaków Customizera
(rura 6–110, rozeta 30–200, grubość 4–30, krawędź 1–20, pierścień 1–20 mm).
