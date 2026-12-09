"""Wspólne wczytywanie danych: ta sama zamiana PNG na cechy w uczeniu i predykcji."""

import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "lab-5-data" / "data"
MODEL = ROOT / "models" / "model.joblib"
RESULTS = ROOT / "results"


def load_image(path):
    """PNG 8x8 w 8-bitowej skali szarości -> 64 cechy w zakresie [0, 1]."""
    with Image.open(path) as im:
        if im.format != "PNG" or im.mode != "L" or im.size != (8, 8):
            raise ValueError(
                f"{path}: oczekiwano PNG 8x8 w trybie L, jest {im.format} {im.size} {im.mode}"
            )
        return np.asarray(im, dtype=np.float64).reshape(64) / 255.0


def load_split(name, data=DATA):
    """Zwraca (wiersze CSV, macierz cech, wektor etykiet) dla train/validation/test."""
    with open(data / f"{name}.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    X = np.stack([load_image(data / r["image_path"]) for r in rows])
    y = np.array([int(r["label"]) for r in rows])
    return rows, X, y


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
