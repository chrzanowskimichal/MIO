"""Oczekiwania wynikają z zasad walidacji i reguły progu z planu."""
import numpy as np
import pytest

from spamclf import cv, io


@pytest.fixture(scope="module")
def train_data():
    return cv.load_training()


def test_no_group_on_both_sides(train_data):
    _, y, groups = train_data
    for repeat in cv.make_splits(y, groups, repeats=3):
        tested = []
        for train_idx, test_idx in repeat:
            assert not set(groups[train_idx]) & set(groups[test_idx])
            tested += list(test_idx)
        assert sorted(tested) == list(range(len(y)))


def test_vocabulary_comes_only_from_training_part():
    texts = ["Subject: a\n\ncommon alpha", "Subject: b\n\ncommon beta"] * 3
    labels = np.array([0, 1] * 3)
    model = cv.make_model("logreg", 1.0).fit(texts, labels)
    model.predict_proba(["Subject: c\n\nunseenword unseenword"])
    assert "unseenword" not in model.named_steps["tfidf"].vocabulary_


def test_threshold_allows_exactly_one_false_positive():
    y = np.array([0, 0, 0, 1, 1, 1])
    scores = np.array([0.1, 0.4, 0.8, 0.3, 0.6, 0.9])
    threshold = cv.threshold_for(y, scores, max_fp=1)
    assert threshold == 0.6  # najniższy zaobserwowany wynik powyżej drugiego najwyższego ham
    assert ((scores >= threshold) & (y == 0)).sum() == 1


def test_repeatable(train_data):
    X, y, groups = train_data
    splits = cv.make_splits(y, groups, repeats=1)
    first = cv.oof_scores(cv.make_model("logreg", 1.0), X, y, splits)
    second = cv.oof_scores(cv.make_model("logreg", 1.0), X, y, splits)
    assert np.array_equal(first, second)


def test_cv_never_reads_validation(monkeypatch):
    seen = []
    original = io.load_split
    monkeypatch.setattr(io, "load_split", lambda split, *a: seen.append(split) or original(split, *a))
    cv.load_training()
    assert seen == ["train"]


def test_ties_in_ap_are_broken_by_log_loss():
    candidates = {
        0.1: {"tied": True, "log_loss": 0.65},
        10.0: {"tied": True, "log_loss": 0.22},
        100.0: {"tied": False, "log_loss": 0.05},
    }
    assert cv.choose_param(candidates) == 10.0
