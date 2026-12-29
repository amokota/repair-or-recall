"""Read NHTSA complaints, recalls and investigations with one shared name for each part of the car."""
import re
import zipfile
from pathlib import Path
import pandas as pd

# first word of the NHTSA component name -> (key, plain name)
PARTS = {"ENGINE": "Engine", "ELECTRICAL": "Electrical system", "POWER": "Transmission and drivetrain", "AIR": "Air bags", "STEERING": "Steering",
         "SERVICE": "Brakes", "PARKING": "Parking brake", "FUEL": "Fuel system", "STRUCTURE": "Body and frame", "VEHICLE": "Speed control",
         "SUSPENSION": "Suspension", "FORWARD": "Collision warning and auto braking", "EXTERIOR": "Exterior lights", "VISIBILITY": "Windows, wipers and mirrors",
         "SEAT": "Seat belts", "SEATS": "Seats", "LANE": "Lane assist", "BACK": "Backup camera and sensors", "ELECTRONIC": "Stability control",
         "LATCHES": "Doors, locks and latches", "WHEELS": "Wheels", "TIRES": "Tires", "HYBRID": "Hybrid or electric drive"}


def part_of(component):
    return re.split(r"[ /,:]", str(component), maxsplit=1)[0]


def read(path, cols):
    with zipfile.ZipFile(path) as z:
        return pd.concat([pd.read_csv(z.open(n), sep="\t", header=None, usecols=list(cols), quoting=3, encoding="latin1", on_bad_lines="skip", dtype=str)
                          .rename(columns=cols) for n in z.namelist() if n.lower().endswith(".txt")], ignore_index=True)


def clean(d, dates):
    d = d[~d.year.isin(["9999"])].copy()
    d["year"] = pd.to_numeric(d.year, errors="coerce")
    for c in dates:
        d[c] = pd.to_datetime(d[c], format="%Y%m%d", errors="coerce")
    d["part"] = d.component.map(part_of)
    d["model"] = d.make.str.strip() + "|" + d.model.str.strip()
    d = d[d.part.isin(PARTS)].dropna(subset=["year", "model", dates[0]])
    return d.assign(year=d.year.astype(int)).drop(columns="component")


def load(folder="data"):
    f = Path(folder)
    cache = f / "tables.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    c = pd.concat([read(p, {0: "row", 1: "id", 3: "make", 4: "model", 5: "year", 6: "crash", 8: "fire", 11: "component", 16: "date", 17: "miles", 45: "kind"})
                   for p in sorted(f.glob("cmpl_*.zip"))], ignore_index=True)
    c = clean(c[c.kind == "V"], ["date"]).drop_duplicates(["id", "model", "year", "part"]).drop(columns=["row", "kind"])
    r = read(f / "rcl.zip", {1: "campaign", 2: "make", 3: "model", 4: "year", 6: "component", 10: "kind", 15: "date", 19: "defect"})
    r = clean(r[r.kind == "V"], ["date"]).drop_duplicates(["campaign", "model", "year", "part"]).drop(columns="kind")
    i = read(f / "inv.zip", {0: "action", 1: "make", 2: "model", 3: "year", 4: "component", 6: "date", 7: "closed"})
    i = clean(i, ["date", "closed"]).drop_duplicates(["action", "model", "year", "part"])
    pd.to_pickle((c, r, i), cache)
    return c, r, i
