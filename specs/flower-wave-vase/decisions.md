# Log decyzji projektowych — Wazon Fala Kwiatu

## 2026-12-10 — v0.1.0 — Nowy model z grafiki „Wazon 9 – Fala Kwiatu”

**Wymagania:** REQ-001..REQ-007 (`requirements.yaml`); źródło: grafika
użytkownika („traktuj to jako source of true”).

**Z grafiki (tabela „Wymiary”):** wysokość 220, Ø maks. (góra) 160,
Ø podstawy 110, 8 fal, ścianka 2,4–3,2 (przyjęto środek: **2,8 — do
potwierdzenia**), Bambu Lab P1S (pole 256 mm), zakresy parametrów
z „Parametry projektowe”.

**Odczytane z rzutów — do potwierdzenia:**

* sylwetka z widoku z przodu (szerokość różowych pikseli w każdym wierszu,
  skala: wysokość = 220 mm): brzusiec **Ø154 na z = 80**, szyjka **Ø106 na
  z = 155**, rozchylenie do Ø160 na krawędzi;
* `wave_amplitude` **12 mm** szczyt–dolina (rzut z góry: płatki ≈ 11–12 mm
  głębokości; w zakresie grafiki 10–40);
* `rim_wave_depth` **12 mm** (widok z przodu: szczyty krawędzi ≈ 10–15 mm nad
  dolinami; profil „≈30 mm” na grafice obejmuje też wywinięcie krawędzi);
* `wave_crest_shape` **0,2**: rzut z góry (promień obrysu co 2°) pokazuje
  szerokie, zaokrąglone szczyty i węższe doliny, głębokość 8–15 mm (średnio
  ≈ 11) — czysta sinusoida dawała w rzucie z góry ostre „gwiazdki”;
* `wave_twist_deg` **60°** i `wave_s_bend_deg` **6°**: na rzutach fale
  biegną wyraźnie po skosie (moduł fali ≈ 60 mm = jedna fala obwodu).
  Próby: 45°/15° → nawis 47,3° pod krawędzią (> 45°, podpory); 45°/8° →
  43,4° (render: skręt słabszy niż na grafice); 60°/6° → **43,7°**. Wygięcie
  S podnosi nawis najbardziej (pochodna fazy jest największa przy krawędzi);
* `floor_thickness` 3,0, `max_overhang_angle_deg` 45, `rows_per_mm` 0,25,
  `points_per_wave` 16.

**Konstrukcja:** jedna część, jednolita ścianka — dwie powierzchnie B-spline
interpolujące dokładnie powierzchnię analityczną (okresowe po obwodzie, bez
szwu), zszyte z płaską podstawą, płaskim dnem i pasem krawędzi. Grubość po
normalnej: przesunięcie poziome `t/|N_h|`.
