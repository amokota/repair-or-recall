"""Download the public NHTSA files (about 220 MB) into data/."""
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://static.nhtsa.gov/odi/ffdd/"
FILES = {"cmpl_2015-2019.zip": "cmpl/COMPLAINTS_RECEIVED_2015-2019.zip", "cmpl_2020-2024.zip": "cmpl/COMPLAINTS_RECEIVED_2020-2024.zip",
         "cmpl_2025-2026.zip": "cmpl/COMPLAINTS_RECEIVED_2025-2026.zip", "rcl.zip": "rcl/FLAT_RCL_POST_2010.zip", "inv.zip": "inv/FLAT_INV.zip"}


def get(item):
    name, path = item
    part = Path("data") / (name + ".part")
    urllib.request.urlretrieve(BASE + path, part)
    part.replace(Path("data") / name)
    return name


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        for n in ex.map(get, FILES.items()):
            print("ok", n)
