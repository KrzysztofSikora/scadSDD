# Ograniczenia — Wazon Fala Kwiatu

* **Grafika jako źródło prawdy.** Wymiary z tabeli grafiki są „≈” — model
  trzyma je dokładnie; wartości odczytane z rzutów (brzusiec, szyjka, skręt,
  amplituda, fala krawędzi) są propozycjami do potwierdzenia
  (`decisions.md`).
* **Druk bez podpór (REQ-007).** Nawis ograniczony do 45° od pionu; skręt
  fal i wygięcie S podnoszą nachylenie ścianki przy rozchylonej krawędzi —
  największy nawis jest tuż pod krawędzią. Pas krawędzi jest prawie poziomy,
  ale skierowany w górę (nie jest sufitem).
* **Szczelność.** Jedna zamknięta bryła ze ścianką ≥ 2 mm; szczelność
  wydruku zależy od ustawień slicera (≥ 3 obwody przy dyszy 0,4 mm daje
  pełną ściankę 2,8 mm; Silk PLA jest mniej szczelny niż zwykły PLA —
  ewentualnie zalać wnętrze żywicą/lakierem). Nie jest to sprawdzane
  automatycznie.
* **Walidacja ścianki** — próbkowanie (768 punktów powierzchni
  wewnętrznej), nie dowód dla każdego punktu; nawisy — próbkowanie normalnych
  (`printability.py`).
* **Tryb wazy (spiralizacja)** slicera nie jest zalecany: ścianka 2,8 mm i
  pełne dno wymagają zwykłego druku z obwodami.
