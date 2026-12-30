Now I see the content. Both articles have substantial Arabic prose. The gap-115 article starts with an infobox template ({{Ø¨Ø·Ø§ÙØ© GebÃ¤ude}}) then has rich prose. gap-116 has a city infobox then prose about burial mounds (Ø§ÙÙ Ø§ÙØ­Ø¬Ø±) Ã¢ÂÂ on-topic per the task.

My stripper removed ALL {{...}} templates including the leading infobox. For gap-115, the leading template is big ({{Ø¨Ø·Ø§ÙØ© ...}}) and then there's prose. But stripped was 0? That means my template removal with brace counting might have a bug, OR the regex `\s+` collapse removed everything because... no. Let me debug the stripper. Actually wait, for gap-115, after removing the big leading template {{Ø¨Ø·Ø§ÙØ© GebÃ¤ude ...}}, the rest is prose. But it returned 0. There must be a bug in my template-removal loop. Let me look: 

```
if text[i:i2] if False else text[i:i+2]=='{{':
```
This is syntactically valid but weird: `text[i:i2]` is in a conditional expression `A if False else B` ÃÂ¢ÃÂÃÂ it evaluates B (since condition False), so `text[i:i+2]=='{{'`. OK that works.

The loop: when it finds '{{', sets depth=2, i+=2, then inner loop increments i until depth 0. Looks OK. But maybe there's an issue with '{{!' (the {{!}} pipe template) or nested. Actually the issue might be that the template removal consumed the WHOLE text because of unbalanced braces. E.g., {{Ø§Ø³ØªØ´ÙØ§Ø¯ ÙÙØ¨ ... }} has balanced. Hmm.

Actually, wait ÃÂ¢ÃÂÃÂ maybe the problem is different. Let me just test the stripper on the gap-115 wikitext directly and print result length. But regardless, I now know the content is rich. Let me redesign the stripper to be content-preserving:

New strip approach:
1. Templates {{...}}: instead of deleting, extract parameter VALUES. Split template body by '|', drop first token (template name), for each remaining param, if it contains '=', take value after '='; else keep the token. Join values with space. This retains infobox content and cite content (titles, URLs). Also handle {{!}} -> '|'.
   Actually simpler and still "crude": replace '{{' and '}}' and '|' within? No. Let me do value extraction.
2. [[target|display]] -> display; [[target]] -> target; drop Category/File/Image.
3. [URL text] -> text; [] -> ''.
4. Remove '' emphasis.
5. Remove HTML tags.
6. Remove == headers markers.
7. Remove <gallery>...</gallery> blocks.
8. Remove {{...}} that remain (navigation templates at bottom like {{Ø§Ø¬Ø¹}}, {{Ø§ÙØ¹ Ø§ÙØªØ±Ø§Ø« ÙÙ Ø§ÙØ¨Ø­Ø±ÙÙ}}) Ã¢ÂÂ after value extraction these yield little. Actually those bottom templates have no params, so they'd become empty. Good.
9. Collapse whitespace.

This will retain lots of Arabic text. Both well over 500 chars.

Let me also handle the {{!}} (pipe) inside templates ÃÂ¢ÃÂÃÂ replace {{!}} with | before splitting.

Let me rewrite the stripper:

```python
def strip_wt(wt):
    text = wt
    # gallery blocks
    text = re.sub(r'<gallery[^>]*>.*?</gallery>', ' ', text, flags=re.S)
    # html tags
    text = re.sub(r'</?[^>]+>', ' ', text)
    # templates: extract parameter values
    def tmpl(m):
        body = m.group(1)
        body = body.replace('{{!}}', '|')
        parts = body.split('|')
        vals = []
        for p in parts[1:]:  # skip template name
            p = p.strip()
            if not p: continue
            if '=' in p:
                vals.append(p.split('=',1)[1].strip())
            else:
                vals.append(p)
        return ' '.join(vals)
    text = re.sub(r'\{\{(.*?)\}\}', tmpl, text)  # non-greedy; may not handle nested {{}} but ok crude
    # links
    def link(m):
        body = m.group(1)
        if body.startswith(('Category:','File:','Image:','Media:','Special:')): return ''
        if '|' in body: return body.split('|',1)[1]
        return body
    text = re.sub(r'\[\[([^\]]*?)\]\]', link, text)
    # external links
    text = re.sub(r'\[https?://[^\s\]]*?\s*([^\]]*?)\]', r'\1', text)
    text = re.sub(r'\[([^\]]*?)\]', '', text)
    # emphasis
    text = re.sub(r"'{2,}", '', text)
    # headers
    text = re.sub(r'={2,}', '', text)
    # table pipes
    text = text.replace('{|','').replace('|}','').replace('|-','').replace('|',' ')
    text = re.sub(r'\s+', ' ', text)
    return text.strip()
```

Non-greedy \{\{(.*?)\}\} won't handle nested templates (e.g., {{Ø§ÙØ¨Ø­Ø±ÙÙ}} inside {{ Stadt}}). The city infobox has | Ø§ÙØ¨ÙØ¯ = {{Ø§ÙØ¨Ø­Ø±ÙÙ}} ÃÂ¢ÃÂÃÂ nested. Non-greedy would match "{{Ø§ÙØ¨Ø­Ø±ÙÙ}}" separately first? Regex finds first '{{' then first '}}' ÃÂ¢ÃÂÃÂ for "{{\n| ... | Ø§ÙØ¨ÙØ¯ = {{Ø§ÙØ¨Ø­Ø±ÛÙ}}\n}}" non-greedy \{\{(.*?)\}\} would match from first {{ to the first }} which is inside {{Ø§ÙØ¨Ø­Ø±ÙÙ}} -> "{{Ø§ÙØ¨Ø­Ø±ÛÙ}}" leaving "{{ ... | Ø§ÙØ¨ÙØ¯ = " and "}}" mismatched. This could leave cruft but not break length. It's crude; fine. The length will still be >>500.

