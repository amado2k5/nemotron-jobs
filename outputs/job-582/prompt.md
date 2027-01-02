# albania groundwork fill batch 23 (67-69)

**Requester:** devin

Shell access on LaCie-mounted machine; HOME=/Users/nemotron. Fill groundwork rows 67-69 of /Volumes/LaCie/devin-harvest/albania/groundwork/gap-queue.md.

Canonical subjects (clean UTF-8 — use these EXACT strings in manifest+report):
67. Atheist state campaign and the closure of mosques, churches, and tekkes
68. Self-reliance policy and Albania's isolation from the outside world
69. Post-1991 pyramid schemes collapse and civil unrest of 1997

STEP 0 — queue repair: python3 binary-read gap-queue.md; for each line matching ^(67|68|69)\. replace whole line with 'N. <canonical subject>' UTF-8 via lines[i]=... then b'\n'.join; never filter the file; verify ^\d+\. rows == 150 after write, else abort+report.

For each subject pick the single best English Wikipedia doc; MUST differ from every source_url in manifests/harvest_manifest-gap-fill.jsonl (ids 1-66). Likely: 67 State atheism / Religion in communist Albania; 68 People's Socialist Republic of Albania is used (id 65) so pick e.g. Albanian–Soviet split or Hoxhaism; 69 Albanian civil unrest of 1997 / pyramid schemes.
Fetch via fetch_url: https://en.wikipedia.org/api/rest_v1/page/summary/<Title>; if rest_v1 404s use action API extract (api.php?action=query&prop=extracts&explaintext&titles=<Title>&format=json) and save that JSON. Save groundwork/sources/gap-<id>-<slug>.txt (<50KB).
Append manifest lines keys exactly {"id":N,"subject":"...","source_url":"...","local_path":"...","licence":"CC BY-SA 4.0","sha256":"...","size":N,"fetched_at":"<UTC ISO>"} — skip if id present. Append '## Gap-fill subjects 67-69' + 9-cell rows to **gaps-report.md** (NEVER gap-queue.md; address=https://en.wikipedia.org/wiki/<Title>; day=2027-01-02) if absent.
VALIDATE: manifest all lines json.loads, UTF-8, sha256+size match files; queue still 150 numbered rows.
Report ONLY: queue_fixed, 3 ids+docs, manifest lines, json_valid, queue_rows. Under 8 lines.
