# OpenSCAD — pipe-rosette-001 v0.1.0 (MakerWorld)

`pipe-rosette.scad` to parametryczne źródło rozety dla MakerWorld (Parametric Model
Maker / „Customize”). Wygenerowany ze specyfikacji komendą
`python -m cad_project.pipe_rosette.cli openscad` i porównany z modelem
Build123d (`openscad-report.json`) — nie edytuj go ręcznie.

## Publikacja na MakerWorld

1. Wgraj STL-e z `../stl/` (jedna połówka na kombinację obrys × profil — drukuj 2×).
2. Dołącz `pipe-rosette.scad` — MakerWorld doda przycisk „Customize”.
3. Domyślnie `part = pair`: obie połówki na stole, tyłem do stołu, bez podpór.

## Parametry w Customizerze

| Parametr | Opis | Domyślnie | Zakres |
|---|---|---|---|
| `outline` | Obrys rozety | round | `round, hex` |
| `profile` | Profil przodu (płaska / ścięta / zaokrąglona) | chamfer | `flat, chamfer, rounded` |
| `pipe_diameter` | Średnica rury (mm) | 16.0 | `[6:0.5:110]` |
| `rosette_diameter` | Średnica rozety (mm; sześciokąt: między ściankami) | 60.0 | `[30:1:200]` |
| `thickness` | Grubość przy rurze (mm) | 10.0 | `[4:0.5:30]` |
| `edge_thickness` | Grubość na krawędzi (mm; profil ścięty i zaokrąglony) | 3.0 | `[1:0.5:20]` |
| `plateau_width` | Płaski pierścień przy rurze (mm) | 4.0 | `[1:0.5:20]` |

Zatrzask (hak sprężysty w płaszczyźnie druku), luzy otworu i zatrzasku oraz
fazy są zablokowane. Niewykonalne ustawienie (np. za cienka rozeta na
zatrzask, za mała średnica względem rury) kończy się czytelnym błędem
`assert()` zamiast modelu. **Nie skaluj w slicerze** — skala zmienia luzy.

Montaż: przyłóż połówki do rury z dwóch stron i dociśnij — haki wskakują
z kliknięciem. Demontaż: zdejmij rozetę z podłogi i odegnij hak przez okno
otwarte od tyłu (płaski śrubokręt).
