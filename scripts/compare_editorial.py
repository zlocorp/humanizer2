"""Export editorial requests or summarise a complete, paired assessment CSV."""

import argparse
import csv
import json
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / 'tests' / 'editorial' / 'cases.json'
FIELDS = ['model', 'case', 'plain', 'skill', 'preferred']


def read_pairs(path, cases):
    models = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError('expected header ' + ','.join(FIELDS))
        for row in reader:
            if len(row) != len(FIELDS):
                raise ValueError(f'line {reader.line_num}: expected five fields')
            model, key, plain, skill, preferred = row
            if (not model.strip() or key not in cases or plain not in ('0', '1')
                    or skill not in ('0', '1') or preferred not in ('plain', 'skill', 'tie')):
                raise ValueError(f'line {reader.line_num}: invalid model, case or assessment')
            pairs = models.setdefault(model, {})
            if key in pairs:
                raise ValueError(f'line {reader.line_num}: duplicate {model}/{key}')
            pairs[key] = (int(plain), int(skill), preferred)
    if not models:
        raise ValueError('empty assessment')
    for model, pairs in models.items():
        missing = cases.keys() - pairs.keys()
        if missing:
            raise ValueError(f'{model}: missing ' + ', '.join(sorted(missing)))
    return models


def totals(rows):
    return {
        'pairs': len(rows),
        'plain': sum(a for a, _, _ in rows),
        'skill': sum(b for _, b, _ in rows),
        'gained': sum(a < b for a, b, _ in rows),
        'lost': sum(a > b for a, b, _ in rows),
        'preferred': {v: sum(p == v for _, _, p in rows) for v in ('plain', 'skill', 'tie')},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scores', nargs='?', type=Path, help='CSV of paired assessments')
    args = parser.parse_args()
    cases = json.loads(CASES.read_text(encoding='utf-8'))
    if args.scores is None:
        result = {key: case['request'] for key, case in cases.items()}
    else:
        try:
            models = read_pairs(args.scores, cases)
        except (OSError, ValueError, csv.Error) as error:
            parser.error(str(error))
        result = {}
        for model, pairs in models.items():
            summary = {'all': totals(pairs.values())}
            for field in ('mode', 'set'):
                summary[field] = {
                    value: totals([pairs[k] for k, case in cases.items() if case[field] == value])
                    for value in sorted({case[field] for case in cases.values()})
                }
            result[model] = summary
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
