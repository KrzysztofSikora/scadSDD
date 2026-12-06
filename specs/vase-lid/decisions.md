# Log decyzji projektowych — Pokrywka do szklanego wazonu z plexi

## 2026-12-05 — v0.1.0 — Nowy model: pokrywka z kołnierzem i plexi od spodu

**Wymagania:** REQ-001..REQ-004 (`requirements.yaml`).

**Pomiar szkła.** Użytkownik obrysował krawędź na papierze w kratkę;
dopasowanie okręgu do linii obrysu (≈56 tys. pikseli, odchylenie 0,6 mm) i
liczenie kratek (5 mm) wzdłuż dwóch osi dało Ø 160,9–162,1 mm. Po odjęciu
grubości ołówka przyjęto Ø161 — potwierdzone przez użytkownika; ścianka 4 mm
od użytkownika.

**Opcje konstrukcji (design-options)** — problem: przy plexi „od góry, na
równo z wierzchem” rant leżący na szkle (4,5 mm) albo dno gniazda (5 mm)
zawsze wypada jako poziomy nawis:

* A — plexi od góry, spód rantu ścięty 45°: bez podpór, ale klinowa
  szczelina do 4,5 mm między szkłem a rantem na zewnątrz.
* B — plexi od góry, druk kołnierzem do stołu: pierścień podpór pod rantem.
* **C — plexi od spodu, druk wierzchem do stołu** (wybór użytkownika): wierzch
  gładki, bez podpór, pokrywka leży płasko; plexi cofnięta o
  `plate_thickness`.

**Mocowanie plexi** — zintegrowane zaczepy policzone: ramię ~5 mm, ugięcie
0,8 mm → ε ≈ 4,8 % (limit 2 %), chwyt tylko 0,6 mm krawędzi przy ręcznym
cięciu ±1 mm; rozważony pierścień zatrzaskowy (druga część). Wybór
użytkownika: **bez mocowania, klej/silikon** — jedna część.

**Żeberka.** Pionowe języczki zamocowane w pierścieniu (szczeliny otwarte na
końcu kołnierza) — drukowalne bez nawisów poza skosem garbu 45°. Wyliczenia
(wartości domyślne): garb do r = 77,0, docisk 0,1–0,9 mm w zakresie szkła
±0,4 mm promieniowo, ramię a = 8,2 mm, ε_max = 1,5·0,8·0,9/8,2² = 1,61 %.

**Wartości do potwierdzenia** (propozycje Claude): `plate_thickness` 2,4,
`collar_clearance` 1,0, `collar_wall` 2,0, `top_edge_chamfer` 0,8,
`collar_tip_chamfer` 0,6, `rib_count` 8, `rib_width` 10, `rib_thickness`
0,8, `rib_slot_width` 0,8, `rib_interference` 0,5, `vase_radial_tolerance`
0,4, `rib_contact_flat` 0,6, `plexi_glue_overlap` 3, `plexi_edge_clearance`
0,5, `max_rib_strain` 0,02. Interpretacja szkicu: „1 cm” = głębokość
wejścia kołnierza w szkło (od krawędzi szkła), „1,5 cm” = szerokość
pierścienia od krawędzi zewnętrznej do otworu.
