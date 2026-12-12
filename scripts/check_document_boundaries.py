"""Export editing prompts or compare one complete set of model answers."""

import argparse
import difflib
import json
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / 'tests' / 'document_boundaries.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('answers', nargs='?', type=Path,
                        help='JSON object mapping each prompt ID to its answer. Omit to print prompts.')
    args = parser.parse_args()
    cases = json.loads(CASES.read_text(encoding='utf-8'))
    if args.answers is None:
        print(json.dumps({key: case['request'] for key, case in cases.items()},
                         ensure_ascii=False, indent=2))
        return 0

    answers = json.loads(args.answers.read_text(encoding='utf-8'))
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
        for line in difflib.unified_diff(expected.split('\n'), actual.split('\n'),
                                         f'{key}/expected', f'{key}/actual', lineterm=''):
            print(line)
    print(f'{passed}/{len(cases)} exact matches')
    return int(passed != len(cases))


if __name__ == '__main__':
    raise SystemExit(main())
