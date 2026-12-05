# OpenSCAD — moss-pole-planter-001 v4.1.0 (MakerWorld)

Plik `moss-pole-planter.scad` jest parametrycznym źródłem modelu dla MakerWorld
(Parametric Model Maker / przycisk „Customize”). Jest wygenerowany ze
specyfikacji komendą `python -m cad_project.moss_pole_planter.cli openscad`
i sprawdzony z modelem Build123d (`openscad-report.json`) — nie edytuj go ręcznie.

## Publikacja na MakerWorld

1. Wgraj STL-e z katalogu `../stl/` jak zwykle.
2. Dołącz `moss-pole-planter.scad` — MakerWorld doda przycisk „Customize”.
3. W Customizerze użytkownik wybiera część (`part`) i wygląd; każda część
   wychodzi w orientacji do druku.

## Co można zmienić (tylko wygląd)

| Parametr | Opis | Domyślnie | Zakres suwaka |
|---|---|---|---|
| `window_length` | Długość liścia (mm) | 20 | `[12:0.5:30]` |
| `window_width` | Szerokość liścia (mm) | 7 | `[3:0.5:12]` |
| `window_tilt_deg` | Pochylenie liścia od pionu (°, + = w stronę skrętu) | 20 | `[-35:1:35]` |
| `windows_per_row` | Liści w rzędzie | 7 | `[3:1:12]` |
| `window_row_pitch` | Odstęp rzędów liści (mm) | 13 | `[8:0.5:30]` |
| `twist_rib_count` | Liczba grzbietów twist | 12 | `[3:1:24]` |
| `twist_rib_height` | Wysokość grzbietu twist (mm) | 3 | `[0.5:0.5:10]` |
| `twist_angle_deg` | Skręt grzbietów od dna do krawędzi (°) | 90 | `[-360:5:360]` |

Zakres suwaka to tylko granice interfejsu: o wykonalności decydują reguły
`assert()` w pliku (nawis ≤ 45°, mostek między oknami ≥ 2 × ścianka, osłonka
≤ 220 mm). Wygląd niewykonalny kończy się komunikatem
błędu zamiast modelu.

Gwinty, luzy, ścianki i wymiary są zablokowane, więc części z różnych
wydruków i ustawień zawsze się skręcają. **Nie skaluj modelu w slicerze** —
skala zmienia luzy gwintów i pasowań.

Bez bibliotek, zgodny z OpenSCAD 2021.01 i nowszymi.
