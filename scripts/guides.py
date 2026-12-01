"""Build linked HTML summaries and reconcile them with ESDC workbook totals."""
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
import json
import re
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
from refresh import FIELDS, EXTERNAL_REGION


def link(href, text):
    return f'<a href="{escape(href, quote=True)}">{escape(text)}</a>'


def period(key):
    return key.replace("Q", " Q")


def region_name(value):
    return "Head office outside Canada" if value == EXTERNAL_REGION else value


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def search(prefix, **filters):
    return prefix + "#" + urlencode(filters)


def unpack(stage, entry):
    raw = (stage / "data" / (entry["quarter"] + ".json")).read_bytes()
    if sha256(raw).hexdigest() != entry["records_sha256"]:
        raise ValueError("Quarter and index fingerprints disagree")
    data = json.loads(raw)
    if tuple(data["fields"]) != FIELDS or len(data["records"]) != entry["row_count"]:
        raise ValueError("Unexpected record layout or incomplete file")
    rows = []
    for record in data["records"]:
        p, _, _, _, o = record[:5]
        region, occupation = data["labels"][0][p], data["labels"][4][o]
        rows.append((entry["quarter"], region, occupation, record[-1]))
    if sum(r[-1] for r in rows) != entry["positions"]:
        raise ValueError("Quarter position totals do not reconcile")
    return rows


def table(col, caption, pairs):
    return ('<div class="table-wrap"><table><caption>' + escape(caption) + '</caption><thead><tr><th scope="col">'
            + escape(col) + '</th><th scope="col">Approved positions</th></tr></thead><tbody>'
            + ''.join(f'<tr><th scope="row">{label}</th><td>{value:,}</td></tr>' for label, value in pairs)
            + '</tbody></table></div>')


def render_guides(stage, tool, config):
    index = json.loads((stage / "data/index.json").read_text())
    entries = index["quarters"]
    rows = [r for q in entries for r in unpack(stage, q)]
    if not rows or len(rows) != index["row_count"]:
        raise ValueError("Missing records for the index")
    directory = tool["result_directory"]["path"]
    base = "https://coolcode.ca" + tool["url"]
    paths = []
    links = defaultdict(list)
    source = link(index["dataset"], "ESDC’s quarterly employer lists")
    licence = link(index["licence"], "Open Government Licence – Canada")
    start, end = period(entries[0]["quarter"]), period(entries[-1]["quarter"])
    curated = set(config["occupation_guides"])

    def make(path, title, description, body, prefix):
        canonical = base + path
        tags = f'<link rel="canonical" href="{escape(canonical)}"><meta property="og:url" content="{escape(canonical)}">' if tool["source"] == f'https://github.com/jsdyer/{tool["id"]}' else ''
        html = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · LMIA Trail</title><meta name="description" content="{escape(description, quote=True)}">{tags}
<link rel="stylesheet" href="{prefix}style.css"></head><body><a class="skip" href="#main">Skip to results</a>
<header><a href="https://coolcode.ca/">← CoolCode.ca</a>{link(prefix, 'LMIA Trail lookup')}</header>
<main id="main"><p class="eyebrow">Canada / Positive LMIA records</p><h1>{escape(title)}</h1><p>{escape(description)}</p>{body}
<section class="sources"><h2>Read these figures</h2><p>Each position was approved on a positive Labour Market Impact Assessment.
The records describe the employer’s business address, which can differ from the worksite. Approvals can be cancelled.
The list excludes personal names and cannot establish whether a work permit was issued or a person was hired.</p>
<p>Source checked {escape(index["checked_at"][:10])}. {source}. {licence}.</p></section></main>
<footer>{link(prefix, "Search LMIA Trail")} · {link(prefix + directory, "Browse all summaries")}</footer></body></html>"""
        dest = stage / path
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(html, encoding="utf-8")
        paths.append(path)

    def add(key, group, name, subset, filters):
        path = directory + key + "/"
        positions = sum(r[-1] for r in subset)
        active = sorted({r[0] for r in subset})
        coverage = period(active[0]) if len(active) == 1 else f"{period(active[0])} to {period(active[-1])}"
        title = f"Positive LMIA records for {name}"
        description = f"{positions:,} positions across {len(subset):,} published rows in {coverage}. Explore the employers and occupations behind the total."
        body = '<p>' + link(search("../../", **filters), "Open these rows in the employer lookup →") + '</p>'
        if group != "Decision quarters":
            by_quarter = Counter()
            for quarter, _, _, n in subset:
                by_quarter[quarter] += n
            pairs = [(link(search("../../", **(filters | {"quarter": k})), period(k)), n) for k,n in sorted(by_quarter.items())]
            body += '<section><h2>When positions were approved</h2>' + table("Decision period", "Positions in each quarter with listed records", pairs) + '</section>'
        if group != "Featured occupations":
            occupations = Counter()
            for _, _, occupation, n in subset:
                occupations[occupation] += n
            pairs = []
            for occupation, n in occupations.most_common(8):
                code, _, label = occupation.partition("-")
                anchor = link(search("../../", **(filters | {"noc": code})), label + " (" + code + ")") if code.isdigit() else escape(occupation.replace("(blank)", "Occupation unspecified"))
                pairs.append((anchor,n))
            body += '<section><h2>Which occupations appear most often?</h2>' + table("Occupation", "Largest published position totals", pairs) + '</section>'
        if group != "Business locations":
            counts = Counter()
            for _, region, _, n in subset:
                counts[region] += n
            pairs = [(link(search("../../", **(filters | {"province": r})), region_name(r)), n) for r,n in counts.most_common()]
            body += '<section><h2>Where employers reported a business address</h2>' + table("Business location", "Published positions by location", pairs) + '</section>'
        if "noc" in filters:
            body += '<p>' + link("/wagewindow/?noc="+filters["noc"],"Compare Job Bank wages for this occupation in Wage Window") + '</p>'
        body += '<p>Original files: ' + ' · '.join(link(e["url"], period(e["quarter"]) + " workbook") for e in entries if e["quarter"] in active) + '.</p>'
        make(path, title, description, body, "../../")
        links[group].append((key, name))

    places, quarters, occupations = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        quarter, region, occupation, _ = row
        places[region].append(row)
        quarters[quarter].append(row)
        if occupation.partition("-")[0] in curated:
            occupations[occupation].append(row)
    if set(places) != set(index["regions"]):
        raise ValueError("Region directory and source rows differ")
    for value in sorted(places, key=region_name):
        name = region_name(value)
        add(slug(name), "Business locations", name, places[value], {"quarter":"all","province":value})
    for occupation, subset in sorted(occupations.items(), key=lambda pair: pair[0].partition("-")[2]):
        code, _, title = occupation.partition("-")
        add("noc-" + code, "Featured occupations", title + f" (NOC {code})", subset, {"quarter":"all","noc":code})
    for key in sorted(quarters, reverse=True):
        add(key.lower(), "Decision quarters", period(key), quarters[key], {"quarter":key})
    if len(paths) != len(set(paths)):
        raise ValueError("Guide slugs collide")
    body = ''.join(f'<section><h2>{label}</h2><ul class="link-list">' + ''.join('<li>' + link(k+"/",name) + '</li>' for k,name in items) + '</ul></section>' for label,items in links.items())
    make(directory, "Canadian LMIA records by place, occupation and quarter",
         f"Explore employer approvals from {start} to {end}. Select a summary to see approved positions, then open the matching employer records.", body, "../")
    from compliance import render as render_compliance
    paths.extend(render_compliance(stage))
    xml = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in sorted(paths):
        ET.SubElement(ET.SubElement(xml, "url"), "loc").text = base + path
    if tool["source"] == f'https://github.com/jsdyer/{tool["id"]}':
        ET.ElementTree(xml).write(stage / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    latest = entries[-1]
    intro = (f'<p>The latest workbook, {period(latest["quarter"])}, lists {latest["positions"]:,} approved positions across {latest["row_count"]:,} rows. '
             f'The lookup covers {start} through {end}.</p><ul class="link-list">' +
             ''.join('<li>' + link(directory+k+"/", name) + '</li>' for k,name in [(latest["quarter"].lower(), "Latest quarter"), *links["Featured occupations"][:2]]) + '</ul>')
    return intro
