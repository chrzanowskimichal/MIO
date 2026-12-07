"""Kroki 1-2: kontrola danych, czyszczenie, grupy duplikatów."""
import json

from . import io
from .dedup import THRESHOLD, group_ids, similar_to_any
from .preprocess import clean


def run():
    train, validation = io.load_verified()
    io.PREPARED_DIR.mkdir(exist_ok=True)
    cleaned = {}
    for name, frame in (("train", train), ("validation", validation)):
        cleaned[name] = frame.assign(text=frame.text.map(clean))
        cleaned[name].to_csv(io.PREPARED_DIR / f"{name}.csv", index=False)
    groups = group_ids(list(train.message_id), list(cleaned["train"].text))
    leaked = similar_to_any(
        list(validation.message_id), list(cleaned["validation"].text), list(cleaned["train"].text)
    )
    report = {
        "jaccard_threshold": THRESHOLD,
        "shingle_words": 3,
        "train_groups": groups,
        "validation_similar_to_train": leaked,
    }
    (io.PREPARED_DIR / "duplicate_groups.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    sizes = {}
    for group in groups.values():
        sizes[group] = sizes.get(group, 0) + 1
    multi = sorted((s for s in sizes.values() if s > 1), reverse=True)
    print(f"train: {len(train)}, validation: {len(validation)} (sumy i liczności zgodne)")
    print(f"grupy duplikatów w train (rozmiar > 1): {multi}")
    print(f"wiadomości walidacyjne podobne do train: {len(leaked)}")
