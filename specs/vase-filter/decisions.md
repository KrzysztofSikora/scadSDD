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

## 2026-12-06 — v1.0.0 — Mały filtr na podłożu, gotowy po wydruku: jeden korpus z kanałem powietrza i króćcem, pokrywka z kratką, szablon gąbki

**Wymagania**: REQ-007, REQ-008, REQ-009 (`requirements.yaml`)

**Problem**: v0.1.0 (kolumna z modułami, wężyk wsuwany w rurę) wymagała
składania, a powietrze uciekałoby na stykach modułów. Użytkownik: „ten
filtr chcę taki, żeby był gotowy po wydruku, podłączam wężyk z tlenem i
wkładam gąbkę”, „ma być mały”, „ma być położony na podłożu”.

**Rozważone opcje** (design-options):
* **A — korpus + głowica, minimum styków** (wybór użytkownika);
* B — kolumna modułowa z wężykiem w rurze (v0.1.0), odrzucona przez styki
  w torze powietrza.

Odpowiedzi użytkownika:
* drukarka Bambu Lab P1S, filtr mały;
* szablon gąbki: tak;
* stoi na podłożu;
* rozmiar 6 × 3 cm, wys. 7 cm;
* wylot wzdłuż szkła.

**Decyzja**:
* Korpus jest jednym wydrukiem z kanałem powietrza w mostku rury i
  króćcem na szczycie komina. Tor powietrza ma zero styków, a jedynym
  połączeniem jest wężyk na króćcu.
* Głowicę z opcji A sprowadzono do płaskiej pokrywki z kratką, bo przy
  7 cm wysokości osobna głowica nie ma sensu, a komin z wylotem jest
  częścią korpusu.
* Rura zamknięta stożkiem 45° (bez sufitu). Wylot w kominie nad
  pokrywką, kierunek +Y.
* Szczeliny z ostrymi końcami 45°, grzbiety króćca ze skosem 45°, więc
  wszystko drukuje się bez podpór.
* Szablon gąbki jako trzecia część.

**Zmienione parametry / konsekwencje**:
* Usunięte: `vase_height`, `lid_collar_depth`, `top_clearance`,
  `airline_diameter`, `airline_clearance`, `seat_flat`,
  `riser_joint_gap`, `foot_height`, `module_height`, `module_count`,
  `head_height`, `cap_thickness`, `top_chamfer`.
* Nowe:
  * rozmiar: `total_height`, `chimney_height`, `top_thickness`;
  * kanał powietrza: `air_channel_*`, `air_port_*`;
  * króciec: `airline_inner_diameter`, `barb_*`;
  * pokrywka: `lid_*`, `grip_*`;
  * otwory: `outlet_direction_deg`;
  * szablon: `template_thickness`, `sponge_oversize`;
  * zanurzenie: `min_water_cover`.
* Rura Ø12 → Ø8 (50,3 mm², bez wężyka w środku), ścianka 2,4 → 2,0.
* REQ-005 (kolumna modułowa) zastąpione przez REQ-008.

**Wartości do potwierdzenia przez użytkownika** (propozycje Claude):
* położenie: `substrate_depth` 50, `water_level` 260, `min_water_cover` 20;
* wężyk 4/6: `airline_inner_diameter` 4, `barb_ridge_diameter` 4,8,
  `barb_shaft_diameter` 3,8, `barb_length` 9, `barb_ridges` 2;
* korpus: `back_gap` 1,0, `corner_radius` 4, `wall_thickness` 2,0,
  `floor_thickness` 2,0, `chimney_height` 10, `top_thickness` 1,2;
* airlift: `riser_bore` 8, `riser_wall` 1,5, `min_riser_flow_area` 40,
  `air_channel_diameter` 2,5, `air_channel_wall` 1,2, port 2,0 × 3,0;
* pokrywka: `lid_thickness` 2,4, `lid_seat` 1,0, `lid_clearance` 0,3,
  szczeliny 1,2 / 3,6 / margines 2,5, uchwyt 10 × 3;
* otwory:
  * szczeliny 1,2 / 3,6 / margines 5 / ±68°;
  * wloty 3 × (3 × 8);
  * wylot 5 × 7;
* szablon: `template_thickness` 1,6, `sponge_oversize` 1,0.
