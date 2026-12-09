"""Odporność zapisanego modelu na zmiany obrazów walidacyjnych.

Warianty: przesunięcie o 1 px w prawo (brzeg zerami) i kontrast x0.5.
Czyta tylko validation.csv; niczego nie uczy ani nie zmienia w modelu.
Sprawdzenie wykonane po ocenie testowej, nie służy do doboru modelu.
"""

import json

import joblib
import numpy as np

from digits import MODEL, RESULTS, load_split, sha256, write_csv


def shift_right(X):
    images = X.reshape(-1, 8, 8)
    shifted = np.zeros_like(images)
    shifted[:, :, 1:] = images[:, :, :-1]
    return shifted.reshape(-1, 64)


def main():
    selection = json.loads((RESULTS / "selection.json").read_text())
    if sha256(MODEL) != selection["model_sha256"]:
        raise SystemExit("Zapisany model różni się od wybranego w results/selection.json.")
    model = joblib.load(MODEL)["model"]
    _, X, y = load_split("validation")

    variants = {
        "original": X,
        "shift_right_1px": shift_right(X),
        "contrast_x0.5": X * 0.5,
    }
    table = []
    for name, Z in variants.items():
        pred = model.predict(Z)
        correct = int((pred == y).sum())
        d2 = np.median(((Z - X) ** 2).sum(axis=1))
        table.append((name, correct, len(y), f"{correct / len(y):.4f}", f"{d2:.2f}",
                      f"{np.exp(-model.gamma * d2):.3f}", int((pred == 9).sum())))

    header = ["variant", "correct", "total", "accuracy", "median_sq_distance",
              "rbf_similarity_at_median", "predicted_9"]
    write_csv(RESULTS / "validation_robustness.csv", header, table)
    for row in [header, *table]:
        print(*row, sep=",")


if __name__ == "__main__":
    main()
