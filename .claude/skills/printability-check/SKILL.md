---
name: printability-check
description: Verifies FDM printability of every part on the built solids, in the declared print orientation — overhangs, horizontal ceilings, bed fit, bed contact — using src/cad_project/printability.py. Use after any geometry change and before a release.
---

# printability-check

## Zasady

* Każdy model deklaruje **orientację druku** każdej części funkcją
  (np. `print_oriented(name, part)` w `planter/model.py`): część leży na
  Z=0 dokładnie tak, jak będzie drukowana. Eksport STL używa tej
  orientacji.
* Granica nawisu pochodzi ze specyfikacji (`max_overhang_angle_deg`),
  nigdy z kodu.
* Wszystko mierzymy na **zbudowanej bryle**, nie z założeń konstrukcyjnych
  — w historii doniczki źle scalona bryła po cichu zamknęła otwory kolumn
  poziomym sufitem, a wyliczenia mówiły, że wszystko jest dobrze.

## Kroki

1. Dla każdej części w orientacji druku:
   ```python
   from cad_project.printability import analyse
   rep = analyse(print_oriented(name, part))
   rep.problems(max_overhang_deg=..., bed_size_mm=..., min_bed_contact_mm2=...)
   ```
2. Oczekiwane: `max_overhang_deg ≤ limit + 0.5`, **brak**
   `horizontal_ceilings`, `footprint ≤ stół`. Mała powierzchnia styku =
   nie błąd, ale wpis w `constraints.md` („zalecany brim”).
3. Kontrola musi też być w walidacji modelu (`<part>_printable_without_supports`)
   i w teście z sanity-checkiem samego skanu (np. kształt T → 90°), oraz —
   gdy orientacja ma znaczenie — test, że w złej orientacji skan *nie*
   przechodzi.
4. Jeśli skan wskazuje problem: popraw geometrię (45° stożek/fazowanie
   zamiast poziomej półki, romb zamiast prostokąta w ściance pionowej,
   oparcie elementu na istniejącym materiale), nie granicę w specyfikacji.

## Znane ograniczenia (wpisz do constraints.md modelu)

Skan próbkuje normalne na siatce 7×7 parametrów ściany (próbki mogą leżeć
poza przyciętym obszarem ściany), nie ocenia mostków w otworach w
ściankach pionowych ani wytrzymałości.

## Kryteria ukończenia

Wszystkie części: brak problemów z `rep.problems(...)` poza świadomie
udokumentowanymi w `constraints.md`; kontrole w raporcie walidacji = passed.
