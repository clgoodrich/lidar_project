"""List and download Penn Pilot historical aerial photos over 9t and the four random test tiles.

Source: Penn Pilot, Penn State / PASDA, public index service (PennPilot MapServer) and file server. Photos are
USDA contact prints at about 1:20,000, so a 9 inch frame covers about 4.6 km. The index gives one point per
photo. A photo is kept if its point is within 2,286 m (half a frame, per axis) of the area. The scans are NOT
georeferenced.

Outputs: data/_source/imagery/penn_pilot/penn_pilot_index_test_areas.csv and <era>/<scan>. Scans are gitignored.
Run: python notebooks/wellsight_v2/s1_build/_fetch_penn_pilot_aerials.py [--eras 1939,1950] [--list-only]
"""
import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/_source/imagery/penn_pilot"
API = ("https://services.pasda.psu.edu/server/rest/services/PennPilot/MapServer/{}/query?",
       "https://apps.pasda.psu.edu/arcgis/rest/services/PennPilot/MapServer/{}/query?")
LAYERS = {"1939": 0, "1950": 1, "1958": 2, "1968": 3}
HALF = 2286
AREAS = {"9t": (619500, 4593000, 624000, 4597500), "606605": (606000, 4605000, 607500, 4606500),
         "610608": (610500, 4608000, 612000, 4609500), "613602": (613500, 4602000, 615000, 4603500),
         "616597": (616500, 4597500, 618000, 4599000)}


def ask(layer, q):
    """Query the index, alternating hosts. The service throws occasional 500s."""
    for i in range(8):
        try:
            d = json.load(urllib.request.urlopen(API[i % 2].format(layer) + urllib.parse.urlencode(q), timeout=120))
            if "error" not in d:
                return d
            err = d["error"]
        except OSError as e:
            err = e
        time.sleep(3 * (i + 1))
    raise RuntimeError(err)


def index():
    rows = {}
    for era, layer in LAYERS.items():
        for area, (x0, y0, x1, y1) in AREAS.items():
            q = dict(f="json", where="1=1", geometry=f"{x0 - HALF},{y0 - HALF},{x1 + HALF},{y1 + HALF}",
                     geometryType="esriGeometryEnvelope", inSR=26917, outSR=26917, outFields="*")
            for f in ask(layer, q)["features"]:
                urls = re.findall(r"https?://[^\"<> ]+?\.(?:tif\.zip|tif|zip)", json.dumps(f["attributes"]))
                jpg = re.findall(r"https?://[^\"<>\ ]+?/px/era\d+/[^/\"<>\ ]+?\.jpg", json.dumps(f["attributes"]))
                name = Path((urls or jpg)[0]).name.split(".")[0]
                r = rows.setdefault((era, name), dict(era=era, photo=name, x=round(f["geometry"]["x"]),
                                                      y=round(f["geometry"]["y"]), areas=set(),
                                                      tif_url=urls[0] if urls else "", jpg_url=jpg[0] if jpg else ""))
                r["areas"].add(area)
    d = pd.DataFrame(rows.values())
    d["areas"] = d.areas.map(lambda s: " ".join(sorted(s)))
    return d.sort_values(["era", "photo"]).reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eras", default="1939")
    ap.add_argument("--list-only", action="store_true")
    ap.add_argument("--tif", action="store_true", help="full TIFF scans instead of 800 dpi JPEG")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    d = index()
    d.to_csv(OUT / "penn_pilot_index_test_areas.csv", index=False)
    print(d.groupby("era").agg(photos=("photo", "size"), with_tif=("tif_url", lambda s: (s != "").sum())))
    if a.list_only:
        return
    mid = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in AREAS.values()]
    d["dist"] = d.apply(lambda r: min(((r.x - x) ** 2 + (r.y - y) ** 2) ** 0.5 for x, y in mid), axis=1)
    for r in d[d.era.isin(a.eras.split(","))].sort_values("dist").itertuples():
        url = (r.tif_url or r.jpg_url).replace("http://", "https://")
        if not a.tif:        # same 800 dpi scan as JPEG, about 5 MB against 42 MB. The server gives ~30 KB/s
            url = re.sub(r"_photos_tif/([^/.]+)\.tif(\.zip)?$", r"_photos_jpg_800/\1.jpg", url)
        f = OUT / r.era / Path(url).name
        f.parent.mkdir(exist_ok=True)
        if f.exists():
            continue
        try:
            tmp = f.with_suffix(".part")
            with urllib.request.urlopen(url, timeout=180) as s, tmp.open("wb") as o:
                want = int(s.headers.get("Content-Length") or 0)
                while b := s.read(1 << 20):
                    o.write(b)
            if want and tmp.stat().st_size != want:
                raise OSError("short download")
            tmp.replace(f)
            print("ok", f.name, f.stat().st_size // 1_000_000, "MB", flush=True)
        except OSError as e:
            print("FAILED", url, e, flush=True)


if __name__ == "__main__":
    main()
