# Log decyzji projektowych — Mini filtr powietrzny do wazonu — kolumna przyścienna

## 2026-12-06 — v0.1.0 — Nowy model: mini filtr powietrzny, kolumna przyścienna

**Wymagania:** REQ-001..REQ-006 (`requirements.yaml`).

**Research** (źródła w rozmowie):
* filtry gąbkowe/HMF są najbezpieczniejsze dla krewetek;
* wylot airliftu najlepiej przy powierzchni;
* małe rury airliftu podnoszą wodę wydajnie przy dużym zanurzeniu;
* PETG zamiast PLA w wodzie;
* osłony wlotu: gąbka ~0,5 mm (drukowane szczeliny same nie wystarczą).

**Opcje (design-options):**
* A — łukowy filtr matowy HMF (9 % przekroju);
* **B — smukła kolumna przyścienna** (wybór użytkownika);
* C — płyta pod podłożem (zła z korzeniami i aquasoilem).

**Decyzje konstrukcyjne (Claude):**
* Profil 48×22 ze szkicu nie mieści rury Ø15 z gąbką, więc profil
  powiększony do 60×30 (7,1 % przekroju).
* Rura przy czole, a nie przy szkle: okno wylotu przechodzi wprost przez
  czoło, bez kanału z sufitem.
* Wężyk w rurze do dna stopy: maksymalne zanurzenie, brak osobnego kanału
  powietrza.
* Kolumna modułowa: części ≤ 220 mm na stół, a nieznana wysokość wazonu
  przekłada się tylko na liczbę modułów.
* Połączenie: półka + skos 45° (samocentrujące, bez podpór, bez luzu, który
  trzeba by dobierać).
* Głowica drukowana daszkiem do stołu, więc daszek nie jest mostem.

**Wartości do potwierdzenia** (propozycje Claude, wysokości nie zostały
podane):
* wysokości: `vase_height` 300, `water_level` 260, `substrate_depth` 50,
  `top_clearance` 5;
* wężyk: `airline_diameter` 6 (4/6), `airline_clearance` 0,5;
* profil: `back_gap` 1,0, `body_width` 60, `body_depth` 30, `corner_radius`
  4, `wall_thickness` 2,4, `seat_flat` 1,2;
* rura: `riser_bore` 12, `riser_wall` 1,5, `riser_joint_gap` 0,3,
  `min_riser_flow_area` 60;
* stos: `foot_height` 60, `floor_thickness` 2, `module_height` 90,
  `module_count` 2, `head_height` 40, `cap_thickness` 2,4, `top_chamfer` 1;
* szczeliny: `slot_width` 1,2, `slot_pitch` 3,6, `slot_margin` 6,
  `slot_field_half_angle_deg` 68;
* wloty: `intake_count` 3, `intake_width` 4, `intake_height` 12;
* wylot: `outlet_width` 8, `outlet_height` 24;
* limity: `max_footprint_share` 0,08, `min_bed_contact` 150.

`lid_collar_depth` 10 wzięty z vase-lid-001 (szkic użytkownika „1 cm”).
