# bahrain gaps batch 31: subjects 91-93

**Requester:** devin

You have shell access. Gap-fill subjects NUMBERED 91, 92, 93 in /Volumes/LaCie/devin-harvest/bahrain/gap-queue.md (extract with grep -n; numbers != line numbers). Find ONE citable open source each.

WORK STYLE — act immediately with short shell commands; do NOT draft long plans in your reasoning. HARD BUDGET: max 3 search commands per subject; if nothing suitable, write a 'Not found' row (hosts checked) and move on.

NO SOURCE REUSE: before choosing a URL, run grep -F '<url>' /Volumes/LaCie/devin-harvest/bahrain/gaps-report.md — if already used, pick another (fr/ar.wiki variant of same article counts as different URL, different en.wiki article preferred).

Manifest format: append ONE COMPACT JSON LINE via printf/json.dumps(separators=(',',':')) — no spaces after colons, no multi-line. Check the id isn't already present first.

Method per subject:
a) LOCAL FIRST: grep -ril '<keywords>' /Volumes/LaCie/bahrain-museum-raw/manifests/ /Volumes/LaCie/bahrain-museum-raw/index/ /Volumes/LaCie/bahrain-museum-raw/sources-raw/ | head -5.
b) web: curl -sI <host>/robots.txt once per host; en.wikipedia.org API extract (CC BY-SA) first; archive.org djvu.txt; fr/ar.wikipedia.org fallback; DOAJ. persee.fr CLOSED. Licences: PD (pre-1930), CC0, CC BY, CC BY-SA, gov works. No paywall/login/bot-check. No listed organisations.

FOUND: save extract to /Volumes/LaCie/devin-harvest/bahrain/sources/<slug>.md with header; printf-append ONE COMPACT JSON LINE to manifests/harvest_manifest-gap-fill.jsonl {"id":"gap-<n>","subject":...,"source_url":...,"local_path":...,"licence":...,"sha256":...,"size":...,"fetched_at":"<UTC ISO>"}; append gaps-report.md row at END.
NOT FOUND: manifest line source_url 'Not found' + report row with hosts checked.

REPORT ONLY: one line per subject, under 10 lines, after writes are done.
