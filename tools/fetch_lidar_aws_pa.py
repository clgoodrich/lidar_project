"""Rebuild USGS 3DEP Western PA 2019 (D20) 1.5 km LAZ tiles from the public copy on AWS (usgs-lidar-public/PA_WesternPA_2_2019, EPT, EPSG:3857).
Why: rockyweb.usgs.gov is rate limited (HTTP 429) and gave 0.06-0.5 MB/s; the AWS copy gave about 2 MB/s.
Usage: py tools/fetch_lidar_aws_pa.py --urls data/_source/reference/sgl72/sgl72_lidar_tiles.csv   (needs Python with laspy, pyproj, requests: use `py`)
       py tools/fetch_lidar_aws_pa.py --tiles 17TPF634569,17TPF634566
Method (adapted from C:/Users/colto/Documents/GitHub/game/tools/fetch_lidar_aws.py): each tile's point count and extent come from the first 375 bytes of the USGS
LAZ header (HTTP Range request). The tile is cut out of the octree nodes, converted back to EPSG:6346 (the project CRS), rounded to the survey's 0.01 m,
and saved ONLY if the number of points equals USGS's own count. Fields not in the AWS copy (scanner_channel) are left 0; points are in time order.
Verified 2026-12-09 against the USGS original of 17TPF634569 (17,067,160 points, matched in GPS-time/XYZ order): X, Y, Z, intensity, classification,\nflags, scan angle, user data, point source and GPS time equal on 100% of points. KNOWN LOSSES: scanner_channel is 0 (original 1-2); return_number and\nnumber_of_returns of 8 or more wrap to 0-7 in the AWS copy (942 and 6,944 points in that tile, 0.006% / 0.04%), so a 0 there means 8+.
Safe to stop and rerun: finished tiles and downloaded nodes (--cache) are kept.
"""
import argparse, csv, json, re, struct, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import laspy, numpy as np, pyproj, requests
from laspy.vlrs.vlrlist import VLRList

ROOT = Path(__file__).resolve().parents[1]
EPT = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/PA_WesternPA_2_2019/"
USGS = ("https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PA_WesternPA_2019_D20/PA_WesternPA_2_2019/LAZ/"
        "USGS_LPC_PA_WesternPA_2019_D20_%s.laz")
X0, Y0, WIDTH = -8965171, 4889038, 203256.0   # ept.json bounds of PA_WesternPA_2_2019

ap = argparse.ArgumentParser()
ap.add_argument("--urls", help="CSV with a url column (e.g. sgl72_lidar_tiles.csv); only WesternPA_2019 rows are used")
ap.add_argument("--tiles", help="comma list like 17TPF634569")
ap.add_argument("--out", default=str(ROOT / "data/_source/lidar/westernpa"))
ap.add_argument("--cache", default=str(ROOT / "data/_source/lidar/_aws_cache"))   # under data/_source/**, already gitignored
ap.add_argument("--like", default=str(ROOT / "data/_source/lidar/westernpa/USGS_LPC_PA_WesternPA_2019_D20_17TPF604590.laz"), help="an original tile, for the CRS record")
ap.add_argument("--jobs", type=int, default=8)
a = ap.parse_args()
out, cache = Path(a.out), Path(a.cache)
cache.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
LAZ_BACKEND = (laspy.LazBackend.LazrsParallel if laspy.LazBackend.LazrsParallel.is_available()
               else laspy.LazBackend.detect_available()[0])
to_web = pyproj.Transformer.from_crs(6346, 3857, always_xy=True)
to_utm = pyproj.Transformer.from_crs(3857, 6346, always_xy=True)
local, lock = threading.local(), threading.Lock()
got_b, t0 = 0, time.time()
a.size = 1500


def get(url, name):
    """Download once into the cache and return the path."""
    global got_b
    p = cache / name
    if p.exists():
        return p
    for n in range(12):
        try:
            if not hasattr(local, "s"):
                local.s = requests.Session()
            r = local.s.get(url, timeout=60)
            r.raise_for_status()
            if len(r.content) != int(r.headers.get("Content-Length", len(r.content))):
                raise OSError("short read")
            tmp = p.with_name(p.name + f".{threading.get_ident()}.part")
            tmp.write_bytes(r.content)
            tmp.replace(p)
            with lock:
                got_b += len(r.content)
            return p
        except (requests.RequestException, OSError):
            local.__dict__.pop("s", None)
            if n == 11:
                raise
            time.sleep(min(2 ** n, 60))


hier = {}


def nodes(pool, x_min, x_max, y_min, y_max):
    """Every octree node that can hold points of the tile (extent in EPSG:6346)."""
    x, y = to_web.transform([x_min, x_max, x_min, x_max], [y_min, y_min, y_max, y_max])
    x0, x1, y0, y1 = min(x) - 3, max(x) + 3, min(y) - 3, max(y) + 3
    found, todo = [], ["0-0-0-0"]
    while todo:
        new = [k for k in todo if k not in hier]
        for k, p in zip(new, pool.map(lambda k: get(f"{EPT}ept-hierarchy/{k}.json", f"h{k}.json"), new)):
            hier[k] = [(q, v, *map(int, q.split("-")[:3])) for q, v in json.loads(p.read_text()).items()]
        nxt = []
        for k in todo:
            for q, v, d, i, j in hier[k]:
                w = WIDTH / 2 ** d
                if X0 + i * w <= x1 and X0 + (i + 1) * w >= x0 and Y0 + j * w <= y1 and Y0 + (j + 1) * w >= y0:
                    if v == -1:
                        nxt.append(q)
                    elif v > 0:
                        found.append(q)
        todo = nxt
    return found


def build(e, n, paths, want, final):
    """Cut the tile out of the nodes; returns the number of points (saved only when it equals `want`)."""
    with laspy.open(a.like) as f:
        like = f.header
    hd = laspy.LasHeader(point_format=6, version="1.4")
    hd.scales, hd.offsets = like.scales, like.offsets
    hd.vlrs.extend(v for v in like.vlrs if v.user_id == "LASF_Projection")
    # 2026-12-09: the WesternPA originals keep the CRS WKT in an EVLR, not a VLR; without this the tile had no CRS
    hd.evlrs = VLRList(v for v in (like.evlrs or []) if v.user_id == "LASF_Projection")
    hd.global_encoding.wkt = True
    hd.global_encoding.gps_time_type = like.global_encoding.gps_time_type
    parts = []
    wx, wy = to_web.transform([e, e + a.size, e, e + a.size], [n, n, n + a.size, n + a.size])
    for p in paths:
        s = laspy.read(p, laz_backend=LAZ_BACKEND)
        sx, sy = np.asarray(s.x), np.asarray(s.y)
        # cheap cut in the node's own CRS first; reprojection is the slow step
        near = (sx >= min(wx) - 3) & (sx <= max(wx) + 3) & (sy >= min(wy) - 3) & (sy <= max(wy) + 3)
        if not near.any():
            continue
        s = s[near]
        x, y = to_utm.transform(sx[near], sy[near])
        X, Y = np.rint(x * 100).astype(np.int64), np.rint(y * 100).astype(np.int64)   # whole cm, as the survey stores them
        m = (X >= e * 100) & (X < (e + a.size) * 100) & (Y >= n * 100) & (Y < (n + a.size) * 100)
        if not m.any():
            continue
        r = laspy.ScaleAwarePointRecord.zeros(int(m.sum()), header=hd)
        r["X"], r["Y"], r["Z"] = X[m], Y[m], np.rint(np.asarray(s.z)[m] * 100).astype(np.int64)
        for k in ("intensity", "return_number", "number_of_returns", "scan_direction_flag", "edge_of_flight_line", "classification",
                  "user_data", "point_source_id", "gps_time"):
            r[k] = np.asarray(s[k])[m]
        dims = set(s.point_format.dimension_names)
        flags = np.asarray(s["ClassFlags"])[m].astype(np.uint8)
        for bit, k in enumerate(("synthetic", "key_point", "withheld", "overlap")):
            r[k] = (flags >> bit) & 1
        if "ScanChannel" in dims:
            r["scanner_channel"] = np.asarray(s["ScanChannel"])[m]
        r["scan_angle"] = np.rint(np.asarray(s["scan_angle_rank"])[m] / 0.006).astype(np.int16)
        parts.append(r.array)
    if not parts:
        return 0
    pts = np.concatenate(parts)
    if len(pts) != want:
        return len(pts)
    pts = pts[np.argsort(pts["gps_time"], kind="stable")]
    tmp = final.with_name(final.name + ".part")
    with laspy.open(tmp, mode="w", header=hd, do_compress=True, laz_backend=LAZ_BACKEND) as w:
        w.write_points(laspy.ScaleAwarePointRecord(pts, hd.point_format, hd.scales, hd.offsets))
        w.write_evlrs(hd.evlrs)      # the CRS WKT; the writer does not do this by itself
    tmp.replace(final)
    return len(pts)




def header(tile):
    """Grid corner, true extent and point count of the USGS tile from its first 375 header bytes."""
    for n in range(12):
        try:
            r = requests.get(USGS % tile, headers={"Range": "bytes=0-374"}, timeout=60)
            r.raise_for_status()
            b = r.content
            mx, nx, my, ny = struct.unpack("<4d", b[179:211])
            # A partial tile (water, project edge) does not start on the grid, so snap
            # the corner to the 1,500 m grid and keep the true extent for the node search.
            # 1e-4, not 0.01: coordinates are in whole cm, so +0.01 would push x.99 into the next tile
            e, n_ = (int((v + 1e-4) // a.size) * a.size for v in (nx, ny))
            return e, n_, (nx, mx, ny, my), struct.unpack("<Q", b[247:255])[0]
        except (requests.RequestException, struct.error):
            time.sleep(min(2 ** n, 30))
    raise OSError("no header for " + tile)


if a.tiles:
    tiles = a.tiles.split(",")
else:
    with open(a.urls) as f:
        found = [re.search(r"_(17T\w+)\.laz", r["url"]) for r in csv.DictReader(f) if "WesternPA_2019" in r["url"]]
    tiles = [m.group(1) for m in found if m]
tiles = [t for t in tiles if not (out / f"USGS_LPC_PA_WesternPA_2019_D20_{t}.laz").exists()]
print(len(tiles), "tiles to build:", tiles, flush=True)
bad, ok = [], 0
with ThreadPoolExecutor(a.jobs) as pool:
    for t in tiles:
        e, n, extent, want = header(t)
        try:
            ps = list(pool.map(lambda k: get(f"{EPT}ept-data/{k}.laz", k + ".node"), nodes(pool, *extent)))
            m = build(e, n, ps, want, out / f"USGS_LPC_PA_WesternPA_2019_D20_{t}.laz")
        except Exception as ex:
            m = repr(ex)
        good = m == want
        ok += good
        if not good:
            bad.append(t)
        print(f"{ok}/{len(tiles)} {t} {'ok' if good else 'FAILED'}: {m} points, USGS {want}; {got_b / 1e9:.2f} GB, "
              f"{got_b / 1e6 / (time.time() - t0):.2f} MB/s", flush=True)
print(f"finished: {ok} ok, {len(bad)} failed {bad}, {(time.time() - t0) / 60:.0f} min")
sys.exit(1 if bad else 0)
