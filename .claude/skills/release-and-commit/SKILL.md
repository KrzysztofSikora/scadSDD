---
name: release-and-commit
description: Fixed end-of-change sequence — full checks, requirements check, immutable release, then (only with the user's explicit consent) a commit/push whose message cites the requirements and decisions. Use when a change is finished.
---

# release-and-commit

## Kolejność (zawsze ta sama)

1. `make lint typecheck test` — wszystko zielone (pokaż wynik).
2. `python tools/spec_sync.py <model> --check` → IN SYNC.
3. `python tools/check_requirements.py <model>` → OK (żadnego `BLOCKED`;
   jeśli jest — to nie jest koniec zmiany).
4. Pełny pipeline (`… cli all`) dla każdego wariantu, którego dotyczy
   zmiana → `status: passed`.
5. `render-review` przejrzane; `print-scale-guard`:
   `python tools/check_print_scale.py <model>` → dopuszczalna skala wydruku.
6. **Zapytaj użytkownika o commit** (CLAUDE.md pkt 10). Po zgodzie:
   commit na gałęzi roboczej, wiadomość: co zmieniono + `REQ-…` + wpis
   z `decisions.md` + wynik testów; potem push.
7. Dopiero po commicie: `release` (`make planter-release VARIANT=…`,
   `make rifle-release`, `make release`) — manifest wydania wskaże wtedy
   czysty commit (`"dirty": false`). Jeśli użytkownik nie chce commitu,
   wydanie z `"dirty": true` jest dopuszczalne, ale powiedz to wprost.
   Potem osobny commit samego archiwum `releases/v<wersja>/` (+ push).
   `dirty` liczy tylko źródła — generowany `output/` jest pomijany.
   Każda zmiana geometrii = **nowa wersja i nowe wydanie** obok
   poprzednich (nigdy wydanie przed commitem kodu tej wersji).
8. Podsumowanie dla użytkownika: wersja, ścieżka wydania, wyniki,
   wartości do potwierdzenia, dopuszczalna skala wydruku
   („drukuj w 100%”), znane ograniczenia, otwarte pytania.

## Zabronione

* Commit/push/tag bez wyraźnej zgody użytkownika.
* Wydanie przy `status: failed` albo przy otwartym konflikcie wymagań.
* Nadpisywanie lub ręczna edycja istniejącego wydania.

## Kryteria ukończenia

Punkty 1–5 zielone, wydanie utworzone (albo jawnie pominięte), commit
wykonany za zgodą (albo jawnie odłożony), użytkownik dostał podsumowanie.
