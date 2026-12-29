"""One row per car model, year and part, using only what was known on a given day."""
import pandas as pd

KEY = ["model", "year", "part"]
NUM = ["n90", "n365", "n730", "nall", "growth", "fires", "crashes", "miles", "car_n365", "share", "model_n365", "age",
       "recalls_same", "recalls_model", "recalls_model_2y", "recalls_model_1y", "recalls_car", "recalls_make_1y", "inv_open", "inv_open_model", "inv_ever"]
CAT = ["make", "part"]


def snapshot(c, r, i, day, label=True):
    day = pd.Timestamp(day)
    p = c[(c.date < day) & (c.date >= day - pd.DateOffset(years=5)) & c.year.between(day.year - 15, day.year + 1)]
    ago = (day - p.date).dt.days
    g = pd.DataFrame({"n90": ago <= 90, "n365": ago <= 365, "n730": ago <= 730, "nall": True, "fires": p.fire == "Y", "crashes": p.crash == "Y"}).astype(int)
    g = g.join(p[KEY]).groupby(KEY).sum()
    g["miles"] = pd.to_numeric(p.miles, errors="coerce").groupby([p[k] for k in KEY]).median()
    g = g[g.n365 > 0].reset_index()
    g["make"] = g.model.str.split("|").str[0]
    g["growth"] = (g.n365 + 1) / (g.n730 - g.n365 + 1)
    g["car_n365"] = g.groupby(["model", "year"]).n365.transform("sum")
    g["share"] = g.n365 / g.car_n365
    g["model_n365"] = g.groupby(["model", "part"]).n365.transform("sum")
    g["age"] = day.year - g.year

    def count(table, keys, col):
        n = table.groupby(keys)[col].nunique().rename("n").reset_index()
        return g[keys].merge(n, on=keys, how="left").n.fillna(0).values

    old = r[r.date < day]
    y1, y2 = old[old.date >= day - pd.DateOffset(years=1)], old[old.date >= day - pd.DateOffset(years=2)]
    g["recalls_same"] = count(old, KEY, "campaign")
    g["recalls_model"] = count(old, ["model", "part"], "campaign")
    g["recalls_model_2y"] = count(y2, ["model", "part"], "campaign")
    g["recalls_model_1y"] = count(y1, ["model", "part"], "campaign")
    g["recalls_car"] = count(old, ["model", "year"], "campaign")
    g["recalls_make_1y"] = count(y1.assign(make=y1.model.str.split("|").str[0]), ["make", "part"], "campaign")
    known = i[i.date < day]
    is_open = known[known.closed.isna() | (known.closed >= day)]       # a later closing date is only used to know it was still open
    g["inv_open"], g["inv_open_model"], g["inv_ever"] = count(is_open, KEY, "action"), count(is_open, ["model", "part"], "action"), count(known, KEY, "action")
    if label:
        new = r[(r.date >= day) & (r.date < day + pd.DateOffset(years=1))]
        g["recalled"] = (count(new, KEY, "campaign") > 0).astype(int)
    return g
