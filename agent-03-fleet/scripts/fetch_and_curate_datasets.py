"""One-time dataset acquisition + curation script -- NOT part of the running app.

Downloads two small, real, open datasets and curates them into the small CSV
fixtures committed at backend/app/data/. Run once via a throwaway container:

    docker run --rm \
      -v "<repo>/agent-03-fleet/backend/app/data:/out" \
      -v "<repo>/agent-03-fleet/scripts:/scripts" \
      -w /scripts python:3.11-slim bash -c \
      "pip install --no-cache-dir scipy pandas requests remotezip && python fetch_and_curate_datasets.py /out"

Sources (verified live, both open, no login required):
  - AI4I 2020 Predictive Maintenance Dataset (UCI ML Repository, dataset 601, CC BY 4.0)
    https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip (~510KB)
  - NASA PCoE Li-ion Battery Aging Dataset (Saha & Goebel, 2007), official current host
    https://phm-datasets.s3.amazonaws.com/NASA/5.+Battery+Data+Set.zip (~200MB; only 4 of 34
    batteries are needed, fetched via remotezip range-requests to avoid the full transfer,
    falling back to a full download+extract if range requests aren't supported here).
"""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import scipy.io

AI4I_URL = "https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip"
NASA_ZIP_URL = "https://phm-datasets.s3.amazonaws.com/NASA/5.+Battery+Data+Set.zip"
BATTERY_IDS = ["B0005", "B0006", "B0007", "B0018"]
RATED_CAPACITY_AH = 2.0


def fetch_ai4i(out_dir: Path) -> None:
    print(f"Fetching AI4I 2020 from {AI4I_URL}")
    resp = requests.get(AI4I_URL, timeout=60)
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as f:
            df = pd.read_csv(f)
    out_path = out_dir / "ai4i_2020.csv"
    df.to_csv(out_path, index=False)
    print(f"  wrote {out_path} ({len(df)} rows, {df['Machine failure'].sum()} positive failures)")


def _find_member(names: list[str], battery_id: str) -> str:
    matches = [n for n in names if n.endswith(f"{battery_id}.mat")]
    if not matches:
        raise RuntimeError(f"no zip member found for {battery_id} -- inspect the zip listing")
    return matches[0]


def _extract_capacity_series(mat_path: Path, battery_id: str) -> pd.DataFrame:
    mat = scipy.io.loadmat(mat_path, simplify_cells=True)
    cycles = mat[battery_id]["cycle"]
    rows = []
    cycle_number = 0
    for cyc in cycles:
        if cyc["type"] != "discharge":
            continue
        cycle_number += 1
        capacity_ah = float(np.ravel(cyc["data"]["Capacity"])[0])
        rows.append(
            {
                "battery_id": f"nasa_pcoe_{battery_id}",
                "cycle_number": cycle_number,
                "capacity_pct_of_rated": round(capacity_ah / RATED_CAPACITY_AH * 100, 3),
            }
        )
    return pd.DataFrame(rows)


def fetch_nasa_via_remotezip(out_dir: Path, scratch_dir: Path) -> pd.DataFrame:
    from remotezip import RemoteZip

    print(f"Attempting range-request extraction from {NASA_ZIP_URL}")
    # The top-level zip contains six *nested* zips (one per experiment batch),
    # not raw .mat files directly. B0005/6/7/18 are the original Saha & Goebel
    # FY08Q4 batch. Fetch only that one nested zip (~56.5MB, vs. ~200MB for the
    # whole archive) via a remotezip range-request, then extract locally.
    inner_zip_name = "5. Battery Data Set/1. BatteryAgingARC-FY08Q4.zip"
    with RemoteZip(NASA_ZIP_URL) as zf:
        print(f"  fetching nested zip {inner_zip_name} (~56.5MB)")
        zf.extract(inner_zip_name, path=scratch_dir)

    inner_zip_path = scratch_dir / inner_zip_name
    frames = []
    with zipfile.ZipFile(inner_zip_path) as inner_zf:
        names = inner_zf.namelist()
        print(f"  nested zip contains {len(names)} entries, sample: {names[:5]}")
        for battery_id in BATTERY_IDS:
            member = _find_member(names, battery_id)
            print(f"  extracting {member} ({battery_id})")
            inner_zf.extract(member, path=scratch_dir)
            mat_path = scratch_dir / member
            frames.append(_extract_capacity_series(mat_path, battery_id))

    inner_zip_path.unlink()
    return pd.concat(frames, ignore_index=True)


def fetch_nasa_via_full_download(out_dir: Path, scratch_dir: Path) -> pd.DataFrame:
    print(f"Falling back to full download of {NASA_ZIP_URL} (~200MB, one-time)")
    inner_zip_name = "5. Battery Data Set/1. BatteryAgingARC-FY08Q4.zip"
    zip_path = scratch_dir / "battery_full.zip"
    with requests.get(NASA_ZIP_URL, stream=True, timeout=600) as resp:
        resp.raise_for_status()
        with open(zip_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                f.write(chunk)

    with zipfile.ZipFile(zip_path) as outer_zf:
        outer_zf.extract(inner_zip_name, path=scratch_dir)
    zip_path.unlink()

    inner_zip_path = scratch_dir / inner_zip_name
    frames = []
    with zipfile.ZipFile(inner_zip_path) as inner_zf:
        names = inner_zf.namelist()
        for battery_id in BATTERY_IDS:
            member = _find_member(names, battery_id)
            print(f"  extracting {member} ({battery_id})")
            inner_zf.extract(member, path=scratch_dir)
            mat_path = scratch_dir / member
            frames.append(_extract_capacity_series(mat_path, battery_id))

    inner_zip_path.unlink()
    return pd.concat(frames, ignore_index=True)


def fetch_nasa(out_dir: Path, scratch_dir: Path) -> None:
    try:
        df = fetch_nasa_via_remotezip(out_dir, scratch_dir)
    except Exception as e:  # noqa: BLE001 -- deliberate broad fallback trigger
        print(f"  remotezip approach failed ({e!r}), falling back to full download")
        df = fetch_nasa_via_full_download(out_dir, scratch_dir)

    out_path = out_dir / "nasa_pcoe_capacity_fade.csv"
    df.to_csv(out_path, index=False)
    print(f"  wrote {out_path} ({len(df)} rows across {df['battery_id'].nunique()} batteries)")
    for battery_id, group in df.groupby("battery_id"):
        print(
            f"    {battery_id}: {len(group)} cycles, "
            f"capacity {group['capacity_pct_of_rated'].iloc[0]:.1f}% -> {group['capacity_pct_of_rated'].iloc[-1]:.1f}%"
        )


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/out")
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch_dir = Path("/tmp/dataset_scratch")
    scratch_dir.mkdir(parents=True, exist_ok=True)

    fetch_ai4i(out_dir)
    fetch_nasa(out_dir, scratch_dir)

    print("Done. Scratch files intentionally left in the throwaway container (not committed).")


if __name__ == "__main__":
    main()
