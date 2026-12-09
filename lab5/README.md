# Lab 5: rozpoznawanie odręcznie zapisanych cyfr

Klasyfikator SVM (jądro RBF, `C=10`, `gamma=0.3`) dla obrazów PNG 8×8 w 8-bitowej skali szarości. Działa lokalnie na CPU.

## Środowisko

Sprawdzone na macOS (Apple M4) z Pythonem 3.14.5. Z katalogu `lab5/`:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

## Dane

Zawartość `lab-5-data.zip` powinna leżeć w `lab-5-data/`, tak że istnieją `lab-5-data/data/{train,validation,test}.csv`, `manifest.json` i `images/`. Dane i ich licencję (CC BY 4.0) opisuje `lab-5-data/README.md`.

## Odtworzenie

Uczenie obu modeli, wybór na walidacji i zapis modelu (nie czyta `test.csv`):

```bash
.venv/bin/python train.py
```

Ocena zapisanego modelu na teście (niczego nie uczy ani nie dobiera):

```bash
.venv/bin/python evaluate.py
```

Odporność na przesunięcie i niższy kontrast (tylko walidacja, zapis do `results/validation_robustness.csv`):

```bash
.venv/bin/python robustness.py
```

Przewidywanie dla jednego obrazu, bez etykiety i bez uczenia:

```bash
.venv/bin/python predict.py lab-5-data/data/images/digit-17a28342e8c0.png
```

Plik `models/model.joblib` to pickle: wczytuj tylko model z tego repozytorium lub własny, z wersjami z `requirements.txt`.

## Pliki

| Plik | Zawartość |
|---|---|
| `digits.py` | Wczytywanie i przetwarzanie obrazów (64 piksele / 255). |
| `models/model.joblib` | Model, jego ustawienia i opis przetwarzania. |
| `results/selection.json` | Wybrany model i jego SHA-256. |
| `results/validation_*.csv` | Siatka ustawień, macierze pomyłek, różnice między modelami. |
| `results/test_predictions.csv` | 200 przewidywań testowych z `image_id`. |
| `results/test_metrics.json`, `test_confusion.csv` | Metryki i macierz pomyłek. |
| `results/test_errors.csv`, `test_errors.png` | Błędnie rozpoznane obrazy. |
