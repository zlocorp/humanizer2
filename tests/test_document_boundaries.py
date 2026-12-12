"""Check the offline comparison against known document-boundary failures."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_document_boundaries.py'
CASES = json.loads((ROOT / 'tests' / 'document_boundaries.json').read_text(encoding='utf-8'))


class DocumentBoundaryTests(unittest.TestCase):
    def compare(self, answers):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'answers.json'
            path.write_text(json.dumps(answers), encoding='utf-8')
            return subprocess.run([sys.executable, str(SCRIPT), str(path)],
                                  capture_output=True, text=True)

    def test_export_and_exact_answers(self):
        prompts = json.loads(subprocess.check_output([sys.executable, str(SCRIPT)]))
        self.assertEqual(prompts, {key: case['request'] for key, case in CASES.items()})
        result = self.compare({key: case['expected'] for key, case in CASES.items()})
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_detects_extra_missing_and_changed_text(self):
        answers = {key: case['expected'] for key, case in CASES.items()}
        answers['first-section'] = answers['directory']
        policy = CASES['directory']['request'].split('\n\n')[1]
        answers['directory'] = policy + '\n\n' + answers['directory']
        answers['second-section'] = 'Южный зал' + answers['second-section'].split('Южный зал')[1]
        answers['internal-note'] = answers['internal-note'].split('\n\nСправка')[0]
        answers['excerpt'] += '\n'
        result = self.compare(answers)
        self.assertEqual(result.returncode, 1, result.stderr)
        for key in ('directory', 'second-section', 'first-section', 'internal-note', 'excerpt'):
            self.assertIn(f'+++ {key}/actual', result.stdout)

    def test_rejects_incomplete_run(self):
        result = self.compare({'excerpt': CASES['excerpt']['expected']})
        self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
