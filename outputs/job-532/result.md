Confirmed: line 26 of gaps-report.md is MIXED:
- Subject column: "Selc c3 83 c2 ab" = double-encoded "SelcÃÂÃÂ«" (chars U+00C3 U+00AB)
- speaks-for column: "Selc c3 ab" = proper UTF-8 "SelcÃÂ«" (U+00EB)
- "what it says": "Kor c3 a7 c3 ab" = proper UTF-8 "KorÃÂÃÂ§ÃÂÃÂ«"
- Later: "Selc c3 ab" proper again.

So the line contains both double-encoded (subject) and proper (other columns) diacritics. A full-line encode('latin-1') succeeds (all chars are latin-1: U+00C3, U+00AB, U+00EB all in latin-1), but decode('utf-8') throws on byte EB (from the proper ÃÂ«).

Per the task's literal algorithm: decode throws ÃÂ¢ÃÂÃÂ hmm, the spec says "try ...; if the result differs ... keep; else stop". An exception means no result ÃÂ¢ÃÂÃÂ stop, leave line. Then ÃÂÃÂÃÂÃÂ remains in the subject, and the final grep verification fails.

But the task DEMANDS zero ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ remaining. So I need to handle this. How?

Option A: On UnicodeDecodeError, skip the line (per "else stop" spirit) ÃÂ¢ÃÂÃÂ fails verification.

Option B: Fix the line in a way that handles the proper parts. E.g., we could process the line but protect already-valid UTF-8. But the task explicitly says per-line loop with the full-line decode.

Hmm, wait ÃÂ¢ÃÂÃÂ let me reconsider. Maybe I'm wrong that decode throws. "Selc c3 83 c2 ab" ÃÂ¢ÃÂÃÂ encode latin-1: C3 83 C2 AB. "Selc c3 ab" part: U+00EB ÃÂ¢ÃÂÃÂ byte EB. So the full byte stream: ... C3 83 C2 AB ... C3 AB ... wait no. The line str: "Selc" + U+00C3 + U+00AB + " e Poshtme near Pogradec | Selc" + U+00EB + " e Poshtme | ..."

encode latin-1: "Selc" + C3 83 C2 AB + ... + "Selc" + EB + ...
decode utf-8: "Selc" + C3 83 = ÃÂÃÂÃÂÃÂ, C2 AB = ÃÂÃÂÃÂÃÂ« ÃÂ¢ÃÂÃÂ "SelcÃÂÃÂÃÂÃÂÃÂÃÂÃÂÃÂ«" ... then later EB alone ÃÂÃÂ¢ÃÂÃÂÃÂÃÂ UnicodeDecodeError.

So yes, decode throws. Per spec, we'd stop and leave it. But verification requires zero ÃÂÃÂÃÂÃÂ.

Hmm, wait ÃÂ¢ÃÂÃÂ actually, let me re-read the spec statement once more: "If encode('latin-1') throws (chars outside latin-1), the line is clean â skip it." 

Maybe the intended interpretation: the only failure mode they anticipate is encode throwing. For decode throwing... not specified. But the verification is absolute: zero ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ.

Given the verification requirement, I think the right move is: handle mixed lines by fixing the decodable portions. But how to stay true to "process each line as text"?

Alternative interpretation: maybe for line 26, we should apply the decode pass and when it throws, we could split on the error? That's hacky.

Better idea: process the line char by char? No ÃÂ¢ÃÂÃÂ too far from spec.

Hmm, actually, wait. Let me reconsider the problem. Perhaps the cleanest robust approach that satisfies both the spec's algorithm AND zero mojibake:

For each line containing ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ:
- Loop up to 4 times: try full-line encode latin-1 + decode utf-8.
  - On UnicodeEncodeError: skip line (per spec).
  - On UnicodeDecodeError: the line has a mix. We could then... hmm.

Actually, hold on. Let me think about what the task author likely intended. The data has exactly one mixed line (report line 26). The author's verification says grep must return nothing. So the author's reference solution must handle line 26 somehow. 

How could the reference solution handle it while following "for each line, loops: try line.encode('latin-1').decode('utf-8')"? If decode throws, maybe the reference catches and continues to next line ÃÂ¢ÃÂÃÂ but then ÃÂÃÂÃÂÃÂ remains. Unless the author's data doesn't actually have this mixed line... but it does.

OR maybe the reference solution checks the pattern BEFORE attempting: only lines where the mojibake is "pure". Line 26 would be skipped and fail verification. Since the author demands verification pass, the reference must fix line 26 too.

Hmm, wait ÃÂ¢ÃÂÃÂ maybe I should reconsider: is it possible the author considers line 26's subject "SelcÃÂÃÂ«" as already handled because... no.

Let me think about a pragmatic approach: for a line where full-line decode throws UnicodeDecodeError, fall back to a segment-wise fix: split the line into segments, fix each segment independently? But "structural JSON is ASCII anyway" and for the report, the table line ÃÂ¢ÃÂÃÂ

Actually, simpler robust approach: process the line, and if decode throws, try to fix by applying the decode to the maximal prefix that decodes? Too hacky.

Alternative: handle it at the character level but ONLY for lines containing ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ: iterate over chars; a "mojibake sequence" is ÃÂÃÂÃÂÃÂ (U+00C3) followed by a second byte-char (U+0080-U+00BF range? or specifically the trail bytes). When we see U+00C3 or U+00C2 followed by a trail byte (U+0080-U+00BF), replace the pair with the single UTF-8-decoded char. Proper UTF-8 chars like U+00EB (ÃÂ«) are single chars not preceded by U+00C3/U+00C2 ÃÂ¢ÃÂÃÂ left alone.

That would correctly fix line 26: "Selc" + U+00C3 + U+00AB -> "Selc" + ÃÂ« (U+00EB); the existing U+00EB stays. Result: all "SelcÃÂ«". 

But the task explicitly prescribes the whole-line encode/decode loop. Deviating risks not matching the author's expected method. However, the task's PRIMARY requirement is the verification: zero ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ, manifest valid, subjects byte-match queue. The method is described as "SAFEST approach" guidance.

Hmm, wait. Actually, let me reconsider: maybe I can make the whole-line approach work for line 26 by iterating the loop differently: 

What if on UnicodeDecodeError, I don't skip the line but instead... the error occurs at the proper ÃÂ« byte. The portion before it decoded fine. Python's decode doesn't give partial results easily. 

Alternatively: use errors='ignore'? No, that drops chars ÃÂ¢ÃÂÃÂ bad.

OK here's another thought: what if I apply the decode pass to the line, catching UnicodeDecodeError, and on error, I remove nothing but mark the line as "needs segment handling", then do a targeted char-pair fix ONLY on lines that contain ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ and failed full-line decode? This is a minimal deviation that guarantees verification.

Actually, wait. Let me reconsider the whole thing. Let me re-examine: does the decode actually throw for line 26? U+00EB encoded latin-1 = byte 0xEB. In UTF-8, 0xEB is a 3-byte lead byte (1110 1011) expecting two continuation bytes. The next bytes after the proper ÃÂ« in "SelcÃÂ« e Poshtme" are " e" = 0x20 0x65, not continuation ÃÂ¢ÃÂÃÂ decode error at that point. Yes, throws.

Hmm, but hold on ÃÂ¢ÃÂÃÂ what about the ORDER of bytes? The line is "...Selc c3 83 c2 ab e Poshtme near Pogradec | Selc c3 ab e Poshtme...". The decoder processes sequentially: C3 83 -> ÃÂÃÂÃÂÃÂ, C2 AB -> ÃÂÃÂÃÂÃÂ«, then " e Poshtme near Pogradec | Selc" ASCII, then EB -> error. So it throws AFTER having decoded the subject's mojibake correctly. If we could capture partial output, we'd get most of the fix. But codecs don't do partial.

OK let me just decide: I'll implement the prescribed algorithm as the primary pass. Then, for any line that still contains ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ after the prescribed pass (i.e., the mixed line), apply a targeted repair: replace each occurrence of U+00C3/U+00C2 followed by a trail byte (0x80-0xBF) with the UTF-8 interpretation of that pair. Repeat until clean. This guarantees zero ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ while disturbing nothing else (proper UTF-8 chars are single chars > U+007F but not U+00C3/U+00C2 followed by trail... wait, proper ÃÂ« is U+00EB, not preceded by U+00C3, so untouched. But what about a proper char like ÃÂÃÂ (U+0080 control)? Not present.)

Hmm, wait, but actually, is this overkill? Let me check: are there other mixed lines? From the analyze output: only line 26 of gaps-report had passes=0 while containing mojibake. All others either fixed cleanly (1 pass) or had no mojibake. Also need to double check lines with mojibake where passes=0 means stuck: only line 26.

But wait, there's subtlety: my analyze used the same loop; for line 26 it reported passes=0 because decode threw on first attempt. So exactly one problematic line.

Now, is the targeted repair "safe" per the task? The task says: "already-clean ASCII text and real UTF-8 must not be touched." My targeted repair only touches U+00C3/U+00C2 + trail byte pairs ÃÂ¢ÃÂÃÂ precisely mojibake lead bytes. Real UTF-8 ÃÂ« is U+00EB single char ÃÂ¢ÃÂÃÂ not touched. ASCII untouched. So it's safe.

Alternatively, simpler: for the mixed line, I could just directly replace "SelcÃÂÃÂ«" with "SelcÃÂ«" ÃÂ¢ÃÂÃÂ but that's hardcoding. The segment/targeted approach is more general.

Hmm, actually, wait. Let me reconsider once more whether the prescribed loop could be made to work for line 26 by a different reading: "if the result differs and contains fewer ÃÂÃÂÃÂÃÂ/'ÃÂÃÂÃÂÃÂ' chars, keep it and repeat; else stop." 

What if decode throws ÃÂ¢ÃÂÃÂ maybe the intent is to treat that as "the result is not usable, stop" ÃÂ¢ÃÂÃÂ leaving the line. Then verification fails on line 26. Since the task explicitly demands verification pass, and this is a real mixed line in the data, the task author must expect line 26 to be fixed somehow. 

Actually ÃÂ¢ÃÂÃÂ hold on! Maybe I should reconsider: maybe the author intends that we DON'T skip on decode error, but rather the data was designed so that lines with ÃÂÃÂÃÂÃÂ either fully decode or... line 26 breaks that. Unless the author's own solution would fail verification on line 26 too, which seems unlikely given they wrote the verification.

Hmm, wait, actually let me recheck line 26's subject: "Selc c3 83 c2 ab" ÃÂ¢ÃÂÃÂ this is DOUBLE-encoded ÃÂ«: ÃÂ« (c3 ab) misread as ÃÂÃÂÃÂÃÂÃÂÃÂÃÂÃÂ« (c3 83 = ÃÂÃÂÃÂÃÂ, c2 ab = ÃÂÃÂÃÂÃÂ«). And speaks-for "Selc c3 ab" is proper. So yes mixed.

You know what, let me look at this from a different angle: what does the task's verification "Each manifest 'subject' field byte-matches the corresponding numbered line in gap-queue.md" require? Manifest subject 9 = "Illyrian tombs of SelcÃÂ« e Poshtme near Pogradec" (after fix). Queue line 9 = "9. Illyrian tombs of SelcÃÂ« e Poshtme near Pogradec". Byte match after stripping "9. ". So both queue line 9 and manifest line 9 must end up "SelcÃÂ«" proper. Fine.

For gaps-report, no byte-match requirement, just zero mojibake. So line 26's subject must become "SelcÃÂ«" proper.

OK, decision: implement the prescribed loop; then a cleanup pass for residual ÃÂÃÂÃÂÃÂ/ÃÂÃÂÃÂÃÂ using the targeted pair-repair (only on lines that still contain those leads). Actually, I can make the cleanup the fallback within the loop: on UnicodeDecodeError, do the pair-repair once and re-check. Let me just write it cleanly:

```python
C3 = '\u00c3'; C2 = '\u00c2'
TRAIL = set(chr(c) for c in range(0x80, 0xc0))  # continuation bytes as latin-1 chars

def repair_pairs(s):
    # fix residual mojibake lead bytes: U+00C3/U+00C2 followed by a trail byte
    out = []
    i = 0
    changed = False
    while i < len(s):
        c = s[i]
        if c in (C3, C2) and i + 1 < len(s) and s[i+1] in TRAIL:
            b = bytes([ord(c), ord(s[i+1])])
            out.append(b.decode('utf-8'))
            i += 2
            changed = True
        else:
            out.append(c)
            i += 1
    return ''.join(out), changed

def fix_line(line, max_passes=4):
    passes = 0
    while passes < max_passes:
        if C3 not in line and C2 not in line:
            return line, passes
        try:
            decoded = line.encode('latin-1').decode('utf-8')
        except UnicodeEncodeError:
            return line, passes  # clean per spec
        except UnicodeDecodeError:
            # mixed line: proper UTF-8 coexists with mojibake leads -> repair pairs
            repaired, changed = repair_pairs(line)
            if not changed or repaired == line:
                return line, passes
            line = repaired
            passes += 1
            continue
        if decoded == line:
            return line, passes
        before = line.count(C3) + line.count(C2)
        after = decoded.count(C3) + decoded.count(C2)
        if after >= before:
            return line, passes
        line = decoded
        passes += 1
    return line, passes
```

Wait, but for line 26: first iteration, decode throws UnicodeDecodeError -> repair_pairs: "Selc c3 83 c2 ab" -> "Selc" + decode(C3 AB=ÃÂ«) -> "SelcÃÂ«"; the proper "Selc c3 ab" (U+00EB) stays. Result: all proper. No more C3/C2. Next iteration: no C3/C2 -> return. 

But hmm, is repair_pairs deviating too much? It only activates on decode-error lines. For pure lines, the prescribed loop runs exactly as spec'd. I think this is the right call to satisfy verification.

Actually, wait. Let me reconsider whether to even worry: is it possible the task author's verification grep pattern 'ÃÂÃÂÃÂÃÂ\|ÃÂÃÂÃÂÃÂ' refers to the literal glyphs as they appear, and line 26's "SelcÃÂÃÂ«" contains ÃÂÃÂÃÂÃÂ (U+00C3) yes. So it would fail. Must fix.

Alternatively, maybe simpler: since I KNOW the only residual is line 26, I could handle it generally with the pair repair. Let me go with the general approach ÃÂ¢ÃÂÃÂ it's principled.

But actually, hold on. Let me reconsider the whole thing once more. Is it possible the intended solution treats the FULL line decode and for line 26... you know, let me just test: what does "line.encode('latin-1').decode('utf-8', errors=...)"? No, don't use errors.

Hmm, actually there's another possibility I dismissed: maybe the author's reference solution applies the loop and for line 26 the decode throws, and they catch and skip, and then their verification grep... would fail. So the author must have a solution that fixes line 26. The pair-repair is my best guess at an equivalent. Or maybe the author's solution processes with errors='replace' or ignores errors? That would corrupt. 

OR maybe the author's solution does the loop but checks the mojibake pattern BEFORE trying, and line 26... also has the pattern, tries, throws, skips ÃÂ¢ÃÂÃÂ fail. So author's data+solution must handle it. I'll