"""Krok 4: trening na całym train z parametrami wybranymi w CV i zapis modelu."""
import hashlib
import json
import platform

import joblib
import numpy
import sklearn

from . import cv, io

MODEL_PATH = io.ROOT / "models" / "model.joblib"


def fit_and_save(path=MODEL_PATH):
    selection = json.loads((io.RESULTS_DIR / "model_selection.json").read_text(encoding="utf-8"))
    threshold = json.loads((io.RESULTS_DIR / "threshold.json").read_text(encoding="utf-8"))
    if selection["selected"] != "logreg" or threshold["model"] != "logreg":
        raise RuntimeError("Wybór modelu wymaga decyzji; zobacz results/model_selection.json")
    X, y, _ = cv.load_training()
    pipeline = cv.make_model("logreg", threshold["C"]).fit(X, y)
    bundle = {
        "pipeline": pipeline,
        "threshold": threshold["threshold"],
        "metadata": {
            "model": "logreg",
            "C": threshold["C"],
            "threshold": threshold["threshold"],
            "train_rows": len(y),
            "train_sha256": hashlib.sha256((io.DATA_DIR / "train.csv").read_bytes()).hexdigest(),
            "vocabulary_size": len(pipeline.named_steps["tfidf"].vocabulary_),
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "numpy": numpy.__version__,
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path)
    path.with_name("model_metadata.json").write_text(json.dumps(bundle["metadata"], indent=2), encoding="utf-8")
    return bundle


def run():
    bundle = fit_and_save()
    print(f"zapisano {MODEL_PATH.relative_to(io.ROOT)}")
    print(json.dumps(bundle["metadata"], indent=2))
