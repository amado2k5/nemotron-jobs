# afghanistan gap-fill batch 38: subjects 112-114

**Requester:** devin

Shell access. Gap-fill groundwork for /Volumes/LaCie/devin-harvest/afghanistan/ (HOME=/Users/nemotron; use env HOME=/Users/nemotron on every command).

Subjects from groundwork/gap-queue.md:
112. Garden and orchard cultivation at Istalif
113. Kilns and glazed ceramics in Istalif after displacement
114. Historic Sikh and Hindu worship sites in Jalalabad

For EACH subject, find ONE freely-licensed web document (prefer Wikipedia REST summary: https://<lang>.wikipedia.org/api/rest_v1/page/summary/<Title> — en first, then other-language wikis like fa/de/fr/ar if the en URL is already used; 'Not found' with hosts checked is acceptable).
NOTE: en.wiki 'Istalif' was used for subject 75 (so 112 AND 113 each need different sources — e.g. different-language Istalif articles, or orchard/kiln/pottery-specific articles); 'Hinduism_in_Afghanistan' used for subject 47; 'Sikhism'/'Jalalabad' may need checking — for 114 try e.g. 'Sikhs_in_Afghanistan' or Jalalabad Sikh site articles, else a different-language wiki.

HARD RULES:
- No source_url may appear twice in groundwork/gaps-report.md AND no two rows may point to the same Wikipedia article (en.wiki 'X', en.wiki api/rest_v1 'X', and m.wiki 'X' are the same document — a different-language wiki counts as a different URL). Before choosing, grep -F the report for the article title AND variants.
- Fetch to groundwork/sources/ with filename gap-<n>-<slug>.txt (do NOT double-prefix if slug already starts with gap-).
- APPEND ONLY to groundwork/manifests/harvest_manifest-gap-fill.jsonl — never rewrite/truncate the file. One compact single-line JSON per subject: {"id":<n>,"subject":"...","source_url":"...","local_path":"groundwork/sources/<file>","licence":"CC BY-SA 4.0","sha256":"<sha256>","size":<bytes>,"fetched_at":"<UTC ISO>"} separators=(',',':'). For not-found: source_url=null, local_path=null, sha256=null, size=0.
- Append ONE row per subject to groundwork/gaps-report.md section '## Gap-fill subjects 112-114' with EXACTLY 9 columns: | # | subject | document | address | licence | speaks for | what it says | day | file |
- Do NOT duplicate the section header if it exists; append rows under it.
- Verify manifest has one valid compact line per subject id 1..114 and report has one row per subject before finishing.

Report ONLY: per subject 'n = Found <title>' or 'n = Not found (checked: ...)'. Under 10 lines.
