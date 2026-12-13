"""List doubled letters for review or apply the selected one-letter deletions."""
# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only

import argparse
import hashlib
import json
import re
import sys


# Match common protected spans before looking for words in ordinary prose.
TOKEN = re.compile(
    r'(?P<ticks>`+)[\s\S]*?(?P=ticks)'
    r'|«[^»]*»|„[^“]*“|“[^”]*”|"[^"\r\n]*"'
    r"|‘(?:[^’]|(?<=\w)’(?=\w))*’|(?<!\w)'(?:[^'\r\n]|(?<=\w)'(?=\w))*'(?!\w)"
    r'|(?i:<(?P<tag>code|pre)\b[^>]*>[\s\S]*?</(?P=tag)\s*>|<[/a-z!][^>\n]*>|https?://[^\s<>]+)'
    r'|\]\([^\n)]*\)'
    r'|(?P<word>\b(?:[А-Яа-яЁё]{4,}|[A-Za-z]{4,})\b)'
)
RUN = re.compile(r'(.)\1+')


def candidates(text):
    revision = hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]
    for token in TOKEN.finditer(text):
        word = token.group('word')
        if word and RUN.search(word):
            start, end = token.span()
            yield start, {
                'id': f'{revision}-{start}',
                'word': word,
                'context': text[max(0, start - 60):start] + '【' + word + '】' + text[end:end + 60],
            }


def one_deletion(word, correction):
    if len(correction) != len(word) - 1:
        return False
    # The first mismatch follows the retained letters of the shortened run.
    pos = next((i for i, char in enumerate(correction) if word[i] != char), len(correction))
    return pos > 0 and word[pos - 1] == word[pos] and word[pos + 1:] == correction[pos:]


def apply_selected(text, edits):
    if not isinstance(edits, list):
        raise ValueError
    pending = {}
    for pair in edits:
        if (not isinstance(pair, list) or len(pair) != 2
                or not all(isinstance(s, str) for s in pair) or pair[0] in pending):
            raise ValueError
        pending[pair[0]] = pair[1]

    parts = []
    cursor = 0
    for start, item in candidates(text):
        if item['id'] not in pending:
            continue
        correction = pending.pop(item['id'])
        if not one_deletion(item['word'], correction):
            raise ValueError
        parts.extend([text[cursor:start], correction])
        cursor = start + len(item['word'])
    if pending:
        raise ValueError
    parts.append(text[cursor:])
    return ''.join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', metavar='JSON', help='Array of [id, corrected word] pairs for this draft')
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read().decode('utf-8')
        if args.apply is None:
            items = [item for _, item in candidates(text)]
            result = json.dumps(items, ensure_ascii=False) + '\n'
        else:
            result = apply_selected(text, json.loads(args.apply))
    except (ValueError, RecursionError):
        parser.error('Expected UTF-8 and unique [id, word] pairs deleting one repeated letter.')
    sys.stdout.buffer.write(result.encode('utf-8'))


if __name__ == '__main__':
    main()
