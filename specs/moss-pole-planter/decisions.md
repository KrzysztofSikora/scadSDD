# Log decyzji projektowych — Doniczka z tyczką mchową — system skręcany

## v0.1.0 — nowy model (2026-12-04)

**Wymagania użytkownika:** REQ-001…REQ-010 (`requirements.yaml`): tyczka +
doniczka, tyczka Ø60, segment 200 mm, P1S z zapasem (≤ 220 mm), kapanie
przez otworki, doniczka Ø200 × 190, gniazdo z gwintem w dnie, otwory +
podstawka, złącze A (gwint na segmencie), druk bez podpór.

**Złącze (design-options):** rozważone A — gwint wprost na segmencie,
B — osobna tuleja łącząca, C — bagnet. Wybór użytkownika: **A** (najmniej
części, jedna geometria gwintu wszędzie).

**Własny wygląd:** rombowe okna w przesuniętych rzędach, stożkowa doniczka,
płaska podstawka z żeberkami — bez kopiowania wyglądu produktu ze zrzutów.

### Propozycje Claude'a — DO POTWIERDZENIA przez użytkownika

| Parametr | Wartość | Uzasadnienie |
|---|---|---|
| `pole_wall` | 2,0 mm | 5 obrysów 0,4; sztywność rury Ø60 |
| `thread_pitch` / `thread_depth` | 5 / 1,6 mm | gruby gwint, odporny na błąd FDM, 3 zwoje na 15 mm |
| `thread_flank_angle_deg` | 50° | nawis 40° od pionu — druk bez podpór (REQ-010) |
| `thread_apex_width` | 0,6 mm | ≥ 1,5 szerokości linii — wierzchołek się drukuje |
| `thread_clearance` | 0,3 mm | typowy luz FDM dla gwintów 0,4 mm dyszą; zablokowany na skalę |
| `thread_engagement` | 15 mm | 3 zwoje |
| okna (`window_*`) | romb 12, 8/rząd, co 11, margines 5 | mostki ≥ 2 × ścianka, boki 45° bez podpór |
| `reservoir_length` | 200 mm | jak segment; ~352 ml (zmierzone) |
| `drip_hole_diameter` / `count` | 1,2 mm / 3 | wolne kapanie; do korekty po teście |
| `vent_hole_diameter` | 1,5 mm | napowietrzenie zbiornika |
| `lid_thickness` | 3 mm | |
| `pot_bottom_diameter` | 170 mm | stożek 4,6° — łatwe wyjęcie bryły ziemi |
| `pot_wall` / `pot_floor` | 2,5 / 3 mm | |
| `drain_hole_*` | 8 × Ø8 na r = 60 + 1 w osi | |
| `socket_wall` | 3 mm | |
| `saucer_*` | Ø215, rant 15, ścianka 2, 3 żeberka × 3 mm | doniczka na żeberkach — odpływ spod dna |
| `segment_count` | 4 | złożenie ~0,95 m; system dowolnie rozszerzalny |

### Decyzje techniczne

* Gwint wewnętrzny = odjęcie narzędzia (gwint zewnętrzny o wierzchołku na
  dnie rowka i stopie na średnicy wierzchołków gwintu wewnętrznego +
  rdzeń), bo `bd_warehouse` gwint wewnętrzny daje nawis 88°. Szerokość
  stopy narzędzia jest przyłożona dokładnie na średnicy wierzchołków
  (`interference` poniżej) — inaczej flanki się przechylają i szczelina
  spada z 0,23 do 0,08 mm (zmierzone).
* Powierzchnia przewężenia i rdzeń narzędzia +0,02 mm za dnem rowka —
  wspólne ściany dawały mikrościanki z nawisem 88° (`occt-pitfalls`).
* Rendery przekroju tną płaszczyzną obróconą o 10° — szwy brył obrotowych
  leżą na XZ i cięcie dokładnie tam zawodzi w OCCT.
