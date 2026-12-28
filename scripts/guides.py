"""Build linked HTML summaries and reconcile them with ESDC workbook totals."""
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
import json
import re
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
from refresh import FIELDS, EXTERNAL_REGION
from contrast import add_occupation, comparison


JOB_OFFER_CHECK = """<details id="job-offer">
<summary>A match can’t verify a job offer. How to check with the employer</summary>
<p>Someone posing as a recruiter can copy the employer name, location and occupation from this list. Even an exact match can’t prove an LMIA letter is genuine.</p>
<p>Find the employer’s official website without using links in the offer. Call the number listed there and ask, “Did you offer me this job, and does this recruiter represent you?”</p>
<p>Keep ID documents private until you know who you’re dealing with. Never pay for a job or reimburse recruitment fees. Work permit, medical exam and biometrics fees are separate.</p>
<p><a href="https://antifraudcentre-centreantifraude.ca/scams-fraudes/job-emploi-eng.htm" referrerpolicy="no-referrer">Canadian Anti-Fraud Centre advice on job scams</a> ·
<a href="https://www.canada.ca/en/employment-social-development/services/foreign-workers/protected-rights.html" referrerpolicy="no-referrer">ESDC guide to temporary foreign workers’ rights</a></p>
</details>"""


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


def unpack(stage, entry, summary):
    raw = (stage / "data" / (entry["quarter"] + ".json")).read_bytes()
    if sha256(raw).hexdigest() != entry["records_sha256"]:
        raise ValueError("Quarter and index fingerprints disagree")
    data = json.loads(raw)
    if tuple(data["fields"]) != FIELDS or len(data["records"]) != entry["row_count"]:
        raise ValueError("Unexpected record layout or incomplete file")
    if sum(record[-2] for record in data["records"]) != entry["lmias"]:
        raise ValueError("Quarter LMIA totals do not reconcile")
    rows = []
    for record in data["records"]:
        p, _, _, _, o = record[:5]
        region, occupation = data["labels"][0][p], data["labels"][4][o]
        add_occupation(summary, entry["quarter"], occupation, record[-2], record[-1])
        rows.append((entry["quarter"], region, occupation, record[-2], record[-1]))
    if sum(r[-1] for r in rows) != entry["positions"]:
        raise ValueError("Quarter position totals do not reconcile")
    return rows


def bar(value, high, kind):
    label = "approved positions" if kind == "positions" else "positive LMIAs"
    return (f'<span class="measure {kind}"><span class="track" aria-hidden="true">'
            f'<span style="width:{100*value/high:.5f}%"></span></span>'
            f'<strong>{value:,}<span class="sr"> {label}</span></strong></span>')


def national_chart(stage, prefix):
    index = json.loads((stage / "data/index.json").read_text())
    entries = index["quarters"]
    high = max(1, *(max(e["positions"], e["lmias"]) for e in entries))
    peak = max(entries, key=lambda e: e["positions"])
    bars = ''.join(
        f'<a class="pair" href="{prefix}#quarter={e["quarter"]}"><b>{period(e["quarter"])}</b>'
        f'<span>{bar(e["positions"], high, "positions")}{bar(e["lmias"], high, "lmias")}</span></a>'
        for e in entries)
    deeper = (link("places/trends/", "Compare quarters and see the source totals") if prefix == "./"
              else link("../../#quarter=all", "Rank occupations, business locations, streams or employers"))
    return f"""<div class="chart">
<p class="kicker">Canada · ESDC employer lists</p>
<h2>How many positions did Canada approve?</h2>
<p>Approvals peaked in {period(peak['quarter'])} among the quarters shown. ESDC listed <strong>{peak['positions']:,} approved positions</strong> and {peak['lmias']:,} positive assessments that quarter.</p>
<div class="legend"><span>Approved positions</span><span>Positive LMIAs</span></div>
{bars}</div>
<p>Choose a quarter to see its employers. Both bars start at zero and use the same scale. Each quarter covers three months from January to March (Q1) through October to December (Q4).</p>
<p>{deeper} · ESDC files checked {escape(index["checked_at"][:10])}</p>"""


def table(col, caption, pairs):
    high = max([1] + [value for _,value in pairs])
    return ('<div class="table-wrap"><table><caption>' + escape(caption) + '</caption><thead><tr><th scope="col">'
            + escape(col) + '</th><th scope="col">Approved positions</th></tr></thead><tbody>'
            + ''.join(f'<tr><th scope="row">{label}</th><td>{bar(value, high, "positions")}</td></tr>' for label, value in pairs)
            + '</tbody></table></div>')


def render_guides(stage, tool, config):
    index = json.loads((stage / "data/index.json").read_text())
    entries = index["quarters"]
    summary = {}
    rows = [r for q in entries for r in unpack(stage, q, summary)]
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

    def make(path, title, description, body, prefix, opening=None):
        if opening is None:
            opening = f"<h1>{escape(title)}</h1><p>{escape(description)}</p>"
        canonical = base + path
        tags = f'<link rel="canonical" href="{escape(canonical)}"><meta property="og:url" content="{escape(canonical)}">' if tool["source"] == f'https://github.com/jsdyer/{tool["id"]}' else ''
        if tags:
            crumbs = [("LMIA Trail", base)]
            if path != directory:
                crumbs.append(("Published summaries", base + directory))
            crumbs.append((title, canonical))
            schema = {"@context": "https://schema.org", "@type": "WebPage", "url": canonical,
                      "name": title, "description": description, "inLanguage": "en-CA",
                      "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                          {"@type": "ListItem", "position": i, "name": n, "item": u}
                          for i,(n,u) in enumerate(crumbs,1)]}}
            encoded = json.dumps(schema).replace("<", r"\u003c")
            tags += (f'<meta property="og:title" content="{escape(title)} · LMIA Trail">'
                     f'<meta property="og:description" content="{escape(description)}">'
                     '<meta property="og:type" content="website"><meta name="twitter:card" content="summary">'
                     '<meta property="og:image" content="https://coolcode.ca/assets/coolcode-share.png">'
                     f'<script type="application/ld+json">{encoded}</script>')
        html = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · LMIA Trail</title><meta name="description" content="{escape(description, quote=True)}">{tags}
<link rel="icon" href="{prefix}favicon.svg"><link rel="stylesheet" href="{prefix}style.css"><link rel="stylesheet" href="{prefix}records.css"></head><body><a class="skip" href="#main">Skip to results</a>
<header><a href="https://coolcode.ca/">← CoolCode.ca</a>{link(prefix, 'LMIA Trail lookup')}</header>
<main id="main"><p class="eyebrow">Canada / Positive LMIA records</p>{opening}{body}
<section class="sources"><h2>Read these figures</h2><p>Each position was approved on a positive Labour Market Impact Assessment.
The records describe the employer’s business address, which can differ from the worksite. Approvals can be cancelled.
The list excludes personal names and cannot establish whether a work permit was issued or a person was hired.</p>
{JOB_OFFER_CHECK}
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
        lmias = sum(r[-2] for r in subset)
        opening = (f'<h1>{escape(name)}</h1><p class="period">{escape(coverage)}</p>'
                   f'<dl><div><dt>Approved positions</dt><dd>{positions:,}</dd></div>'
                   f'<div><dt>Positive LMIAs</dt><dd>{lmias:,}</dd></div></dl>'
                   f'<p>One assessment can cover several positions. These {len(subset):,} published rows '
                   'show business addresses. Worksites can differ. Approvals don’t confirm hires.</p>')
        body = '<p class="open-rows">' + link(search("../../", **filters), "Open these rows in the employer lookup →") + '</p>'
        if group != "Decision quarters":
            by_quarter = Counter()
            for quarter, _, _, _, n in subset:
                by_quarter[quarter] += n
            pairs = [(link(search("../../", **(filters | {"quarter": k})), period(k)), n) for k,n in sorted(by_quarter.items())]
            body += '<section><h2>When positions were approved</h2>' + table("Decision period", "Positions in each quarter with listed records", pairs) + '</section>'
        if group != "Featured occupations":
            occupations = Counter()
            for _, _, occupation, _, n in subset:
                occupations[occupation] += n
            pairs = []
            for occupation, n in occupations.most_common(8):
                code, _, label = occupation.partition("-")
                anchor = link(search("../../", **(filters | {"noc": code})), label + " (" + code + ")") if code.isdigit() else escape(occupation.replace("(blank)", "Occupation unspecified"))
                pairs.append((anchor,n))
            body += '<section><h2>Which occupations account for the most approved positions?</h2>' + table("Occupation", "Largest published position totals", pairs) + '</section>'
        if group != "Business locations":
            counts = Counter()
            for _, region, _, _, n in subset:
                counts[region] += n
            pairs = [(link(search("../../", **(filters | {"province": r})), region_name(r)), n) for r,n in counts.most_common()]
            body += '<section><h2>Where employers reported a business address</h2>' + table("Business location", "Published positions by location", pairs) + '</section>'
        if "noc" in filters:
            body += '<p>' + link("/wagewindow/?noc="+filters["noc"],"Compare Job Bank wages for this occupation in Wage Window") + '</p>'
        body += '<p>Original files: ' + ' · '.join(link(e["url"], period(e["quarter"]) + " workbook") for e in entries if e["quarter"] in active) + '.</p>'
        make(path, title, description, body, "../../", opening)
        links[group].append((key, name))

    places, quarters, occupations = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        quarter, region, occupation, _, _ = row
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
    trend = directory + "trends/"
    body = '<p>' + link("trends/", "Compare positive LMIAs and approved positions by quarter") + '</p>' + body
    workbooks = ''.join('<li>' + link(e["url"], period(e["quarter"])+" workbook") +
                        f' · {e["row_count"]:,} published rows</li>' for e in entries)
    make(trend, "Canadian LMIA approvals by quarter",
         f"Compare approved positions with positive Labour Market Impact Assessments from {start} to {end}. Open any quarter to explore the employer records.",
         national_chart(stage, "../../") +
         '<h2>Why are there two counts?</h2><p>One positive assessment can cover several positions. '
         'The bars sum each of the two count columns in the published employer rows. '
         'The files contain positive decisions only, so these figures cannot give an approval rate. '
         'Seasonal hiring can affect comparisons between adjacent quarters.</p>'
         '<h2>Check the original spreadsheets</h2><ul>' + workbooks + '</ul>', "../../")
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
             ''.join('<li>' + link(directory+k+"/", name) + '</li>' for k,name in [("trends", "Quarterly approval charts"), (latest["quarter"].lower(), "Latest quarter"), *links["Featured occupations"][:2]]) + '</ul>')
    return intro, comparison(summary, config["opening_comparison"], entries)
