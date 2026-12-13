"""Check that each quoted fragment occurs verbatim in the source."""
# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only

import json
import sys


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode('utf-8'), object_pairs_hook=unique_keys)
        if (not isinstance(data, dict) or set(data) != {'source', 'quotes'}
                or not isinstance(data['source'], str) or not isinstance(data['quotes'], list)
                or not all(isinstance(q, str) and q for q in data['quotes'])):
            raise ValueError
    except (ValueError, RecursionError):
        print('Expected UTF-8 JSON with a source string and a quotes array of nonempty strings.',
              file=sys.stderr)
        return 2

    missing = [str(i) for i, quote in enumerate(data['quotes'], 1) if quote not in data['source']]
    if missing:
        print('Quotes missing from source: ' + ', '.join(missing) + '.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
