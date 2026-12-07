# Prototyp klasyfikatora spamu

Lokalny klasyfikator `spam` / `ham` dla pojedynczej wiadomości (temat i treść): TF-IDF (unigramy i bigramy) i regresja logistyczna. Nie łączy się ze skrzynką, nie otwiera linków i niczego nie usuwa.

## Wymagania

- Python 3.13 (na tej wersji uruchomiono projekt)
- zależności z `requirements.txt`

## Instalacja

Wszystkie polecenia uruchamia się w katalogu `project/`.

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
export PYTHONPATH=src
```

## Pełny przebieg

Kolejność ma znaczenie: każdy krok korzysta z wyników poprzednich.

```bash
.venv/bin/python -m spamclf.cli prepare
```
```bash
.venv/bin/python -m spamclf.cli cv
```
```bash
.venv/bin/python -m spamclf.cli train
```
```bash
.venv/bin/python -m spamclf.cli evaluate
```

`cv` trwa około minuty lub dwóch. Testy (część z nich wymaga `results/`, które są w repozytorium):

```bash
.venv/bin/pytest -q
```

## Przewidywanie zapisanym modelem (bez uczenia)

Jedna wiadomość:

```bash
.venv/bin/python -m spamclf.cli predict --text $'Subject: FREE money!!!\n\nClick here to claim $5,000 today!'
```

Z pliku (`--file -` czyta ze standardowego wejścia) lub wsadowo z CSV o kolumnach `message_id,text`:

```bash
.venv/bin/python -m spamclf.cli predict --csv data/validation.csv --out /tmp/predictions.csv
```

Z kodu:

```python
from spamclf import predict

bundle = predict.load()
predict.predict("Subject: hello\n\nsee you tomorrow", bundle)
```

Wynik: `label`, `spam_probability`, `threshold`, `top_reasons` (cechy przemawiające za decyzją; wkład = waga TF-IDF × współczynnik). Wiadomość bez żadnego tekstu kończy się błędem. W trybie CSV taki wiersz dostaje opis w kolumnie `error` i puste pozostałe pola, pozostałe wiersze są przetwarzane, a polecenie kończy się kodem 1.

`model.joblib` to plik pickle: wczytuj tylko zaufany plik, z wersjami bibliotek z `models/model_metadata.json`.

## Gdzie są wyniki

| Plik | Zawartość |
|---|---|
| `prepared/train.csv`, `prepared/validation.csv` | oczyszczony tekst |
| `prepared/duplicate_groups.json` | grupy prawie-duplikatów |
| `models/model.joblib`, `models/model_metadata.json` | cały potok (czyszczenie, TF-IDF, model) i próg |
| `results/cv_results.csv`, `results/model_selection.json` | porównanie modeli i wybór |
| `results/threshold.json` | próg i test jego stabilności |
| `results/oof_predictions.csv`, `results/oof_errors.csv` | predykcje out-of-fold i największe błędy |
| `results/ablation.csv` | surowy/oczyszczony × bez grup/z grupami |
| `results/validation_predictions.csv` | przewidywania dla danych do oceny |
| `results/validation_metrics.json` | PR-AUC z 95% CI, precision, recall, macierz pomyłek |
| `results/validation_errors.csv`, `results/top_weights.csv` | przegląd błędów i wag |
| `results/summary.md` | podsumowanie, odstępstwa i ograniczenia |

## Układ kodu

`src/spamclf/`: `io` (kontrola danych), `preprocess` (czyszczenie), `dedup`, `prepare`, `cv`, `train`, `predict`, `evaluate`, `cli`. Pliki w `data/` są tylko do odczytu.
