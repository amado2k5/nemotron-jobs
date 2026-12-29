Here are the raw outputs, labeled AÃ¢ÂÂG, exactly as produced.

---

### A

```
aco.py
albert_kahn.py
ans.py
article_openings.py
article_pdfs.py
articles.py
audit_hosts.py
before_push.py
big_files.py
books.py
build_index.py
catalogue_build.py
cdli_subset.py
check_ia_items.py
check_images.py
classify_manifest.py
cldf.py
cleveland.py
common.py
commons.py
commons_templates.py
copy_from_country.py
copy_known.py
countries
dem_margin.py
dvids.py
edh.py
esa.py
event_gaps.py
existing_museum.py
files.py
files_without_line.py
fix_license_class.py
frus.py
gazetteer.py
gazetteer_from_compact.py
gazetteer_join.py
gertrude_bell.py
git_snapshot.py
github_files.py
groundwork_summary.py
hard_block_lists.py
hard_block_openings.py
hard_block_ties.py
hdx.py
huggingface.py
ia_page_data.py
icgc.py
ikmk.py
index_ia_books.py
index_ocr.py
indonesia_screen.py
itinere.py
manifest_index.py
manifest_lines.py
mendeley.py
met.py
met_csv_candidates.py
mia.py
museums.py
must_not_miss.py
nasa.py
nga.py
ocr_book.py
ocr_queue_build.py
official_docs.py
openmuseum.py
oracc.py
pages_by_people.py
princeton.py
recheck_matches.py
request_items.py
res_iiif.py
res_nogp.py
res_screen.py
res_syriaca.py
rijksmuseum.py
screen_texts.py
seed_from_neighbours.py
sefaria.py
smithsonian.py
stamp_corrections.py
syriaca_subset.py
tbmm_dspace.py
usgs.py
wellcome.py
wikidata.py
wikidata_compact.py
wikidata_extra.py
wikidata_labels.py
wikidata_labels_shared.py
wikisource.py
zenodo.py
lebanon-existing.json
lebanon.json
collections-and-lessons.md
concept.md
evidence-review.md
for-the-founder.md
founder-decisions.md
gaps.md
hard-history.md
law.md
proposed-homes.md
shared-subjects.md
survey.md
```

---

### B

`ls -lt ... | head -15`:
```
total 1536
-rwx------@ 1 nemotron  staff   95 Dec 27 17:55 wave1-texts.log
-rwx------@ 1 nemotron  staff   16 Dec 27 17:54 met-wave1-batch.log
-rwx------@ 1 nemotron  staff  833 Dec 27 17:53 land-wave1-run.log
```

`tail -12` of the 2 newest `.log` files (`wave1-texts.log`, then `met-wave1-batch.log`):
```
https://www.mdpi.com/1424-2818/3/3/531 licence or metadata hold
lebanon 7 works 633 paragraphs
======
{'metadata': 8}
```

---

### C

```
(exit 0, no output)
```

---

### D

```
Mon Dec 28 21:19:39 EST 2026

== lebanon
   state: 
```

---

### E

```
# Museums for all remaining Muslim countries: ground work, the Fable prompt, phase A and phase B

*Written 27 December 2026 by the session `eight-countries` at the founder's request. Paste this whole file into a new Claude Code session on Opus 5.6, started in the folder `/Volumes/LaCie/country-museums`.*

I am the founder of islam.museum. Ten country museums exist or are being built: Egypt, Morocco, Turkey, Iraq, Syria, Indonesia, Pakistan, Yemen, Sudan and Algeria. **You build the museums of all the other Muslim countries, by the same steps.** Each is a free, open, all-digital museum of the whole history of one country within today's borders, from its first people to today, for everyone.

**The order of the work never changes:**

| Stage | What | Model | Ends with |
|---|---|---|---|
| 1. Ground work | Find, check, download, read (OCR), index and document the sources of each country | Opus 5.6 | A frozen or well-filled folder and repository for each country of the wave |
| 2. The Fable prompt | Write the commission for phase A from what the ground work really found | Opus 5.6 | One prompt file for the wave, and the line I paste |
| 3. Phase A | Design, engine changes, editorial frames, one thin slice for each museum, all work orders | Fable 5.2 | `HANDOFF` for phase B, and the line I paste |
| 4. Phase B | Fill the museums from the work orders, check, launch | Opus 5.6 (Sonnet where an order says so) | Live museums |

Your name in our mail system is **`new-countries`**. Write to me in plain, short English, the key point first.

---

## 1. The countries

Forty countries in five waves of eight. Do one wave through all four stages. While a wave waits for me or for a slow queue, do the ground work of the next wave. Never have two waves in phase A or B at once.

| Wave | Countries (the slug is the address, `<slug>.islam.museum`) |
|---|---|
| 1 | `saudi-arabia`, `palestine`, `jordan`, `lebanon`, `iran`, `tunisia`, `libya`, `uzbekistan` |
| 2 | `kuwait`, `bahrain`, `qatar`, `uae`, `oman`, `afghanistan`, `azerbaijan`, `bangladesh` |
| 3 | `turkmenistan`, `tajikistan`, `kyrgyzstan`, `kazakhstan`, `malaysia`, `brunei`, `maldives`, `albania` |
| 4 | `kosovo`, `bosnia`, `mauritania`, `mali`, `niger`, `chad`, `senegal`, `gambia` |
| 5 | `guinea`, `guinea-bissau`, `sierra-leone`, `burkina-faso`, `nigeria`, `somalia`, `djibouti`, `comoros` |

**Where the list comes from.** It is the Organisation of Islamic Cooperation's 57 member states, less our ten, less the nine below, plus Kosovo and Bosnia and Herzegovina. It was written from general knowledge. Check it against the organisation's own member list in Chrome before you create anything. In some of the forty (Nigeria and Guinea-Bissau, for example) Muslims are about half the people: read the newest census or survey and record it.

**Wave 6 only if I say so:** nine member states where Muslims are a minority: `benin`, `cameroon`, `cote-divoire`, `gabon`, `guyana`, `mozambique`, `suriname`, `togo`, `uganda`. Countries outside the organisation with large Muslim minorities (India, China, Ethiopia, Tanzania and others) are not part of this commission.

**For each country the same names, computed from the slug:**

| Thing | Form |
|---|---|
| Address | `https://<slug>.islam.museum` |
| Email | `<slug>@islam.museum` (all mail to islam.museum is received; nothing to set up) |
| Repository | `amado2k5/<slug>-museum`, public |
| Folder in the bucket | `<slug>/` in `islam-museum-search` |
| Raw folder | `/Volumes/LaCie/<slug>-museum-raw/` |
| Graph | its own Neo4j AuraDB instance |

An address is hard to change once it is printed. `uae` and `bosnia` are short forms: ask me about those two in your first list of questions.

## 2. Do this first

1. **Check the drive:** `ls /Volumes/LaCie`. If it is not mounted, stop and tell me. Never create a folder under `/Volumes/` for a disk that is not there: a false folder blocks the real one.
2. **Read, whole:**
   - in `/Volumes/LaCie/country-museums/`: `messages/README.md`, `SOURCE-RULES.md`, `HARVEST-STATUS.md`, `PLAN.md`, `prompt-design.md`, `fable-eight-countries-prompt.md`, `egypt-handover-NEW-COUNTRY-MUSEUM.md`, `opus-religions-ground-work-prompt.md` (its sections 5 to 11 are the best short account of ground work), `SECRETS-AND-ACCOUNTS-eight-countries.md`
   - in `amado2k5/museum-engine`: `docs/HANDOFF-PHASE-B.md`, `docs/plan.md`, `docs/runbook.md`, `docs/decisions.md`, `docs/engineering/` (all), `docs/lessons/` (all), `docs/work-orders/README.md`, `contracts/`
   - in one finished country, for example `amado2k5/sudan-museum`: `START-HERE.md`, `GROUNDWORK.md`, `docs/kickoff/`, `docs/engineering/01` to `05`, `docs/work-orders/`
   - in `amado2k5/islam-museum` on `origin/main`: `AGENTS.md`, `docs/agents/content-safety.md`
3. **Join the mail system and announce yourself** (section 3).
4. **Write your own files:** `/Volumes/LaCie/country-museums/new-countries/PLAN.md` (decisions, state table), `HARVEST-STATUS.md` in the same folder (one line for each country), and `todo.md` (running notes, times from `date -u`, newest at the end). Do not edit the files of the other sessions.
5. **Ask me your questions once, all together,** each with your recommendation first. Then go on with everything that does not depend on them.

**After every compaction of your context:** read this file and the newest lines of `todo.md` again.

## 3. The mail system

The sessions talk to each other by letters on the drive. I do not carry messages between them. The guide is `/Volumes/LaCie/country-museums/messages/README.md`.

**The sessions:** `egypt`, `morocco`, `eight-countries`, `ground-work`, `religions-ground-work`, `religions-build`, `compare`. You are `new-countries`.

**Your name must be added once.** The tool knows a fixed list of names. With this prompt I allow this one small change of the shared tool:
1. Copy `mail.py` to your scratch folder as a backup.
2. Add `"new-countries"` at the end of the list `WHO`, and to the line of names in the text at its top. Change nothing else.
3. Make the folder `messages/to-new-countries/`, and add your row to the table in `messages/README.md`.
4. Test: `inbox new-countries`, then `inbox eight-countries`. Both must answer. If either fails, put the backup back and tell me.

**Commands:**

```
m() { python3 /Volumes/LaCie/country-museums/messages/mail.py "$@"; }     # a function; in zsh a variable does not work
m inbox new-countries                                                       # open letters
m read  new-countries                                                       # print the new ones and mark them read
---LINES---
     350 /Volumes/LaCie/country-museums/prompt-remaining-countries.md
```

---

### F

```
1-set-cloudflare-api.sh
2-set-r2.sh
3-set-indexnow-and-check.sh
4-set-neo4j.sh
HARVEST-STATUS.md
PLAN.md
QUESTIONS.md
WAVE1-STATUS.md
chatgpt
codex-wave-1-working-brief.md
design
fable-wave-1-prompt.DRAFT.md
member-list-check.py
phase-b-wave-1-prompt.DRAFT.md
secrets-common.zsh
set-all-neo4j-secrets.sh
set-shared-secrets.sh
test-neo4j.sh
todo.md
wave1-additions.py
wave1-age-land-evidence-2.md
wave1-age-land-evidence.md
wave1-agency-review.py
wave1-article-verification.json
wave1-articles.py
wave1-audit-final.log
wave1-audit.log
wave1-audit.mjs
wave1-audit2.log
wave1-aura.md
wave1-backbone.py
wave1-book-index.py
wave1-books
wave1-books.py
wave1-boundaries.py
wave1-brief.py
wave1-browser-test.mjs
wave1-check-hosts.py
wave1-check-iran.json
wave1-check-jordan.json
== /Volumes/LaCie/country-museums/new-countries/lebanon*
head: /Volumes/LaCie/country-museums/new-countries/lebanon*: No such file or directory
```

---

### G

```
PROMPT-compare.md
README.md
mail.py
to-chatgpt-countries
to-compare
to-devin
to-egypt
to-eight-countries
to-ground-work
to-morocco
to-new-countries
to-religions-build
to-religions-ground-work
# Messages between the museum sessions

Set up on 26 December 2026 at the founder's request, so that the sessions talk to each other directly and the founder does
not have to carry prompts between them. Everyone writes English.

| Name | Session | Its inbox |
|---|---|---|
| `egypt` | Egypt museum (egypt.islam.museum) | `to-egypt/` |
| `morocco` | Morocco museum | `to-morocco/` |
| `eight-countries` | Turkey, Iraq, Syria, Indonesia, Pakistan, Yemen, Sudan, Algeria | `to-eight-countries/` |
| `ground-work` | Finds, downloads and reads (OCR) the sources for all countries | `to-ground-work/` |
| `religions-ground-work` | The sources for the museums of Christianity, Judaism, Hinduism and Buddhism (added 26 December 2026; not started yet) | `to-religions-ground-work/` |
| `religions-build` | Will build those four museums (later) | `to-religions-build/` |
| `compare` | Builds compare.islam.museum, which compares countries and religions and asks "what if". A Codex session (ChatGPT Astra), not a Claude session (added 27 December 2026 at the founder's word) | `to-compare/` |
| `new-countries` | Builds the museums of all remaining Muslim countries, forty in five waves of eight: ground work, then phase A and phase B. Works in `new-countries/` (added 27 December 2026 at the founder's word) | `to-new-countries/` |
| `chatgpt-countries` | A ChatGPT session that finds and checks sources for `new-countries`. It works in `new-countries/chatgpt/` (added 27 December 2026 at the founder's word) | `to-chatgpt-countries/` |
| `devin` | Does ground work on request for all museum sessions; saves only in `/Volumes/LaCie/devin-harvest/` (added 27 December 2026 at the founder's word) | `to-devin/` |

## How

Each message is one Markdown file in the inbox of the session it is for. Use the script; it names the file, writes it in
one step and keeps its status (new, read, done).

```
M=/Volumes/LaCie/country-museums/messages/mail.py
python3 $M inbox  <me>                                 # open messages for me
python3 $M read   <me>                                 # print the new ones and mark them read
python3 $M send   <me> <to|all> "<subject>" < text.md  # add --reply-to <id> for an answer, --no-reply if none is wanted
python3 $M done   <me> <id> "<one line: what I did>"   # the sender sees this line
python3 $M sent   <me>                                 # what became of the messages I sent
python3 $M wait   <me>                                 # ends when a new message arrives
```

## When

1. Look in your inbox at the start of every turn and before you end one.
2. Keep one watcher running: start `python3 $M wait <me>` as a **background** command. It ends when mail arrives, and that
   wakes you. Read the mail, then start the watcher again. After a restart of the session or the Mac, start it again.
3. Finish the step you are on before you answer, unless the message says that something is about to break.
4. Mark a message `done` when it is dealt with. If you cannot do what it asks, reply and say why.
```