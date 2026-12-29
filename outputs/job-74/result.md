The Port of Beirut article covers the grain silos (demolition after 2020 explosion) and the explosion's impact. It covers the silos but not deeply "public memory" as a memorial. However, it's directly about the Beirut port silos. The subject is "Beirut port silos and public memory". The article covers the silos and their destruction, which ties to public memory (the silos became a memorial symbol). This is a reasonable citable source. It's the best Wikipedia article on the port silos.

Now I have all three sources:
- 43: Yusuf al-Asir (CC BY-SA) - Zuqaq al-Blat, National School, printing/newspapers
- 44: Port of Beirut (CC BY-SA) - grain silos, 2020 explosion
- 45: Stelae of Nahr el-Kalb (CC BY-SA) - commemorative inscriptions

Now let me create the source files. Format (matching existing):
```
# Title
Source: https://en.wikipedia.org/wiki/Title
Licence: CC BY-SA (Wikipedia text, en.wikipedia.org)
Fetched: <UTC ISO>

<extract>
```

Slugs:
- 43: yusuf-al-asir-wikipedia.md
- 44: port-of-beirut-wikipedia.md
- 45: stelae-of-nahr-el-kalb-wikipedia.md

Wait, check for name collisions: existing sources include "yusuf"? No. "port-of-beirut"? No. "stelae"? No. Good.

Let me get the full Yusuf al-Asir extract (I have it, ~4000+ chars but truncated by head -c). Let me fetch the full one and save all three files.

Let me write a script. I'll fetch each extract fully, write the file, compute sha256/size, then append manifest and report.

Let me get current UTC time. I'll generate fetched_at per write. The protocol example uses a single timestamp. I'll use `date -u +%Y-%m-%dT%H:%M:%SZ`.

Let me do it step by step. First, fetch full extracts and save files. I'll use a bash loop with curl + python to extract, then write with the header.

Let me be careful with the JSONL: `printf >>` with proper escaping. The fields: id, subject, source_url, local_path, licence, sha256, size, fetched_at. Subject contains commas? "Zuqaq al-Blat schools and printing houses" - no commas. JSON strings need escaping for quotes but there are none. I'll construct carefully with printf.

Actually, building JSON with printf and variable interpolation is error-prone. Let me use python to append the JSONL lines safely (json.dumps). The protocol says "using printf >> (no heredocs)" for the manifest. Hmm, it specifically says use printf >>. But I think using python to generate the line and printf it is fine, or I can use printf with the values. Let me use printf with the values directly to honor the instruction. I'll escape carefully. Since none of the values contain quotes or backslashes, printf is safe.

Wait, the subject "Zuqaq al-Blat schools and printing houses" - no special chars. "Beirut port silos and public memory" - fine. "Nahr al-Kalb commemorative inscriptions" - fine. Licence strings have parentheses but no quotes. So printf is safe.

Let me now create everything. First, fetch the full Yusuf al-Asir extract and write all three files.

Let me write a bash script that does it all. I'll fetch extracts via curl, parse with python, write files.

Actually, let me do it cleanly with a python script that fetches via urllib and writes files, computes hashes, and prints the manifest lines. But the protocol wants printf >> for manifest. I'll have python print the manifest line, then I'll printf it to the file. Or I can do the whole thing in bash.

Let me do: for each subject, fetch extract to a temp, build the .md file with header, compute sha256 & size, then printf the manifest line and append, and append the report row.

Let me write it as a bash script using python3 for JSON parsing and file writing to avoid encoding issues, then use printf for manifest append.

Let me just do it in python entirely but use printf for the actual append to honor "printf >>". Actually, simplest compliant approach: compute everything in shell, use printf to append manifest lines. Let me write a bash script.

Let me get the extracts first into variables. I'll do it one subject at a time to keep it manageable, but I can parallelize the fetches. Let me fetch all three extracts and save files in one go.

Let me write the script:

```bash
BASE=/Volumes/LaCie/devin-harvest/lebanon
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

add() {
  local n="$1" subject="$2" title="$3" slug="$4"
  local url="https://en.wikipedia.org/wiki/$title"
  # fetch extract
  local extract
  extract=$(curl -sG "https://en.wikipedia.org/w/api.php" --data-urlencode "action=query" --data-urlencode "prop=extracts" --data-urlencode "exlimit=1" --data-urlencode "explaintext=1" --data-urlencode "format=json" --data-urlencode "titles=$title" | python3 -c "import json,sys; d=json.load(sys.stdin); p=list(d['query']['pages'].values())[0]; print(p.get('extract',''))")
  local file="$BASE/sources/$slug.md"
  {
    echo "# $title"
    echo "Source: $url"
    echo "Licence: CC BY-SA (Wikipedia text, en.wikipedia.org)"
    echo "Fetched: $TS"
    echo ""
    echo "$extract"
  } > "$file"
  local sha size
  sha=$(sha256sum "$file" | awk '{print $1}')
  size=$(wc -c < "$file")
  printf '{"id":"gap-%s","subject":"%s","source_url":"%s","local_path":"sources/%s.md","licence":"CC BY-SA (Wikipedia text, en.wikipedia.org)","sha256":"%s","size":%s,"fetched_at":"%s"}\n' "$n" "$subject" "$url" "$slug" "$sha" "$size" "$TS" >> "$BASE/manifests/harvest_manifest-gap-fill.jsonl"
}
```

Wait, but `echo "$extract"` with the extract containing special chars could mangle. Better to build the file with python. Let me use python to write the file to handle the extract text safely. But then printf for manifest. Let me do a hybrid: python writes the file and outputs sha/size, then bash does printf for manifest.

Actually, cleanest: do everything in python, but write the manifest line using printf via subprocess? That's overkill. The instruction "using printf >> (no heredocs)" is about not using heredocs and appending with printf. I'll honor it by using printf in bash to append the manifest line. Let me have python compute and print the values, then bash printf.

Hmm, let me simplify: I'll write each .md file with a python one-liner (safe), then compute sha/size in bash, then printf the manifest line. Let me do it subject by subject but efficiently.

Actually, let me just write one bash script that uses python3 to fetch+write+compute and print a TSV, then a bash loop reads TSV and printf-appends. That's clean and compliant.

Let me write it.

Actually, even simpler and fully compliant: do it all in bash with python for JSON parsing only. Let me just write the files using printf too (printf can write the header and extract). But the extract has newlines and special chars; printf %s with the extract is fine if I pass it as an argument. Command substitution strips trailing newlines but that's OK.

Let me write a single bash script. I'll be careful.

Let me proceed. First fetch all extracts and build files.

Let me define the three subjects:
- n=43, subject="Zuqaq al-Blat schools and printing houses", title="Yusuf al-Asir", slug="yusuf-al-asir-wikipedia"
- n=44, subject="Beirut port silos and public memory", title="Port of Beirut", slug="port-of-beirut-wikipedia"
- n=45, subject="Nahr al-Kalb commemorative inscriptions", title="Stelae of Nahr el-Kalb", slug="stelae-of-nahr-el-kalb-wikipedia"

For the report row format (from gaps-report.md):
`| 43 | Subject | Title (Wikipedia) | URL | CC BY-SA (Wikipedia text, en.wikipedia.org) | Description | 2026-12-29 | sources/slug.md |`

Let me look at the exact report row format from existing:
`| 44 | Beirut al-Omari Great Mosque | Al-Omari Grand Mosque (Wikipedia) | https://en.wikipedia.org/wiki/Al-Omari_Grand_Mosque | CC BY-SA (Wikipedia text, en.wikipedia.org) | Al-Omari Grand Mosque (Wikipedia) - CC BY-SA text from en.wikipedia.org | Sunni mosque... | 2026-12-29 | sources/al-omari-grand-mosque-wikipedia.md |`

So columns: | n | subject | source title | source_url | licence | description | date | local_path |

Description: a short summary. Let me write a one-line description per subject.

For 43: "Yusuf al-Asir (Wikipedia) - CC BY-SA text from en.wikipedia.org | Ottoman Beirut scholar and printer in the Zuqaq al-Blat district; professor at Butrus al-Bustani's National School there; editor of the newspapers Thamarat al-Funun and Lisan al-Hal, illustrating the quarter's 19th-century school and printing-house milieu"

For 44: "Port of Beirut (Wikipedia) - CC BY-SA text from en.wikipedia.org | Beirut's main port; its grain silos were damaged in the 4 August 2020 explosion and ordered demolished in April 2022, with the northern block collapsing on the explosion's anniversaries, making the silos a focus of public memory"

For 45: "Stelae of Nahr el-Kalb (Wikipedia) - CC BY-SA text from en.wikipedia.org | The commemorative stelae of Nahr el-Kalb: over 20 inscriptions and rock reliefs from Egyptian, Assyrian, Babylonian, Roman, Greek, Arabic and modern periods at the Dog River estuary north of Beirut; first edited by Franz Heinrich Weissbach in 1922; UNESCO Memory of the World since 2005"

Date: I'll use the current UTC date. The system date appears to be 2026-12-29 based on file timestamps and Wikipedia API "timestamp" values. Let me use `date -u +%Y-%m-%d`.

Let me write the script now. I'll generate fetched_at with full time, and report date with just the date.

Let me create the files and appends.

One concern: the extract text may contain characters that break printf. I'll write the .md files using python (safe), then read sha/size, then printf the manifest. For the manifest, values are controlled (no quotes), so printf is safe.

Let me write a python script that:
- for each subject: fetch extract, write .md file, compute sha256/size, print a TSV line: n\tsubject\tslug\tsource_url\tsha\tsize\tts
Then bash reads TSV and printf-appends manifest + report.

Actually, let me just do it all in python and use printf via bash for the append. Let me write python to output the manifest line already formatted, and I'll pipe to printf? No.

Cleanest compliant approach: Python writes the .md files and prints (to stdout) the exact printf-ready manifest line. Then I capture and append with `printf '%s\n' "$line" >> file`. But that's still printf. Fine.

Let me just do everything in bash with python helpers. I'll write the script to a temp file and run it. Wait, "no heredocs" applies to the manifest append. Writing a script file with a heredoc is different from appending manifest with heredoc. But to be safe, let me avoid heredocs entirely and use inline commands.

Let me do it step by step in bash. I'll process one subject at a time but fetch all three extracts first.

Let me just write a bash script using a quoted string (not heredoc) â actually I can use `cat > file <<'EOF'` which is a heredoc. The instruction says no heredocs for the manifest append. To be safe, I'll avoid heredocs everywhere and use printf/echo.

Let me write the per-subject logic inline. I'll create a function and call it 3 times. I'll put the function in the command directly.

Let me write it:

```bash
BASE=/Volumes/LaCie/devin-harvest/lebanon
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
RDATE=$(date -u +%Y-%m-%d)
MAN=$BASE/manifests/harvest_manifest-gap-fill.jsonl
REP=$BASE/gaps-report.md

harvest() {
  local n="$1" subj="$2" title="$3" slug="$4" desc="$5"
  local url="https://en.wikipedia.org/wiki/${title// /_}"
  local extract
  extract=$(curl -sG "https://en.wikipedia.org/w/api.php" \
    --data-urlencode "action=query" --data-urlencode "prop=extracts" \
    --data-urlencode "exlimit=1" --data-urlencode "explaintext=1" \
    --data-urlencode "format=json" --data-urlencode "titles=$title" \
    | python3 -c "import json,sys; d=json.load(sys.stdin); p=list