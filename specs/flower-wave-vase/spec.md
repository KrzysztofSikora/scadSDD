# Specyfikacja modelu CAD: Wazon Fala Kwiatu

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | Wazon Fala Kwiatu |
| Identyfikator modelu  | `flower-wave-vase-001` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

**Wazon „Fala Kwiatu”** (REQ-001) wg grafiki użytkownika „Wazon 9 – Fala
Kwiatu”, która jest **źródłem prawdy**: organiczny wazon z miękką, falującą
formą. Na obwodzie biegnie **8 fal (płatków)**, skręconych spiralnie w
łagodny kształt S od podstawy do krawędzi (REQ-004); krawędź faluje w pionie,
ze szczytami nad szczytami fal. Sylwetka: płaska podstawa Ø110, brzusiec,
przewężenie (szyjka) i rozchylona krawędź Ø160 (REQ-002). Ścianka ma stałą
grubość (przekrój A–A, REQ-003), dno jest pełne i płaskie — wazon trzyma
wodę (REQ-006). Jedna część, druk podstawą do stołu bez podpór na Bambu Lab
P1S z SUNLU Silk PLA+ Tri-Color, warstwa 0,16–0,20 mm (REQ-007). Model jest
parametryczny w zakresach z grafiki (REQ-005).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py flower-wave-vase --write`):

```yaml
project:
  name: "Wazon Fala Kwiatu"
  model_id: "flower-wave-vase-001"
  spec_version: "0.1.0"
  units: "mm"

parameters:
  # --- from the user's graphic "Wazon 9 – Fala Kwiatu" (REQ-001..REQ-007) -------
  - {id: height, name: "Wysokość", value: 220.0, unit: mm, tolerance: 0.2,
     description: "Wysokość całkowita do szczytów falującej krawędzi (grafika ≈220 mm; zakres 150–300)."}
  - {id: top_diameter, name: "Średnica maks. (góra)", value: 160.0, unit: mm, tolerance: 0.5,
     description: "Średnica po szczytach fal na krawędzi — największa średnica wazonu (grafika ≈160 mm; zakres 120–200)."}
  - {id: base_diameter, name: "Średnica podstawy", value: 110.0, unit: mm, tolerance: 0.5,
     description: "Średnica płaskiej podstawy po szczytach fal (rzut od spodu ≈110 mm; zakres 80–140)."}
  - {id: wave_count, name: "Liczba fal (płatków)", value: 8, unit: "-", tolerance: 0,
     description: "Liczba fal na obwodzie (grafika: 8, parametrycznie 6–12)."}
  - {id: wall_thickness, name: "Grubość ścianki", value: 2.8, unit: mm, tolerance: 0.15,
     description: "Stała grubość ścianki mierzona po normalnej (przekrój A–A; grafika 2,4–3,2, zakres 2,0–4,0); wartość 2,8 do potwierdzenia."}
  - {id: max_part_size, name: "Pole robocze drukarki", value: 256.0, unit: mm, tolerance: 0.0,
     description: "Bambu Lab P1S: 256 × 256 × 256 mm."}
  # --- proposed (do potwierdzenia) — read from the graphic's views -------------
  - {id: belly_diameter, name: "Średnica brzuśca", value: 154.0, unit: mm, tolerance: 0.5,
     description: "Największa średnica dolnej części (po szczytach fal), zmierzona z widoku z przodu."}
  - {id: belly_height, name: "Wysokość brzuśca", value: 80.0, unit: mm, tolerance: 0.0,
     description: "Wysokość najszerszego miejsca brzuśca nad stołem (widok z przodu)."}
  - {id: neck_diameter, name: "Średnica szyjki", value: 106.0, unit: mm, tolerance: 0.5,
     description: "Najmniejsza średnica przewężenia (po szczytach fal), widok z przodu."}
  - {id: neck_height, name: "Wysokość szyjki", value: 155.0, unit: mm, tolerance: 0.0,
     description: "Wysokość przewężenia nad stołem (widok z przodu)."}
  - {id: wave_amplitude, name: "Amplituda fali", value: 12.0, unit: mm, tolerance: 0.0,
     description: "Głębokość fali promieniowo, szczyt–dolina (rzut z góry; suwak grafiki 10–40)."}
  - {id: wave_crest_shape, name: "Kształt fali (zaokrąglenie szczytu)", value: 0.2, unit: "-", tolerance: 0.0,
     description: "k w f(x) = (cos x − k·cos 2x − (1 − k))/2: 0 = sinusoida, bliżej 0,25 = okrągłe płatki i wąskie doliny (rzut z góry)."}
  - {id: wave_twist_deg, name: "Skręt fal", value: 60.0, unit: deg, tolerance: 0.0,
     description: "Obrót fal od podstawy do krawędzi (fale biegną spiralnie)."}
  - {id: wave_s_bend_deg, name: "Wygięcie S fal", value: 6.0, unit: deg, tolerance: 0.0,
     description: "Amplituda dodatkowego wygięcia fal w kształt S (sinus na wysokości, zero u dołu i u góry)."}
  - {id: rim_wave_depth, name: "Głębokość fali krawędzi", value: 12.0, unit: mm, tolerance: 0.2,
     description: "Pionowa głębokość falowania krawędzi, szczyt–dolina; szczyty nad szczytami fal (profil fali ≈30 mm z wywinięciem)."}
  - {id: floor_thickness, name: "Grubość dna", value: 3.0, unit: mm, tolerance: 0.1,
     description: "Pełne, płaskie dno (wazon trzyma wodę)."}
  - {id: max_overhang_angle_deg, name: "Maks. nawis", value: 45.0, unit: deg, tolerance: 0.0,
     description: "Największy dopuszczalny nawis od pionu przy druku bez podpór (podstawą do stołu)."}
  - {id: rows_per_mm, name: "Gęstość przekrojów", value: 0.25, unit: 1/mm, tolerance: 0.0,
     description: "Liczba przekrojów powierzchni na mm wysokości (dokładność aproksymacji B-spline)."}
  - {id: points_per_wave, name: "Punkty na falę", value: 16, unit: "-", tolerance: 0,
     description: "Liczba punktów przekroju na jedną falę obwodu."}
```

## Geometria

Współrzędne walcowe, orientacja druku (podstawa na Z = 0):

* sylwetka `D(z)` — średnica po szczytach fal; krzywa PCHIP (bez
  przeregulowań) przez punkty `(0, base_diameter)`, `(belly_height,
  belly_diameter)`, `(neck_height, neck_diameter)`, `(height, top_diameter)`;
* ścianka zewnętrzna `r(θ, z) = D(z)/2 + A · f(n · (θ − φ(z)))`,
  fala `f(x) = (cos x − k·cos 2x − (1 − k))/2` (0 na szczycie, −1 w dolinie),
  `A = wave_amplitude` (szczyt–dolina), `n = wave_count`,
  `k = wave_crest_shape` (okrągłe płatki, wąskie doliny — rzut z góry);
* faza fal `φ(z) = wave_twist · z/H + wave_s_bend · sin(2π z/H)`;
* krawędź `z_top(θ) = H − rim_wave_depth · (1 − cos(n · (θ − φ(H))))/2`;
* ścianka wewnętrzna: każdy punkt zewnętrzny przesunięty poziomo o
  `t / |N_h|` (N — normalna jednostkowa), czyli ścianka `wall_thickness` po
  normalnej; dno wnęki płaskie na `floor_thickness`;
* bryła: dwie powierzchnie B-spline interpolujące siatkę punktów analitycznych
  (`rows_per_mm`, `points_per_wave`; okresowe po obwodzie), płaska podstawa,
  płaskie dno wnęki i pas prostokreślny krawędzi, zszyte w jedną bryłę.

## Reguły

`derive_dimensions()` odrzuca (`SpecificationError`), nigdy nie poprawia:

* wartości spoza zakresów grafiki (liczba fal 6–12, wysokość 150–300,
  Ø góry 120–200, Ø podstawy 80–140, ścianka 2,0–4,0, amplituda 10–40);
* sylwetkę inną niż na grafice: wymagane `0 < belly_height < neck_height <
  height` oraz podstawa < brzusiec > szyjka < góra, góra największa;
* falę krawędzi sięgającą poniżej szyjki, dno nie poniżej brzuśca;
* `wave_crest_shape` poza [0; 0,25) (szczyt rozdzieliłby się na dwa);
* fale zbyt głębokie (wnętrze doliny ≤ ścianka) albo zbyt ostre (promień
  krzywizny szczytu < 1,5 × ścianka — ścianka wewnętrzna by się złożyła);
* wazon większy niż pole robocze drukarki;
* nawis powierzchni analitycznej > `max_overhang_angle_deg` (siatka 64
  punkty na falę × 4 wiersze na mm, ścianka zewnętrzna i wewnętrzna).

## Oczekiwane wyniki

Raport `output/flower-wave-vase/reports/validation-report.json` — wszystkie
wartości mierzone na bryle: `single_solid`, `height`, `top_diameter`,
`base_diameter`, `profile_matches_graphic` (brzusiec, szyjka),
`wave_count` (przekroje), `waves_twist` (faza szczytów ±1°), `rim_wave`
(głębokość i liczba szczytów krawędzi), `wall_thickness` (768 sond),
`closed_floor` (sonda wzdłuż osi), `flat_base`, `fits_printer`,
`max_overhang`. Informacyjnie: pojemność do najniższego punktu krawędzi,
masa PLA. Podglądy jak na grafice: przód, bok, tył, izometria, góra, spód,
przekrój A–A.

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py flower-wave-vase` = OK.
* Pipeline `all` kończy się `status: passed`.
