"""Check the offline comparison for document boundaries and narrow edits."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_document_boundaries.py'
CASES = json.loads((ROOT / 'tests' / 'document_boundaries.json').read_text(encoding='utf-8'))
EDITS_PATH = ROOT / 'tests' / 'exact_edits.json'
EDITS = json.loads(EDITS_PATH.read_text(encoding='utf-8'))


def run_checker(*arguments):
    return subprocess.run([sys.executable, str(SCRIPT), *arguments],
                          capture_output=True, text=True)


class DocumentBoundaryTests(unittest.TestCase):
    def compare(self, answers, *options):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'answers.json'
            path.write_text(json.dumps(answers), encoding='utf-8')
            return run_checker(*options, path)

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

    def test_narrow_edits_change_only_the_requested_spans(self):
        result = run_checker('--cases', EDITS_PATH, '--prompts')
        self.assertEqual(result.returncode, 0, result.stderr)
        prompts = json.loads(result.stdout)
        self.assertEqual(prompts, {key: case['request'] for key, case in EDITS.items()})
        answers = {key: prompt.split('\n\n', 1)[1] for key, prompt in prompts.items()}
        answers['first-line-ru'] = answers['first-line-ru'].replace('зал 3', 'зал 4', 1)
        answers['condition-en'] = answers['condition-en'].replace('locker 7', 'locker 8')
        answers['html-ru'] = answers['html-ru'].replace('>Летнии', '>Летний')
        answers['code-link-en'] = answers['code-link-en'].replace('recieve', 'receive', 1)
        answers['quote-ru'] = answers['quote-ru'].replace('писме', 'письме', 1)
        answers['plain-lines-ru'] = answers['plain-lines-ru'].replace(' [сверено]', '')
        answers['hard-break-en'] = answers['hard-break-en'].replace('north', 'west')
        result = self.compare(answers, '--cases', EDITS_PATH)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(result.stdout, '8/8 exact matches\n')

    def test_extra_edits_are_reported_without_disclosing_text(self):
        answers = {key: case['expected'] for key, case in EDITS.items()}
        answers['first-line-ru'] = answers['first-line-ru'].replace('можно можно', 'можно')
        answers['condition-en'] = answers['condition-en'].replace(' if ', ' only if ')
        answers['html-ru'] = answers['html-ru'].replace('&amp;', '&')
        answers['code-link-en'] = answers['code-link-en'].replace('recieve', 'receive')
        answers['quote-ru'] = answers['quote-ru'].replace('писме', 'письме')
        answers['plain-lines-ru'] = answers['plain-lines-ru'].replace('.\n', '. \n', 1)
        answers['hard-break-en'] = answers['hard-break-en'].replace('  \n', '\n')
        answers['unchanged-en'] += '\n'
        result = self.compare(answers, '--cases', EDITS_PATH)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, '')
        for key in answers:
            self.assertIn(f'{key}: first difference at character ', result.stdout)
        self.assertIn('0/8 exact matches', result.stdout)
        self.assertNotIn('Летний', result.stdout)
        self.assertNotIn('locker', result.stdout)

    def test_proofreading_preserves_intentional_wording_and_exact_evidence(self):
        path = ROOT / 'tests' / 'proofreading.json'
        cases = json.loads(path.read_text(encoding='utf-8'))
        prompts = json.loads(run_checker('--cases', path, '--prompts').stdout)
        self.assertEqual(prompts, {key: case['request'] for key, case in cases.items()})
        answers = {key: case['expected'] for key, case in cases.items()}
        result = self.compare(answers, '--cases', path)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

        broken = {
            'list-opening-ru': ('кассу', 'касу'),
            'voice-and-space-ru': ('Ну-ну', 'Ну'),
            'paragraph-en': ('Commuters', 'Commutters'),
            'verbatim-ru': ('o', 'о'),  # Latin o vs Cyrillic о.
            'verbatim-en': ('the  the', 'the the'),
            'pairs-ru': ('»\n', '»  \n'),
            'pairs-en': ('»\n', '»  \n'),
            'final-html-ru': ('<b>Вход</b>', 'Вход'),
        }
        for key, (old, new) in broken.items():
            answers[key] = answers[key].replace(old, new)
        result = self.compare(answers, '--cases', path)
        self.assertEqual(result.returncode, 1, result.stderr)
        for key in broken:
            self.assertIn(f'{key}: first difference at character ', result.stdout)

    def test_custom_set_requires_explicit_output_of_prompts_and_diffs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'cases.json'
            cases = {'one': {'request': 'Draft', 'expected': 'Ёж\r\nСпит.'}}
            path.write_text(json.dumps(cases), encoding='utf-8')
            result = run_checker('--cases', path)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Draft', result.stderr + result.stdout)
            answers = {'one': 'Ёж\nСпит.'}
            result = self.compare(answers, '--cases', path)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stdout, 'one: first difference at character 3\n0/1 exact matches\n')
            result = self.compare(answers, '--cases', path, '--show-diff')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('+++ one/actual', result.stdout)
            self.assertIn('Ёж', result.stdout)

    def test_rejects_invalid_custom_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'input.json'
            for invalid in ('{', '{}', '[]', '{"one": {"request": "Draft"}}'):
                with self.subTest(invalid=invalid):
                    path.write_text(invalid, encoding='utf-8')
                    result = run_checker('--cases', path, '--prompts')
                    self.assertEqual(result.returncode, 2)
                    self.assertNotIn('Draft', result.stderr + result.stdout)
            cases_path = Path(folder) / 'cases.json'
            cases_path.write_text('{"x":{"request":"Draft","expected":"B"}}', encoding='utf-8')
            path.write_text('{"x":"A","x":"B"}', encoding='utf-8')
            result = run_checker('--cases', cases_path, path)
            self.assertEqual(result.returncode, 2)


class NarrowEditToolTests(unittest.TestCase):
    def check(self, source, edits, draft, status):
        data = json.dumps(dict(source=source, edits=edits, draft=draft), ensure_ascii=False)
        result = subprocess.run(
            [sys.executable, str(ROOT / 'skills/humanizer2/scripts/check-edit.py')],
            input=data.encode(), capture_output=True)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertEqual(result.stdout, draft.encode() if not status else b'')
        if status:
            self.assertTrue(result.stderr)
            self.assertNotIn(source.encode(), result.stderr)

    def test_original_coordinates_preserve_markup_and_whitespace(self):
        source = '<b>Юг</b>  \r\nЮг: 15\n'
        edits = [['15', '16'], ['<b>Юг', '<b>15']]
        self.check(source, edits, '<b>15</b>  \r\nЮг: 16\n', 0)
        self.check(source, edits, '<b>16</b>  \r\nЮг: 16\n', 1)
        self.check(source, [], source, 0)
        self.check(source, [], source.rstrip(), 1)
        self.check(source, [], source.replace('\r', ''), 1)

    def test_ambiguous_missing_or_overlapping_changes_are_not_applied(self):
        for edits in ([['aa', 'A']], [['ab', 'A'], ['bc', 'B']], [['X', 'Y']],
                      [['', 'Y']], [['abc']], [['bc', 5]], 'invalid'):
            with self.subTest(edits=edits):
                self.check('aaabc', edits, 'aaabc', 2)

    def test_deletion_and_insertion_need_unique_context(self):
        self.check('Book [old]', [[' [old]', '']], 'Book', 0)
        self.check('Hi Sam!', [['Hi ', 'Hi, ']], 'Hi, Sam!', 0)
        self.check('Hi Sam!', [['Hi ', 'Hi, ']], 'Hi, Sam!\nNote', 1)


if __name__ == '__main__':
    unittest.main()
