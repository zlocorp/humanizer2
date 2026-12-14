"""Verify literal excerpts or render verified one-line audit corrections."""
# Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only

import argparse
import json
import sys
from pathlib import Path


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def read_input(args):
    data = json.loads(sys.stdin.buffer.read().decode('utf-8'), object_pairs_hook=unique_keys)
    key = 'pairs' if args.pairs else 'quotes'
    fields = {key} if args.source is not None else {'source', key}
    if not isinstance(data, dict) or set(data) != fields or not isinstance(data[key], list):
        raise ValueError

    # Read bytes to preserve CRLF and avoid platform-dependent newline translation.
    source = args.source.read_bytes().decode('utf-8') if args.source is not None else data['source']
    if not isinstance(source, str):
        raise ValueError
    if args.pairs:
        pairs = data['pairs']
        if not pairs or any(not isinstance(pair, list) or len(pair) != 2 for pair in pairs):
            raise ValueError
        for pair in pairs:
            for value in pair:
                if not isinstance(value, str) or not value or value.splitlines() != [value]:
                    raise ValueError
        return source, [old for old, new in pairs], pairs

    quotes = data['quotes']
    if not all(isinstance(q, str) and q for q in quotes):
        raise ValueError
    return source, quotes, []


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--source', type=Path, help='Read the original UTF-8 file instead of a JSON source field')
    parser.add_argument('--pairs', action='store_true', help='Render verified [excerpt, correction] pairs')
    args = parser.parse_args()
    try:
        source, quotes, pairs = read_input(args)
        missing = [str(i) for i, quote in enumerate(quotes, 1) if quote not in source]
        if missing:
            print('Quotes missing from source: ' + ', '.join(missing) + '.', file=sys.stderr)
            return 1
        # Validate and encode the complete answer before emitting any lines.
        output = ''.join(f'«{old}» → «{new}»\n' for old, new in pairs).encode('utf-8')
    except (OSError, ValueError, RecursionError):
        print('Invalid UTF-8 source or JSON input. Supply one source and a quotes or pairs array.',
              file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output)
    return 0


if __name__ == '__main__':
    sys.exit(main())
