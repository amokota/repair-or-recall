"""Stand on a past day, predict the next year, compare with what happened. Writes reports/metrics.json.

The model type and training period were chosen on December 2023 and 2024 only. An early test of the idea had already looked at 2025.
"""
import json
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score as auc
from ror.data import load
from ror.features import snapshot
from ror.model import RecallModel

DAYS = [f"{y}-{m}-01" for y in range(2018, 2026) for m in ("06", "12")]
BANDS = [0, .05, .15, 1]


def known_on(day):
    """Snapshots whose following year was already over on `day`."""
    return [d for d in DAYS if pd.Timestamp(d) + pd.DateOffset(years=1) <= pd.Timestamp(day)]


def rule(tr, te, cols=("recalls_model_2y", "age")):
    """The strongest two-fact table a person could use without a model."""
    def cell(d):
        return d[cols[0]].clip(upper=3).astype(int) * 100 + d[cols[1]].clip(0, 15).astype(int)
    rate = tr.recalled.groupby(cell(tr)).agg(["sum", "count"])
    return cell(te).map((rate["sum"] + 50 * tr.recalled.mean()) / (rate["count"] + 50)).fillna(tr.recalled.mean())


def check(snaps, day):
    train, te = [snaps[d] for d in known_on(day)], snaps[day]
    p, y = RecallModel("logit").fit(train).predict(te), te.recalled
    trees, simple = RecallModel().fit(train).predict(te), rule(pd.concat(train), te)
    fresh, band, order = te.recalls_same == 0, pd.cut(p, BANDS, labels=["low", "raised", "high"]), np.argsort(-p)
    return {"cars_and_parts": len(te), "recalled_pct": 100 * y.mean(), "auc_model": auc(y, p), "auc_trees": auc(y, trees), "auc_two_fact_rule": auc(y, simple),
            "auc_more_complaints_rule": auc(y, te.n365), "average_precision_model": average_precision_score(y, p), "average_precision_two_fact_rule": average_precision_score(y, simple),
            "auc_never_recalled_before": auc(y[fresh], p[fresh]), "top_500_recalled_pct": 100 * y.values[order[:500]].mean(), "top_500_rule_recalled_pct": 100 * y.values[np.argsort(-simple.values)[:500]].mean(),
            "bands": {b: {"cars_and_parts": int((band == b).sum()), "predicted_pct": 100 * p[band == b].mean(), "recalled_pct": 100 * y[band == b].mean(),
                          "share_of_complaints_pct": 100 * te.n365[band == b].sum() / te.n365.sum(), "share_of_recalls_caught_pct": 100 * y[band == b].sum() / y.sum()} for b in ["low", "raised", "high"]},
            "complaints_with_an_earlier_recall_pct": 100 * te.n365[~fresh].sum() / te.n365.sum()}


if __name__ == "__main__":
    c, r, i = load()
    snaps = {d: snapshot(c, r, i, d) for d in DAYS}
    out = {d: check(snaps, d) for d in ("2023-12-01", "2024-12-01", "2025-12-01")}
    pooled = {}
    for b in ("low", "raised", "high"):
        n = sum(o["bands"][b]["cars_and_parts"] for o in out.values())
        pooled[b] = {"cars_and_parts": n, "recalled_pct": sum(o["bands"][b]["recalled_pct"] * o["bands"][b]["cars_and_parts"] for o in out.values()) / n}
    n = sum(o["cars_and_parts"] for o in out.values())
    pooled["all"] = {"cars_and_parts": n, "recalled_pct": sum(o["recalled_pct"] * o["cars_and_parts"] for o in out.values()) / n}
    out["three_years_together"] = pooled
    out = json.loads(json.dumps(out), parse_float=lambda x: round(float(x), 3))
    json.dump(out, open("reports/metrics.json", "w"), indent=2)
    print(json.dumps(out["2025-12-01"], indent=1))
    print({d: {k: v for k, v in o.items() if "auc" in k or "top" in k or "average" in k} for d, o in out.items() if d[0] == "2"})
    print(out["three_years_together"])
