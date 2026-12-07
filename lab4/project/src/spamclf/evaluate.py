"""Krok 5: jednorazowa ocena zamrożonego modelu na validation."""
import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from . import io, predict

SEED = 2026
RESAMPLES = 2000


def metrics(y, scores, threshold, resamples=RESAMPLES):
    rng = np.random.default_rng(SEED)
    samples = []
    while len(samples) < resamples:
        idx = rng.integers(len(y), size=len(y))
        if y[idx].min() != y[idx].max():
            samples.append(average_precision_score(y[idx], scores[idx]))
    predicted = scores >= threshold
    tp = int((predicted & (y == 1)).sum())
    fp = int((predicted & (y == 0)).sum())
    fn = int((~predicted & (y == 1)).sum())
    tn = int((~predicted & (y == 0)).sum())
    return {
        "rows": len(y),
        "spam": int(y.sum()),
        "pr_auc": float(average_precision_score(y, scores)),
        "pr_auc_ci95": [float(v) for v in np.percentile(samples, [2.5, 97.5])],
        "threshold": threshold,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def top_weights(bundle, n=25):
    pipeline = bundle["pipeline"]
    names = pipeline.named_steps["tfidf"].get_feature_names_out()
    weights = pipeline[-1].coef_[0]
    order = np.argsort(weights, kind="stable")
    rows = [("spam", i) for i in order[::-1][:n]] + [("ham", i) for i in order[:n]]
    return pd.DataFrame([{"direction": d, "feature": names[i], "weight": float(weights[i])} for d, i in rows])


def run():
    bundle = predict.load()
    validation = io.load_split("validation")
    duplicates = json.loads((io.PREPARED_DIR / "duplicate_groups.json").read_text(encoding="utf-8"))
    predictions = predict.predict_frame(validation, bundle)
    predictions.insert(1, "true_label", validation.label.to_numpy())
    similar = validation.message_id.isin(duplicates["validation_similar_to_train"]).to_numpy()
    predictions["similar_to_train"] = similar
    predictions.to_csv(io.RESULTS_DIR / "validation_predictions.csv", index=False)

    y = (validation.label == "spam").to_numpy(dtype=int)
    scores = predictions.spam_probability.to_numpy()
    report = {
        "full": metrics(y, scores, bundle["threshold"]),
        "without_near_duplicates": metrics(y[~similar], scores[~similar], bundle["threshold"]),
    }
    (io.RESULTS_DIR / "validation_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

    errors = predictions.assign(
        error=np.abs(scores - y), subject=[t.split("\n")[0] for t in validation.text]
    ).sort_values("error", ascending=False)
    errors.head(10)[["message_id", "true_label", "label", "spam_probability", "error", "subject", "top_reasons"]].to_csv(
        io.RESULTS_DIR / "validation_errors.csv", index=False
    )
    top_weights(bundle).to_csv(io.RESULTS_DIR / "top_weights.csv", index=False)
