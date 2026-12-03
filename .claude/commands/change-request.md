---
description: Ordered, deterministic process for any change request to a model — requirements ledger, design options, spec bump, implementation, validation, renders, release.
---

Przeprowadź zmianę **dokładnie w tej kolejności**. Nie przeskakuj kroków;
krok zakończony `BLOCKED`/`STOP` kończy turę pytaniem do użytkownika.

1. **Model**: ustal, którego modelu dotyczy prośba; czytaj tylko jego `specs/`.
2. **Rejestr wymagań** — skill `requirements-ledger`:
   `python tools/check_requirements.py <model>`; dopisz nowe wymagania;
   konflikt → `open-conflict` + pytanie → **STOP**.
3. **Opcje konstrukcji** (jeśli zmienia się konstrukcja/mechanizm/liczba
   części) — skill `design-options`: 2–4 policzone opcje z przekrojami →
   wybór użytkownika → **STOP do czasu wyboru**.
4. **Specyfikacja** — skill `spec-reader` (status READY/BLOCKED), potem
   `spec-bump` (`tools/spec_bump.py`, `tools/spec_sync.py`).
5. **Implementacja** — skill `cad-generator` + `occt-pitfalls`
   (`geom_utils.py`); testy do każdego nowego wymagania (`verified_by`).
6. **Drukowalność** — skill `printability-check`, potem `print-scale-guard`
   (`tools/check_print_scale.py`: nowe luzy/części kupne zadeklarowane,
   dopuszczalny zakres skali wydruku).
7. **Walidacja** — skill `cad-validator`; raport `status: passed`.
8. **Rendery** — skill `render-review` (+ porównanie z poprzednim wydaniem).
9. **Przegląd** — skill `cad-reviewer` (niezależny).
10. **Zakończenie** — skill `release-and-commit` (commit tylko za zgodą).

Na końcu podaj: co się zmieniło, które `REQ-…` są spełnione, wartości
dobrane przez Claude do potwierdzenia, dopuszczalną skalę wydruku, znane ograniczenia, otwarte pytania.
