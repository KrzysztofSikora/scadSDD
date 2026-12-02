---
name: requirements-ledger
description: Maintains specs/<model>/requirements.yaml — the numbered list of everything the user required or approved — and stops work on any contradiction. Use FIRST on every change request, before design-options, spec-bump or any code change.
---

# requirements-ledger

## Po co

Wymagania użytkownika padają w rozmowie i giną przy kolejnych zmianach
(przykład z historii doniczki: „jeden knot” z decyzji A zniknął po cichu
przy przejściu na dwie części). Rejestr robi z nich numerowaną, sprawdzalną
listę: każde aktywne wymaganie musi być potwierdzone testem albo kontrolą
walidacji, a sprzeczność **zatrzymuje pracę**.

## Plik

`specs/<model>/requirements.yaml` (dla `bracket`: `specs/requirements.yaml`):

```yaml
model_id: "..."
requirements:
  - id: REQ-001                 # nigdy nie zmieniaj ani nie używaj ponownie
    text: "..."                 # jedno zdanie, słowami użytkownika
    source: "użytkownik, <data> (cytat / kontekst)"
    status: active              # active | superseded | open-conflict
    verified_by:                # tylko dla active, co najmniej jedno
      - "test:tests/<pkg>/<plik>.py::<funkcja>"
      - "check:<id kontroli w validation-report.json>"
    superseded_by: REQ-0xx      # tylko dla superseded
    conflicts_with: [REQ-...]   # tylko dla open-conflict
    question: "..."             # tylko dla open-conflict: gotowe pytanie z opcjami
```

## Kroki (przy każdym nowym poleceniu użytkownika)

1. Uruchom `python tools/check_requirements.py <model>`. Jeśli są `BLOCKED`,
   najpierw rozwiąż je z użytkownikiem (krok 5) — nie zaczynaj nowej pracy.
2. Rozbij polecenie na pojedyncze wymagania (jedno zdanie = jedno
   wymaganie). Cytuj użytkownika; nie dopisuj własnych założeń.
3. Porównaj każde nowe wymaganie z **każdym** `active`:
   * zgodne → nowy wpis `active` (z `verified_by` uzupełnionym po
     implementacji),
   * zastępuje stare za wyraźną zgodą użytkownika → stare `superseded`
     z `superseded_by`,
   * wyklucza się z którymś aktywnym → wpis `open-conflict` z
     `conflicts_with` i `question` (konkretne opcje, liczby, skutki).
4. Sprawdź też wykonalność łączną (np. geometrycznie: „dwie części +
   płaskie dno + jeden knot + bez podpór” — każde z osobna OK, razem
   niewykonalne). Wykluczenie łączne to też `open-conflict`.
5. Jeśli jest `open-conflict`: **STOP**. Zadaj pytanie użytkownikowi
   (AskUserQuestion, opcje z pola `question`). Nie wybieraj sam. Po
   odpowiedzi zaktualizuj statusy (zwycięzca `active`, przegrany
   `superseded`).
6. Po implementacji uzupełnij `verified_by` i uruchom ponownie
   `check_requirements.py` — ma zwrócić `OK` (exit 0).

## Zabronione

* Usuwanie wpisów (tylko `superseded`), zmiana `id`, przepisywanie `text`
  starego wymagania tak, by pasowało do nowej implementacji.
* Rozwiązywanie konfliktu samodzielnie albo „po cichu” (zmiana konstrukcji
  bez wpisu w rejestrze).
* Wpisywanie jako wymagania wartości dobranych przez Claude — to propozycje,
  trafiają do `decisions.md` jako „do potwierdzenia”, nie do rejestru.

## Kryteria ukończenia

`python tools/check_requirements.py <model>` kończy się `OK` (exit 0), a
każde wymaganie z bieżącego polecenia ma swój wpis.
