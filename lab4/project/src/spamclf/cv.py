"""Krok 3: walidacja krzyżowa, wybór modelu i progu. Korzysta wyłącznie z train."""
import json

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, log_loss
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC

from . import io
from .dedup import group_ids
from .preprocess import analyze, clean, raw_tokens

SEED = 2026
FOLDS = 5
REPEATS = 10
BOOTSTRAP = 2000
MAX_FP = 1  # na 120 ham (całe train)
WIDE_SPREAD = 0.25  # rozstęp progów z planu Labu 2 (0,45-0,70)

GRIDS = {"logreg": [0.1, 1.0, 10.0], "nb": [0.1, 0.5, 1.0], "svm": [0.1, 1.0, 10.0]}

# Lista ustalona przed pierwszym pomiarem (K7).
KEYWORDS = frozenset(
    "free money click offer guarantee guaranteed winner credit cash order remove "
    "unsubscribe loan mortgage viagra".split()
)


def clean_all(texts):
    return [clean(t) for t in texts]


def raw_all(texts):
    return [raw_tokens(t) for t in texts]


def make_model(name, param, cleaned=True):
    classifier = {
        "logreg": lambda: LogisticRegression(C=param, class_weight="balanced", max_iter=5000),
        "nb": lambda: MultinomialNB(alpha=param),
        "svm": lambda: LinearSVC(C=param, class_weight="balanced", random_state=SEED),
    }[name]()
    return Pipeline(
        [
            ("clean", FunctionTransformer(clean_all if cleaned else raw_all)),
            ("tfidf", TfidfVectorizer(analyzer=analyze, min_df=2, sublinear_tf=True, norm="l2")),
            ("clf", classifier),
        ]
    )


def load_training():
    train = io.load_split("train")
    X = train.text.to_numpy(dtype=object)
    y = (train.label == "spam").to_numpy(dtype=int)
    groups = group_ids(list(train.message_id), clean_all(X))
    return X, y, np.array([groups[m] for m in train.message_id])


def make_splits(y, groups, repeats=REPEATS):
    placeholder = np.zeros(len(y))
    return [
        list(StratifiedGroupKFold(FOLDS, shuffle=True, random_state=SEED + r).split(placeholder, y, groups))
        for r in range(repeats)
    ]


def oof_scores(model, X, y, splits):
    """Macierz (powtórzenia, wiadomości) wyników out-of-fold."""
    scores = np.full((len(splits), len(y)), np.nan)
    for r, repeat in enumerate(splits):
        for train_idx, test_idx in repeat:
            model.fit(X[train_idx], y[train_idx])
            if hasattr(model, "predict_proba"):
                scores[r, test_idx] = model.predict_proba(X[test_idx])[:, 1]
            else:
                scores[r, test_idx] = model.decision_function(X[test_idx])
    return scores


def mean_ap(y, scores):
    return float(np.mean([average_precision_score(y, row) for row in scores]))


def baseline_scores(X, y, splits):
    keywords = np.array([len(KEYWORDS & {w.removeprefix("subj_") for w in clean(t).split()}) for t in X], float)
    return {
        "majority": np.zeros((len(splits), len(y))),
        "keywords": np.tile(keywords, (len(splits), 1)),
    }


def paired_bootstrap(y, a, b, groups, n=BOOTSTRAP):
    """95% CI różnicy AP(a) - AP(b); losowane są całe grupy duplikatów."""
    rng = np.random.default_rng(SEED)
    members = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    differences = []
    while len(differences) < n:
        idx = np.concatenate([members[i] for i in rng.integers(len(members), size=len(members))])
        if y[idx].min() == y[idx].max():
            continue
        differences.append(mean_ap(y[idx], a[:, idx]) - mean_ap(y[idx], b[:, idx]))
    return [float(v) for v in np.percentile(differences, [2.5, 97.5])]


def threshold_for(y, scores, max_fp=MAX_FP):
    """Najniższy zaobserwowany wynik jako próg (spam gdy >=) dający najwyżej max_fp FP."""
    ham = np.sort(scores[y == 0])[::-1]
    limit = ham[max_fp]  # próg musi leżeć ściśle powyżej tego wyniku ham
    above = scores[scores > limit]
    return float(above.min() if above.size else np.nextafter(limit, np.inf))


def rates(y, scores, threshold):
    predicted = scores >= threshold
    return int((predicted & (y == 0)).sum()), int((predicted & (y == 1)).sum())


def dry_run(y, scores, splits, max_fp):
    """Próg z 4 foldów sprawdzany na 5.; sumy po jednym powtórzeniu."""
    rows = []
    for r, repeat in enumerate(splits):
        fp = tp = 0
        for train_idx, test_idx in repeat:
            t = threshold_for(y[train_idx], scores[r, train_idx], max_fp)
            fold_fp, fold_tp = rates(y[test_idx], scores[r, test_idx], t)
            fp, tp = fp + fold_fp, tp + fold_tp
        rows.append((fp, tp / int(y.sum())))
    fps, recalls = zip(*rows)
    return {
        "max_fp_on_4_folds": max_fp,
        "fp_per_repeat": list(fps),
        "mean_fp": float(np.mean(fps)),
        "mean_recall": float(np.mean(recalls)),
    }


def choose_param(candidates):
    """Spośród C remisujących w PR-AUC wybiera to o najniższym log-loss."""
    tied = {param: c for param, c in candidates.items() if c["tied"]}
    return min(tied, key=lambda param: tied[param]["log_loss"])


def write_json(name, content):
    (io.RESULTS_DIR / name).write_text(json.dumps(content, indent=2), encoding="utf-8")


def run():
    io.RESULTS_DIR.mkdir(exist_ok=True)
    X, y, groups = load_training()
    ids = io.load_split("train").message_id
    splits = make_splits(y, groups)

    rows, best, logreg = [], {}, {}
    for name, grid in GRIDS.items():
        for param in grid:
            scores = oof_scores(make_model(name, param), X, y, splits)
            per_repeat = [average_precision_score(y, row) for row in scores]
            loss = float(np.mean([log_loss(y, row) for row in scores])) if name != "svm" else None
            rows.append({"model": name, "param": param, "ap_mean": np.mean(per_repeat),
                         "ap_std": np.std(per_repeat), "ap_min": min(per_repeat), "ap_max": max(per_repeat),
                         "log_loss": loss})
            if name == "logreg":
                logreg[param] = {"scores": scores, "ap": float(np.mean(per_repeat)), "log_loss": loss}
            if name not in best or np.mean(per_repeat) > best[name]["ap"]:
                best[name] = {"param": param, "ap": float(np.mean(per_repeat)), "scores": scores}
    for name, scores in baseline_scores(X, y, splits).items():
        ap = mean_ap(y, scores)
        rows.append({"model": name, "param": None, "ap_mean": ap, "ap_std": 0.0, "ap_min": ap, "ap_max": ap})
    table = pd.DataFrame(rows)
    table.to_csv(io.RESULTS_DIR / "cv_results.csv", index=False)
    print(table.round(4).to_string(index=False))

    # C regresji: remis, gdy 95% CI różnicy względem najlepszego AP sięga zera.
    top = best["logreg"]
    for param, candidate in logreg.items():
        ci = [0.0, 0.0] if param == top["param"] else paired_bootstrap(y, candidate["scores"], top["scores"], groups)
        candidate["ci95_vs_best_ap"] = ci
        candidate["tied"] = ci[1] >= 0
    chosen = choose_param(logreg)
    best["logreg"] = {"param": chosen, "ap": logreg[chosen]["ap"], "scores": logreg[chosen]["scores"]}

    # Remis (CI obejmuje zero) rozstrzyga się na korzyść regresji logistycznej.
    comparisons = {
        other: {
            "ap_difference_vs_logreg": best[other]["ap"] - best["logreg"]["ap"],
            "ci95": paired_bootstrap(y, best[other]["scores"], best["logreg"]["scores"], groups),
        }
        for other in ("nb", "svm")
    }
    better = [name for name, c in comparisons.items() if c["ci95"][0] > 0]
    selection = {
        "selected": None if better else "logreg",
        "needs_consultation": bool(better),
        "significantly_better_than_logreg": better,
        "best_per_model": {n: {"param": b["param"], "ap_mean": b["ap"]} for n, b in best.items()},
        "comparisons": comparisons,
        "logreg_c_rule": "remis w PR-AUC (95% CI) -> najniższy log-loss",
        "logreg_c_candidates": {
            str(p): {k: c[k] for k in ("ap", "log_loss", "ci95_vs_best_ap", "tied")} for p, c in logreg.items()
        },
        "folds": FOLDS, "repeats": REPEATS, "bootstrap": BOOTSTRAP, "seed": SEED,
    }
    write_json("model_selection.json", selection)
    print(json.dumps(comparisons, indent=2))

    param, scores = best["logreg"]["param"], best["logreg"]["scores"]
    thresholds = [threshold_for(y, row) for row in scores]
    spread = max(thresholds) - min(thresholds)
    wide = spread >= WIDE_SPREAD
    final = float(np.quantile(thresholds, 0.75) if wide else np.median(thresholds))
    outcomes = [rates(y, row, final) for row in scores]
    threshold_report = {
        "model": "logreg", "C": param, "threshold": final,
        "rule": "upper quartile" if wide else "median",
        "per_repeat": thresholds, "spread": spread, "wide_spread": wide,
        "oof_mean_fp_at_threshold": float(np.mean([fp for fp, _ in outcomes])),
        "oof_mean_recall_at_threshold": float(np.mean([tp / y.sum() for _, tp in outcomes])),
        "dry_run": [dry_run(y, scores, splits, k) for k in (1, 0)],
    }
    write_json("threshold.json", threshold_report)
    print(json.dumps(threshold_report, indent=2))

    oof = pd.DataFrame({"message_id": ids, "label": np.where(y == 1, "spam", "ham"), "group": groups,
                        "spam_probability_mean": scores.mean(axis=0)})
    for r, row in enumerate(scores):
        oof[f"repeat_{r}"] = row
    oof.to_csv(io.RESULTS_DIR / "oof_predictions.csv", index=False)

    errors = oof[["message_id", "label", "spam_probability_mean"]].assign(
        error=np.abs(scores.mean(axis=0) - y),
        non_ascii_share=[sum(ord(c) > 127 for c in t) / len(t) for t in X],
        subject=[t.split("\n")[0] for t in X],
    )
    errors.sort_values("error", ascending=False).head(15).to_csv(io.RESULTS_DIR / "oof_errors.csv", index=False)

    ablation = []
    for cleaned in (False, True):
        for grouped in (False, True):
            s = make_splits(y, groups if grouped else np.arange(len(y)))
            ablation.append({"text": "cleaned" if cleaned else "raw", "grouping": grouped,
                             "ap_mean": mean_ap(y, oof_scores(make_model("logreg", param, cleaned), X, y, s))})
    pd.DataFrame(ablation).to_csv(io.RESULTS_DIR / "ablation.csv", index=False)
    print(pd.DataFrame(ablation).round(4).to_string(index=False))
