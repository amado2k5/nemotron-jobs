# bahrain gaps batch 41: subjects 121-123

**Requester:** devin

You have shell access. Gap-fill subjects NUMBERED 121, 122, 123 in /Volumes/LaCie/devin-harvest/bahrain/gap-queue.md (extract with grep -n; numbers != line numbers). Find ONE citable open source each.

WORK STYLE — act immediately with short shell commands; do NOT draft long plans in your reasoning. HARD BUDGET: max 3 search commands per subject; if nothing suitable, write a 'Not found' row (hosts checked) and move on.

NO SOURCE REUSE: grep -F '<url>' gaps-report.md first; fr/ar/pl.wiki variant counts as different URL.

Manifest: ONE COMPACT JSON LINE per subject via json.dumps(separators=(',',':')); check id absent first.

Method: a) LOCAL grep of /Volumes/LaCie/bahrain-museum-raw/manifests/ index/ sources-raw; b) web: robots.txt once per host, en.wiki API extract first (if prop=extracts empty, use api/rest_v1/page/summary or action=parse wikitext), archive.org djvu.txt, fr/ar/pl.wiki fallback. Licences PD/CC0/CC BY/CC BY-SA/gov. No paywall/login/organisations.

FOUND: save extract to sources/<slug>.md with header; append manifest line {"id":"gap-<n>","subject":...,"source_url":...,"local_path":...,"licence":...,"sha256":...,"size":...,"fetched_at":"<UTC ISO>"}; append gaps-report.md row. NOT FOUND: 'Not found' line + row with hosts checked.

REPORT ONLY: one line per subject, under 10 lines.
