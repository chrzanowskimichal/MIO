from spamclf.dedup import group_ids, similar_to_any

TEXT = "alpha beta gamma delta epsilon zeta eta theta"


def test_near_duplicates_share_a_group():
    groups = group_ids(["a", "b", "c"], [TEXT, TEXT + " iota", "completely different words here now"])
    assert groups["a"] == groups["b"] != groups["c"]


def test_similar_to_any():
    assert similar_to_any(["v1", "v2"], [TEXT, "nothing in common at all"], [TEXT]) == ["v1"]
