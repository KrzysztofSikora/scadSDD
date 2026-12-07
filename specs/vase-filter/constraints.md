# Ograniczenia — Mini filtr powietrzny do wazonu — na podłoże, gotowy po wydruku

* **Położenie i woda to propozycja.** `substrate_depth` 50 i `water_level`
  260 to szacunek ze zdjęcia. Wpływają tylko na złożenie i regułę
  zanurzenia, geometria części od nich nie zależy. Filtr ma być cały pod
  wodą (≥ 20 mm nad króćcem).
* **Wężyk 4/6 mm** (standard pompek akwariowych). Inny wężyk wymaga
  zmiany `airline_inner_diameter` i parametrów króćca, nie skalowania.
* **Króciec drukowany pionowo** ma grzbiety z warstw. Szczelność daje
  wcisk 0,4 mm/stronę w miękki wężyk silikonowy. Twardy wężyk PVC zakładać
  po ogrzaniu końcówki w ciepłej wodzie. Nie ciągnąć filtra za wężyk.
* **Złamanie króćca** (wydruk v1.9.0, 2026-12-07): trzpień Ø3,8 z kanałem
  Ø2,5 (ścianka 0,65 mm) ułamał się po warstwie tuż nad płaskim kołnierzem
  przy nakładaniu wężyka. Od v1.10.0 (REQ-022): stopa stożkowa zamiast
  kołnierza, trzpień Ø3,9, kanał w króćcu Ø1,5 (ścianka 1,2 mm), króciec
  8 mm. Średnicy trzpienia nie da się bardziej zwiększyć, bo ogranicza ją
  Ø wewn. wężyka 4. Wężyk nakładać prosto, osiowo, nie wyginać na boki;
  przy twardym PVC ogrzać końcówkę. Od v1.11.0 (REQ-023) króciec ma 9 mm: skosy
  wejściowe 10° i nos Ø3,0 ułatwiają naciąganie wężyka, ale ramię siły na
  trzonie rośnie z 6 do 7 mm.
* **Kanał powietrza Ø2,5** drukuje się jako pionowy otwór. Po wydruku
  przedmuchać go i sprawdzić, czy powietrze wychodzi portem przy dnie.
  Nitki PETG można usunąć drutem Ø1,5–2.
* **Barierą dla krewetek jest gąbka**, nie szczeliny (1,2 mm przepuszcza
  młode). Gąbkę docina się wg szablonu (z naddatkiem 1 mm na wcisk),
  drobna (np. 30 PPI), na całą wysokość wnętrza 55,6 mm.
* **Wydajność airliftu nie jest symulowana.** Rura Ø8 przy zanurzeniu
  ~140 mm daje kilka–kilkanaście l/h z małą pompką. Regulować zaworkiem,
  na wężyku zalecany zawór zwrotny.
* **Druk** (Bambu Lab P1S): PETG, bez podpór, korpus pionowo. Przed
  użyciem wypłukać. Nie skalować w slicerze, bo zmienia to luz pokrywki i
  wcisk króćca (`tools/check_print_scale.py vase-filter`).
* **Filtr stoi wolno** na podłożu, przy szkle, bez mocowania. Wężyk
  prowadzony wzdłuż szkła stabilizuje go.
* **Zatrzask pokrywki** (od v1.4.0, REQ-013) jest samozwalniający
  (listwy 45°/45°): trzyma przy nacisku gąbki, a zdejmuje się
  pociągnięciem za listwę uchwytu. Sprężynki uginają się w płaszczyźnie
  pokrywki, wzdłuż warstw, więc nie łamią się na liniach warstw jak
  języczek z v1.1.0. Siła jest tylko szacowana (wzór belki, E ≈ 2 GPa:
  ok. 8 N na sprężynkę przy zdejmowaniu) i zależy od druku. Jeśli
  trzyma za słabo albo za mocno, zmienia się `latch_hook_overlap` lub
  `latch_lip_length` (nowa wersja). Szczeliny sprężynek 1,0 mm muszą
  wyjść otwarte. Od v1.5.0 listwy stoją na ciągłym grzbiecie pleców
  (REQ-015): na linii warstw nad krawędzią ok. 56 mm² zamiast 2 × 4,8 mm²,
  naprężenie szacunkowo ok. 3 MPa zamiast ok. 12.
* **Przyssawki** (REQ-016) są kupne; ich wymiary w `parameters.yaml` to
  typowa przyssawka Ø20 do potwierdzenia. Jeśli łebek lub szyjka są
  inne, zmienia się `suction_*` (nowa wersja). Ucho ma 1,7 mm i jest
  zginane przez przyssawkę w poprzek płytki, ale drukuje się pionowo, więc
  zgina się wzdłuż warstw. Udział w przekroju wazonu (REQ-006) liczy
  profil bez uszu.
* **Belka wylotu z dziurkami** (od v1.7.0, REQ-019) zastąpiła sitko z
  żeber (v1.6.0). Dach belki ma 45°, ścianki dziurek są pionowe, a mostki
  1,0 mm między dziurkami stoją na dachu, więc nie ma mostów w powietrzu.
  Check drukowalności widzi tylko nawisy i poziome sufity, a nie krawędzie
  wiszące w powietrzu (lekcja z kratki V w v1.4.0). Dlatego brak mostów
  sprawdza się konstrukcyjnie: dziurka zaczyna się na wysokości podstawy
  dachu (`roof_z`), nad pustą komorą. Długość belki (20 mm) ogranicza
  wężyk 4/6 na króćcu z jednej strony i pasek pokrywki ≥ `lid_slot_margin`
  z drugiej; dłuższa belka wymaga przesunięcia króćca (nowa wersja).
  Dziurki 1,2 mm to 3 ścieżki dyszy 0,4. Ich rozmiar bąbli zależy też od
  przepływu pompki; wartości są do potwierdzenia wydrukiem.