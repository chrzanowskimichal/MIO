"""Przewidywanie zapisanym modelem. Niczego nie uczy."""
import json

import joblib
import numpy as np
import pandas as pd

from .preprocess import clean
from .train import MODEL_PATH

TOP_REASONS = 5


def load(path=MODEL_PATH):
    # joblib to pickle: wczytuj tylko własny, zaufany plik modelu.
    return joblib.load(path)


def predict(text, bundle):
    if not clean(text).split():
        raise ValueError("Wiadomość nie zawiera tekstu do klasyfikacji")
    pipeline = bundle["pipeline"]
    features = pipeline[:-1].transform([text])
    classifier = pipeline[-1]
    probability = float(classifier.predict_proba(features)[0, 1])
    label = "spam" if probability >= bundle["threshold"] else "ham"
    # Wkład cechy = waga TF-IDF * współczynnik; pokazujemy cechy przemawiające za decyzją.
    row = features.tocsr()[0]
    contributions = row.data * classifier.coef_[0][row.indices]
    sign = 1 if label == "spam" else -1
    names = pipeline.named_steps["tfidf"].get_feature_names_out()
    reasons = [
        {"feature": str(names[row.indices[i]]), "contribution": round(float(contributions[i]), 4)}
        for i in np.argsort(-sign * contributions)[:TOP_REASONS]
        if sign * contributions[i] > 0
    ]
    return {"label": label, "spam_probability": probability, "threshold": bundle["threshold"], "top_reasons": reasons}


def predict_frame(frame, bundle):
    rows = []
    for message_id, text in zip(frame.message_id, frame.text):
        try:
            result = predict(text, bundle)
        except ValueError as error:
            raise ValueError(f"{message_id}: {error}") from error
        result["top_reasons"] = json.dumps(result["top_reasons"], ensure_ascii=False)
        rows.append({"message_id": message_id, **result})
    return pd.DataFrame(rows)


def predict_csv(source, target, bundle):
    frame = pd.read_csv(source, dtype=str, keep_default_na=False)
    missing = {"message_id", "text"} - set(frame.columns)
    if missing:
        raise ValueError(f"Brak kolumn: {', '.join(sorted(missing))}")
    predict_frame(frame, bundle).to_csv(target, index=False)
