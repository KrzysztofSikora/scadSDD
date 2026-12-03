---
name: print-scale-guard
description: Guards against printing a model at a slicer scale that breaks its fits — clearances between printed parts, purchased parts (magnets), standard fasteners — using tools/check_print_scale.py. Use whenever the user mentions scaling, a smaller/test print or a part that "does not fit", and before every release.
---

# print-scale-guard

## Dlaczego

Skalowanie w slicerze zmienia **wszystkie** wymiary proporcjonalnie, a
błąd druku FDM (otwory mniejsze o 0,1–0,2 mm, szew, stopa słonia) się nie
skaluje. Przykład z historii doniczki: wydruk w skali 21,95% zmniejszył
luz wkład/zbiornik z 0,5 mm do 0,11 mm i wkład nie wszedł do osłonki,
a wciśnięty na siłę rozwarstwił górną krawędź. Tak samo nie skaluje się
magnes ani śruba.

## Zasady

* Wymiary zablokowane na skalę deklaruje `SCALE_LOCKED` w
  `tools/check_print_scale.py` (id parametru + rodzaj: `clearance`,
  `purchased`, `fastener`). Wartości i tolerancje są brane **tylko** z
  `specs/<model>/parameters.yaml`. Dopuszczalna skala to taka, przy której
  każdy wymiar mieści się w swojej tolerancji ze specyfikacji.
* Nigdy nie doradzaj skalowania w slicerze modelu z pasowaniami.
  Mniejszy egzemplarz to **nowy wariant/parametry w specyfikacji**
  (`/change-request`), z luzem w milimetrach, który się nie zmienia.
  Doniczka ma warianty w `parameters.yaml`.
* Nowy parametr typu luz/pasowanie (id z `clearance`, `fit`, `play`) albo
  nowa część kupna → dopisz do `SCALE_LOCKED` w tej samej zmianie.
  `make process-check` (`--lint`) wyłapie niezadeklarowany luz.
* Nie zmieniaj tolerancji w specyfikacji, żeby „dopuścić” jakąś skalę.

## Kroki

1. Użytkownik podaje skalę (albo opisuje, że część nie pasuje po
   przeskalowaniu):
   `python tools/check_print_scale.py <model> --scale <skala>`
   (czynnik `0.2195` albo procent `21.95`). Pokaż wynik: faktyczny luz
   przy tej skali i dopuszczalny zakres skali.
2. `FAIL` → wyjaśnij przyczynę liczbami i zaproponuj:
   a) druk w 100%,
   b) kupon pasowania 1:1 (wycinek strefy pasowania w skali 1:1),
   c) mniejszy wariant w specyfikacji, tylko na polecenie użytkownika.
3. Przy każdym wydaniu (`release-and-commit`) uruchom narzędzie bez
   `--scale` dla modelu i podaj użytkownikowi dopuszczalny zakres skali
   („drukuj w 100%; dopuszczalnie X–Y%”).

## Kryteria ukończenia

`check_print_scale.py --lint` = OK; użytkownik dostał dopuszczalny
zakres skali; żadna rekomendacja nie zakłada skalowania poza tym zakresem.
