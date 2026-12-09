"""Uczy k-NN i SVM na train.csv, wybiera model na validation.csv i zapisuje go.

Nie czyta test.csv.

Reguła wyboru (ustalona przed uruchomieniem):
1. W rodzinie: najwyższa accuracy, potem macro-F1, potem prostsze ustawienie
   (k-NN: większe k; SVM: mniejsze C, potem mniejsze gamma).
2. Między rodzinami: najwyższa accuracy; przy remisie k-NN.
"""

import json

import joblib
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

from digits import MODEL, RESULTS, load_split, sha256, write_csv

KNN_K = [1, 3, 5, 7]
SVM_C = [1, 10, 100]
SVM_GAMMA = [0.1, 0.3, 1.0]


def candidates():
    """Zwraca (rodzina, parametry, klucz prostoty, model); większy klucz = prostszy."""
    for k in KNN_K:
        yield "knn", {"k": k}, (k,), KNeighborsClassifier(n_neighbors=k)
    for c in SVM_C:
        for g in SVM_GAMMA:
            yield "svm_rbf", {"C": c, "gamma": g}, (-c, -g), SVC(C=c, gamma=g)


def main():
    _, X_train, y_train = load_split("train")
    val_rows, X_val, y_val = load_split("validation")

    grid, best = [], {}
    for family, params, simplicity, model in candidates():
        model.fit(X_train, y_train)
        pred = model.predict(X_val)
        acc = accuracy_score(y_val, pred)
        f1 = f1_score(y_val, pred, average="macro")
        correct = int((pred == y_val).sum())
        grid.append((family, json.dumps(params), correct, f"{acc:.4f}", f"{f1:.4f}"))
        key = (acc, f1, simplicity)
        if family not in best or key > best[family]["key"]:
            best[family] = {"key": key, "params": params, "model": model, "pred": pred,
                            "correct": correct, "accuracy": acc, "macro_f1": f1}

    # max() zwraca pierwszy z równych, więc przy remisie wygrywa k-NN.
    chosen = max(["knn", "svm_rbf"], key=lambda f: best[f]["accuracy"])

    RESULTS.mkdir(exist_ok=True)
    MODEL.parent.mkdir(exist_ok=True)
    write_csv(RESULTS / "validation_grid.csv",
              ["model", "params", "correct_of_200", "accuracy", "macro_f1"], grid)
    for family, b in best.items():
        write_csv(RESULTS / f"validation_confusion_{family}.csv",
                  ["true\\pred", *range(10)],
                  [[d, *row] for d, row in enumerate(confusion_matrix(y_val, b["pred"]))])
    knn, svm = best["knn"]["pred"], best["svm_rbf"]["pred"]
    write_csv(RESULTS / "validation_differences.csv",
              ["image_id", "image_path", "label", "knn", "svm_rbf"],
              [[r["image_id"], r["image_path"], t, a, b]
               for r, t, a, b in zip(val_rows, y_val, knn, svm) if a != t or b != t])

    joblib.dump({"model": best[chosen]["model"], "family": chosen,
                 "params": best[chosen]["params"],
                 "preprocessing": "PNG 8x8 L, 64 piksele wierszami, /255"}, MODEL)
    summary = {
        "chosen": chosen,
        "best_per_family": {
            f: {k: b[k] for k in ("params", "correct", "accuracy", "macro_f1")}
            for f, b in best.items()
        },
        "model_sha256": sha256(MODEL),
    }
    (RESULTS / "selection.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
