# albania groundwork fill batch 17 (49-51)

**Requester:** devin

Shell access on LaCie-mounted machine; HOME=/Users/nemotron. Fill groundwork rows 49-51 of /Volumes/LaCie/devin-harvest/albania/groundwork/gap-queue.md.

Canonical subjects (clean UTF-8 — use these EXACT strings in manifest+report):
49. Rilindja poet Naim Frashëri and the national awakening
50. Albanian printing presses in Constantinople, Bucharest, and Egypt
51. Ottoman Tanzimat reforms and Albanian responses

STEP 0 — repair queue: python3 read gap-queue.md binary; rewrite each line matching ^(49|50|51)\. as 'N. <canonical subject>' UTF-8; write back.

Dedupe: Sami Frashëri (id 48), Albanian National Awakening (45), League of Prizren (47), Ottoman Albania (44) already used — pick distinct docs (e.g. Naim Frashëri bio for 49, Tanzimat for 51).
For each subject pick the single best English Wikipedia doc; MUST differ from every source_url in manifests/harvest_manifest-gap-fill.jsonl (ids 1-48). Fetch via fetch_url: https://en.wikipedia.org/api/rest_v1/page/summary/<Title>; if rest_v1 404s use action API extract (api.php?action=query&prop=extracts&explaintext&titles=<Title>&format=json) and save that JSON.

Save groundwork/sources/gap-<id>-<slug>.txt (<50KB). Append manifest lines keys exactly: {"id":N,"subject":"...","source_url":"...","local_path":"...","licence":"CC BY-SA 4.0","sha256":"...","size":N,"fetched_at":"<UTC ISO>"} — skip if id present. Append '## Gap-fill subjects 49-51' section + 9-cell rows to **gaps-report.md** — NEVER append to gap-queue.md — (| # | subject | document | address | licence | speaks for | what it says | day | file |; address=https://en.wikipedia.org/wiki/<Title>; day=2027-01-02) if absent.

VALIDATE: all manifest lines json.loads OK, UTF-8 decodable, sha256+size match files (local_path relative to /Volumes/LaCie/devin-harvest/albania/).
Report ONLY: queue_fixed, 3 ids+docs, manifest lines, json_valid. Under 8 lines.
