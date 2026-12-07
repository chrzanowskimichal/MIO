"""Odczyt danych z kontrolą integralności. Katalog data/ jest tylko do odczytu."""
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
PREPARED_DIR = ROOT / "prepared"
RESULTS_DIR = ROOT / "results"
SPLITS = {"train": "train.csv", "validation": "validation.csv"}


class DataError(Exception):
    pass


def load_split(split, data_dir=DATA_DIR):
    """Wczytuje jeden zbiór i porównuje go z manifestem."""
    data_dir = Path(data_dir)
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    name = SPLITS[split]
    expected = manifest["files"][name]
    path = data_dir / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected["sha256"]:
        raise DataError(f"{name}: suma SHA-256 niezgodna z manifestem")
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(frame.columns) != ["message_id", "text", "label"]:
        raise DataError(f"{name}: nieoczekiwane kolumny {list(frame.columns)}")
    counts = frame.label.value_counts().to_dict()
    if len(frame) != expected["rows"] or counts != {k: expected[k] for k in ("ham", "spam")}:
        raise DataError(f"{name}: liczność lub etykiety niezgodne z manifestem")
    ids = {m["message_id"] for m in manifest["messages"] if m["split"] == split}
    if not frame.message_id.is_unique or set(frame.message_id) != ids:
        raise DataError(f"{name}: identyfikatory niezgodne z manifestem")
    return frame


def load_verified(data_dir=DATA_DIR):
    return load_split("train", data_dir), load_split("validation", data_dir)
