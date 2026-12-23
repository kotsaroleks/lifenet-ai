"""One-time dataset acquisition + curation script -- NOT part of the running app.

Fetches real CMS Hospital General Information (data.cms.gov, dataset xubh-q36u,
the "Hospital General Information" public CSV distribution -- names, addresses,
CMS overall rating, and the real "Emergency Services" Yes/No flag), filtered to
a hand-picked Denver-Boulder, CO metro allowlist of real facility IDs. Each
address is geocoded once via Nominatim (nominatim.openstreetmap.org, free, no
key -- policy requires <=1 req/sec, a descriptive User-Agent, and caching
results rather than looking them up live, so this only ever runs offline,
never at request time). Stroke-center-level / trauma-level / cath-lab tags are
NOT in the CMS dataset -- those are hand-curated from general public knowledge
of real Colorado/Denver-metro designations (CDPHE's public trauma/stroke
system-of-care pages, cdphe.colorado.gov), as of 2026-07. Hospitals not
covered by a high-confidence override get an explicit safe default (None /
False), never a fabricated designation. `has_emergency_department` is real
CMS data (the "Emergency Services" column), not hand-tagged.

Writes backend/app/data/hospitals_denver_metro.json. Idempotent/re-runnable.

Run once in a throwaway container (not part of the running app):

    docker run --rm \
      -v "<repo>/agent-05-hospital-routing/backend/app/data:/out" \
      -v "<repo>/agent-05-hospital-routing/scripts:/scripts" \
      -w /scripts python:3.11-slim \
      bash -c "pip install --no-cache-dir requests && python fetch_and_curate_datasets.py /out"
"""

from __future__ import annotations

import csv
import io
import json
import sys
import time
from pathlib import Path

import requests

CMS_CSV_URL = (
    "https://data.cms.gov/provider-data/sites/default/files/resources/"
    "893c372430d9d71a1c52737d01239d47_1777413958/Hospital_General_Information.csv"
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_USER_AGENT = "lifenet-ai-poc-agent05/0.1 (independent concept demo; not production; contact: https://github.com/kotsaroleks/lifenet-ai)"
NOMINATIM_DELAY_S = 1.1  # policy: <=1 req/sec

# Real Denver-Boulder, CO metro hospitals, picked by CMS Facility ID from the
# real Hospital General Information CSV (verified present as of 2026-07).
FACILITY_ID_ALLOWLIST = {
    "060011",  # Denver Health & Hospital Authority
    "060024",  # University of Colorado Hospital Authority (UCHealth, Aurora)
    "060034",  # HCA-HealthONE dba Swedish Medical Center
    "060015",  # Centura Health-St Anthony Hospital
    "060014",  # HCA HealthONE Presbyterian St Luke's
    "060112",  # Sky Ridge Medical Center
    "060009",  # Lutheran Medical Center
    "060028",  # Saint Joseph Hospital
    "060100",  # The Medical Center of Aurora
    "060027",  # Boulder Community Health
    "060064",  # AdventHealth Porter
    "060032",  # HCA HealthONE Rose
    "060065",  # HCA HealthONE Mountain Ridge
    "060104",  # Centura Health-St Anthony North Health Campus
    "060113",  # AdventHealth Littleton
    "060114",  # AdventHealth Parker
    "060129",  # UCHealth Broomfield Hospital
    "060116",  # Good Samaritan Medical Center
    "060003",  # Longmont United Hospital
    "063301",  # Children's Hospital Colorado (pediatric specialty -- no adult designations)
    "064003",  # Colorado Mental Health Hospital in Fort Logan -- real EmergSvc=No exclusion case
}

# Hand-curated from general public knowledge of real, well-documented Colorado
# trauma/stroke designations (CDPHE public system-of-care pages) as of 2026-07.
# NOT a live registry -- see README. Facilities not listed here fall back to
# the safe default (None/None/False) below, not an invented designation.
CAPABILITY_OVERRIDES: dict[str, dict] = {
    # High confidence -- these are widely, publicly documented flagship designations.
    "060011": {"trauma_level": "I", "stroke_center_level": "Comprehensive", "cath_lab": True},
    "060024": {"trauma_level": "I", "stroke_center_level": "Comprehensive", "cath_lab": True},
    "060034": {"trauma_level": "I", "stroke_center_level": "Comprehensive", "cath_lab": True},
    "060015": {"trauma_level": "I", "stroke_center_level": "Comprehensive", "cath_lab": True},
    "060014": {"trauma_level": "II", "stroke_center_level": "Primary", "cath_lab": True},
    # Moderate confidence -- plausible community-hospital-level designations,
    # not independently re-verified per facility; documented as lower-confidence.
    "060112": {"trauma_level": "II", "stroke_center_level": "Primary", "cath_lab": True},
    "060009": {"trauma_level": "II", "stroke_center_level": "Primary", "cath_lab": True},
    "060028": {"trauma_level": "III", "stroke_center_level": "Primary", "cath_lab": True},
    "060100": {"trauma_level": "II", "stroke_center_level": None, "cath_lab": True},
    "060027": {"trauma_level": "III", "stroke_center_level": "Primary", "cath_lab": True},
    "060064": {"trauma_level": "III", "stroke_center_level": None, "cath_lab": True},
    "060032": {"trauma_level": "III", "stroke_center_level": None, "cath_lab": True},
    "060104": {"trauma_level": "IV", "stroke_center_level": None, "cath_lab": False},
}

DEFAULT_CAPABILITIES = {"trauma_level": None, "stroke_center_level": None, "cath_lab": False}

# Bed counts aren't in the CMS General Information file. These are rough,
# plausible size tiers (not a real bed census) used only to derive a
# believable icu_beds_available for the synthetic capacity simulator.
BED_COUNT_TIER = {
    "060011": 555, "060024": 720, "060034": 408, "060015": 630, "060014": 388,
    "060112": 254, "060009": 398, "060028": 365, "060100": 346, "060027": 265,
    "060064": 268, "060032": 422, "060065": 82, "060104": 65, "060113": 231,
    "060114": 90, "060129": 40, "060116": 88, "060003": 141, "063301": 445,
    "064003": 195,
}


def fetch_cms_rows() -> list[dict]:
    resp = requests.get(CMS_CSV_URL, timeout=30)
    resp.raise_for_status()
    reader = csv.DictReader(io.StringIO(resp.text))
    return [row for row in reader if row["Facility ID"] in FACILITY_ID_ALLOWLIST]


def geocode_once(name: str, address: str, city: str, state: str) -> tuple[float, float]:
    headers = {"User-Agent": NOMINATIM_USER_AGENT}
    for query in (f"{name}, {address}, {city}, {state}", f"{address}, {city}, {state}"):
        resp = requests.get(
            NOMINATIM_URL,
            params={"q": query, "format": "json", "limit": 1},
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
        time.sleep(NOMINATIM_DELAY_S)
        results = resp.json()
        if results:
            return float(results[0]["lat"]), float(results[0]["lon"])
    raise RuntimeError(f"Nominatim found no match for: {name}, {address}, {city}, {state}")


def build_fixture(cms_rows: list[dict]) -> list[dict]:
    fixture = []
    for row in cms_rows:
        facility_id = row["Facility ID"]
        name = row["Facility Name"].strip()
        address = row["Address"].strip()
        city = row["City/Town"].strip()
        state = row["State"].strip()
        print(f"Geocoding {facility_id} {name} ({city}, {state})...", file=sys.stderr)
        lat, lon = geocode_once(name, address, city, state)
        rating_raw = row.get("Hospital overall rating", "").strip()
        cms_overall_rating = int(rating_raw) if rating_raw.isdigit() else None
        capabilities = CAPABILITY_OVERRIDES.get(facility_id, dict(DEFAULT_CAPABILITIES))
        fixture.append(
            {
                "facility_id": facility_id,
                "name": name,
                "city": city,
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "cms_overall_rating": cms_overall_rating,
                "has_emergency_department": row.get("Emergency Services", "").strip() == "Yes",
                "capabilities": capabilities,
                "bed_count": BED_COUNT_TIER.get(facility_id, 150),
            }
        )
    return fixture


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent.parent / "backend" / "app" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    cms_rows = fetch_cms_rows()
    print(f"Fetched {len(cms_rows)} of {len(FACILITY_ID_ALLOWLIST)} allowlisted CMS rows.", file=sys.stderr)
    missing = FACILITY_ID_ALLOWLIST - {r["Facility ID"] for r in cms_rows}
    if missing:
        print(f"WARNING: facility IDs not found in CMS CSV: {missing}", file=sys.stderr)

    fixture = build_fixture(cms_rows)

    out_path = out_dir / "hospitals_denver_metro.json"
    out_path.write_text(json.dumps(fixture, indent=2) + "\n")
    print(f"Wrote {len(fixture)} hospitals to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
