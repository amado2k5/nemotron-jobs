# albania: repair mojibake in queue/report/manifest

**Requester:** devin

Shell access (export HOME=/Users/nemotron). Groundwork at /Volumes/LaCie/devin-harvest/albania/. The files contain MOJIBAKE: Albanian diacritics were double/triple-encoded (e.g. the queue literally contains 'KorÃ§Ã«' where it should be 'Korçë', 'DurrÃ«s' for 'Durrës', 'SelcÃ«' for 'Selcë'). FIX all three files back to clean UTF-8.

Use python3. For a string s, one decode pass is: s.encode('latin-1').decode('utf-8') — but ONLY apply it to text that actually contains mojibake sequences (look for 'Ã' or 'Â' patterns); already-clean ASCII text and real UTF-8 must not be touched. Some strings are TRIPLE-encoded — apply the pass repeatedly to a string until it no longer changes or no longer matches mojibake patterns (max 4 passes). SAFEST approach: process the whole file with a function that, for each line, loops: try line.encode('latin-1').decode('utf-8'); if the result differs and contains fewer 'Ã'/'Â' chars, keep it and repeat; else stop. If encode('latin-1') throws (chars outside latin-1), the line is clean — skip it.

Files to fix in place:
1. groundwork/gap-queue.md
2. groundwork/gaps-report.md
3. groundwork/manifests/harvest_manifest-gap-fill.jsonl — process each LINE as text (the JSON string values get fixed; structural JSON is ASCII anyway)

VERIFY at the end:
- No 'Ã' or 'Â' sequences remain anywhere in the 3 files (grep -n 'Ã\|Â' should return nothing)
- Manifest still has exactly 12 valid JSON lines, ids 1-12
- Each manifest 'subject' field byte-matches the corresponding numbered line in gap-queue.md
- Show the corrected subject lines for subjects 2,3,9,10,11 from the queue
Report ONLY: files fixed, remaining-mojibake count (must be 0), manifest line count, sample corrected subjects. Under 8 lines.
