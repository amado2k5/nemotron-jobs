# bahrain fix+sync batch 39: retry ar.wiki extracts, push metadata

**Requester:** devin

You have shell access. export HOME=/Users/nemotron first. git push DOES NOT WORK — gh api only. WORK FAST.

PART A — retry gap-115/116 sources. prop=extracts returned empty for these ar.wiki pages but content EXISTS — use action=parse wikitext instead:
- gap-115: curl 'https://ar.wikipedia.org/w/api.php?action=parse&page=قلعة_البحرين&prop=wikitext&format=json' -> strip wikitext markup crudely -> if >500 chars of text, save to sources/gap-115-qalat-al-bahrain-ar.md with header (Source/URL/Licence CC BY-SA/Fetched/Subject), REWRITE its manifest line to source_url https://ar.wikipedia.org/wiki/قلعة_البحرين + local_path + sha256 + size (keep single-line compact JSON), update report row to Found.
- gap-116: same with page=الحجر_(بحرين) -> url https://ar.wikipedia.org/wiki/الحجر_(بحرين) -> sources/gap-116-al-hajar-ar.md (this article documents excavated burial mounds — on-topic).
URL-encode Arabic titles in the curl URL. If parse also yields nothing within 1 try each, leave as Not found.

PART B — sync via gh api: sha=$(gh api repos/amado2k5/bahrain-museum/branches/main --jq '.commit.sha'); gh api repos/amado2k5/bahrain-museum/git/refs/heads/groundwork/sync -X DELETE 2>/dev/null; gh api repos/amado2k5/bahrain-museum/git/refs -X POST -f ref='refs/heads/groundwork/sync' -f sha=$sha. PUT 4 files under groundwork/ from /Volumes/LaCie/devin-harvest/bahrain/: gap-queue.md, gaps-report.md, manifests/harvest_manifest-gap-fill.jsonl, STATUS.md. Pattern: sha=$(gh api repos/amado2k5/bahrain-museum/contents/<path>?ref=groundwork/sync --jq '.sha' 2>/dev/null); gh api repos/amado2k5/bahrain-museum/contents/<path> -X PUT -f message='sync groundwork' -f branch=groundwork/sync -f content="$(base64 -i <local> | tr -d '\\n')" ${sha:+-f sha=$sha}
gh pr create --repo amado2k5/bahrain-museum --base main --head groundwork/sync --title 'groundwork: sync batch 39 (115-117)' --body 'Metadata sync: 117/182 subjects processed.'; gh pr merge --repo amado2k5/bahrain-museum <PR#> --squash; gh api repos/amado2k5/bahrain-museum/git/refs/heads/groundwork/sync -X DELETE

REPORT: retry outcome per gap + PR URL. Under 12 lines.
