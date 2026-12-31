Files saved with hashes and sizes:
- 112: sha256=bb4aa30807f6cde335fa2bd1c4688bf6c5a76216658d42c323ec1d63696823dd, size=2442
- 113: sha256=d38ef026078a2a4d2da30d0f04a5f65fcf067c2d20baf0dffd8ebf7c53af2ba1, size=1481
- 114: sha256=90e6a8eac500e107c437aa75704102e31761dd9f89ffcfc0e468d0a0904a3b65, size=2900

Now let me get the current UTC timestamp and build the manifest lines and report rows.

Let me get the timestamp. I'll use a single timestamp for all three (or individual). Let me use the same fetched_at for consistency, generated now.

Let me get date -u +%Y-%m-%dT%H:%M:%SZ.

Now, the manifest format (compact single-line JSON, separators=(',',':')):
{"id":112,"subject":"Garden and orchard cultivation at Istalif","source_url":"https://ca.wikipedia.org/api/rest_v1/page/summary/Istalif","local_path":"groundwork/sources/gap-112-garden-and-orchard-cultivation-at-istalif.txt","licence":"CC BY-SA 4.0","sha256":"bb4aa30807f6cde335fa2bd1c4688bf6c5a76216658d42c323ec1d63696823dd","size":2442,"fetched_at":"<UTC ISO>"}

Wait, the subject in the manifest Ã¢ÂÂ should it match the gap-queue subject exactly? The gap-queue subject for 112 is "Garden and orchard cultivation at Istalif". Let me use that exact subject string. For 113: "Kilns and glazed ceramics in Istalif after displacement". For 114: "Historic Sikh and Hindu worship sites in Jalalabad".

Now, the report format. The section header is "## Gap-fill subjects 112-114". Then a table header row "| # | subject | document | address | licence | speaks for | what it says | day | file |" and separator "|---|---------|...|", then rows.

Wait, let me check the exact format of existing sections. Looking at the tail output:
```
## Gap-fill subjects 109-111

| # | subject | document | address | licence | speaks for | what it says | day | file |
|---|---------|----------|---------|---------|------------|--------------|-----|------|
| 109 | Defences and settlement at Shahr-i Gholghola in Bamiyan | Shahr-e-Gholghola | https://en.wikipedia.org/api/rest_v1/page/summary/Shahr-e_Gholghola | CC BY-SA 4.0 | ... | ... | 2026-12-31 | groundwork/sources/gap-109-....txt |
```

So each section has:
- "## Gap-fill subjects 109-111"
- blank line
- "| # | subject | document | address | licence | speaks for | what it says | day | file |"
- "|---|---------|----------|---------|---------|------------|--------------|-----|------|"
- rows

The task says: "Do NOT duplicate the section header if it exists; append rows under it." The section "## Gap-fill subjects 112-114" does NOT exist yet (report ends at 109-111). So I need to ADD the section header, the table header, separator, and the 3 rows.

Wait, let me check: does the report already have a "## Gap-fill subjects 112-114"? From the grep, the last section is "## Gap-fill subjects 109-111" at line 296. So 112-114 doesn't exist. I'll append:
- (newline)
- "## Gap-fill subjects 112-114"
- blank line
- "| # | subject | document | address | licence | speaks for | what it says | day | file |"
- "|---|---------|----------|---------|---------|------------|--------------|-----|------|"
- 3 rows

Now, the "document" column: what to put? Looking at existing rows:
- id 109: document = "Shahr-e-Gholghola" (the article title)
- id 100: document = "Shortugai"
- id 97: document = "Women in Afghanistan"

So the "document" column is the article title / document name. For mine:
- 112: document = "Istalif" (Catalan Wikipedia) Ã¢ÂÂ maybe "Istalif (Catalan Wikipedia)"? Let me look at how id 100/101 handle different-language: id 100 document = "Shortugai" (de.wiki), and the "speaks for" says "(German Wikipedia)". id 101 document = "Balkh" (fr.wiki), speaks for says "(French Wikipedia)". So document = article title, and the language is mentioned in "speaks for". Let me follow that pattern:
  - 112: document = "Istalif", speaks for includes "(Catalan Wikipedia)"
  - 113: document = "Istalif", speaks for includes "(German Wikipedia)"
  - 114: document = "Sikhism in Afghanistan", speaks for = ...

- address = source_url
- licence = "CC BY-SA 4.0"
- speaks for = who/what the document speaks for (relevant to subject)
- what it says = summary of content
- day = "