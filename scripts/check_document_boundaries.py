"""Export editing prompts or compare one complete set of model answers."""

import argparse
import difflib
import json
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / 'tests' / 'document_boundaries.json'


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON key')
    return obj


def read_json(parser, path, label):
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    except (OSError, ValueError):
        parser.error(f'{label} must be a readable UTF-8 JSON file with unique keys')


def first_difference(expected, actual):
    for position, (left, right) in enumerate(zip(expected, actual), 1):
        if left != right:
            return position
    return min(len(expected), len(actual)) + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('answers', nargs='?', type=Path,
                        help='JSON object mapping each prompt ID to its answer.')
    parser.add_argument('--cases', type=Path,
                        help='JSON object mapping IDs to request and expected strings.')
    parser.add_argument('--prompts', action='store_true',
                        help='Print prompts without expected answers. Default with no arguments.')
    parser.add_argument('--show-diff', action='store_true',
                        help='Print expected and actual text in diffs. Default for the original set.')
    args = parser.parse_args()
    if args.answers is None and (args.show_diff or (args.cases and not args.prompts)):
        parser.error('provide an answers file or use --prompts without --show-diff')
    if args.prompts and args.answers is not None:
        parser.error('--prompts cannot be used with an answers file')

    cases = read_json(parser, args.cases or CASES, 'cases')
    if not isinstance(cases, dict) or not cases:
        parser.error('expected a nonempty object of cases')
    for key, case in cases.items():
        if not key or not isinstance(case, dict) or not all(
                isinstance(case.get(field), str) for field in ('request', 'expected')):
            parser.error('each case needs an ID and request and expected strings')
    if args.answers is None:
        print(json.dumps({key: case['request'] for key, case in cases.items()},
                         ensure_ascii=False, indent=2))
        return 0

    answers = read_json(parser, args.answers, 'answers')
    if not isinstance(answers, dict) or answers.keys() != cases.keys():
        parser.error('expected one answer for each ID: ' + ', '.join(cases))

    passed = 0
    for key, case in cases.items():
        actual = answers[key]
        if not isinstance(actual, str):
            parser.error(f'{key}: expected a string')
        expected = case['expected']
        if actual == expected:
            passed += 1
            continue
        if args.cases:
            print(f'{key}: first difference at character {first_difference(expected, actual)}')
            if not args.show_diff:
                continue
        for line in difflib.unified_diff(expected.split('\n'), actual.split('\n'),
                                         f'{key}/expected', f'{key}/actual', lineterm=''):
            print(line)
    print(f'{passed}/{len(cases)} exact matches')
    return int(passed != len(cases))


if __name__ == '__main__':
    raise SystemExit(main())
