"""Compare an edit or check an optional review. UTF-8 JSON in and out."""
# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only

import argparse
from difflib import SequenceMatcher
import json
import re
import sys


# Common inline Markdown, reference definitions, HTML attributes and plain URLs.
LINK = re.compile(
    r'\[(?P<label>[^\]\n]*)\]\((?P<md><[^>\n]+>|(?:[^()\s]|\([^()\n]*\))+)(?:[ \t]+(?P<title>"[^"\n]*"))?\)'
    r'|^ {0,3}\[[^\]\n]+\]:[ \t]*(?P<ref>\S+)'
    r'|\b(?:href|src)\s*=\s*(?P<quote>["\x27])(?P<html>.*?)(?P=quote)'
    r'|(?P<bare>https?://[^\s<>"\x27]+)', re.I | re.M)
CODE = re.compile(r'(?P<fence>`+|~{3,}).*?(?P=fence)|<(pre|code)\b[^>]*>.*?</\2>', re.S | re.I)
REFERENCE = re.compile(r'\[[^\]\n]*\]\[[^\]\n]*\]|^ {0,3}\[[^\]\n]+\]:', re.M)
TAG = re.compile(r'</?[a-zA-Z][^<>]*>')
QUOTE = re.compile(r'«[^»]*»|“[^”]*”|„[^“]*“|"[^"\n]*"|‘[^’]*’|(?<!\w)\x27[^\x27\n]+\x27(?!\w)')
NUMBER = re.compile(
    r'[+−-]?[$€£₽]?\d+(?:[.,:/–-]\d+)*(?:[kкKК]\b|[ \xa0\u202f]?(?:%|‰|млн|тыс|млрд))?\+?')
UNIT = re.compile(
    r'[ \xa0\u202f]*(?:[$€£₽]|(?:руб\w*|доллар\w*|евро|человек\w*|сотрудник\w*|час\w*|день|дн\w*|месяц\w*|'
    r'год\w*|лет|недел\w*|минут\w*|секунд\w*|страниц\w*|кг|км|мг|мл|'
    r'people|users?|pages?|days?|months?|years?|hours?|minutes?|seconds?|kg|km|mg|ml|usd|eur)'
    r'\b)(?: +(?:в|за|per|a) +(?:день|месяц|год|неделю|час|day|month|year|week|hour)\b)?', re.I)
WORD = re.compile(r'\w+')


def align(source, draft):
    """Keep both documents intact and bring corresponding changes close together."""
    left, right = source.splitlines(keepends=True), draft.splitlines(keepends=True)
    segments = []
    for op, i, j, x, y in SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if op == 'equal':
            segments.append(''.join(left[i:j]))
        else:
            segments.append({'source': ''.join(left[i:j]), 'draft': ''.join(right[x:y])})
    return segments


def reviewer_input(data):
    if not isinstance(data, dict) or set(data) != {'task', 'source', 'draft'}:
        raise ValueError
    if not all(isinstance(item, str) for item in data.values()):
        raise ValueError
    return dict(task=data['task'], segments=align(data['source'], data['draft']))


def targets(text):
    for match in LINK.finditer(text):
        name = 'md' if match['md'] else match.lastgroup
        start, end = match.span(name)
        if name == 'bare':
            end = start + len(match[name].rstrip('.,;:!?)]}»”'))
        yield match['label'], text[start:end], start, end


def fields(text):
    prose = CODE.sub(' ', text)
    visible = TAG.sub(' ', LINK.sub(lambda m: m['label'] or ' ', prose))
    numbers, units = [], []
    for match in NUMBER.finditer(visible):
        numbers.append(match[0])
        unit = UNIT.match(visible, match.end())
        if unit:
            units.append((match[0], unit[0].strip()))
    links = list(targets(text))
    return {
        'links': [url for _, url, _, _ in links],
        'labels': [label for label, _, _, _ in links if label is not None],
        'titles': [m['title'] for m in LINK.finditer(text) if m['title']],
        'references': REFERENCE.findall(prose),
        'numbers': numbers, 'units': units,
        'quotes': QUOTE.findall(visible),
        'code': [m[0] for m in CODE.finditer(text)],
        'tags': TAG.findall(prose),
        'structure': re.findall(r'^#+ |^---$|[\r\n]+', text, re.M),
        'controls': re.findall(r'[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff—]', text),
    }


def changes(before, after):
    for key, left in before.items():
        right = after[key]
        if left == right:
            continue
        for op, i, j, x, y in SequenceMatcher(None, left, right, autojunk=key == 'structure').get_opcodes():
            if op != 'equal':
                yield dict(field=key, source_index=i+1, draft_index=x+1,
                           source=left[i:j], draft=right[x:y])


# Surface cues for inspection, never automatic repairs or proof of a change in meaning.
QUALIFIER = re.compile(
    r"из-за|не|нет|нельзя|только|кроме|если|без|лишь|обязан[аы]?|долж(?:ен|на|но|ны)|нужно|надо|"
    r"необходимо|можно|может|могут|мог(?:л[аио])?|возможно|вероятно|всегда|никогда|"
    r"больше|меньше|выше|ниже|реже|чаще|более|менее|поэтому|поскольку|потому|вследствие|"
    r"\w+n['’]t|not|never|no|only|except|unless|without|if|must|shall|should|can|cannot|could|may|might|"
    r"possibly|probably|always|more|less|fewer|higher|lower|because|therefore|hence"
)
PROSE_WORD = re.compile(r"из-за\b|\w+n['’]t\b|\w+", re.I)


def wording_changes(source, draft):
    """Locate changed cues and possible omissions by word position in visible prose."""
    def tokens(text):
        visible = TAG.sub(' ', LINK.sub(lambda m: m['label'] or ' ', CODE.sub(' ', text)))
        visible = QUOTE.sub(' ', visible)
        return visible, list(PROSE_WORD.finditer(visible))

    text, left = tokens(source)
    _, right = tokens(draft)
    a, b = ([m[0].casefold() for m in side] for side in (left, right))
    if a == b:
        return
    # For long documents, avoid matching every occurrence of frequent words.
    matcher = SequenceMatcher(None, a, b, autojunk=max(len(a), len(b)) > 4000)
    for op, i, j, x, y in matcher.get_opcodes():
        if op == 'equal':
            continue
        if any(QUALIFIER.fullmatch(w) for w in a[i:j] + b[x:y]):
            field = 'qualifier'
        elif op == 'delete':
            before = text[left[i-1].end():left[i].start()] if i else ''
            after = text[left[j-1].end():left[j].start()] if j < len(left) else ''
            starts = i == 0 or re.search(r'[.!?…\n]', before)
            ends = j == len(left) or re.search(r'[.!?…\n]', after)
            if j - i < 5 and not (starts and ends):
                continue
            field = 'omission'
        else:
            continue
        yield dict(field=field, source_index=i+1, draft_index=x+1,
                   source=[m[0] for m in left[i:j]], draft=[m[0] for m in right[x:y]])


def light_edit(data):
    """Report differences without applying edits or echoing the whole draft."""
    if not isinstance(data, dict) or set(data) - {'source', 'draft', 'protected'}:
        raise ValueError
    source, draft = data['source'], data['draft']
    locked = data.get('protected', [])
    if not isinstance(source, str) or not isinstance(draft, str) or not isinstance(locked, list):
        raise ValueError
    if any(not isinstance(span, str) or not span or span not in source for span in locked):
        raise ValueError

    def collect(text):
        result = fields(text)
        # Count repeated and overlapping passages in document order.
        hits = [(m.start(), span) for span in set(locked)
                for m in re.finditer(r'(?=' + re.escape(span) + ')', text)]
        result['protected'] = [span for _, span in sorted(hits)]
        return result

    differences = list(changes(collect(source), collect(draft)))
    differences.extend(wording_changes(source, draft))
    return {'differences': differences}


def restore_link(source, text):
    """Only restore an isolated, unchanged Markdown link line at the same position."""
    a, b = list(targets(source)), list(targets(text))
    if len(a) != len(b):
        return text, None
    diff = [i for i in range(len(a)) if a[i][:2] != b[i][:2]]
    if len(diff) != 1 or not 0 < diff[0] < len(a)-1:
        return text, None
    i = diff[0]
    label, url, start, end = a[i]
    other, changed, x, y = b[i]
    if not label or label != other or not all(u.startswith(('https://', 'http://')) for u in (url, changed)):
        return text, None
    if any(m.start() <= pos < m.end() for t, pos in [(source, start), (text, x)]
           for pattern in (CODE, QUOTE) for m in pattern.finditer(t)):
        return text, None

    def context(t, left, right):
        return (t.count('\n', 0, left), t[t.rfind('\n', 0, left)+1:left],
                t[right:].split('\n', 1)[0])

    if context(source, start, end) != context(text, x, y):
        return text, None
    candidate = text[:x] + url + text[y:]
    if [r[:2] for r in targets(candidate)] != [r[:2] for r in a]:
        return text, None
    return candidate, dict(index=i+1, before=changed, after=url)


def local_edit(old, new):
    """Allow punctuation, a single spelling change or deletion of a literal adjacent copy."""
    if old.count('*') != new.count('*'):
        return False
    if old.replace('*', '') == new.replace('*', ''):
        return True
    if re.findall(r'[^\w \t.,!?…:;*]', old) != re.findall(r'[^\w \t.,!?…:;*]', new):
        return False
    a, b = WORD.findall(old), WORD.findall(new)
    if a == b:
        return True
    if len(a) == len(b):
        delta = [(x, y) for x, y in zip(a, b) if x != y]
        if len(delta) != 1:
            return False
        x, y = delta[0]
        # Limit spelling candidates to a single insertion, deletion or substitution.
        if min(len(x), len(y)) < 3 or abs(len(x) - len(y)) > 1:
            return False
        if len(x) == len(y):
            return sum(c != d for c, d in zip(x, y)) == 1
        short, long = sorted((x, y), key=len)
        index = next((i for i, c in enumerate(short) if c != long[i]), len(short))
        return short[index:] == long[index+1:]
    # Exact copies may include several words. Never delete a non-adjacent parallel verb.
    for m in re.finditer(r'(?=\b(\w+(?:[ \t]+\w+)*?)[ \t]+(\1)\b)', old, re.I):
        if old[:m.end(1)] + old[m.end(2):] == new:
            return True
    return False


def unique(text, fragment):
    start = text.find(fragment)
    return start >= 0 and text.find(fragment, start+1) < 0


def review(data, restore):
    if not isinstance(data, dict) or set(data) - {'source', 'draft', 'review'}:
        raise ValueError
    source, draft = data['source'], data['draft']
    report = data.get('review', {})
    if not all(isinstance(t, str) for t in (source, draft)) or not isinstance(report, dict):
        raise ValueError
    if set(report) - {'fix', 'ask', 'repeats'}:
        raise ValueError
    for key, size in [('fix', 3), ('ask', 3), ('repeats', 2)]:
        rows = report.get(key, [])
        if not isinstance(rows, list) or any(
            not isinstance(row, list) or len(row) != size or
            not all(isinstance(s, str) and s for s in row) for row in rows
        ):
            raise ValueError

    before, base = fields(source), fields(draft)
    accepted, blocked, edits = [], [], []
    for i, (old, new, _) in enumerate(report.get('fix', []), 1):
        start = draft.find(old)
        end = start + len(old)
        if not unique(draft, old) or old == new:
            reason = ['not-unique-or-unchanged']
        elif any(start < y and x < end for x, y, _ in edits):
            reason = ['overlap']
        elif not local_edit(old, new):
            reason = ['wording']
        else:
            trial = fields(draft[:start] + new + draft[end:])
            reason = [key for key in base if base[key] != trial[key]]
        if reason:
            blocked.append(dict(index=i, reason=reason))
        else:
            accepted.append(i)
            edits.append((start, end, new))

    text = draft
    for start, end, new in sorted(edits, reverse=True):
        text = text[:start] + new + text[end:]
    if fields(text) != base:
        blocked.extend(dict(index=i, reason=['combined']) for i in accepted)
        text, accepted = draft, []
    restored = None
    if restore:
        text, restored = restore_link(source, text)
    unverified = []
    for key in ('ask', 'repeats'):
        for i, row in enumerate(report.get(key, []), 1):
            if not unique(draft, row[-2]) or (key == 'ask' and not unique(source, row[0])):
                unverified.append(dict(group=key, index=i))
    return dict(text=text, accepted=accepted, blocked=blocked, restored=restored,
                unverified=unverified, differences=list(changes(before, fields(text))))


def unique_keys(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError
    return dict(pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--light-edit', action='store_true', help='compare documents and optional protected passages')
    mode.add_argument('--align', action='store_true', help='prepare lossless input for the reviewer')
    mode.add_argument('--restore-link', action='store_true', help='try one isolated Markdown URL repair')
    args = parser.parse_args()
    try:
        data = json.loads(sys.stdin.buffer.read().decode('utf-8'), object_pairs_hook=unique_keys)
        if args.light_edit:
            result = light_edit(data)
        else:
            result = reviewer_input(data) if args.align else review(data, args.restore_link)
        sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
    except (ValueError, KeyError, RecursionError):
        expected = 'task, source and draft' if args.align else 'source, draft and optional review'
        if args.light_edit:
            expected = 'source, draft and optional protected list of nonempty source passages'
        print('Expected UTF-8 JSON with ' + expected + '.', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
