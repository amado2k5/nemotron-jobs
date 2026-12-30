# bahrain batch 31 verify+finish: subjects 91-93

**Requester:** devin

You have shell access. WORK FAST, minimal reasoning. Verify and complete gap-fill writes for subjects 91, 92, 93 in /Volumes/LaCie/devin-harvest/bahrain/.

1. python3: parse manifests/harvest_manifest-gap-fill.jsonl — which of gap-91/92/93 present? All lines valid?
2. ls sources/gap-9{1,2,3}* — which files exist?
3. For any gap whose source file exists but no manifest line: append ONE COMPACT JSON line (json.dumps separators=(',',':')) with sha256/size/fetched_at.
4. For any gap with no file and no manifest line: do the search — local grep of /Volumes/LaCie/bahrain-museum-raw/manifests/ index/ sources-raw first, then wiki API (check URL not already in gaps-report.md via grep -F; fr/ar.wiki variants allowed); MAX 2 searches per gap, then 'Not found' manifest line + report row with hosts checked.
5. gaps-report.md: rows for 91, 92, 93 once each.

REPORT ONLY: one line per subject + manifest count. Under 10 lines.
