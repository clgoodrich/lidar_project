"""One command from .laz to RRIM for a Western PA 1.5 km tile.

    1. find the tile and its 8 neighbours (--download rebuilds missing ones from AWS)
    2. _build_derivatives.py : DEM, the 7 model channels, features_<sfx>.tif, other layers
    3. _make_rrim.py         : RRIM (viewing only, not a model input)

Only a driver: all processing lives in those scripts, so there is one copy of it.

    python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605
    python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --download --with-extras
    python notebooks/wellsight_v2/s1_build/_run_lidar_to_rrim.py --tile 606605 --dry-run

Outputs: data/<tile>/derived/05/ (--out-dir changes it). An existing DEM there is
REUSED unless --overwrite is given; the layers derived from it are rewritten.
"""
from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
LAZ_DIR = ROOT / "data/_source/lidar/westernpa"
PREFIX = "USGS_LPC_PA_WesternPA_2019_D20_17T"
SIZE = 1500


def corner(tile: str) -> tuple[int, int]:
    """Lower-left corner of a tile id such as 606605 (EPSG:6346, 1,500 m grid)."""
    e_km, n_km = int(tile[:3]), int(tile[3:]) + 4000
    x, y = (math.ceil(k * 1000 / SIZE) * SIZE for k in (e_km, n_km))
    if (x // 1000, y // 1000) != (e_km, n_km):
        raise ValueError(f"{tile} is not a corner of the 1,500 m grid (did you mean "
                         f"{x // 1000:03d}{y // 1000 - 4000:03d}?)")
    return x, y


def usgs_name(x: int, y: int) -> str:
    """USGS name part, e.g. PG606605: MGRS 100 km square (UTM zone 17) + km."""
    col = "JKLMNPQR"[x // 100_000 - 1]
    row = "ABCDEFGHJKLMNPQRSTUV"[(y // 100_000) % 20]
    return f"{col}{row}{x // 1000:03d}{y // 1000 - 4000:03d}"


def laz_path(name: str) -> Path:
    return LAZ_DIR / f"{PREFIX}{name}.laz"


def environment() -> dict:
    """The current environment, with the pdal CLI findable."""
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    if not shutil.which("pdal"):
        for base in ("miniconda3", "anaconda3"):
            folder = Path.home() / base / "envs/lidar/Library/bin"
            if (folder / "pdal.exe").exists():
                # first, so another GDAL/PROJ on PATH cannot shadow conda's DLLs
                env["PATH"] = str(folder) + os.pathsep + env.get("PATH", "")
                break
        else:
            sys.exit("pdal CLI not found: put it on PATH (conda env 'lidar')")
    return env


def run(cmd: list, env: dict, dry: bool, check: bool = True) -> int:
    print("\n>", subprocess.list2cmdline([str(c) for c in cmd]), flush=True)
    if dry:
        return 0
    rc = subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env).returncode
    if rc and check:
        sys.exit(f"step failed (rc={rc})")
    return rc


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tile", required=True, help="six digits, e.g. 606605")
    ap.add_argument("--margin", type=float, default=100.0, help="metres around the tile (default 100)")
    ap.add_argument("--bbox", help="X0,Y0,X1,Y1 instead of tile + margin")
    ap.add_argument("--res", type=float, default=0.5)
    ap.add_argument("--out-dir", help="default: data/<tile>/derived/<res>")
    ap.add_argument("--download", action="store_true", help="rebuild missing tiles from the AWS copy")
    ap.add_argument("--overwrite", action="store_true", help="rebuild DEM/DSM/density/intensity too")
    ap.add_argument("--ml-only", action="store_true", help="model channels only (no RRIM)")
    ap.add_argument("--with-extras", action="store_true", help="also breach, fill, sink depth, SVF, geomorphons")
    ap.add_argument("--no-rrim", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not (len(a.tile) == 6 and a.tile.isdigit()):
        ap.error("--tile must be six digits")

    venv = ROOT / ".venv/Scripts/python.exe"
    py = venv if venv.exists() else Path(sys.executable)
    env = environment()

    x, y = corner(a.tile)
    centre = usgs_name(x, y)
    names = [usgs_name(x + dx, y + dy) for dx in (-SIZE, 0, SIZE) for dy in (-SIZE, 0, SIZE)]

    missing = [n for n in names if not laz_path(n).exists()]
    if missing and a.download:
        # an import error must not look like "that tile does not exist"
        run([py, "-c", "import laspy, lazrs, pyproj, requests, numpy"], env, a.dry_run)
        # a tile may not exist at all (water, survey edge), so a failure here is not fatal
        run([py, ROOT / "tools/fetch_lidar_aws_pa.py", "--tiles",
             ",".join("17T" + n for n in missing)], env, a.dry_run, check=False)
        missing = [n for n in names if not laz_path(n).exists()]
    if laz_path(centre) in [laz_path(n) for n in missing] and not a.dry_run:
        sys.exit(f"the tile itself is missing: {laz_path(centre)} (try --download)")
    if missing:
        print(f"WARNING: {len(missing)} of 9 tiles absent, the margin may have gaps: {missing}")
    tiles = [laz_path(n) for n in names if n not in missing or a.dry_run]

    if a.bbox:
        bbox = a.bbox
    else:
        m = a.margin
        bbox = ",".join(f"{v:.2f}" for v in (x - m, y - m, x + SIZE + m, y + SIZE + m))
    tag = "05" if a.res == 0.5 else f"{a.res:g}m"
    sfx = f"{a.tile}_{tag}"
    out_dir = Path(a.out_dir) if a.out_dir else ROOT / "data" / a.tile / "derived" / tag
    if (out_dir / f"dem_{sfx}.tif").exists() and not a.overwrite:
        print(f"NOTE: reusing the DEM already in {out_dir} (--overwrite rebuilds it)")

    cmd = [py, HERE / "_build_derivatives.py", "--tiles", ",".join(str(t) for t in tiles),
           "--bbox", bbox, "--res", f"{a.res:g}", "--suffix", sfx, "--out-dir", out_dir]
    cmd += ["--ml-only"] * a.ml_only + ["--with-extras"] * a.with_extras + ["--overwrite"] * a.overwrite
    run(cmd, env, a.dry_run)

    if not (a.ml_only or a.no_rrim):
        argv = ["--tile", a.tile, "--suffix", tag, "--dir", str(ROOT / out_dir)]
        if not a.dry_run and Path(sys.executable).resolve() == py.resolve():
            import _make_rrim                      # same interpreter: skip a Python start
            _make_rrim.main(argv)
        else:
            run([py, HERE / "_make_rrim.py", *argv], env, a.dry_run)
    print(f"\nfeatures: {out_dir / f'features_{sfx}.tif'}")


if __name__ == "__main__":
    main()
