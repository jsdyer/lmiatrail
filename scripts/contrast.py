"""Independent counts for two occupations from the same ESDC decision quarter."""
from html import escape
import json
import re

MONTHS = ("Jan–Mar", "Apr–Jun", "Jul–Sep", "Oct–Dec")


def add_occupation(summary, quarter, occupation, lmias, positions):
    if occupation == "(blank)":
        return  # No NOC to select. The full search retains this row.
    parsed = re.fullmatch(r"(\d{5})\s*[-–]\s*(.+)", occupation)
    if not parsed or any(type(value) is not int or value < 0 for value in (lmias, positions)):
        raise ValueError("Review occupation or count in " + quarter)
    code, title = parsed.groups()
    job = summary.setdefault(code, {"title": title, "totals": {}})
    if job["title"] != title:
        raise ValueError("Occupation title changed for " + code)
    counts = job["totals"].setdefault(quarter, [0, 0, 0])
    counts[0] += lmias
    counts[1] += positions
    counts[2] += 1


def comparison(summary, config, entries):
    """Keep a working comparison and evidence links even without JavaScript."""
    pairs = config["pairs"]
    key = config["quarter"]
    periods = {}
    for entry in entries:
        q = entry["quarter"]
        periods[q] = {"url": entry["url"], "period": f"{MONTHS[int(q[-1])-1]} {q[:4]}"}
    if key not in periods or not pairs:
        raise ValueError("Choose an available comparison quarter and occupation pairs")
    for slug, codes in pairs.items():
        if (not re.fullmatch("[a-z][a-z0-9-]*", slug) or len(codes) != 2
                or codes[0] == codes[1] or not all(key in summary.get(c, {}).get("totals", {}) for c in codes)):
            raise ValueError("Choose two distinct published occupation codes for " + slug)
    selected = next(iter(pairs.values()))
    high = max(1, *(summary[c]["totals"][key][1] for c in selected))
    rows = []
    for code in selected:
        job = summary[code]
        decisions, posts, _ = job["totals"][key]
        rows.append(f'''<a class="job-line" href="{escape(periods[key]['url'], quote=True)}">
          <span>{escape(job["title"])}</span><strong>{posts:,}</strong>
          <i aria-hidden="true" style="--share:{100*posts/high:.5f}%"></i>
          <small>{decisions:,} positive {"LMIAs" if decisions != 1 else "LMIA"} · NOC {code} · Open XLSX →</small></a>''')
    payload = json.dumps(dict(config=config, jobs=summary, periods=periods),
                         ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return f'''<section id="contrast" aria-labelledby="compare-question">
      <div class="contrast-head"><strong>Canada</strong>
        <span id="period-text">{periods[key]["period"]}</span>
        <select id="when" aria-label="Decision period for these occupations" hidden></select></div>
      <h2 id="compare-question">How many positions were approved?</h2>
      <div id="job-bars" aria-live="polite">{"".join(rows)}</div>
      <p class="meaning">One approval can cover several positions. It doesn’t confirm a hire.</p>
      <div id="compare-actions" hidden>
        <button type="button" id="another">Another pair →</button>
        <button type="button" id="switch-count">Show approvals</button>
      </div>
      <details id="choose-jobs" hidden><summary>Choose two occupations</summary>
        <label>First occupation<select id="job-one"></select></label>
        <label>Second occupation<select id="job-two"></select></label>
      </details>
      <details id="job-source"><summary>Source and counts</summary>
        <p>LMIA means Labour Market Impact Assessment. Employment and Social Development Canada (ESDC) publishes positive decisions. Personal names are excluded. These counts cannot measure the approval rate.</p>
        <p>In the <a id="source-file" href="{escape(periods[key]['url'], quote=True)}">quarterly workbook (XLSX)</a>, filter Occupation (E) by the five-digit code. Add Approved LMIAs (G) and Approved Positions (H) separately, across all streams and business locations.</p>
        <p id="job-math"></p>
        <p>Both bars start at zero. The longer one sets the scale. A dash means no matching published row.</p>
      </details>
      <script type="application/json" id="comparison-data">{payload}</script>
    </section>'''
