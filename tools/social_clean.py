#!/usr/bin/env python3
"""social_clean.py FILE [FILE...]  (Jack 12/31/2026): social posts carry no briefing link and no hashtags.
Removes 'read more at lakefrontfutures.com/briefing/' (and any line with lakefrontfutures.com/briefing),
hashtag-only lines, and the '#' on inline tags (#Brent: -> Brent:). Edits files in place; prints the result."""
import re, sys
for f in sys.argv[1:]:
    out = []
    for ln in open(f, encoding="utf-8").read().splitlines():
        if re.search(r"lakefrontfutures\.com/briefing|^\s*read more\b", ln, re.I): continue
        if ln.strip() and all(w.startswith("#") for w in ln.split()): continue
        out.append(re.sub(r"(?<![\w&])#([A-Za-z][\w]*)", r"\1", ln))
    t = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    open(f, "w", encoding="utf-8").write(t); print(t)
