"""Check one final UTF-8 plain text or HTML draft and return its original bytes."""
# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only

import re
import sys
import unicodedata
from html.parser import HTMLParser


# Match the AWK checker's alphanumeric words, including internal hyphens and apostrophes.
WORD = re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*")
BLOCKS = set("""
    address article aside blockquote br caption dd details dialog div dl dt fieldset
    figcaption figure footer form h1 h2 h3 h4 h5 h6 header hgroup hr legend li main
    menu nav ol p pre section summary table tbody td tfoot th thead tr ul
""".split())
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
# Skip metadata elements individually because HTML permits an omitted </head>.
NONVISIBLE = {'title', 'script', 'style', 'template', 'noscript'}
PARAGRAPH_END = BLOCKS - {'br', 'caption', 'dd', 'dt', 'li', 'td', 'th', 'tr'}
LISTS = {'ul', 'ol', 'menu'}


def normalize(text):
    text = unicodedata.normalize('NFC', text.replace('\u00ad', ''))
    text = re.sub(r'(?<=[а-яА-ЯёЁ])\u0301', '', text)  # Russian stress marks.
    return ' '.join(text.split())


class VisibleText(HTMLParser):
    """Read structural text without executing scripts or applying CSS."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skipped = []

    def handle_starttag(self, tag, attrs):
        # HTMLParser does not emit implicit </p> or </li> callbacks.
        if self.skipped and self.skipped[0] == 'p' and tag in PARAGRAPH_END:
            self.skipped.clear()
        if (self.skipped and self.skipped[0] == 'li' and tag == 'li'
                and LISTS.isdisjoint(self.skipped)):
            self.skipped.clear()
        if self.skipped:
            if tag not in VOID:
                self.skipped.append(tag)
        elif tag in NONVISIBLE or 'hidden' in dict(attrs):
            if tag not in VOID:
                self.skipped.append(tag)
        elif tag in BLOCKS:
            self.parts.append(' ')

    def handle_endtag(self, tag):
        if self.skipped:
            if tag in self.skipped:
                while self.skipped[-1] != tag:
                    self.skipped.pop()
                self.skipped.pop()
            elif ((self.skipped[0] == 'li' and tag in LISTS)
                  or (self.skipped[0] == 'p' and tag in BLOCKS)):
                self.skipped.clear()
                self.parts.append(' ')
        elif tag in BLOCKS:
            self.parts.append(' ')

    def handle_data(self, data):
        if not self.skipped:
            self.parts.append(data)


def main():
    if (len(sys.argv) != 4 or sys.argv[1] not in ('--plain', '--html')
            or not re.fullmatch(r'-|[0-9]+', sys.argv[2])):
        print("Usage: python3 check-text.py --plain|--html LIMIT|- 'anchor1|anchor2' < draft",
              file=sys.stderr)
        return 2

    mode, limit, anchors = sys.argv[1:]
    source = sys.stdin.buffer.read()
    try:
        text = source.decode('utf-8-sig')
        if mode == '--html':
            parser = VisibleText()
            parser.feed(text)
            parser.close()
            text = ''.join(parser.parts)
    except (ValueError, AssertionError):
        print('Cannot read the draft in the requested UTF-8 format.', file=sys.stderr)
        return 2

    text = normalize(text)
    if not text:
        print('No visible text to check.', file=sys.stderr)
        return 1
    if limit != '-':
        count = sum(1 for _ in WORD.finditer(text))
        if count > int(limit):
            print(f'Found {count} words, limit {limit}.', file=sys.stderr)
            return 1
    folded = text.casefold()
    for index, anchor in enumerate(anchors.split('|'), 1):
        if normalize(anchor).casefold() not in folded:
            print(f'Missing required fragment {index}.', file=sys.stderr)
            return 1

    sys.stdout.buffer.write(source)
    return 0


if __name__ == '__main__':
    sys.exit(main())
