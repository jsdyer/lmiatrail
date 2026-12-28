"""Collect IRCC's published decisions and render the separate employer lookup."""
from collections import Counter
from datetime import date, datetime, timezone
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from http.client import HTTPException
from shutil import which
import subprocess
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://www.canada.ca/en/immigration-refugees-citizenship/services/work-canada/employers-non-compliant.html"
FEED = "https://www.canada.ca/content/dam/ircc/documents/json/non_compliant.json"
TERMS = "https://www.canada.ca/en/immigration-refugees-citizenship/corporate/terms-conditions.html"
BASE = "https://coolcode.ca/lmiatrail/"
ANNUAL_PATH = "compliance/decisions-by-year/"
MAX_BYTES = 16 * 1024 * 1024


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, text):
        self.parts.append(text)

    def handle_starttag(self, name, attrs):
        if name == "br":
            self.parts.append(" ")


def text(value):
    reader = PlainText()
    reader.feed(value)
    return " ".join("".join(reader.parts).split())


def normalize(records):
    rows = []
    for row in records:
        fields = {key: text(row[src]) for key, src in [
            ("operating", "bn_operating"), ("legal", "bn_legal"), ("location", "bn_address_en"),
            ("decision", "date"), ("penalty", "penalty_en"), ("status", "status_en")]}
        if not all(fields.values()):
            raise ValueError("Incomplete IRCC decision")
        try:
            day = date.fromisoformat(fields["decision"]).isoformat()
        except ValueError:
            day = None
        # IRCC occasionally publishes a non-calendar date; keep the original text searchable.
        reasons = re.findall(r'href=["\']#list(\d+)["\']', row["reason"])
        if not reasons and "#fn*" not in row["reason"]:
            raise ValueError("Unrecognized IRCC reason reference")
        rows.append({**fields, "day": day, "reasons": reasons})
    if not rows or not any(r["day"] for r in rows):
        raise ValueError("Missing dated IRCC decisions")
    return sorted(rows, key=lambda r: r["day"] or "", reverse=True)


def fetch_decisions():
    agent = "CoolCode LMIA Trail (+https://coolcode.ca/lmiatrail/)"
    try:
        with urlopen(Request(FEED, headers={"User-Agent": agent, "Accept": "application/json"}), timeout=30) as response:
            raw = response.read(MAX_BYTES + 1)
    except (OSError, HTTPException):
        if not which("curl"):
            raise
        print("IRCC did not complete the initial request. Retrying its JSON feed using curl.", flush=True)
        raw = subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--location", "--compressed",
             "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "15",
             "--max-time", "60", "--retry", "2", "--retry-delay", "3", "--max-filesize", str(MAX_BYTES),
             "--user-agent", agent, "--header", "Accept: application/json", FEED],
            check=True, stdout=subprocess.PIPE, timeout=200,
        ).stdout
    if len(raw) > MAX_BYTES:
        raise ValueError("IRCC decision response exceeds the size limit")
    return raw


def refresh(raw=None):
    if raw is None:
        raw = fetch_decisions()
    rows = normalize(json.loads(raw.decode("utf-8-sig"))["list"])
    data = {"checked_at":datetime.now(timezone.utc).isoformat(timespec="seconds"), "count":len(rows), "rows":rows}
    path = ROOT / "web/data/compliance.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)


def render(stage):
    data = json.loads((stage / "data/compliance.json").read_text())
    rows = data["rows"]
    if len(rows) != data["count"] or not rows:
        raise ValueError("Inconsistent compliance snapshot")
    checked = escape(data["checked_at"][:10])
    valid = [r["day"] for r in rows if r["day"]]
    counts = Counter(day[:4] for day in valid)
    year_rows = "".join(f'<tr><th scope="row">{year}</th><td>{n:,}</td></tr>' for year,n in sorted(counts.items(), reverse=True))
    scope = ('<p>The list covers published inspection findings under the Temporary Foreign Worker Program and the International Mobility Program, '
             'including LMIA-exempt employment. A search with no match cannot establish whether an employer was inspected or met its obligations. '
             'IRCC’s reported status concerns eligibility to hire temporary workers. Check the official list for updates.</p>')
    sources = (f'<p>Source checked {checked}. This non-commercial reproduction uses the version of <a href="{SOURCE}">Employers who have been found non-compliant</a> '
               f'published by Immigration, Refugees and Citizenship Canada. <a href="{FEED}">Official data file</a> · <a href="{TERMS}">IRCC reproduction terms</a>.</p>')
    for path,title,summary,content in [
        ("compliance/", "Search Canadian employer non-compliance decisions",
         f"Search {len(rows):,} decisions published by Immigration, Refugees and Citizenship Canada (IRCC). The latest dated decision here is {max(valid)}.",
         '<p>Check the operating name, legal name and address. An empty result doesn’t prove compliance.</p>'
         '<form id="find"><label>Employer name or location<input id="query" type="search" placeholder="Try Winnipeg or a name" maxlength="200"></label>'
         '<button>Search decisions</button></form><p id="status" role="status"></p><div id="matches"></div><button id="more" type="button" hidden>Show more decisions</button>'
         f'<p><a href="./decisions-by-year/">Compare decision counts by year</a></p><script type="module" src="./search.mjs"></script>'),
        (ANNUAL_PATH, "Canadian employer non-compliance decisions by year",
         f"IRCC’s public list contains {len(rows):,} decision records. Its dated records span {min(valid)} to {max(valid)}.",
         '<table><caption>Records by calendar year of final decision</caption><thead><tr><th>Decision year</th><th>Published records</th></tr></thead>'
         f'<tbody>{year_rows}</tbody></table><p>{len(rows)-len(valid):,} records have an unrecognized source date and are excluded from the annual counts. '
         'An employer can appear more than once. The number of decisions alone cannot measure the share of employers that complied.</p><a href="../">Search individual findings</a>')]:
        depth = "../" * path.count("/")
        head = f'<title>{title} · LMIA Trail</title><meta name="description" content="{escape(summary)}"><link rel="canonical" href="{BASE+path}">'
        body = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{head}<link rel="icon" href="{depth}favicon.svg"><link rel="stylesheet" href="{depth}style.css"><link rel="stylesheet" href="{depth}records.css"></head>
<body><a class="skip" href="#main">Skip to decisions</a><header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="{depth}">LMIA Trail</a></header><main id="main"><p class="eyebrow">IRCC · Inspection findings</p><h1>{title}</h1><p>{summary}</p>{content}<section><h2>Source and coverage</h2>{scope}{sources}</section>
<p><a href="{depth}">Search ESDC’s positive LMIA approvals</a> · <a href="/ask/#employer-compliance">Ask the Record</a></p></main></body></html>'''
        dest = stage / path
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(body)
    return ["compliance/", ANNUAL_PATH]


if __name__ == "__main__":
    refresh()
