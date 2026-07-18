"""Fetch Indonesian earthquake data from the USGS FDSN event web service.

The USGS API caps responses at 20,000 events per request, so this script
downloads the catalog in one-year chunks (2015-2026), concatenates them,
removes any duplicate event IDs at the chunk boundaries, and writes a single
combined snapshot to data/indonesia_earthquakes.csv.

Usage:
    py -3.12 src/fetch_data.py
"""

from __future__ import annotations

import io
import os
import sys
import time
from datetime import datetime, timezone

import pandas as pd

# --- Configuration -----------------------------------------------------------

BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

# Bounding box covering the Indonesian archipelago.
REGION = {
    "minlatitude": -11.0,
    "maxlatitude": 6.0,
    "minlongitude": 95.0,
    "maxlongitude": 141.0,
}

MIN_MAGNITUDE = 4.5
START_YEAR = 2015
END_YEAR = 2026  # inclusive; the final chunk simply ends at the request date

# If the combined snapshot would exceed this size on disk, raise the magnitude
# floor to keep the repository lightweight.
MAX_SNAPSHOT_MB = 8.0
FALLBACK_MIN_MAGNITUDE = 5.0

USGS_ROW_LIMIT = 20000  # hard cap per request imposed by the USGS API

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_PATH = os.path.join(PROJECT_ROOT, "data", "indonesia_earthquakes.csv")


# --- HTTP layer (requests preferred, urllib fallback) ------------------------

def _http_get(url: str, params: dict, timeout: int = 120) -> str:
    """Return the response body for a GET request as text."""
    try:
        import requests

        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        return response.text
    except ImportError:
        import urllib.parse
        import urllib.request

        query = urllib.parse.urlencode(params)
        with urllib.request.urlopen(f"{url}?{query}", timeout=timeout) as resp:
            return resp.read().decode("utf-8")


def fetch_year(year: int, min_magnitude: float, max_retries: int = 3) -> pd.DataFrame:
    """Download one calendar year of events as a DataFrame."""
    start = f"{year}-01-01T00:00:00"
    end = f"{year + 1}-01-01T00:00:00"

    params = {
        "format": "csv",
        "starttime": start,
        "endtime": end,
        "minmagnitude": min_magnitude,
        "orderby": "time-asc",
        **REGION,
    }

    for attempt in range(1, max_retries + 1):
        try:
            text = _http_get(BASE_URL, params)
            break
        except Exception as exc:  # network hiccups: retry with backoff
            if attempt == max_retries:
                raise RuntimeError(f"Failed to fetch {year} after {max_retries} attempts: {exc}")
            wait = 5 * attempt
            print(f"  attempt {attempt} failed ({exc}); retrying in {wait}s...")
            time.sleep(wait)

    if not text.strip():
        return pd.DataFrame()

    frame = pd.read_csv(io.StringIO(text))
    if len(frame) >= USGS_ROW_LIMIT:
        raise RuntimeError(
            f"Year {year} returned {len(frame)} rows, hitting the USGS "
            f"{USGS_ROW_LIMIT}-row cap. Split this chunk further."
        )
    return frame


# --- Main --------------------------------------------------------------------

def fetch_catalog(min_magnitude: float) -> pd.DataFrame:
    """Fetch the full 2015-2026 catalog at the given magnitude floor."""
    chunks: list[pd.DataFrame] = []
    current_year = datetime.now(timezone.utc).year

    for year in range(START_YEAR, END_YEAR + 1):
        if year > current_year:
            break
        print(f"Fetching {year} (M >= {min_magnitude}) ...", flush=True)
        frame = fetch_year(year, min_magnitude)
        print(f"  {len(frame)} events")
        if not frame.empty:
            chunks.append(frame)

    if not chunks:
        raise RuntimeError("No data returned from the USGS API.")

    catalog = pd.concat(chunks, ignore_index=True)

    # Defensive dedup: chunk boundaries should not overlap, but event IDs are
    # the authoritative key either way.
    before = len(catalog)
    catalog = catalog.drop_duplicates(subset="id", keep="first")
    dropped = before - len(catalog)
    if dropped:
        print(f"Dropped {dropped} duplicate event IDs at chunk boundaries.")

    catalog = catalog.sort_values("time").reset_index(drop=True)
    return catalog


def main() -> None:
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    catalog = fetch_catalog(MIN_MAGNITUDE)

    # Keep the committed snapshot small: if it exceeds the size budget,
    # raise the magnitude floor instead of shipping a bloated CSV.
    csv_bytes = catalog.to_csv(index=False).encode("utf-8")
    size_mb = len(csv_bytes) / (1024 * 1024)
    if size_mb > MAX_SNAPSHOT_MB:
        print(
            f"Snapshot would be {size_mb:.1f} MB (> {MAX_SNAPSHOT_MB} MB); "
            f"raising magnitude floor to {FALLBACK_MIN_MAGNITUDE}."
        )
        catalog = catalog[catalog["mag"] >= FALLBACK_MIN_MAGNITUDE].reset_index(drop=True)
        csv_bytes = catalog.to_csv(index=False).encode("utf-8")
        size_mb = len(csv_bytes) / (1024 * 1024)

    with open(OUTPUT_PATH, "wb") as handle:
        handle.write(csv_bytes)

    print("\n--- Snapshot summary ---")
    print(f"Events:     {len(catalog)}")
    print(f"Time span:  {catalog['time'].min()}  to  {catalog['time'].max()}")
    print(f"Magnitude:  {catalog['mag'].min():.1f} to {catalog['mag'].max():.1f}")
    print(f"File:       {OUTPUT_PATH}")
    print(f"Size:       {size_mb:.2f} MB")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
