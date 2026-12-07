# Poprawki po code review (Lab 4)

Kod przed poprawką: `lab3/project/`. Kod po poprawce: `lab4/project/`.
Poprawki powstały po ocenie walidacyjnej, na wyraźne polecenie autora projektu.

## Co poprawiono

| Błąd | Przed | Po |
|---|---|---|
| Linia stopki na początku treści ukrywała resztę wiadomości | spam → ham (0,28) | spam (0,73) |
| Pusta linia, BOM lub `subject:` zmieniały sposób czytania tematu | 0,92 zamiast 0,65 | 0,65 |
| Pusta wiadomość w CSV przerywała cały przebieg | brak pliku wynikowego | wiersz z opisem w `error`, kod wyjścia 1 |
| URL pochłaniał końcowe `!` | token `!` ginął | token zachowany (test jednostkowy) |

Stopkę odcina się teraz tylko wtedy, gdy przed nią jest treść, a od jej początku zostało najwyżej 15 linii. Limit wybrano na `train.csv` (57 stopek, najdłuższa 11 linii).

## Dowody

- [testy przed poprawką](testy-przed-poprawka.txt): 9 nowych przypadków nie przechodzi.
- [testy po poprawce](testy-po-poprawce.txt): cały zestaw przechodzi.
- [porównanie z Labem 3](porownanie-z-lab3.txt): przygotowane dane, model i wyniki bez zmian.
- [sprawdzenia przed](wynik-przed-poprawka.txt) i [po](wynik-po-poprawce.txt), skrypt: [sprawdzenia.py](sprawdzenia.py).

Powtórne `evaluate` jest tu testem regresji, a nie nową niezależną oceną jakości.
`results/freeze_sha256.txt` opisuje stan z Labu 3, więc dla `preprocess.py`, `predict.py` i `cli.py` w `lab4/project/` suma się teraz różni.

## Czego nie naprawiono

- **Obejście regułą stopki nadal istnieje:** treść, potem linia stopki, potem krótki spam (do 15 linii) daje ham (0,28).
- **Fałszywe alarmy na zwykłych wiadomościach** (4 z 6 ręcznych przykładów): wynika z cech modelu i danych, nie z błędu w kodzie. Strojenie po obejrzeniu walidacji unieważniłoby ocenę.
- `model.joblib` odwołuje się do kodu czyszczenia z projektu, więc jego zmiana wpływa na przewidywania bez ostrzeżenia.
- Możliwe ślady korpusu w cechach (`__num__ __url__`, `subj_re`, `wrote`).
