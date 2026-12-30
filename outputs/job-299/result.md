Header format:
```
# <subject> (gap-<n>)
Source: <url>
Licence: CC BY-SA (Wikipedia text)
Fetched: <UTC ISO>

<extract>
```

Now create the three source files. The extracts:

121 (A'ali): the extract from pageid 4717495.
122 (Qal'at al-Bahrain): the extract from the first fetch (full extract text).
123 (Hawar Islands): the extract from en.wiki.

I need to write the files with the exact extract text. The extracts contain Unicode characters. I'll write them via heredoc in shell. Careful with special characters and quotes. Use `cat > file << 'EOF'` to avoid interpolation.

Let me get the exact extract texts again to write them accurately. I have them from the fetch outputs above. Let me reconstruct:

121 A'ali extract:
"A'ali (Arabic: \u0639\u0627\u0644\u064a) is a major town in northern Bahrain. It is a part of the Northern Governorate, although from 2001 to 2014 it lay within the Central Governorate. A'ali is famous for its ancient burial mounds, especially several very large burial mounds in the city centre. A'ali is also famous for its traditional handcrafted pottery, which can be seen and bought from different potters and boutiques in the whole town.

History

Dilmun era

The burial mounds date to the Dilmun era (3200 BC-330 BC). In February 1889 some of the mounds were investigated by the British explorer J. Theodore Bent and his wife Mabel. The site was then excavated by many foreign archaeological teams throughout the 20th century. An important group of artifacts was excavated by the British archaeologist Ernest Mackay and can now be found in the British Museum, London. It includes an unusual statuette of a nude woman with a curvaceous body dating from between 2000 and 1500 BC. The discovery of a "new and rare type of burial mound encircled by an outer ring wall" has led archaeologists to believe that specific mounds were made for the social elite, indicating that early Dilmun culture had a class system.

20th century

According to J. G. Lorimer's 1908 Gazetteer of the Persian Gulf, A'ali was a considerable village situated 6 miles southwest of the Manama fort. The town consisted of 200 houses populated by the Baharna, who were primarily pottery-makers and date palm cultivators. There were an estimated 8,250 date palms in the village and livestock included 35 donkeys & 10 cattle. Lorimer also mentions that the village was the site of the largest tumuli on the island

Archaeology

Three cuneiform inscriptions were found, in Mound 8. They were all variants of the text
"[Pa]lace of [Y]aglÄ«-'el, [son] of Ri'mum, [the servant] of Inzak [of] Akarum". The same inscription was recovered, as a surface find, at Qal'at al-Bahrain.

Geography

A'ali is located in the middle of Bahrain Island (al-awal island), south of Isa Town and north of Riffa. Its name (Arabic: \u0639\u0627\u0644\u064a) translates to "high" in English and refers to the town's high elevation from sea level. It lays approximately 15 km (9.3 miles) southwest of the capital Manama.

Controversy

The mounds have been a source of controversy in Bahraini politics; in July 2008, the municipal council chairman of the central governorate called for the demolition of 62 ancient burial mounds to make way for the construction of a nearby junction. In 2009, the construction of a museum dedicated to the history of the mounds and of A'ali was announced.

See also

Bahrain Fort
Arad Fort
Riffa Fort
List of cities in Bahrain

References"

Better approach: instead of retyping (error-prone), I can have the shell fetch and save directly using curl, then add the header. That's more reliable. Let me use curl to fetch the API JSON, extract the extract field with python3, and write the file with header. Then compute sha256/size and append manifest + report rows.

Plan:
1. For each subject, curl the API URL to a temp json, use python3 to parse .extract, write sources/<slug>.md with header.
2. sha256sum, stat size.
3. Append manifest line via python json.dumps.
4. Append report row.

Let me write a small script. URLs:
- 121: https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exsectionformat=plain&pageids=4717495&format=json
- 122: https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exsectionformat=plain&titles=Qal'at%20al-Bahrain&format=json&redirects=1
- 123: https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exsectionformat=plain&titles=Hawar%20Islands&format=json&redirects=1

Note: curl to en.wikipedia.org might need a user-agent. Wikipedia blocks default curl UA sometimes. Let me use -A "Nemotron/1.0 (research; contact example@example.com)" or similar. Existing process used fetch_url which worked. For curl, set a UA.

Let me write the script:

```bash
cd /Volumes/LaCie/devin-harvest/bahrain
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
UA="Nemotron-harvest/1.0 (research automation)"

fetch() {
  curl -s -A "$UA" "$1"
}

# 121
JSON=$(fetch "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exsectionformat=plain&pageids=4717495&format=json")
python3 - "$JSON" "gap-121" "Medieval settlement remains at Aali and their relationship to the mounds" "https://en.wikipedia.org/wiki/A%27Ali" "sources/gap-121-aali-settlement-mounds.md" "$TS" <<'PY'
import json, sys, hashlib, os
jsonstr, gid, subject, url, path, ts = sys.argv[1:7]
data = json.loads(jsonstr)
page = next(iter(data["query"]["pages"].values()))
extract = page.get("extract","")
header = f"# {subject} ({gid})\nSource: {url}\nLicence: CC BY-SA (Wikipedia text)\nFetched: {ts}\n\n"
text = header + extract
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path,"w",encoding="utf-8") as f: f.write(text)
b = text.encode("utf-8")
print(json.dumps({"id":gid,"subject":subject,"source_url":url,"local_path":path,"licence":"CC BY-SA","sha256":hashlib.sha256(b).hexdigest(),"size":len(b),"fetched_at":ts}, separators=(",",":")))
PY
```

Wait, the existing manifest "size" values: gap-118 size 23902. Let me check whether size is bytes of the file. File gap-118-beth-qatraye.md â the manifest size 23902 likely bytes of the saved file (including header). I'll use len of the written text in bytes.

Also licence in manifest is "CC BY-SA" while file header says "CC BY-SA (Wikipedia text)". Match existing manifest style: "CC BY-SA".

Then append manifest line to harvest_manifest-gap-fill.jsonl, and append row to gaps-report.md. Where to append rows in gaps-report? The report is grouped: "## Gap-fill subjects 118-120" is the last section. I'll add a new section "## Gap-fill subjects 121-123" at the end with the three rows.

Row format (following existing): 
| 121 | Medieval settlement remains at Aali and their relationship to the mounds | A'ali | https://en.wikipedia.org/wiki/A%27Ali | CC BY-SA | en.wikipedia.org | | | | sources/gap-121-aali-settlement-mounds.md |

Hmm, existing rows with document title: "| 118 | ... | Beth_Qatraye | https://... | CC BY-SA | Wikipedia | | | | sources/... |". The "speaks for" column = "Wikipedia" or host. Some rows use host like "pl.wikipedia.org". I'll use the host. Columns: # | subject | document | address | licence | speaks for | what it says | day | file |. That's 9 columns. Row 118: "| 118 | Late antique Christian occupation at Samahij on Muharraq | Beth_Qatraye | https://en.wikipedia.org/wiki/Beth_Q