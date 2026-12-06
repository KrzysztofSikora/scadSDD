# Ograniczenia — Pokrywka do szklanego wazonu z plexi

* **Wymiary szkła są zmierzone, nie znormalizowane.** Ø161 odczytano z
  obrysu na papierze w kratkę 5 mm (dopasowanie okręgu na zdjęciu: Ø161–162,
  różnica ~1 mm między kierunkami = owalność lub perspektywa). Kołnierz jest
  policzony na wnętrze 153 ± 0,8 mm (`vase_radial_tolerance`); szkło spoza
  tego zakresu wymaga zmiany parametrów (nowa wersja spec).
* **Bez zatrzasku (od v1.0.0)**: pokrywka leży na szkle swoim ciężarem,
  gładki kołnierz z luzem 1,0 mm tylko ją centruje; nie trzyma przy
  przechyleniu wazonu.
* **Druk wierzchem do stołu** — jedyna orientacja bez podpór (przy druku
  kołnierzem do stołu rant leżący na szkle byłby nawisem 4,5 mm).
* **Nie skalować w slicerze**: luz kołnierza i luz plexi są
  zablokowane na skalę (`tools/check_print_scale.py vase-lid`); skala
  zmienia też średnicę dopasowaną do konkretnego szkła.
* **Plexi** jest częścią kupną (4 mm); mocowana klejem/silikonem — model nie
  ma zaczepów (wybór użytkownika). Docięcie ręczne: Ø 131–146 mm.
