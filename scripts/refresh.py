"""Collect the English ESDC positive LMIA workbooks and preserve their reported units."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ("Province/Territory", "Program Stream", "Employer", "Address", "Occupation",
           "Incorporate Status", "Approved LMIAs", "Approved Positions")
FIELDS = ("province", "stream", "employer", "address", "occupation", "lmias", "positions")
PERIOD = re.compile(r"(\d{4})\s*Q([1-4])\b", re.I)
EXTERNAL_REGION = "Employers carrying on business in Canada with Head Office outside of Canada"


def fetch(url):
    if urlparse(url).scheme != "https" or urlparse(url).hostname != "open.canada.ca":
        raise ValueError(f"Unexpected source host: {url}")
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "CoolCode LMIA Trail open-data reader"}), timeout=90) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def quarters(resources, first):
    selected = {}
    for resource in resources:
        if "en" not in (resource.get("language") or []):
            continue
        name = resource.get("name", "")
        period = PERIOD.match(name)
        if not period:
            continue
        key = f"{period[1]}Q{period[2]}"
        if key < first:
            continue
        if "positive" not in name.lower() or resource.get("format", "").lower() != "xlsx":
            raise ValueError(f"Review the source format for {key}")
        if key in selected:
            raise ValueError(f"Ambiguous English source for {key}")
        selected[key] = resource["url"]
    if first not in selected:
        raise ValueError(f"Missing start quarter {first}")
    ordered = sorted(selected)
    for old, new in zip(ordered, ordered[1:]):
        year, quarter = map(int, old.split("Q"))
        expected = f"{year + (quarter == 4)}Q{quarter % 4 + 1}"
        if new != expected:
            raise ValueError(f"Missing source quarter {expected}")
    return dict(sorted(selected.items()))


def parse_workbook(raw, key):
    from openpyxl import load_workbook
    workbook = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    try:
        if len(workbook.worksheets) != 1:
            raise ValueError(f"Review workbook layout for {key}")
        values = iter(workbook.active.values)
        title = str(next(values)[0])
        months = ("January to March", "April to June", "July to September", "October to December")
        year, number = key.split("Q")
        if not title.endswith(f"{months[int(number) - 1]} {year}") or "Positive Labour Market" not in title:
            raise ValueError(f"Unexpected title for {key}")
        if tuple(str(x).strip() for x in next(values)) != HEADERS:
            raise ValueError(f"Changed ESDC columns in {key}")
        rows, notes = [], False
        for number, row in enumerate(values, 3):
            if not any(value is not None for value in row):
                continue
            if str(row[0]).strip().lower() == "notes:" and not any(row[1:]):
                notes = True
                continue
            if notes:
                if any(value is not None for value in row[1:]):
                    raise ValueError(f"Unexpected content after notes in {key} at {number}")
                continue
            fields = [str(value).strip() if value is not None else "" for value in row[:5]]
            counts = row[6:8]
            if not all(fields) or any(type(value) is not int or value < 0 for value in counts):
                raise ValueError(f"Unexpected record in {key} at {number}")
            rows.append([*fields, *counts])
        if not rows or not notes:
            raise ValueError(f"Missing records or source notes in {key}")
        return rows
    finally:
        workbook.close()


def compact(rows):
    # Dictionary encoding keeps four quarters small enough to search on a phone.
    lookups = [{} for _ in FIELDS[:5]]
    records = []
    for row in rows:
        records.append([*(mapping.setdefault(value, len(mapping)) for value, mapping in zip(row, lookups)), *row[5:]])
    return {"fields": FIELDS, "labels": [list(mapping) for mapping in lookups], "records": records}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def refresh(root=ROOT, read=fetch):
    config = json.loads((root / "data/sources.json").read_text())
    catalogue = json.loads(read(config["catalogue_api"]))
    if catalogue.get("success") is not True or catalogue["result"].get("license_url") != config["licence"]:
        raise ValueError("Dataset unavailable or licence changed")
    selected = quarters(catalogue["result"]["resources"], config["first_quarter"])
    target = root / "web/data"
    existing = target / "index.json"
    previous = json.loads(existing.read_text()) if existing.exists() else {"quarters": []}
    if not {q["quarter"] for q in previous["quarters"]}.issubset(selected):
        raise ValueError("Previously published quarter missing from source catalogue")

    def collect(item):
        key, url = item
        raw = read(url)
        rows = parse_workbook(raw, key)
        payload = json_bytes(compact(rows))
        entry = {"quarter": key, "url": url, "sha256": sha256(raw).hexdigest(), "records_sha256": sha256(payload).hexdigest(),
                 "row_count": len(rows), "lmias": sum(r[-2] for r in rows), "positions": sum(r[-1] for r in rows)}
        return key, entry, payload, {row[0] for row in rows}

    with tempfile.TemporaryDirectory(dir=root) as temporary, ThreadPoolExecutor(max_workers=3) as pool:
        stage = Path(temporary)
        entries = []
        regions = set()
        for key, entry, payload, observed_regions in pool.map(collect, selected.items()):
            (stage / f"{key}.json").write_bytes(payload)
            entries.append(entry)
            regions.update(observed_regions)
        index = {"schema": 1, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "dataset": config["dataset"], "licence": config["licence"], "regions": sorted(regions), "quarters": entries,
                 "row_count": sum(q["row_count"] for q in entries)}
        (stage / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
        target.mkdir(exist_ok=True)
        for key in selected:
            (stage / f"{key}.json").replace(target / f"{key}.json")
        (stage / "index.json").replace(existing)
        print(f"Verified {index['row_count']:,} source rows across {len(entries)} quarters.")


if __name__ == "__main__":
    refresh()
