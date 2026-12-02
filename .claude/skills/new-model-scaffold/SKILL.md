---
name: new-model-scaffold
description: Creates a new independent model with the repository's standard structure (specs, package, tests) via tools/scaffold_model.py — with no invented engineering values. Use when the user asks for a new object/project in this repository.
---

# new-model-scaffold

## Kroki

1. Ustal z użytkownikiem nazwę (kebab-case), `model_id` i tytuł; wymagania
   startowe od razu do rejestru (`requirements-ledger`).
2. `python tools/scaffold_model.py <name> --model-id <id> --title "<tytuł>"`
   — tworzy `specs/<name>/` (spec.md, parameters.yaml, constraints.md,
   decisions.md, requirements.yaml), `src/cad_project/<pkg>/`
   (parameters, model) i `tests/<pkg>/`. Niczego nie nadpisuje.
3. Dopisz ręcznie (narzędzie celowo nie rusza plików współdzielonych):
   wpis w `tools/_models.py`, cele w `Makefile`, wpis w `.gitignore`
   (`output/<name>/logs/*`), wiersz w tabeli modeli w `.claude/CLAUDE.md`.
4. Wartości liczbowe dopisuj do `parameters.yaml` wyłącznie z wymagań
   użytkownika albo jako propozycje oznaczone w `decisions.md` „do
   potwierdzenia” i zatwierdzone; potem `tools/spec_sync.py <name> --write`.
5. Dalej: `cad-generator` (geometria, wzorzec: `src/cad_project/planter/`),
   `validation.py` + `cli.py` (wzorzec jak wyżej, z komendą `release`),
   `printability-check`, `render-review`.
6. Reużywaj modułów współdzielonych: `measurements.py`, `exports.py`,
   `rendering.py` (`render_scene_png`), `releases.py`, `geom_utils.py`,
   `printability.py` — nie kopiuj ich.

## Zabronione

* Szkielet z „tymczasowymi” liczbami — dopóki spec jest pusta, budowa ma
  kończyć się `SpecificationError` (tak działa wygenerowany kod).
* Modyfikowanie plików innego modelu.

## Kryteria ukończenia

Szkielet istnieje, `tools/_models.py`/Makefile/.gitignore/CLAUDE.md są
uzupełnione, `pytest tests/<pkg>` przechodzi (test zgodności kopii YAML),
`tools/check_requirements.py <name>` działa.
