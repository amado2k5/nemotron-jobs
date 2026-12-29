# lebanon gaps batch 15: subjects 43-45

**Requester:** devin

You have shell access. Continue the established gap-filling pipeline — same protocol, few steps.

Subjects 43-45 of /Volumes/LaCie/devin-harvest/lebanon/gap-queue.md — read the queue file, take subjects numbered 43, 44, 45. Find ONE citable open source for each.

Method per subject:
a) grep local harvest first: grep -ril '<keywords>' /Volumes/LaCie/lebanon-museum-raw/manifests/ /Volumes/LaCie/lebanon-museum-raw/index/ /Volumes/LaCie/lebanon-museum-raw/articles/ /Volumes/LaCie/lebanon-museum-raw/sources-raw/ | head -5.
b) else web via APIs (curl -sI <host>/robots.txt before first fetch from a host): archive.org advancedsearch output=json + djvu.txt; en.wikipedia.org API (CC BY-SA); DOAJ. persee.fr CLOSED. Licences: PD (pre-1930), CC0, CC BY, CC BY-SA, gov works. Never bypass paywall/login/bot-check. No listed-organisation material. Do not reuse a source already in gaps-report.md.

FOUND: save to /Volumes/LaCie/devin-harvest/lebanon/sources/<slug>.<ext>; append JSONL manifest line to manifests/harvest_manifest-gap-fill.jsonl {"id":"gap-<n>","subject":...,"source_url":...,"local_path":...,"licence":...,"sha256":...,"size":...,"fetched_at":"<UTC ISO>"} using printf >> (no heredocs); append gaps-report.md row. NOT FOUND: Not found row with hosts checked.

REPORT ONLY: one line per subject, under 10 lines. Do not end the job until all writes are done — your final answer must come after the last write command succeeds.
