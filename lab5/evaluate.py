"""Końcowa ocena zapisanego modelu na test.csv. Niczego nie uczy ani nie dobiera."""

import json
from collections import Counter

import joblib
from PIL import Image, ImageDraw
from sklearn.metrics import classification_report, confusion_matrix, f1_score

from digits import DATA, MODEL, RESULTS, load_split, sha256, write_csv


def error_sheet(errors, path, cols=5, cell=160):
    """Arkusz z powiększonymi (bez wygładzania) błędnymi obrazami."""
    rows = (len(errors) + cols - 1) // cols
    sheet = Image.new("L", (cols * cell, rows * (cell + 40)), 255)
    draw = ImageDraw.Draw(sheet)
    for i, (r, true, pred) in enumerate(errors):
        x, y = (i % cols) * cell, (i // cols) * (cell + 40)
        with Image.open(DATA / r["image_path"]) as im:
            sheet.paste(im.resize((128, 128), Image.Resampling.NEAREST), (x + 16, y + 4))
        draw.text((x + 16, y + 136), f"true {true} -> pred {pred}", fill=0)
        draw.text((x + 16, y + 152), r["image_id"], fill=0)
    sheet.save(path)


def main():
    selection = json.loads((RESULTS / "selection.json").read_text())
    if sha256(MODEL) != selection["model_sha256"]:
        raise SystemExit("Zapisany model różni się od wybranego w results/selection.json.")
    bundle = joblib.load(MODEL)
    rows, X, y = load_split("test")
    pred = bundle["model"].predict(X)

    write_csv(RESULTS / "test_predictions.csv", ["image_id", "predicted", "label"],
              [[r["image_id"], p, t] for r, p, t in zip(rows, pred, y)])
    write_csv(RESULTS / "test_confusion.csv", ["true\\pred", *range(10)],
              [[d, *row] for d, row in enumerate(confusion_matrix(y, pred))])
    errors = [(r, int(t), int(p)) for r, t, p in zip(rows, y, pred) if t != p]
    write_csv(RESULTS / "test_errors.csv", ["image_id", "image_path", "label", "predicted"],
              [[r["image_id"], r["image_path"], t, p] for r, t, p in errors])
    if errors:
        error_sheet(errors, RESULTS / "test_errors.png")

    metrics = {
        "model": bundle["family"],
        "params": bundle["params"],
        "model_sha256": sha256(MODEL),
        "test_csv_sha256": sha256(DATA / "test.csv"),
        "total": len(y),
        "correct": len(y) - len(errors),
        "errors": len(errors),
        "accuracy": (len(y) - len(errors)) / len(y),
        "macro_f1": f1_score(y, pred, average="macro"),
        "confused_pairs_true_pred_count": [
            [t, p, n] for (t, p), n in Counter((t, p) for _, t, p in errors).most_common()
        ],
        "per_class": classification_report(y, pred, output_dict=True, zero_division=0),
    }
    (RESULTS / "test_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps({k: v for k, v in metrics.items() if k != "per_class"}, indent=2))


if __name__ == "__main__":
    main()
