"""Compare a draft with the result of explicit, non-overlapping literal edits."""
# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only

import json
import sys


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def apply_edits(source, edits):
    spans = []
    for pair in edits:
        if (not isinstance(pair, list) or len(pair) != 2
                or not all(isinstance(s, str) for s in pair)):
            raise ValueError
        old, new = pair
        start = source.find(old)
        if not old or start < 0 or source.find(old, start + 1) >= 0:
            raise ValueError
        spans.append((start, start + len(old), new))

    parts = []
    cursor = 0
    for start, end, new in sorted(spans):
        if start < cursor:
            raise ValueError
        parts.extend([source[cursor:start], new])
        cursor = end
    parts.append(source[cursor:])
    return ''.join(parts)


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode('utf-8'), object_pairs_hook=unique_keys)
        if (not isinstance(data, dict) or set(data) != {'source', 'edits', 'draft'}
                or not isinstance(data['source'], str) or not isinstance(data['draft'], str)
                or not isinstance(data['edits'], list)):
            raise ValueError
        expected = apply_edits(data['source'], data['edits'])
        draft = data['draft']
        encoded = draft.encode('utf-8')
    except ValueError:
        print('Expected UTF-8 JSON with source, edits and draft. Each [old, new] pair '
              'must identify a unique, non-overlapping source span.', file=sys.stderr)
        return 2
    if draft != expected:
        first = next((i for i, (a, b) in enumerate(zip(expected, draft)) if a != b),
                     min(len(expected), len(draft)))
        print(f'Unexpected change at character {first + 1}.', file=sys.stderr)
        return 1
    sys.stdout.buffer.write(encoded)
    return 0


if __name__ == '__main__':
    sys.exit(main())
