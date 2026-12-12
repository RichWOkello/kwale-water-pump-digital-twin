"""Versioned data acquisition and source-level quality checks."""
import argparse
from datetime import datetime
import hashlib
from io import BytesIO
import json
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
BASE = "https://raw.githubusercontent.com/openwashdata/waterpumpkwale/main/inst/extdata/"
MIRROR = "https://cdn.jsdelivr.net/gh/openwashdata/waterpumpkwale@main/inst/extdata/"
FILES = {"location.csv": 299, "weeklyvol2014.csv": 324, "weeklyvol2015.csv": 297}
WEEKS = [str(week) for week in range(1, 53)]
LOCATION_FIELDS = ["description", "x_arc1960", "y_arc1960", "lat_wgs84", "long_wgs84"]


def inspect(name, contents, full=True):
    columns = ["pumpid", *(LOCATION_FIELDS if name == "location.csv" else WEEKS)]
    data = pd.read_csv(BytesIO(contents), dtype={"pumpid": str})
    if list(data.columns) != columns or data.empty or (full and len(data) != FILES[name]):
        raise ValueError(f"{name}: unexpected dimensions or schema: {data.shape}")
    missing_ids = int(data.pumpid.isna().sum())
    duplicate_ids = int(data.pumpid.duplicated().sum())
    if missing_ids or duplicate_ids:
        raise ValueError(f"{name}: {missing_ids} missing and {duplicate_ids} duplicate pump IDs")
    report = {"rows": len(data), "columns": len(columns), "duplicate_ids": duplicate_ids}
    if name == "location.csv":
        lat = pd.to_numeric(data.lat_wgs84, errors="coerce")
        lon = pd.to_numeric(data.long_wgs84, errors="coerce")
        valid = lat.between(-90, 90) & lon.between(-180, 180)
        report.update(invalid_coordinate_rows=int((~valid).sum()),
                      duplicate_coordinate_rows=int(data.loc[valid].duplicated(
                          ["lat_wgs84", "long_wgs84"]).sum()))
    else:
        source = data[WEEKS]
        values = source.apply(pd.to_numeric, errors="coerce")
        valid = np.isfinite(values) & values.ge(0)
        report.update(missing_cells=int(source.isna().to_numpy().sum()),
                      invalid_cells=int((source.notna() & ~valid).to_numpy().sum()),
                      reported_zeros=int(values.eq(0).to_numpy().sum()),
                      observed_cells=int(valid.to_numpy().sum()))
    return report


def fetch(name):
    for base in (BASE, MIRROR):
        url = base + name
        try:
            request = Request(url, headers={"User-Agent": "KwaleWaterTwin/2.0"})
            with urlopen(request, timeout=20) as response:
                payload = response.read(5_000_001)
            if len(payload) > 5_000_000:
                raise ValueError("File exceeded expected download limit")
            return payload, url, inspect(name, payload)
        except (OSError, URLError, ValueError) as error:
            print(f"{url}: {error}")
    raise RuntimeError(f"Official source and mirror unavailable for {name}")


def acquire(local=False):
    RAW.mkdir(parents=True, exist_ok=True)
    manifest_path = RAW / "manifest.json"
    previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest, verified = {}, {}
    for name in FILES:
        destination = RAW / name
        try:
            if local:
                raise RuntimeError("Using local files")
            contents, url, report = fetch(name)
            acquisition = "download"
        except RuntimeError:
            if not destination.is_file():
                raise RuntimeError(f"{name} is unavailable. Use the explicitly labelled preview "
                                   "or supply the official CSVs in data/raw/.") from None
            contents = destination.read_bytes()
            report = inspect(name, contents)
            url = BASE + name
            acquisition = "local validation"
        digest = hashlib.sha256(contents).hexdigest()
        prior = previous.get(name, {})
        if acquisition == "local validation" and prior.get("sha256") not in (None, digest):
            raise ValueError(f"{name}: cached file does not match its recorded SHA-256")
        day = datetime.now(ZoneInfo("Africa/Nairobi")).date().isoformat()
        manifest[name] = {
            "source_url": url, "licence": "CC BY 4.0", "sha256": digest,
            "acquisition": acquisition, "verified_on": day,
            "downloaded_on": day if acquisition == "download" else prior.get("downloaded_on"),
            **report,
        }
        verified[name] = contents
    for name, contents in verified.items():
        if manifest[name]["acquisition"] == "download":
            temp = RAW / (name + ".part")
            temp.write_bytes(contents)
            temp.replace(RAW / name)
    temporary_manifest = manifest_path.with_suffix(".json.part")
    temporary_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary_manifest.replace(manifest_path)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-local", action="store_true")
    acquire(local=parser.parse_args().validate_local)
