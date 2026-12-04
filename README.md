# LMIA Trail

[Search Canadian LMIA employer records](https://coolcode.ca/lmiatrail/) · [Browse published summaries](https://coolcode.ca/lmiatrail/places/)

<!-- coolcode:guide -->
A Labour Market Impact Assessment (LMIA) considers how hiring a foreign worker could affect jobs in Canada. Try Halifax cooks or BC carpenters to see which businesses received positive decisions and how many positions were approved for each. The address may be a head office. Enter a legal or operating name, an occupation, a five-digit NOC code or a business location. Choose one decision quarter or search across the available archive from 2025 Q3 onward. Compare approved position counts, open the original workbook, or follow an occupation to Job Bank wages in Wage Window. An approval can be cancelled and does not establish a hire, an open job or a work permit.
Use the separate IRCC lookup to search employer inspection findings under both the TFWP and the LMIA-exempt International Mobility Program. Results use the published legal and operating names.
<!-- /coolcode:guide -->

## Data and interpretation

Employment and Social Development Canada publishes [positive LMIA employer workbooks](https://open.canada.ca/data/en/dataset/90fed587-1364-4f33-a9ee-208181dc0b97) under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Each row identifies the employer as recorded, the business address, program stream, occupation and two distinct counts. One assessment can cover multiple approved positions. Search and summaries total the published positions. ESDC excludes personal names, and employer names can vary across records. The business address may be a head office, including one outside Canada, and may differ from the worksite. We preserve ESDC’s spelling. A search for a brand may miss an independently named franchisee. Blank occupation values remain searchable under the other fields. The official catalogue links earlier periods beyond this tool’s archive.

## Expand or customize

Edit `data/sources.json` to add NOC codes to `occupation_guides` or change the earliest supported quarter. The collector requires contiguous English quarterly XLSX resources with the supported NOC 2021 layout. It checks every included file and retains older collected quarters as the archive grows. To extend into an older schema, add explicit mappings and corresponding tests. The collector stops if a previously listed quarter disappears or required workbook fields change.

Install `python3 -m pip install -r scripts/collector-requirements.txt` and run `python3 scripts/refresh.py` for a fresh snapshot. The Actions workflow checks ESDC each Wednesday at 09:23 UTC and supports manual dispatch. The catalogue check time and each source file’s SHA-256 are recorded in `web/data/index.json`. A successful check can find exactly the same quarterly release. The collector validates every workbook before saving and dispatches the Pages workflow after saving. Failed checks retain the last published records and check time. The schedule guard monitors refresh.yml and itself.

## Build and check

The build uses Python’s standard library and the checked data in `web/data/`. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, and `python3 scripts/build.py`. Install the browser test requirements and Chromium, then run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use a system Chrome or Chromium. Serve `dist/` with `python3 -m http.server --directory dist`. Push checked changes to main to deploy. Never commit dist.

Inputs are processed locally. A query is stored in the URL fragment so it can be shared without including it in an HTTP request. The page downloads a first-party static data file only for each selected quarter. No accounts, saved searches, ads or sponsored rankings.

IRCC’s employer findings are checked with `python scripts/compliance.py` during the existing weekly refresh. Source text, attribution, reproduction terms and check date appear on both compliance pages. Keep these records separate from ESDC approvals.
