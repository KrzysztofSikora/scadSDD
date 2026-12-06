# Ograniczenia — Mini filtr powietrzny do wazonu — kolumna przyścienna

* **Wysokości są propozycją.** `vase_height` 300, `water_level` 260 i
  `substrate_depth` 50 to szacunek ze zdjęcia, do zmierzenia. Po pomiarze
  zmienia się `module_count`, `foot_height` albo `head_height`, profil
  zostaje. Reguły odrzucają zestaw, w którym lustro wody nie trafia w okno
  wylotu albo szczyt wchodzi pod pokrywę.
* **Barierą dla krewetek jest gąbka**, nie szczeliny (1,2 mm przepuszcza
  młode). Gąbka ma wypełniać całe wnętrze, bez szpar przy ściankach:
  docinać na wcisk, drobna (np. 30 PPI). Szczeliny styku rury (0,3 mm) są
  wewnątrz gąbki.
* **Wydajność airliftu nie jest symulowana.** Przekrój rury ≈ Ø10,4 mm i
  zanurzenie ~257 mm dają z zapasem 10–25 l/h przy małej pompce;
  regulować zaworkiem na wężyku.
* **Hałas** zależy od pompki. Bąble pękają w górnej części okna wylotu
  przy lustrze wody, bez spadku. Na wężyku zalecany zawór zwrotny.
* **Druk**: moduły stoją na półce 1,2 mm i rurze (~240 mm²), więc zalecany
  brim. PETG, przed użyciem wypłukać. Nie skalować w slicerze
  (`tools/check_print_scale.py vase-filter`).
* **Kolumna stoi wolno** w podłożu (stopa 60 mm, z czego 50 mm w podłożu),
  bez mocowania do szkła.
