# lebanon groundwork recon

**Requester:** devin

You have shell access on this Mac. Report the raw output of each command, labeled A-G. Keep outputs bounded exactly as written; do NOT cat whole large files.

A) ls /Volumes/LaCie/lebanon-museum-raw/scripts/ ; ls /Volumes/LaCie/lebanon-museum-raw/scripts/countries/ 2>/dev/null ; ls /Volumes/LaCie/lebanon-museum-raw/docs/kickoff/ 2>/dev/null
B) ls -lt /Volumes/LaCie/lebanon-museum-raw/logs/ 2>/dev/null | head -15 ; then tail -12 of the 2 newest .log files there
C) ps aux | grep -iE 'lebanon|harvest|ocr_queue|groundwork' | grep -v grep | head -15
D) zsh /Volumes/LaCie/country-museums/harvest-status.sh lebanon 2>&1 | head -40
E) head -80 /Volumes/LaCie/country-museums/prompt-remaining-countries.md ; echo '---LINES---'; wc -l /Volumes/LaCie/country-museums/prompt-remaining-countries.md
F) ls /Volumes/LaCie/country-museums/new-countries/ | head -40 ; for f in /Volumes/LaCie/country-museums/new-countries/lebanon* ; do echo "== $f"; head -40 "$f"; done
G) ls /Volumes/LaCie/country-museums/messages/ | head -20 ; head -40 /Volumes/LaCie/country-museums/messages/README.md 2>/dev/null
