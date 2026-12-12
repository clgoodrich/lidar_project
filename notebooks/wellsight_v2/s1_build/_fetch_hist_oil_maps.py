"""Download the historic oil-region maps listed in docs/iterations/history_oil_maps_inventory_venango.md.

Sources: (1) Library of Congress, Geography and Map Division (loc.gov JSON API). Rights: "free to use and reuse unless a
Rights Advisory statement is present"; each map's statement is kept in the manifest. For every sheet (resource) of an item it
saves the full-resolution JPEG 2000 service copy (about 20-30 MB, readable by GDAL for georeferencing) and a 25% JPEG preview.
The ~300 MB TIFF masters are NOT fetched (use --tif if ever needed; large-file rule applies, data/_source/** is git-ignored).

(2) David Rumsey Map Collection (IIIF; licence CC BY-NC-SA 3.0, credit "David Rumsey Map Collection, David Rumsey Map Center,
Stanford Libraries"). The server returns at most 1536 px per request, so each image is stitched from 1536 px tiles at full size.
Items: data/_source/reference/hist_oil_maps/rumsey/rumsey_items.csv (whole 1865 Beers oil-region atlas, Howe 1866, Hunt 1865, etc.)

Output: data/_source/reference/hist_oil_maps/loc/<loc_id>_<sheet>.jp2 / _preview.jpg, manifest hist_oil_maps_manifest_loc.csv
        data/_source/reference/hist_oil_maps/rumsey/<rumsey_id>.jpg, manifest hist_oil_maps_manifest_rumsey.csv
Run:    python notebooks/wellsight_v2/s1_build/_fetch_hist_oil_maps.py [--source loc|rumsey|all]
Safe to rerun: finished files (size checked against the server) are skipped.
"""
import argparse
import csv
import io
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/_source/reference/hist_oil_maps/loc"
UA = {"User-Agent": "research-map-fetch/1.0"}

# loc id: why it is wanted (areas: 9t = Allegheny/President twps; 606605, 610608 = Cherrytree (+Titusville); 613602 = Oil Creek twp; 616597 = Cornplanter)
LOC = {
    "2012590194": "Lloyd 1864, Cornplanter/Cherrytree/Allegheny twps, Pithole Creek: 9t, 606605, 610608, 616597",
    "2012590190": "1864 survey of President, Porcupine and Redfield Petroleum Co. lands, President twp: 9t",
    "2012592215": "1864 map of the oil district, Venango, Crawford and Warren counties: regional",
    "2012592214": "Hunt 1865, Venango County oil regions: county",
    "90685292": "1865 map of the oil region of Pennsylvania: regional",
    "2012592026": "1865 plan of Allegheny Township: 9t",
    "2012592023": "Beers, Ellis & Soule 1865, map of Venango Co.: county, landowners",
    "2012590195": "1865 map of Crawford Co.: 610608 (Titusville)",
    "2012592218": "1866 oil region of Venango County: county",
    "2012592216": "1890 map of Cornplanter Township: 616597",
    "2012592217": "1890 map of Cornplanter Township (second edition): 616597",
    "2012592022": "1857 map of Venango County, pre-boom baseline: county",
    "75696545": "1896 bird's-eye view of Titusville: 610608 urban part",
}


def get(url, tries=8):
    for n in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(min(2 ** n, 60))
    raise last


def get_json(url, tries=8):
    """JSON with retries: a cut-off response (IncompleteRead) is retried, not fatal."""
    for n in range(tries):
        try:
            with get(url) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(min(2 ** n, 60))
    raise last


def fetch(url, dest, size=None):
    if dest.exists() and (size is None or dest.stat().st_size == size):
        return "skip"
    tmp = dest.with_name(dest.name + ".part")
    for n in range(8):
        try:
            with get(url) as r, open(tmp, "wb") as f:
                while b := r.read(1 << 20):
                    f.write(b)
            if size and tmp.stat().st_size != size:
                raise OSError(f"short file {tmp.stat().st_size} of {size}")
            tmp.replace(dest)
            return "ok"
        except Exception as e:  # noqa: BLE001
            print("   retry", dest.name, e, flush=True)
            time.sleep(min(2 ** n, 60))
    return "FAILED"


RUMSEY = ROOT / "data/_source/reference/hist_oil_maps/rumsey"
IIIF = "https://www.davidrumsey.com/luna/servlet/iiif/"


def rumsey():
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    rows = []
    for it in csv.DictReader(open(RUMSEY / "rumsey_items.csv", encoding="utf-8")):
        rid = it["rumsey_id"]
        dest = RUMSEY / f"{rid.replace('~', '_')}.jpg"
        info = get_json((f"{IIIF}{rid}/info.json"))
        W, H = info["width"], info["height"]
        meta = {}
        try:
            man = get_json((f"{IIIF}m/{rid}/manifest"))
            for m in man["sequences"][0]["canvases"][0]["metadata"]:
                meta.setdefault(m["label"], re.sub(r"<[^>]+>", " ", str(m["value"])))
        except Exception as e:  # noqa: BLE001
            print("   no manifest", rid, e, flush=True)
        status = "skip"
        if not dest.exists():
            canvas = Image.new("RGB", (W, H), "white")
            T = 1536
            for y in range(0, H, T):
                for x in range(0, W, T):
                    w, h = min(T, W - x), min(T, H - y)
                    with get(f"{IIIF}{rid}/{x},{y},{w},{h}/{w},{h}/0/default.jpg") as r:
                        tile = Image.open(io.BytesIO(r.read())).convert("RGB")
                    if tile.size != (w, h):
                        raise OSError(f"tile {x},{y} came back {tile.size}, wanted {(w, h)}")
                    canvas.paste(tile, (x, y))
            tmp = dest.with_name(dest.name + ".part")
            canvas.save(tmp, "JPEG", quality=92)
            tmp.replace(dest)
            status = "ok"
        rows.append(dict(rumsey_id=rid, label=it["label"], width=W, height=H, date=meta.get("Date", ""),
                         author=meta.get("Author", ""), scale=meta.get("Scale 1", ""), full_title=meta.get("Full Title", "")[:300],
                         pub_title=meta.get("Pub Title", "")[:200], note=meta.get("Note", "")[:300], list_no=meta.get("List No", ""),
                         sid_download=re.search(r"https?://\S+?\.sid", meta.get("Download 1", "") or "") and
                         re.search(r"https?://\S+?\.sid", meta.get("Download 1", "")).group(0) or "",
                         licence="CC BY-NC-SA 3.0, David Rumsey Map Collection", status=status))
        print(rid, status, W, H, it["label"][:60], flush=True)
    with open(RUMSEY / "hist_oil_maps_manifest_rumsey.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"rumsey done: {len(rows)} items")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tif", action="store_true", help="also fetch the ~300 MB TIFF masters")
    ap.add_argument("--source", choices=["loc", "rumsey", "all"], default="all")
    a = ap.parse_args()
    if a.source in ("rumsey", "all"):
        rumsey()
    if a.source == "rumsey":
        return
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for lid, why in LOC.items():
        d = get_json((f"https://www.loc.gov/item/{lid}/?fo=json"))
        it = d["item"]
        rights = re.sub(r"<[^>]+>", " ", " ".join(it.get("rights_advisory") or it.get("rights") or [])).split("Credit Line")[0].strip()
        for s, res in enumerate(d.get("resources", [])):
            files = [f for grp in res.get("files", []) for f in grp]
            jp2 = [f for f in files if f.get("mimetype") == "image/jp2"]
            prev = [f for f in files if f.get("mimetype") == "image/jpeg" and "pct:25" in f.get("url", "")]
            tif = [f for f in files if f.get("mimetype") == "image/tiff"]
            stem = f"{lid}_{s}"
            st = {}
            if jp2:
                st["jp2"] = fetch(jp2[0]["url"], OUT / f"{stem}.jp2", jp2[0].get("size"))
            if prev:
                st["preview"] = fetch(prev[0]["url"], OUT / f"{stem}_preview.jpg")
            if a.tif and tif:
                st["tif"] = fetch(tif[0]["url"], OUT / f"{stem}.tif", tif[0].get("size"))
            rows.append(dict(loc_id=lid, sheet=s, title=it.get("title"), date=it.get("date"), why=why,
                             width=jp2[0].get("width") if jp2 else "", height=jp2[0].get("height") if jp2 else "",
                             jp2_url=jp2[0]["url"] if jp2 else "", tif_url=tif[0]["url"] if tif else "",
                             item_url=f"https://www.loc.gov/item/{lid}/", rights=rights[:300], status=json.dumps(st)))
            print(lid, s, it.get("date"), st, (it.get("title") or "")[:70], flush=True)
    with open(OUT / "hist_oil_maps_manifest_loc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if "FAILED" in r["status"]]
    print(f"done: {len(rows)} sheets, {len(bad)} with a failed file")


if __name__ == "__main__":
    main()
