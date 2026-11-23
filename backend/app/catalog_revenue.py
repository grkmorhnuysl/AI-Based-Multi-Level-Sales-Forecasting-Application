"""Pool seasonal demand signals from products with similar catalog descriptions."""

import csv
import re
from collections import Counter, defaultdict

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags


def catalog_neighbors(path, entities, cutoff, limit=12):
    index = {entity: i for i, entity in enumerate(entities)}
    names = defaultdict(Counter)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["sale_date"][:7] <= cutoff and row["product_id"] in index:
                name = row["description"].strip().lower()
                if name:
                    names[row["product_id"]][name] += 1
    words = {}
    rows, cols = [], []
    for entity, i in index.items():
        if names[entity]:
            title = names[entity].most_common(1)[0][0]
            for word in sorted(set(re.findall(r"[a-z]{3,}", title))):
                rows.append(i)
                cols.append(words.setdefault(word, len(words)))
    shape = (len(entities), len(words))
    tokens = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=shape).tocsr()
    frequency = np.asarray(tokens.sum(axis=0)).ravel()
    weighted = tokens.multiply(np.log((1 + len(entities)) / (1 + frequency)))
    norm = np.sqrt(np.asarray(weighted.power(2).sum(axis=1)).ravel())
    unit = diags(1 / np.maximum(norm, 1e-12)) @ weighted
    similarities = (unit @ unit.T).tocsr()
    weights, indices, indptr = [], [], [0]
    for i in range(len(entities)):
        row = similarities.getrow(i)
        valid = (row.indices != i) & (row.data >= 0.25)
        ids, values = row.indices[valid], row.data[valid]
        best = np.lexsort((ids, -values))[:limit]
        scores = values[best] ** 2
        if len(best):
            weights.extend(scores / scores.sum())
            indices.extend(ids[best])
        indptr.append(len(weights))
    return csr_matrix((weights, indices, indptr), shape=(len(entities), len(entities)))


def catalog_adjustment(history, base, neighbors):
    annual = history[:, -12:]
    shares = annual / np.maximum(1, annual.sum(axis=0))
    mean = shares.mean(axis=1)
    seasonal = (shares[:, :2].mean(axis=1) + mean) / np.maximum(
        1e-15, shares[:, -3:].mean(axis=1) + mean
    )
    log_ratio = np.log(np.clip(seasonal, 0.25, 4))
    # A product without matching titles receives a neutral multiplier.
    adjusted = base * np.exp(0.5 * (neighbors @ log_ratio))[:, None]
    return np.rint(adjusted * base.sum() / max(1, adjusted.sum()))
