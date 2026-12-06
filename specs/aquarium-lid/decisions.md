# Log decyzji projektowych — Pokrywa akwariowa do wazonu — modułowa, oprawa GU10

## 2026-12-06 — v0.1.0 — Nowy model: baza + klosz GU10 na bagnet

**Wymagania:** REQ-001..REQ-005 (`requirements.yaml`).

**Research** (źródła w rozmowie): pokrywy akwariowe mają klapkę/drzwiczki do
karmienia, wycięcia na kable, wentylację i szybę/plexi pod oświetleniem
(parowanie, kondensacja na oprawie); okrągłe pokrywy z oświetleniem istnieją
głównie jako projekty DIY (MakerWorld: uchwyt LED, klapka, otwory
wentylacyjne); oprawki do terrariów — ceramiczna E27 w obudowie; PLA mięknie
ok. 55–60 °C; pierścienie COB 12 V Ø120 wymagają zewnętrznego sterownika;
oprawka ceramiczna GU10: Ø27,7 × 19,6, otwory 18 mm; żarówka GU10 IEC-size:
maks. Ø50,2 × 57.

**Opcje (design-options)**: A — płaska pokrywa z ringiem LED i klapką;
B — klosz z żarówką GU10/E27; **C — modułowa na bagnet** (wybór
użytkownika); D — pokrywa na zawiasie z magnesami. Szkice:
`opcje-pokrywy-led.png` (wysłane użytkownikowi). Wybory: światło **GU10 LED**,
zastosowanie **akwarium z rybkami/krewetkami**, moduły na start **klosz
GU10**, przepusty **kabel lampy + rurka powietrza/filtra**, oprawka
**jeszcze niekupiona** (wymiary katalogowe do potwierdzenia).

**Konstrukcja.** Obie części drukowane do góry nogami — jedyna orientacja
bez podpór (dach klosza / wierzch bazy na stole). Dlatego wszystkie powierzchnie
skierowane w dół w druku mają 45°: profil występu i rowka bagnetu (45°/płaski/45°),
półka oparcia, końce szczelin, łezka rurki. Klosz opiera się półką na wierzchu
bazy (pozycja pionowa), bagnet tylko blokuje uniesienie (luz c·√2 = 0,42 mm).
Ścianka klosza 3,0 mm (przy 2,4 za rowkiem zostawało 0,9 mm). Otwór rurki w
bazie połączony z otworem świetlnym (r 68,5) — przy r 70 stykałby się
stycznie z kołnierzem; w plexi wycina się półkole.

**Zmierzone (raport v0.1.0)**: żeberka 8/8 w kontakcie dla wnętrza
152,2–153,8 mm, ε 1,61 %; bagnet: obrót 0…30° bez kolizji, uniesienie o
luz + 0,05 mm = kolizja 5,1 mm³; żarówka 20 mm od klosza, 12 mm od plexi;
48 szczelin przelotowych (1050 mm²); obie części: nawis maks. 45°, brak
poziomych sufitów.

**Wartości do potwierdzenia** (propozycje Claude): `base_thickness` 6,
bagnet (3 × 20°, 1,5 mm, płaski 0,5, Z 0,8, obrót 30°, luz 0,3),
`hood_wall` 3,0, `hood_top` 2,4, `skirt_clearance` 0,3, `skirt_drop` 6,
`seat_width` 2,8, `hood_top_chamfer` 1,5, `bulb_gap` 6, `bulb_min_clearance`
10, słupki Ø7 × 6, dławik Ø12,5 na r 40, wentylacja 2 × 24 × (2,5 × 10),
rurka Ø6 + luz 0,5 na r 68,5 / 67,5°; parametry bazy jak `vase-lid-001`;
części kupne: żarówka Ø50,2 × 57, oprawka Ø28 × 20 / 18 mm / Ø2,5.
