import json
import pandas as pd
from build import make_files, short
from evaluate import known_on
from ror.data import part_of
from ror.features import snapshot

T = pd.Timestamp


def complaints(*dates, model="FORD|EDGE", year=2020, part="ENGINE"):
    return pd.DataFrame([{"id": k, "make": model.split("|")[0], "model": model, "year": year, "part": part, "date": T(d), "miles": 1000, "fire": "N", "crash": "N"} for k, d in enumerate(dates)])


def recalls(*rows, model="FORD|EDGE", year=2020, part="ENGINE"):
    return pd.DataFrame([{"campaign": c, "model": model, "year": year, "part": part, "date": T(d), "defect": "X is recalling certain vehicles. The bolt may break."} for c, d in rows],
                        columns=["campaign", "model", "year", "part", "date", "defect"])


def investigations(*rows):
    d = pd.DataFrame([{"action": a, "model": "FORD|EDGE", "year": 2020, "part": "ENGINE", "date": T(o), "closed": T(c) if c else pd.NaT} for a, o, c in rows], columns=["action", "model", "year", "part", "date", "closed"])
    return d.astype({"date": "datetime64[ns]", "closed": "datetime64[ns]"})


def one(c, r, i=None, day="2024-12-01"):
    g = snapshot(c, r, investigations() if i is None else i, day)
    assert len(g) == 1
    return g.iloc[0]


def test_label_covers_exactly_the_next_year():
    c = complaints("2024-06-01")
    assert one(c, recalls(("A", "2024-12-01"))).recalled == 1
    assert one(c, recalls(("A", "2025-11-30"))).recalled == 1
    assert one(c, recalls(("A", "2025-12-01"))).recalled == 0
    assert one(c, recalls(("A", "2024-11-30"))).recalled == 0


def test_nothing_from_the_future_reaches_the_inputs():
    c, r, i = complaints("2024-06-01"), recalls(("A", "2023-01-01")), investigations(("I", "2024-01-01", None))
    a = one(c, r, i).drop("recalled")
    b = one(pd.concat([c, complaints("2024-12-01", "2025-03-01")]), pd.concat([r, recalls(("B", "2024-12-05"))]), pd.concat([i, investigations(("J", "2025-01-01", None))])).drop("recalled")
    assert a.equals(b)


def test_investigation_closed_later_counts_as_open_then():
    c = complaints("2024-06-01")
    assert one(c, recalls(), investigations(("I", "2024-01-01", "2025-02-01"))).inv_open == 1
    assert one(c, recalls(), investigations(("I", "2024-01-01", "2024-08-01"))).inv_open == 0


def test_only_the_same_part_counts():
    g = one(complaints("2024-06-01"), recalls(("A", "2025-01-10"), part="STEERING"))
    assert g.recalled == 0


def test_training_uses_only_finished_years():
    days = known_on("2024-12-01")
    assert days[-1] == "2023-12-01" and all(T(d) + pd.DateOffset(years=1) <= T("2024-12-01") for d in days)


def test_part_names_match_between_files():
    assert part_of("ENGINE AND ENGINE COOLING:ENGINE") == part_of("ENGINE") and part_of("FUEL/PROPULSION SYSTEM") == part_of("FUEL SYSTEM, GASOLINE") == "FUEL"


def test_short_text():
    assert short("Ford is recalling certain 2020 Edge vehicles. The bolt may break.") == "The bolt may break."
    assert len(short("A " + "word " * 200)) <= 233


def test_website_files(tmp_path):
    c, r = complaints(*["2024-06-01"] * 50), recalls(("20V001000", "2020-01-10"), ("24V002000", "2024-02-10"))
    g = snapshot(c, r, investigations(), "2024-12-01").assign(p=.2)
    makes = make_files(g, r, T("2024-12-01"), tmp_path / "cars")
    assert makes == {"FORD": ["Ford", "ford"]}
    s = (tmp_path / "cars" / "ford.js").read_text()
    row = json.loads(s[s.index("=") + 1:-2])["cars"]["EDGE"]["2020"]["ENGINE"]
    assert row == [.2, 50, 1, 0, ["24V002000", "20V001000"]]
