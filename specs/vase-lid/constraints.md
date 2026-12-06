# Ograniczenia — Pokrywka do szklanego wazonu z plexi

* **Wymiary szkła są zmierzone, nie znormalizowane.** Ø161 odczytano z
  obrysu na papierze w kratkę 5 mm (dopasowanie okręgu na zdjęciu: Ø161–162,
  różnica ~1 mm między kierunkami = owalność lub perspektywa). Żeberka są
  policzone na wnętrze 153 ± 0,8 mm (`vase_radial_tolerance`); szkło spoza
  tego zakresu wymaga zmiany parametrów (nowa wersja spec).
* **Druk wierzchem do stołu** — jedyna orientacja bez podpór (przy druku
  kołnierzem do stołu rant leżący na szkle byłby nawisem 4,5 mm).
* **Nie skalować w slicerze**: luz kołnierza, docisk żeberek i luz plexi są
  zablokowane na skalę (`tools/check_print_scale.py vase-lid`); skala
  zmienia też średnicę dopasowaną do konkretnego szkła.
* **Plexi** jest częścią kupną (4 mm); mocowana klejem/silikonem — model nie
  ma zaczepów (wybór użytkownika). Docięcie ręczne: Ø 137–146 mm.
* **Odkształcenie żeberek** liczone wzorem belki wspornikowej
  (ε = 1,5·t·δ/a²) na wymiarach z konstrukcji — nie symulacja MES.
