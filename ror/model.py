"""Chance of a new recall within a year. Two candidates: boosted trees and a plain logistic regression."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .features import CAT, NUM

SMOOTH = 100


def group_rates(d, prior):
    out = {}
    for c in CAT:
        g = d.groupby(c).recalled.agg(["sum", "count"])
        out[c] = (g["sum"] + SMOOTH * prior) / (g["count"] + SMOOTH)
    return out


def matrix(d, rates, prior, skip=()):
    x = d[[n for n in NUM if n not in skip]].astype(float).copy()
    x["miles"] = x.miles.fillna(-1) if "miles" in x else -1
    for c in CAT:
        x[c + "_rate"] = d[c].map(rates[c]).astype(float).fillna(prior).values
    return x


class RecallModel:
    def __init__(self, kind="trees", skip=(), leaf=60, rate=.04, rounds=200):
        self.kind, self.skip, self.leaf, self.rate, self.rounds = kind, skip, leaf, rate, rounds

    def fit(self, snaps):
        """`snaps` is a list of snapshots, oldest first. Make and part rates for one snapshot come from the others."""
        d = pd.concat(snaps, ignore_index=True)
        self.prior = float(d.recalled.mean())
        xs = []
        for k, s in enumerate(snaps):
            rest = [t for j, t in enumerate(snaps) if j != k]
            xs.append(matrix(s, group_rates(pd.concat(rest) if rest else s, self.prior), self.prior, self.skip))
        x, y = pd.concat(xs, ignore_index=True), d.recalled
        self.rates = group_rates(d, self.prior)
        if self.kind == "trees":
            self.m = [HistGradientBoostingClassifier(max_iter=self.rounds, learning_rate=self.rate, max_leaf_nodes=15, min_samples_leaf=self.leaf,
                                                     l2_regularization=5, early_stopping=False, random_state=s, max_features=.5).fit(x, y) for s in range(3)]
        else:
            self.m = [make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(self._log(x), y)]
        return self

    @staticmethod
    def _log(x):
        return np.sign(x) * np.log1p(x.abs())

    def predict(self, d):
        x = matrix(d, self.rates, self.prior, self.skip)
        x = x if self.kind == "trees" else self._log(x)
        return np.mean([m.predict_proba(x)[:, 1] for m in self.m], axis=0)
