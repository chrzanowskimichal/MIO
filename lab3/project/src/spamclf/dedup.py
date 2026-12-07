"""Prawie-duplikaty: Jaccard na trójkach słów oczyszczonego tekstu (K6)."""
THRESHOLD = 0.5


def shingles(document, k=3):
    words = [w.removeprefix("subj_") for w in document.split()]
    return {tuple(words[i : i + k]) for i in range(max(1, len(words) - k + 1))}


def jaccard(a, b):
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def group_ids(ids, documents, threshold=THRESHOLD):
    """Spójne składowe grafu podobieństwa; zwraca {message_id: numer grupy}."""
    sets = [shingles(d) for d in documents]
    parent = list(range(len(sets)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            if jaccard(sets[i], sets[j]) >= threshold:
                parent[find(j)] = find(i)
    numbers = {}
    return {mid: numbers.setdefault(find(i), len(numbers)) for i, mid in enumerate(ids)}


def similar_to_any(ids, documents, reference, threshold=THRESHOLD):
    reference_sets = [shingles(d) for d in reference]
    return [
        mid
        for mid, document in zip(ids, documents)
        if any(jaccard(shingles(document), r) >= threshold for r in reference_sets)
    ]
