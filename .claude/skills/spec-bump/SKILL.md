---
name: spec-bump
description: Changes a model's specification version deterministically with tools/spec_bump.py (semver rules, YAML mirror regeneration, decision-log template) and completes the paperwork. Use whenever specs/<model>/ values or rules change, after the user approved the change.
---

# spec-bump

## Reguły wersjonowania

| Poziom | Kiedy | Przykład |
|---|---|---|
| MAJOR | zmienia się konstrukcja, liczba części, interfejs, mechanizm | doniczka v2→v3 (3 → 2 części) |
| MINOR | coś dochodzi bez psucia istniejących wariantów | nowy wariant, nowy moduł wzoru |
| PATCH | korekta bez zmiany zamierzonej geometrii | literówka w opisie, poprawka tolerancji walidacji za zgodą |

Zmiana w `specs/` wymaga wyraźnego polecenia użytkownika (`CLAUDE.md`).

## Kroki

1. Upewnij się, że `check_requirements.py <model>` nie ma `BLOCKED` i że
   wybór konstrukcji jest zrobiony (`design-options`).
2. `python tools/spec_bump.py <model> <major|minor|patch> --reason "..." --req REQ-xxx [--req ...]`
   — podbija `spec_version` w `parameters.yaml` i w tabeli metadanych
   `spec.md`, regeneruje kopię YAML, dopisuje szablon do `decisions.md`,
   odmawia, jeśli ta wersja już jest w `releases/`.
3. Edytuj wartości w `parameters.yaml` (jedyne źródło liczb), potem
   **zawsze** `python tools/spec_sync.py <model> --write` — nigdy nie
   edytuj kopii YAML w `spec.md` ręcznie.
4. Zaktualizuj prozę `spec.md` (opis, tabele, Geometria, Reguły,
   Oczekiwane wyniki), `constraints.md`, `requirements.yaml`.
5. Wypełnij wszystkie TODO wpisu w `decisions.md` (problem, opcje, wybór
   użytkownika, zmienione parametry, **wartości dobrane przez Claude do
   potwierdzenia**).
6. Dopisz wpis w `CHANGELOG.md` (i podbij wersję pakietu w
   `pyproject.toml`, jeśli zmienia się zachowanie pakietu).
7. `python tools/spec_sync.py <model> --check` → `IN SYNC`.

## Zabronione

* Ręczna zmiana `spec_version` lub kopii YAML.
* Podbicie wersji, żeby obejść niezmienność wydania bez zmiany geometrii.
* Pozostawienie `TODO` w `decisions.md`.

## Kryteria ukończenia

`spec_sync --check` = IN SYNC, brak `TODO` w ostatnim wpisie
`decisions.md`, wpis w `CHANGELOG.md`, testy zgodności specyfikacji
przechodzą.
