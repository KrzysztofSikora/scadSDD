# Ograniczenia — Pokrywa akwariowa do wazonu — modułowa, oprawa GU10

* **Ciepło**: tylko żarówka LED GU10 (≤ ok. 7 W). Żarówek halogenowych i
  grzewczych nie wolno używać — PLA mięknie ok. 55–60 °C; drukować z PETG
  lub ASA. Oprawka ceramiczna (kupna). Walidacja sprawdza tylko geometryczny
  odstęp obrysu żarówki od tworzyw (≥ `bulb_min_clearance`), nie temperaturę.
* **Elektryka 230 V**: oprawka GU10 to napięcie sieciowe — podłączenie przez
  osobę uprawnioną, kabel przez dławik (odciążenie), przewody nie mogą
  dotykać wody; plexi pod kloszem oddziela wilgoć, ale klosz nie jest
  obudową szczelną (ma wentylację). Model nie zastępuje oceny bezpieczeństwa
  elektrycznego.
* **Wymiary części kupnych do potwierdzenia po zakupie**: oprawka (Ø28 × 20,
  otwory 18 mm, wkręt M3), żarówka (obrys maks. IEC Ø50,2 × 57), dławik M12
  (otwór Ø12,5), wężyk Ø6. Bez potwierdzenia nie robić wydania.
* **Szkło**: jak `vase-lid-001` — Ø161 z obrysu, wnętrze 153 ± 0,8 mm.
* **Nie skalować w slicerze** (`tools/check_print_scale.py aquarium-lid`):
  luzy bagnetu, fartucha, kołnierza, plexi i otwory pod części kupne.
* **Bagnet**: blokada geometryczna (luz osiowy 0,42 mm), bez zatrzasku
  „klik” — trzyma na tarciu i ciężarze klosza. Sprawdzone przesuwaniem brył
  (obrót co 5°, uniesienie), nie symulacją sił.
