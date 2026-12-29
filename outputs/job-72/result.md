Excellent. Rawlinson's History of Phoenicia (1889), Chapter XIV, has a full section on the School of law at Berytus: arose mid-3rd century AD, high distinction, Gibbon, pleaders/magistrates for three centuries (AD 250-550), five-year course, Roman law, Papinian, Justinian's pandects, destroyed by the 551 earthquake, transferred to Sidon. This is exactly the Byzantine Beirut law school topic. PD (1889, pre-1930), archive.org. 

Now I have all three sources. Let me now create the deliverables:

1. Save files:
   - /Volumes/LaCie/devin-harvest/lebanon/sources/rawlinson-1889-history-of-phoenicia.djvu.txt (from /tmp/rawlinson.djvu.txt)
   - /Volumes/LaCie/devin-harvest/lebanon/sources/al-omari-grand-mosque-wikipedia.md (format like existing: title, Source, Licence, Fetched, then content)
   - /Volumes/LaCie/devin-harvest/lebanon/sources/grand-serail-of-beirut-wikipedia.md

2. Compute sha256 and size for each.

3. Append manifest JSONL lines:
   {"id":"gap-40","subject":"Byzantine Beirut law school and its disputed location","source_url":"https://archive.org/details/historyofphoenic00rawl","local_path":"sources/rawlinson-1889-history-of-phoenicia.djvu.txt","licence":"Public domain (1889, pre-1930; Rawlinson, History of Phoenicia; archive.org scan, unrestricted)","sha256":"...","size":...,"fetched_at":"2026-12-29T..Z"}

   {"id":"gap-41","subject":"Beirut's al-Omari Great Mosque","source_url":"https://en.wikipedia.org/wiki/Al-Omari_Grand_Mosque","local_path":"sources/al-omari-grand-mosque-wikipedia.md","licence":"CC BY-SA (Wikipedia text, en.wikipedia.org)","sha256":"...","size":...,"fetched_at":"..."}

   {"id":"gap-42","subject":"Ottoman Grand Serail of Beirut","source_url":"https://en.wikipedia.org/wiki/Grand_Serail_of_Beirut","local_path":"sources/grand-serail-of-beirut-wikipedia.md","licence":"CC BY-SA (Wikipedia text, en.wikipedia.org)","sha256":"...","size":...,"fetched_at":"..."}

4. Append gaps-report.md rows in format:
   | 40 | Byzantine Beirut law school and its disputed location | Rawlinson, *History of Phoenicia* (1889) | https://archive.org/details/historyofphoenic00rawl | Public domain (1889, pre-1930) | Law school at Berytus: arose c. AD 250, five-year course, Papinian and Justinian's Pandects studied, destroyed by the 551 earthquake, school transferred to Sidon | 2026-12-29 | sources/rawlinson-1889-history-of-phoenicia.djvu.txt |
   
   | 41 | Beirut's al-Omari Great Mosque | Al-Omari Grand Mosque (Wikipedia) | https://en.wikipedia.org/wiki/Al-Omari_Grand_Mosque | CC BY-SA (Wikipedia text, en.wikipedia.org) | Sunni mosque in Beirut's central district; Roman temple, Byzantine basilica, rebuilt as mosque 635 under Umar, Crusader church of St John, Mamluk mosque from 1291, Mamluk entrance/domes/minarets added 1350, restored 2004 | 2026-12-29 | sources/al-omari-grand-mosque-wikipedia.md |
   
   | 42 | Ottoman Grand Serail of Beirut | Grand Serail of Beirut (Wikipedia) | https://en.wikipedia.org/wiki/Grand_Serail_of_Beirut | CC BY-SA (Wikipedia text, en.wikipedia.org) | Ottoman government palace on Serail Hill; Egyptian camp 1831, Ottoman governors' HQ from 1840, barracks expanded 1853-1894, final form 1877-1894, French HQ 1918, PM's headquarters today | 2026-12-29 | sources/grand-serail-of-beirut-wikipedia.md |

The report columns: # | subject | document | address | licence | speaks for | what it says | day | file.

"speaks for" = what the source speaks for (relevance to subject). "what it says" = content summary.

Note: existing report rows vary in format somewhat (some put extra detail in licence column). I'll follow the general pattern.

Also need "fetched_at" UTC ISO. Current date is 2026-12-29 (from curl headers). I'll use date -u +%Y-%m-%dT%H:%M:%SZ.

Let me check the exact existing report row format more carefully. From the read:
| 7 | Babylonian authority and the coastal kingdoms | Knudtzon, *Die El-Amarna-Tafeln* vol. 1 (1915) | https://archive.org/details/dieelamarnatafel01knud | Public domain (1915, pre-1930) | Amarna correspondence: ... | 2026-12-29 | sources/kn