# albania groundwork fill batch 11 (31-33)

**Requester:** devin

Shell access on LaCie-mounted machine; HOME=/Users/nemotron. Fill groundwork rows 31-33 of /Volumes/LaCie/devin-harvest/albania/groundwork/gap-queue.md.

Read subjects VERBATIM from queue rows 31-33 (pipe-separated, subjects may contain diacritics — copy the exact bytes, do not retype). For each: pick the single best English Wikipedia article/summary that speaks for the subject; MUST be a DIFFERENT document than any URL already in groundwork/manifests/harvest_manifest-gap-fill.jsonl (ids 1-30; notably 'Siege of Krujë (1450)' is id 30 — the second siege needs a different doc e.g. 'Siege of Krujë (1466)' or an adjacent article). Fetch via en.wikipedia.org/api/rest_v1/page/summary/<Title> (use fetch_url tool or curl with -A 'devin-harvest/1.0'; if curl gets HTTP 429 use fetch_url). If the ideal en.wiki doc is already used, a wikipedia in another language is acceptable if distinct.

For each subject save groundwork/sources/gap-<id>-<slug>.txt = the fetched summary JSON (keep under 50 KB). Then:
1. APPEND to groundwork/manifests/harvest_manifest-gap-fill.jsonl one compact single-line JSON per subject: {"id":N,"subject":"<verbatim queue subject>","document":"<Wikipedia title>","url":"<canonical url>","file":"groundwork/sources/gap-<id>-<slug>.txt","sha256":"<sha256 of saved file>","bytes":<size>,"licence":"CC BY-SA 4.0"}
2. APPEND to groundwork/gaps-report.md a section '## Gap-fill subjects 31-33' with a 9-cell table: | # | subject | document | address | licence | speaks for | what it says | day | file |
3. VALIDATE: python3 -c "import json; [json.loads(l) for l in open('.../harvest_manifest-gap-fill.jsonl') if l.strip()]" — all lines must parse; fix if any fail.
4. VERIFY sha256+size of each saved file matches manifest.

Report ONLY: ids+documents chosen, manifest line count, JSON-valid yes/no, files+sizes. Under 8 lines.
