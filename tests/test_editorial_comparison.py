"""Offline checks for exporting public prompts and recounting blind pairs."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'compare_editorial.py'
DATA = ROOT / 'tests' / 'editorial'
SCORES = DATA / 'comparison.csv'


def run_comparison(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, encoding='utf-8')


class EditorialComparisonTests(unittest.TestCase):
    def test_prompts_exclude_rubric(self):
        cases = json.loads((DATA / 'cases.json').read_text(encoding='utf-8'))
        result = run_comparison()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(cases), 16)
        self.assertEqual(json.loads(result.stdout), {k: v['request'] for k, v in cases.items()})

    def test_published_results_cover_all_tasks(self):
        result = run_comparison(SCORES)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        doc = (ROOT / 'docs' / 'COMPARISON.md').read_text(encoding='utf-8')
        self.assertEqual(set(data), {'A', 'B', 'C'})
        for label, model in data.items():
            row, = [line for line in doc.splitlines() if line.startswith(f'| {label} |')]
            counts = [int(cell.split()[0]) for cell in row.split('|')[2:-1]]
            self.assertEqual(counts, [model['all'][key] for key in ('plain', 'skill', 'gained', 'lost')])
            self.assertEqual(model['all']['pairs'], 16)
            self.assertEqual(len(model['mode']), 4)
            for mode in model['mode'].values():
                self.assertEqual(mode['pairs'], 4)
                self.assertEqual(mode['skill'] - mode['plain'], mode['gained'] - mode['lost'])
                self.assertEqual(sum(mode['preferred'].values()), 4)

    def test_offsetting_changes_are_counted_separately(self):
        cases = json.loads((DATA / 'cases.json').read_text(encoding='utf-8'))
        rows = ['model,case,plain,skill,preferred']
        for key in cases:
            scores = {'A1': '0,1,skill', 'A2': '1,0,plain'}.get(key, '1,1,tie')
            rows.append(f'A,{key},{scores}')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'scores.csv'
            path.write_text('\n'.join(rows), encoding='utf-8')
            result = run_comparison(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        audit = json.loads(result.stdout)['A']['mode']['Аудит']
        self.assertEqual((audit['plain'], audit['skill']), (3, 3))
        self.assertEqual((audit['gained'], audit['lost']), (1, 1))
        self.assertEqual(audit['preferred'], {'plain': 1, 'skill': 1, 'tie': 2})

    def test_invalid_assessments_produce_no_summary(self):
        rows = SCORES.read_text(encoding='utf-8').splitlines()
        for bad in [rows[:1], rows[:-1], rows + rows[1:2],
                    rows[:-1] + ['C,unknown,1,1,tie'],
                    rows[:-1] + ['C,W4,1,2,tie'],
                    rows[:-1] + ['C,W4,1,1,invalid']]:
            with self.subTest(last=bad[-1]), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'scores.csv'
                path.write_text('\n'.join(bad), encoding='utf-8')
                result = run_comparison(path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
