# Ograniczenia — Zaślepka rury — dzielona rozeta

* **Materiał/druk**: FDM, połówka leży płaską tylną stroną na stole;
  wszystkie ścianki otworu i zatrzasku pionowe, gniazda z daszkiem 45°.
* **Skala wydruku**: 100%. Luz otworu (0,3 mm) i zatrzasku (0,2 mm) nie
  mogą się skalować (`tools/check_print_scale.py pipe-cover`).
* **Zatrzask**: odkształcenie języczka przy zatrzaśnięciu
  ε ≈ 1,5·t·δ/L² = 1,5·1,6·0,3/10² ≈ 0,7% (δ = zaczep − luz) — mieści się
  w zakresie sprężystym PLA/PETG (~2–3%), ale **nie jest walidowane
  automatycznie** (brak modelu materiałowego). Pierwsze złożenie wymaga
  lekkiego nacisku; zaczep z 60° ścianką oporową da się rozpiąć.
* **Pomiar zaworu**: 24,2 mm między ściankami zmierzone suwmiarką
  (zdjęcia). Drugi pomiar użytkownika (18,85 mm) nie jest użyty — nie
  wiadomo, czego dotyczy.
* **Walidacja**: kontrole na zbudowanych bryłach (`validation.py`):
  obrys, wysokości, otwór (sonda wzdłuż osi X), brak kolizji połówek,
  luz zatrzasku (odległość brył), drukowalność.
