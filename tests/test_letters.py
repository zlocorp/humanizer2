"""Exercise the doubled-letter checker on synthetic Russian and English drafts."""

import json
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / 'skills' / 'humanizer2' / 'scripts' / 'check-letters.py'


def run_checker(text, *args):
    data = text if isinstance(text, bytes) else text.encode('utf-8')
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=data, capture_output=True)


class LetterTests(unittest.TestCase):
    def candidates(self, text):
        result = run_checker(text)
        self.assertEqual(result.returncode, 0, result.stderr)
        items = json.loads(result.stdout)
        self.assertIsInstance(items, list)
        for item in items:
            self.assertNotIn('replacement', item)
            for field in ('id', 'word', 'context'):
                self.assertIsInstance(item[field], str)
                self.assertTrue(item[field])
        self.assertEqual(len({item['id'] for item in items}), len(items))
        return items

    def apply(self, text, edits):
        result = run_checker(text, '--apply', json.dumps(edits))
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_review_one_word_once_without_suggesting_a_spelling(self):
        items = self.candidates('Лес. Касса. commmittee')
        self.assertEqual([item['word'] for item in items], ['Касса', 'commmittee'])
        self.assertIn('【Касса】', items[0]['context'])
        self.assertEqual(self.candidates('Ой, ааа! A bee.'), [])
        self.assertEqual(self.candidates('Foo_bar11 AA12 22:00'), [])

    def test_correct_only_one_run_in_a_word_with_several_doubles(self):
        for source, target in [('commmittee', 'committee'), ('грууппа', 'группа'),
                               ('оплатаа', 'оплата'), ('сснег', 'снег')]:
            with self.subTest(source=source):
                item, = self.candidates(source)
                self.assertEqual(self.apply(source, [[item['id'], target]]), target.encode())

    def test_apply_only_reviewed_choices_and_preserve_bytes(self):
        text = '  <b>Мооре</b>  «Касса»\r\n\tcooast! 🎈\r\n'
        ids = {item['word']: item['id'] for item in self.candidates(text)}
        self.assertEqual(self.apply(text, []), text.encode())
        self.assertEqual(self.apply(text, [[ids['cooast'], 'coast'], [ids['Мооре'], 'Море']]),
                         '  <b>Море</b>  «Касса»\r\n\tcoast! 🎈\r\n'.encode())

    def test_identical_words_can_be_selected_independently(self):
        text = 'Прривет! Прривет?'
        items = self.candidates(text)
        self.assertCountEqual([self.apply(text, [[item['id'], 'Привет']]) for item in items],
                              ['Привет! Прривет?'.encode(), 'Прривет! Привет?'.encode()])

    def test_protected_spans_cannot_be_selected_even_by_position(self):
        text = ('«Мооре» „Мооре“ “cooast” "cooast" \'cooast\'\r\n'
                '`cooast` ```txt\nМооре\n``` <pre>Мооре</pre> <CODE>cooast</CODE>\n'
                'https://example.org/cooast [link](/cooast) <a href="/Мооре">Мооре</a>')
        item, = self.candidates(text)
        edit = [item['id'], 'Море']
        self.assertEqual(self.apply(text, [edit]), text.replace('>Мооре</a>', '>Море</a>').encode())
        forged = [item['id'].split('-')[0] + '-1', 'Море']
        result = run_checker(text, '--apply', json.dumps([edit, forged]))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b'')

    def test_apostrophes_inside_quotes_do_not_end_protection(self):
        for quote in ("'Don't touch cooast.'", '‘Don’t touch cooast.’'):
            with self.subTest(quote=quote):
                text = quote + ' We saw the cooast.'
                item, = self.candidates(text)
                self.assertEqual(self.apply(text, [[item['id'], 'coast']]),
                                 (quote + ' We saw the coast.').encode())

    def test_invalid_selections_fail_without_partial_output(self):
        text = 'РРоза. Swimmmer.'
        first, second = [item['id'] for item in self.candidates(text)]
        ok = [second, 'Swimmer']
        for selection in (None, {}, [None], [first], [ok, ['unknown', 'Роза']],
                          [ok, ok], [ok, [first, 'роза']], [ok, [first, 'Роза.']],
                          [[first, 'РРоа']], [[first, 'РРоза']], [[second, 'Swimer']],
                          [[first, 1]], [[first, '']], [[second, 'Swimmmer']]):
            with self.subTest(selection=selection):
                result = run_checker(text, '--apply', json.dumps(selection))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b'')
        for draft, arg in ((text, '['), (text + ' More.', json.dumps([ok]))):
            result = run_checker(draft, '--apply', arg)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b'')

    def test_invalid_utf8_fails_in_both_modes(self):
        for args in ((), ('--apply', '[]')):
            with self.subTest(args=args):
                result = run_checker(b'roof\xff', *args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b'')


if __name__ == '__main__':
    unittest.main()
