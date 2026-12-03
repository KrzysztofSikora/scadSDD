---
name: occt-pitfalls
description: Checklist and safe helpers (src/cad_project/geom_utils.py) for Build123d/OCCT boolean pitfalls that silently produce wrong geometry. Use whenever writing or debugging Build123d geometry code.
---

# occt-pitfalls

Każdy punkt to błąd, który w tym repozytorium **po cichu** dał złą
geometrię (bez wyjątku). Regresje: `tests/test_geom_utils.py`.

| Objaw | Przyczyna | Zrób tak |
|---|---|---|
| Brakująca objętość po scaleniu wielu stykających się brył (−6% dla 19 stożków), w efekcie zaślepione otwory | `a.fuse(b, c, d, ...)` jednym wywołaniem | `geom_utils.safe_fuse([...])` (scalanie po kolei) |
| `volume == 0`, przecięcie zwraca pustkę | `Part(solid.wrapped)` | `geom_utils.as_part(solid)` |
| `Null TopoDS_Shape` / niepoprawna bryła przy łączeniu | dwie pokrywające się powierzchnie zbudowane inaczej (walec obrotowy vs skręcony, dwa przeciwnie skręcone rdzenie) | nakładaj objętości z marginesem (np. 0.3 mm pod powierzchnię), nie styk powierzchni; drugi zestaw bez wspólnego rdzenia |
| Mikronawis/„sliver” przy pasie wzoru | splajn przekracza promień o ~1e-3 mm | relief kończ 0.02 mm poniżej obrysu |
| Pusty przekrój płaszczyzną | lokalna oś Y płaszczyzny skierowana w dół (`z_dir` odwrotnie) | sprawdź `z_dir × x_dir = +Z`; wielokąt zamiast `Rectangle(align=None)` (ten się centruje) |
| `extrude_linear_with_rotation` dzieli przez zero | skręt 0° | dla skrętu 0 użyj zwykłego `Solid.extrude` |
| Długie wewnętrzne cięcie gwintu daje 0 brył | limit OCCT dla długich cięć helikalnych | dziel cięcie na odcinki (patrz rifle_mount) |
| Wynik `a & b` to `None` | brak części wspólnej | sprawdzaj `None` przed `.volume` |
| `volume` bryły z dużą, przyciętą powierzchnią B-spline (loft) jest ~1–3% niedokładne — wygląda jak „zgubiony materiał” po boolu, choć geometria jest dobra | domyślne całkowanie objętości OCCT (`BRepGProp`) na przyciętych ścianach B-spline; wersja z zadaną precyzją jest bardzo wolna | weryfikuj bool klasyfikacją punktów (`geom_utils.union_point_mismatches`, używane przez `checked_fuse`), nie samą objętością; objętości takich brył traktuj jako przybliżone (±~1%) |
| Eksport STL / siatkowanie trwa > 10 min (800 tys. trójkątów na jednej ścianie) | **obrotowa** powierzchnia ze splajnu (revolve splajnu) — OCCT siatkuje ją bardzo gęsto | zamiast revolve splajnu: loft przez okręgi (zwykła B-spline); dla dużych skór `export_stl_file(..., absolute=True)` (patrz niżej) |
| Operacja z dużym loftem (B-spline) trwa minuty i/lub daje **złą objętość** (+4000 mm³ bez błędu) — np. wytłoczony napis na dnie misy | wiele małych ścian (litery, wielościenny profil) przecinanych z jedną ogromną ścianą B-spline; tryb `glue` też zawodzi | dziel skórę na lofty ze **wspólnym przekrojem** i operuj tylko na małym; profile wewnętrzne jako jeden splajn, nie wielokąt; zawsze porównuj objętość z niezależnym wyliczeniem |
| STL dużej skóry jest „spikselowany” (fasety w slicerze) mimo `tolerance=0.01` | `build123d.export_stl` woła `BRepMesh_IncrementalMesh(..., relative=True)` — tolerancja jest **względna** do krawędzi (1% obwodu misy = kilka mm) | `exports.export_stl_file(..., tolerance_mm=0.05, angular_tolerance_rad=0.15, absolute=True)` — bezwzględna cięciwa, binarny STL; sprawdzaj odchyłkę siatki od powierzchni |
| `skóra − wnęka` (lub `skóra & cokolwiek`) przy gęstym lofcie: minuty, 4–8 GB RAM, OOM | każdy boolean z ogromną ścianą B-spline liczy przecięcia powierzchni nawet tam, gdzie ich nie ma | **zszyj bryłę z powierzchni** (`Shell(faces)` → `Solid`), gdy ściany i tak dzielą krawędzie; kontrole wnętrza licz na prostszej bryle (wnęce) z analitycznym dowodem, że skóra leży poza badanym obszarem |
| `A − B` dwóch prawie identycznych brył (np. ten sam model z inną etykietą) zwraca **całą** bryłę A zamiast różnicy | cięcie przy niemal pokrywających się powierzchniach nie znajduje przecięć i po cichu zwraca operand | porównuj warstwami: `A & box` vs `B & box` (objętość, pole); nigdy diff dwóch prawie równych brył (`tests/planter/test_forms.py::test_existing_variants_are_unchanged`) |

## Kroki przy pisaniu geometrii

1. Bryły obrotowe: `geom_utils.revolve_profile([(r, z), ...])`.
2. Scalanie list: `safe_fuse`; wycinanie wielu narzędzi: `part.cut(*tools)`
   (cięcie wieloma narzędziami jest bezpieczne — problem dotyczy fuse).
3. Po każdej części: `geom_utils.check_single_valid_solid(part, name)` —
   1 bryła, `is_valid`, `volume > 0`.
4. Weryfikuj cechy sondami na bryle (mały walec/box w miejscu otworu /
   ścianki), nie tylko metadanymi — sonda wykryje zaślepiony otwór.
5. Nowa pułapka = nowy wiersz tutaj + test regresyjny + (jeśli się da)
   helper w `geom_utils.py`.

## Kryteria ukończenia

Kod geometrii nie używa wielo-argumentowego `fuse` ani `Part(x.wrapped)`;
każda część przechodzi `check_single_valid_solid`; kluczowe otwory/ścianki
mają testy-sondy.
