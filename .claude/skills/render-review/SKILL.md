---
name: render-review
description: Produces the standard render set of a model, reviews each image against a fixed checklist and compares it with the previous release (tools/render_compare.py). Use after geometry changes, before showing results to the user and before a release.
---

# render-review

## Standardowy zestaw (każdy model z wieloma częściami)

Generowany przez komendę `render` / `all` CLI modelu, funkcją
`render_scene_png` (`src/cad_project/rendering.py`):

1. każda część osobno, w orientacji druku (część z mechanizmem pod spodem
   — widok od dołu),
2. złożenie,
3. widok rozstrzelony — górna część **w całości** nad dolną,
4. przekrój 3D (połowa),
5. przekrój 2D mechanizmu wycięty z prawdziwych brył (wzorzec:
   `planter/diagrams.py`) — nie rysunek „z ręki”.

## Lista kontrolna (obejrzyj każdy obraz — Read na PNG)

* [ ] nic nie prześwituje (tylne ściany nie malują się na przednich),
* [ ] części się nie przenikają w złożeniu i przekroju,
* [ ] widok rozstrzelony: części rozdzielone w całości,
* [ ] przekrój pokazuje kluczowe elementy (np. kolumny, rurkę, poziom
      wody); opisy się nie nakładają i nie wychodzą poza kadr,
* [ ] liczby na diagramie pochodzą z wyniku (`result.*`), nie są wpisane,
* [ ] kolory części spójne między obrazami.

## Porównanie z poprzednim wydaniem

`python tools/render_compare.py <model> [--variant <id>] --against <wersja>`
→ `…/review/compare-*.png` (lewa: wydanie, prawa: bieżące) + lista
nowych/brakujących podglądów. Opisz użytkownikowi różnice, które widać.

## Zabronione

* Pokazywanie użytkownikowi renderów bez obejrzenia ich samemu.
* „Naprawianie” artefaktu renderera zmianą geometrii.
* Zmiana domyślnego `render_preview_png` (używają go inne modele) zamiast
  dodania opcji.

## Kryteria ukończenia

Wszystkie punkty listy odhaczone (albo wymienione jako znane ograniczenie),
porównanie z poprzednim wydaniem przejrzane, rendery wysłane użytkownikowi.
