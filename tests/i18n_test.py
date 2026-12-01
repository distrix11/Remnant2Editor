"""Every UI string has a Russian and an English text with the same format placeholders, and the What's New
notes have both languages."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from r2save import i18n, whatsnew  # noqa: E402

PH = re.compile(r"%(?:%|[-+ #0]*\d*(?:\.\d+)?[sdifxXr])")


def placeholders(s):
    return [m for m in PH.findall(s) if m != "%%"]


bad = []
for key, val in i18n.S.items():
    if not (isinstance(val, tuple) and len(val) == 2 and all(isinstance(x, str) and x for x in val)):
        bad.append("%s: needs (ru, en)" % key)
        continue
    ru, en = val
    if placeholders(ru) != placeholders(en):
        bad.append("%s: placeholders %s vs %s" % (key, placeholders(ru), placeholders(en)))
for version, langs in whatsnew.NOTES.items():
    for lang in ("ru", "en"):
        if not whatsnew.notes(version, lang):
            bad.append("whatsnew %s: no %s notes" % (version, lang))
if bad:
    raise SystemExit("\n".join(bad))
print("i18n OK (%d strings)" % len(i18n.S))
