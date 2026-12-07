"""Wymaganie zadania: zapisany model przewiduje po wczytaniu bez ponownego uczenia."""
import json
import os
import subprocess
import sys

import pandas as pd
import pytest

from spamclf import io, predict, train

EXAMPLES = [
    "Subject: FREE money!!!\n\nClick here http://x.example to claim $5,000 today!",
    "Subject: Re: build problem\n\nI tried the patch and the compiler still fails. Any ideas?",
]

# Nowy proces; każda próba uczenia kończy się wyjątkiem.
RELOAD = """
import json, sys
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
def forbidden(*a, **k): raise AssertionError("fit przy przewidywaniu")
for cls in (Pipeline, TfidfVectorizer, LogisticRegression):
    cls.fit = forbidden
TfidfVectorizer.fit_transform = forbidden
from spamclf import predict
bundle = predict.load(sys.argv[1])
print(json.dumps([predict.predict(t, bundle)["spam_probability"] for t in json.loads(sys.argv[2])]))
"""


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    path = tmp_path_factory.mktemp("model") / "model.joblib"
    return path, train.fit_and_save(path)


def test_reload_in_new_process_without_fit(saved):
    path, in_memory = saved
    expected = [predict.predict(t, in_memory)["spam_probability"] for t in EXAMPLES]
    env = {**os.environ, "PYTHONPATH": str(io.ROOT / "src")}
    out = subprocess.run(
        [sys.executable, "-c", RELOAD, str(path), json.dumps(EXAMPLES)],
        env=env, check=True, capture_output=True, text=True,
    )
    assert json.loads(out.stdout) == expected


def test_output_contract_and_threshold(saved):
    bundle = saved[1]
    for text in EXAMPLES:
        result = predict.predict(text, bundle)
        assert set(result) == {"label", "spam_probability", "threshold", "top_reasons"}
        assert 0 <= result["spam_probability"] <= 1
        assert (result["label"] == "spam") == (result["spam_probability"] >= result["threshold"])
        sign = 1 if result["label"] == "spam" else -1
        assert result["top_reasons"] and all(sign * r["contribution"] > 0 for r in result["top_reasons"])
    at_threshold = {**bundle, "threshold": predict.predict(EXAMPLES[0], bundle)["spam_probability"]}
    assert predict.predict(EXAMPLES[0], at_threshold)["label"] == "spam"


def test_empty_message_is_rejected(saved):
    for text in ("", "Subject: \n\n   "):
        with pytest.raises(ValueError):
            predict.predict(text, saved[1])


def test_batch_without_labels_keeps_ids(saved, tmp_path):
    source, target = tmp_path / "in.csv", tmp_path / "out.csv"
    pd.DataFrame({"message_id": ["001", "002"], "text": EXAMPLES}).to_csv(source, index=False)
    predict.predict_csv(source, target, saved[1])
    out = pd.read_csv(target, dtype={"message_id": str})
    assert list(out.message_id) == ["001", "002"]
    assert {"label", "spam_probability", "threshold", "top_reasons"} <= set(out.columns)


def test_empty_row_does_not_abort_batch(saved, tmp_path):
    source, target = tmp_path / "in.csv", tmp_path / "out.csv"
    pd.DataFrame({"message_id": ["001", "002", "003"], "text": [EXAMPLES[0], "", EXAMPLES[1]]}).to_csv(source, index=False)
    assert predict.predict_csv(source, target, saved[1]) == 1  # liczba odrzuconych wierszy
    out = pd.read_csv(target, dtype={"message_id": str}, keep_default_na=False)
    assert list(out.message_id) == ["001", "002", "003"]
    assert out.label[1] == "" and out.error[1]
    assert out.label[0] and out.label[2] and out.error[0] == out.error[2] == ""
