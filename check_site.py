"""Structural checks for the generated site (no browser needed)."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

DOCS = Path(__file__).resolve().parent / "docs"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "source", "track", "wbr"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.counts = {}
        self.ids = set()
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        self.counts[tag] = self.counts.get(tag, 0) + 1
        d = dict(attrs)
        if "id" in d:
            if d["id"] in self.ids:
                self.errors.append(f"duplicate id {d['id']}")
            self.ids.add(d["id"])
        if tag == "a" and d.get("href", "").startswith("#"):
            self.anchors.append(d["href"][1:])
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"stray </{tag}>")
            return
        if self.stack[-1] != tag:
            self.errors.append(f"expected </{self.stack[-1]}> got </{tag}>")
            if tag in self.stack:
                while self.stack and self.stack[-1] != tag:
                    self.stack.pop()
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()


ok = True
for path in sorted(DOCS.glob("*.html")):
    parser = Checker()
    parser.feed(path.read_text(encoding="utf-8"))
    if parser.stack:
        parser.errors.append(f"unclosed: {parser.stack}")
    missing = [a for a in parser.anchors if a not in parser.ids]
    if missing:
        parser.errors.append(f"dead anchors: {sorted(set(missing))[:5]}")

    print(f"\n== {path.name}")
    print("   " + ", ".join(f"{k}={v}" for k, v in sorted(parser.counts.items())
                            if k in {"h1", "h2", "h3", "table", "pre", "ul", "ol",
                                     "li", "blockquote", "a", "code", "hr"}))
    if parser.errors:
        ok = False
        for err in parser.errors[:8]:
            print(f"   [FAIL] {err}")
    else:
        print("   [ok] structure ok")

# assets referenced vs present
index = (DOCS / "learning-path.html").read_text(encoding="utf-8")
for ref in set(re.findall(r'(?:href|src)="(assets/[^"]+)"', index)):
    exists = (DOCS / ref).exists()
    print(f"{'[ok]' if exists else '[FAIL]'} {ref}")
    ok = ok and exists

sys.exit(0 if ok else 1)

