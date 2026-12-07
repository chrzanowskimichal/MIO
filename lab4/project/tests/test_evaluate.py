"""Ręcznie policzony przykład; nie korzysta z validation.csv."""
import numpy as np

from spamclf import evaluate


def test_metrics_on_known_example():
    y = np.array([0, 0, 0, 1, 1, 1])
    scores = np.array([0.1, 0.4, 0.8, 0.3, 0.6, 0.9])
    m = evaluate.metrics(y, scores, threshold=0.6, resamples=200)
    assert m["confusion"] == {"tp": 2, "fp": 1, "fn": 1, "tn": 2}
    assert m["precision"] == m["recall"] == 2 / 3
    assert np.isclose(m["pr_auc"], (1 + 2 / 3 + 3 / 5) / 3)
    low, high = m["pr_auc_ci95"]
    assert 0 <= low <= m["pr_auc"] <= high <= 1
