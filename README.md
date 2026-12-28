# LMIA Trail

[Search Canadian LMIA employer records](https://coolcode.ca/lmiatrail/) · [Browse published summaries](https://coolcode.ca/lmiatrail/places/)

Order matching records by approved positions, employer name or newest decision quarter. The chart still covers every matching row. Selecting a linked employer name starts a separate search across all quarters and business locations using its exact published spelling. Back returns to the earlier filters and row order.

<!-- coolcode:guide -->
A Labour Market Impact Assessment (LMIA) considers how hiring a foreign worker could affect jobs in Canada. In April–June 2026, deck officers and fish and seafood plant workers each had 25 positive LMIAs in the Canadian employer lists. Those approvals covered 36 and 471 positions respectively. Switch the chart between approvals and positions. Choose two occupations or change the quarter, then open a bar to see the employer rows. Try Halifax cooks, BC carpenters or Langley. Choose a quarter, then rank matching positions by occupation, employer name, business location or program stream. Select any bar to see the underlying records. The address may be a head office. Enter a legal or operating name, an occupation, a five-digit NOC code or a business location. Choose one decision quarter or search across the available archive from 2025 Q3 onward. Compare approved position counts, open the original workbook, or follow an occupation to Job Bank wages in Wage Window. An approval can be cancelled and does not establish a hire, an open job or a work permit.
Use the separate IRCC lookup to search employer inspection findings under both the TFWP and the LMIA-exempt International Mobility Program. Results use the published legal and operating names.
<!-- /coolcode:guide -->

## Data and interpretation

A matching record cannot verify a job offer or LMIA letter. The [job offer guidance](https://coolcode.ca/lmiatrail/#job-offer) also appears on published summaries and works without JavaScript. Find the employer’s official number independently and ask whether they made the offer and authorized the recruiter. See the [Canadian Anti-Fraud Centre’s guidance on job scams](https://antifraudcentre-centreantifraude.ca/scams-fraudes/job-emploi-eng.htm) and [ESDC’s guide to temporary foreign workers’ rights](https://www.canada.ca/en/employment-social-development/services/foreign-workers/protected-rights.html).

Employment and Social Development Canada publishes [positive LMIA employer workbooks](https://open.canada.ca/data/en/dataset/90fed587-1364-4f33-a9ee-208181dc0b97) under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Each row identifies the employer as recorded, the business address, program stream, occupation and two distinct counts. One assessment can cover multiple approved positions. Search and summaries total the published positions. ESDC excludes personal names, and employer names can vary across records. The business address may be a head office, including one outside Canada, and may differ from the worksite. We preserve ESDC’s spelling. A search for a brand may miss an independently named franchisee. Blank occupation values remain searchable under the other fields. The official catalogue links earlier periods beyond this tool’s archive.

## Reading the charts

In the [two-occupation comparison](https://coolcode.ca/lmiatrail/#pair=sea&when=2026Q2), filter the positive worksheet in the selected ESDC workbook by each five-digit NOC in Occupation (E). Sum Approved LMIAs (G) and Approved Positions (H) separately. In 2026 Q2, code 72602 spans seven rows and 94142 spans 23. The two bars use a shared zero and the larger displayed total. A dash means no published row for that occupation and quarter. Rows without codes stay in the lookup and national totals. The browser link records the pair, decision quarter and measure.

The [quarterly comparison](https://coolcode.ca/lmiatrail/places/trends/) sums the two published count columns separately. Each pair uses the same zero and maximum as every other pair in that chart. These employer lists cover positive assessments only. Neither an approval rate nor a count of unique people can be calculated from these totals. Seasonal work can shift quarter-to-quarter counts.

The interactive charts include every matching row before pagination. A quarter with no matching row is labelled explicitly. Empty searches and failed downloads never draw a zero. Ranking bars use the largest displayed total as their maximum. Shares use all matching positions, including groups below the first ten, and round to one decimal place. Employer names are grouped as published, across addresses. This can combine unrelated businesses or separate spelling variants. An occupation group uses the displayed title and code. Business location groups use the province, territory or overseas head office category.

Selecting a bar adds an exact filter and updates the shareable fragment. Remove it above the chart, go back, or submit the search form for a fresh search. The generated place, occupation and quarter pages retain numeric tables with bars scaled within each table. The national comparison and summaries work without JavaScript. All are rebuilt with the sitemap on each deployment.

## Expand or customize

In `data/sources.json`, set `opening_comparison.quarter` to a collected quarter. Add a named pair such as `"kitchen": ["63200", "63202"]` to `opening_comparison.pairs`. The first pair opens by default. Each pair needs distinct codes present in the starting quarter. Visitors can choose any two codes in the archive, independent of these examples. Run the checks and build below, then push the checked changes to main for Pages. No new collection is required for a pair already in the archive.

Edit `data/sources.json` to add NOC codes to `occupation_guides` or change the earliest supported quarter. The collector requires contiguous English quarterly XLSX resources with the supported NOC 2021 layout. It checks every included file and retains older collected quarters as the archive grows. To extend into an older schema, add explicit mappings and corresponding tests. The collector stops if a previously listed quarter disappears or required workbook fields change.

Install `python3 -m pip install -r scripts/collector-requirements.txt` and run `python3 scripts/refresh.py` for a fresh snapshot. The Actions workflow checks ESDC each Wednesday at 09:23 UTC and supports manual dispatch. The catalogue check time and each source file’s SHA-256 are recorded in `web/data/index.json`. A successful check can find exactly the same quarterly release. The collector validates every workbook before saving and dispatches the Pages workflow after saving. Failed checks retain the last published records and check time. The schedule guard monitors refresh.yml and itself.

## Build and check

The build uses Python’s standard library and the checked data in `web/data/`. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, and `python3 scripts/build.py`. Install the browser test requirements and Chromium, then run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use a system Chrome or Chromium. Serve `dist/` with `python3 -m http.server --directory dist`. Push checked changes to main to deploy. Never commit dist.

Edit the example links in `web/index.html` to add another starting search. Copy the fragment from a tested lookup, escape ampersands in HTML, and rerun the browser test.

Inputs are processed locally. A query is stored in the URL fragment so it can be shared without including it in an HTTP request. The opening page includes occupation totals by quarter. A search downloads first-party employer records for the selected quarters. No accounts, saved searches, ads or sponsored rankings.

IRCC’s employer findings are checked with `python scripts/compliance.py` during the existing weekly refresh. Source text, attribution, reproduction terms and check date appear on both compliance pages. Keep these records separate from ESDC approvals.
