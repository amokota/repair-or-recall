"""Score every car and part as of the newest data and write one small file per make for the website."""
import json
import re
import shutil
from pathlib import Path
import pandas as pd
from evaluate import DAYS, known_on
from ror.data import PARTS, load
from ror.features import KEY, snapshot
from ror.model import RecallModel

MIN_MAKE = 40          # owner complaints in the last year needed to list a make


def short(text, n=230):
    """Drop the opening 'X is recalling certain ... vehicles.' and keep what is wrong, cut at a word."""
    t = " ".join(str(text).encode("latin1", "ignore").decode("utf8", "ignore").split())
    t = re.sub(r"^.*?\bvehicles?(?: equipped with [^.]*| manufactured [^.]*)?\.\s+(?=[A-Z])", "", t, count=1) or t
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;.") + "..."


def nice(name):
    if name == "KIA":
        return "Kia"
    return name if len(name) <= 3 or re.search(r"\d", name) else name.title()


def make_files(now, r, day, folder):
    """`now` is the scored snapshot, `r` all recalls."""
    recent = r[r.year.between(day.year - 15, day.year + 1)].assign(make=lambda d: d.model.str.split("|").str[0])
    makes = now.groupby("make").n365.sum()
    makes = sorted(makes[makes >= MIN_MAKE].index)
    shutil.rmtree(folder, ignore_errors=True)
    Path(folder).mkdir(parents=True)
    for m in makes:
        cars, camp = {}, {}

        def slot(model, year, part):
            return cars.setdefault(model.split("|")[1], {}).setdefault(str(year), {}).setdefault(part, [None, 0, 0, 0, []])
        for t in now[now.make == m].itertuples():
            slot(t.model, t.year, t.part)[:4] = [round(float(t.p), 3), int(t.n365), int(t.recalls_model_2y), int(t.inv_open)]
        for t in recent[recent.make == m].sort_values("date", ascending=False).itertuples():
            slot(t.model, t.year, t.part)[4].append(t.campaign)
            camp[t.campaign] = [str(t.date.date()), short(t.defect)]
        text = json.dumps({"cars": cars, "recalls": camp}, separators=(",", ":"), ensure_ascii=True)
        name = re.sub(r"[^A-Z0-9]+", "-", m).strip("-").lower()
        (Path(folder) / f"{name}.js").write_text(f"CARS[{json.dumps(m)}]={text};\n", encoding="ascii")
    return {m: [nice(m), re.sub(r"[^A-Z0-9]+", "-", m).strip("-").lower()] for m in makes}


if __name__ == "__main__":
    c, r, i = load()
    day = c.date.max() + pd.Timedelta(days=1)
    train = [snapshot(c, r, i, d) for d in known_on(day)]
    now = snapshot(c, r, i, day, label=False)
    now["p"] = RecallModel("logit").fit(train).predict(now)
    makes = make_files(now, r, day, "site/cars")
    metrics = json.load(open("reports/metrics.json"))
    last = metrics["2025-12-01"]
    info = {"day": str(c.date.max().date()), "makes": makes, "parts": PARTS, "check": last, "bands": metrics["three_years_together"]}
    Path("site/info.js").write_text("const INFO=" + json.dumps(info, separators=(",", ":")) + ",CARS={};\n", encoding="utf8")
    size = [f.stat().st_size for f in Path("site/cars").glob("*.js")]
    print(len(makes), "makes,", sum(size) // 1024, "KB in all, largest", max(size) // 1024, "KB; bands", pd.cut(now.p, [0, .05, .15, 1]).value_counts().tolist())
    print(now.sort_values("p", ascending=False).head(12)[KEY + ["n365", "recalls_model_2y", "inv_open", "p"]].round(2).to_string())
