---
name: design-options
description: For any change to a model's construction (parts, mechanism, interfaces), produces 2–4 quantified design options with concept cross-sections and gets the user's explicit choice BEFORE any spec or code change. Use after requirements-ledger and before spec-bump.
---

# design-options

## Po co

Zmiany konstrukcji mają zwykle kilka rozwiązań z różnymi kompromisami.
Wybór należy do użytkownika — raz zrobiony dobrze (opcje A/B/C dna doniczki
z przekrojami i liczbami), raz źle (v3: samodzielny wybór 19 knotów).

## Kiedy

Zmiana liczby części, mechanizmu, sposobu druku/montażu, interfejsu między
częściami, albo gdy `requirements-ledger` wykazał `open-conflict`.
Nie dla: nowego wariantu w istniejącym systemie, poprawki parametru za
zgodą użytkownika, zmiany czysto dekoracyjnej (moduł wzoru).

## Kroki

1. Wypisz wymagania z rejestru, których dotyczy zmiana (ID).
2. Zaproponuj 2–4 **realnie różne** opcje (nie warianty tej samej idei).
3. Dla każdej policz (skryptem w scratchpadzie, na prawdziwych wymiarach z
   `derive_dimensions()` / `parameters.py`, nie z głowy):
   * liczba drukowanych części,
   * kluczowe objętości/wydajności (np. ziemia, woda),
   * drukowalność (nawisy, orientacja, podpory, powierzchnia na stole),
   * **które wymagania z rejestru spełnia, a które łamie** (ID),
   * ryzyka i wartości, które trzeba by dobrać (do potwierdzenia).
4. Narysuj przekroje koncepcyjne obok siebie (matplotlib, jedna figura,
   ta sama skala, legenda: plastik/ziemia/woda/pusta przestrzeń) i wyślij
   je użytkownikowi. Szkic koncepcyjny ≠ model — zaznacz to.
5. Zarekomenduj jedną opcję z uzasadnieniem, ale zapytaj (AskUserQuestion):
   opcja zalecana pierwsza z dopiskiem „(Recommended)”.
6. Zapisz wybór: w rejestrze (`active`/`superseded`) i — przy `spec-bump` —
   w `decisions.md` (rozważone opcje + wybór użytkownika + liczby).

## Zabronione

* Zmiana `specs/` lub `src/` przed wyborem użytkownika.
* Opcja „najlepsza”, która po cichu łamie aktywne wymaganie — każde
  złamanie wymagania musi być nazwane w opisie opcji.
* Liczby szacowane „na oko”, gdy można je policzyć.

## Kryteria ukończenia

Użytkownik wybrał opcję; wybór jest w `requirements.yaml`, a liczby i
odrzucone opcje będą w `decisions.md` przy najbliższym `spec-bump`.
