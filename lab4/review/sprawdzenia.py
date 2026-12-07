"""Sprawdzenia z przeglądu (Lab 4). Niczego nie uczy ani nie zapisuje w projekcie.

Uruchomienie z katalogu lab4/:  PYTHONPATH=project/src project/.venv/bin/python review/sprawdzenia.py
"""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfTransformer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def forbidden(*args, **kwargs):
    raise AssertionError("fit przy przewidywaniu")


for cls in (Pipeline, TfidfVectorizer, TfidfTransformer, LogisticRegression):
    cls.fit = forbidden
TfidfVectorizer.fit_transform = forbidden

from spamclf import io, predict  # noqa: E402

bundle = predict.load()

print("== dostarczony model (fit zablokowany) a zapisane przewidywania")
data = io.load_split("validation")
saved = pd.read_csv(io.RESULTS_DIR / "validation_predictions.csv", dtype={"message_id": str})
fresh = predict.predict_frame(data, bundle)
joined = data.merge(saved, on="message_id", validate="1:1").merge(
    fresh[["message_id", "spam_probability"]], on="message_id", suffixes=("", "_fresh"))
print("wierszy:", len(joined), "| etykiety zgodne z danymi:", bool((joined.label_x == joined.true_label).all()))
print("max różnica prawdopodobieństw:", np.abs(joined.spam_probability - joined.spam_probability_fresh).max())


def show(name, text):
    result = predict.predict(text, bundle)
    print(f"{name:32s} {result['label']:4s} {result['spam_probability']:.3f}")


print("\n== niewinne wiadomości napisane na potrzeby przeglądu (to nie jest próba losowa)")
show("raport przed spotkaniem", "Subject: Meeting\n\nHi, can you send me your report before our meeting? Thank you!")
show("pytanie o fakturę", "Subject: Invoice question\n\nPlease check your invoice. We will call you tomorrow.")
show("odpowiedź o raporcie", "Subject: Re: Meeting\n\nHi, can you send me your report before our meeting? Thank you!")
show("bez your/our i !", "Subject: Meeting\n\nHi, can you send me the report before the meeting? Thanks.")
show("grant i impreza", "Subject: Great news!\n\nWe got the grant! See you at the party!")
show("kolacja", "Subject: dinner\n\nAre we still on for dinner on Friday? Let me know.")

SPAM = "Subject: FREE money!!!\n\nClick here to claim $5,000 today!"
MARKER = "To unsubscribe from this group, send an email to:"
print("\n== warianty tego samego spamu")
show("oryginał", SPAM)
show("pusta linia przed nagłówkiem", "\n" + SPAM)
show("subject: małą literą", SPAM.replace("Subject:", "subject:"))
show("linia stopki na początku", SPAM.replace("\n\n", f"\n\n{MARKER}\n"))
show("treść, stopka, krótki ogon", SPAM.replace("\n\n", f"\n\nhi\n{MARKER}\n"))

print("\n== CSV z jedną pustą wiadomością")
with tempfile.TemporaryDirectory() as folder:
    source, target = Path(folder) / "in.csv", Path(folder) / "out.csv"
    pd.DataFrame({"message_id": ["a", "b"], "text": [SPAM, ""]}).to_csv(source, index=False)
    try:
        predict.predict_csv(source, target, bundle)
        out = pd.read_csv(target, keep_default_na=False)
        print(out.drop(columns=["top_reasons"]).to_string(index=False))
    except ValueError as error:
        print("przerwane, brak pliku wynikowego:", error)
