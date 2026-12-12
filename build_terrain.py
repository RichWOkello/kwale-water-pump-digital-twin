"""Build the offline Kwale elevation grids and CC0 texture bundle."""
import base64
import csv
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "data" / "raw" / "terrain"
TILE = "https://elevation-tiles-prod.s3.amazonaws.com/skadi/S05/S05E039.hgt.gz"
SITES = ("B/63/14", "A/01/12", "A/01/09", "A/01/15")
SIZE = 65
STEP = 30
TEXTURES = {"ground": "red_laterite_soil_stones", "concrete": "granular_concrete"}


def get(url, file):
    if not file.exists():
        with urlopen(Request(url, headers={"User-Agent": "KwaleWaterPump/2.1"}), timeout=40) as response:
            file.write_bytes(response.read())
    return file.read_bytes()


def grid_for_site(elevation, latitude, longitude):
    """Resample the HGT nodes onto a small site-centred metre grid, north first."""
    offset = (np.arange(SIZE) - SIZE // 2) * STEP
    metres_per_degree = np.pi * 6_371_008.8 / 180
    latitudes = latitude - offset / metres_per_degree
    longitudes = longitude + offset / (metres_per_degree * np.cos(np.radians(latitude)))
    rows = (-4 - latitudes) * (len(elevation) - 1)
    cols = (longitudes - 39) * (len(elevation) - 1)
    i, j = np.floor(rows).astype(int), np.floor(cols).astype(int)
    if (i.min() < 0 or j.min() < 0 or i.max() >= len(elevation) - 1
            or j.max() >= len(elevation) - 1):
        raise ValueError("A site falls outside the source tile")
    a, b = (rows - i)[:, None], (cols - j)[None, :]
    corners = [elevation[np.ix_(i + row, j + col)] for row, col in ((0, 0), (0, 1), (1, 0), (1, 1))]
    if any((corner == -32768).any() for corner in corners):
        raise ValueError("Elevation grid contains voids; refusing to invent data")
    nw, ne, sw, se = corners
    height = (1 - a) * ((1 - b) * nw + b * ne) + a * ((1 - b) * sw + b * se)
    return np.rint(height * 10).astype(int)


def write_bundle(filename, variable, payload):
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    (ROOT / "web" / filename).write_text(f"globalThis.{variable} = {data};\n", encoding="utf-8")


def build_relief():
    original = get(TILE, CACHE / "S05E039.hgt.gz")
    samples = np.frombuffer(gzip.decompress(original), dtype=">i2")
    size = int(np.sqrt(samples.size))
    if size not in (1201, 3601) or size * size != samples.size:
        raise ValueError("Unexpected elevation raster structure")
    if size != 3601:
        raise ValueError("Expected a 1-arc-second elevation tile for this release")
    elevation = samples.reshape(size, size)
    with (ROOT / "data/raw/location.csv").open(encoding="utf-8-sig", newline="") as source:
        locations = {row["pumpid"]: row for row in csv.DictReader(source)}
    records = []
    for site in SITES:
        station = locations[site]
        lat, lon = float(station["lat_wgs84"]), float(station["long_wgs84"])
        grid = grid_for_site(elevation, lat, lon)
        records.append({"id": site, "name": station["description"], "lat": lat, "lon": lon,
                        "min": int(grid.min()), "max": int(grid.max()),
                        "center": int(grid[SIZE // 2, SIZE // 2]), "height": grid.ravel().tolist()})
    write_bundle("terrain-data.js", "KWALE_TERRAIN", {
        "source": TILE, "sourceSha256": hashlib.sha256(original).hexdigest(),
        "sourceArcSeconds": 3600 / (size - 1), "size": SIZE, "step": STEP, "sites": records})
    for site in records:
        print(f"{site['name']}: {site['center'] / 10:g} m at pump, "
              f"{site['min'] / 10:g}–{site['max'] / 10:g} m across grid")


def build_textures():
    maps = {}
    for name, asset in TEXTURES.items():
        for property_name in ("diff", "nor_gl"):
            candidates = sorted(CACHE.glob(f"{asset}_{property_name}.*"))
            if candidates:
                source = candidates[0].read_bytes()
            else:
                request = Request(f"https://api.polyhaven.com/files/{asset}",
                                  headers={"User-Agent": "KwaleWaterPump/2.1"})
                with urlopen(request, timeout=30) as response:
                    key = "Diffuse" if property_name == "diff" else property_name
                    files = json.load(response)[key]["1k"]
                entry = files.get("jpg") or files["png"]
                suffix = entry["url"].rsplit(".", 1)[-1]
                source = get(entry["url"], CACHE / f"{asset}_{property_name}.{suffix}")
            with Image.open(BytesIO(source)) as picture:
                rgb = picture.convert("RGB")
                rgb.thumbnail((500, 500), Image.Resampling.LANCZOS)
                result = BytesIO()
                rgb.save(result, "WEBP", quality=79 if property_name == "diff" else 87)
            maps[f"{name}_{property_name}"] = "data:image/webp;base64," + base64.b64encode(result.getvalue()).decode()
    write_bundle("terrain-textures.js", "KWALE_TEXTURES", maps)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    build_relief()
    build_textures()
