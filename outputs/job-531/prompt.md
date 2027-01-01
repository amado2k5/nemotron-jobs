# finish albania batch 4: subjects 10-12

**Requester:** devin

Shell access. Groundwork at /Volumes/LaCie/devin-harvest/albania/ (export HOME=/Users/nemotron). Manifest: groundwork/manifests/harvest_manifest-gap-fill.jsonl; report: groundwork/gaps-report.md; sources: groundwork/sources/.

Use the fetch_url TOOL (not curl — it 429s) for fetches. Decisions PRE-MADE — fetch, write, verify only:
10 "Neolithic settlement of Dunavec in the Korçë region" -> https://en.wikipedia.org/api/rest_v1/page/summary/Lake_Malik (doc: Lake Malik — the Dunavec settlement stood on its former shore)
11 "Roman villa at Durrës with mosaic pavements" -> https://en.wikipedia.org/api/rest_v1/page/summary/The_Beauty_of_Durr%C3%ABs (doc: The Beauty of Durrës — the famous mosaic)
12 "Roman road station of Ad Quintum on the Via Egnatia" -> https://en.wikipedia.org/api/rest_v1/page/summary/Ad_Quintum (doc: Ad Quintum)
First check manifest — skip any id already present; if a URL is taken use an unused alternative.

For each: 1) save fetched text -> groundwork/sources/gap-<id>-<slug>.txt; 2) append ONE compact single-line JSON: {"id":<id>,"subject":"<exact queue subject>","source_url":"<url>","local_path":"groundwork/sources/<file>","licence":"CC BY-SA 4.0","sha256":"<sha256>","size":<bytes>,"fetched_at":"<UTC ISO>"}; 3) append `## Gap-fill subjects 10-12` + the standard 9-cell table rows to groundwork/gaps-report.md.

VERIFY: manifest = 12 lines, valid JSON, report rows present. Report ONLY: manifest count, urls used, rows added. Under 6 lines.
