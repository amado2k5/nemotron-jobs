# afghanistan gap-fill batch 19: subjects 55-57

**Requester:** devin

Shell access. Gap-fill groundwork for /Volumes/LaCie/devin-harvest/afghanistan/ (HOME=/Users/nemotron; use env HOME=/Users/nemotron on every command).

Subjects from groundwork/gap-queue.md:
55. Hanafi legal learning in medieval Ghazni
56. Early Muslim communities in the Sistan borderlands
57. Religious schools and manuscript circulation in Kabul

For EACH subject, find ONE freely-licensed web document (prefer Wikipedia REST summary: https://<lang>.wikipedia.org/api/rest_v1/page/summary/<Title> — en first, then other-language wikis like fa/de/fr/ar if the en URL is already used; 'Not found' with hosts checked is acceptable).

HARD RULES:
- No source_url may appear twice in groundwork/gaps-report.md. Before choosing a URL, grep -F the report for it AND for variants (%28/%29 vs literal parens, space vs underscore). Different-language wikis count as different URLs.
- Fetch to groundwork/sources/ with filename gap-<n>-<slug>.txt (do NOT double-prefix if slug already starts with gap-).
- Append ONE compact single-line JSON object per subject to groundwork/manifests/harvest_manifest-gap-fill.jsonl: {"id":<n>,"subject":"...","source_url":"...","local_path":"groundwork/sources/<file>","licence":"CC BY-SA 4.0","sha256":"<sha256 of file>","size":<bytes>,"fetched_at":"<UTC ISO>"} with separators=(',',':'). For not-found use source_url=null, local_path=null, sha256=null, size=0.
- Append ONE row per subject to groundwork/gaps-report.md section '## Gap-fill subjects 55-57' with EXACTLY 9 columns: | # | subject | document | address | licence | speaks for | what it says | day | file |
  # = subject number, document = page title, address = source URL, licence = CC BY-SA 4.0, speaks for = what community/tradition the doc speaks for, what it says = 1-line summary, day = today's date, file = local filename.
- Do NOT duplicate the section header if it exists; append rows under it.
- Verify manifest has one valid compact line per subject id 1..57 and report has one row per subject before finishing.

Report ONLY: per subject 'n = Found <title>' or 'n = Not found (checked: ...)'. Under 10 lines.
