"""Exercise the bundled literal quotation checker with synthetic text."""

import json
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / 'skills' / 'humanizer2' / 'scripts' / 'check-quotes.py'


def check(payload):
    if not isinstance(payload, bytes):
        payload = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    return subprocess.run([sys.executable, str(SCRIPT)], input=payload, capture_output=True)


class QuoteTests(unittest.TestCase):
    def test_exact_fragments_may_overlap_and_repeat(self):
        result = check({'source': 'Лёд, лёд!\r\n<b>⛸</b> лёд.',
                        'quotes': ['лёд', 'Лёд, лёд', 'лёд', '!\r\n<b>⛸</b>']})
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'', b''))

    def test_no_quotations(self):
        result = check({'source': '', 'quotes': []})
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'', b''))

    def test_only_one_based_missing_indices_are_reported(self):
        result = check({'source': 'Бирка 823. Рядом стоял ящик.',
                        'quotes': ['Бирка 827', 'Рядом', 'Бирка ящик', 'Бирка 827']})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(result.stderr, b'Quotes missing from source: 1, 3, 4.\n')

    def test_no_case_whitespace_unicode_or_markup_normalization(self):
        result = check({'source': 'Сосна  №3\r\nCafé <i>sea</i> salt',
                        'quotes': ['сосна', 'Сосна №3', '№3\nCafé', 'Cafe\u0301',
                                   'Сoсна', 'sea salt', 'Сосна  №3']})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, b'Quotes missing from source: 1, 2, 3, 4, 5, 6.\n')

    def test_invalid_input_does_not_disclose_content(self):
        for data in (b'\xff', b'{"source":', [], {'source': 'private'},
                     b'{"source":"private","quotes":["private"],"quotes":[]}',
                     {'source': None, 'quotes': []}, {'source': 'private', 'quotes': 'private'},
                     {'source': 'private', 'quotes': ['']}, {'source': 'private', 'quotes': [0]},
                     {'source': 'private', 'quotes': [], 'extra': 1}):
            with self.subTest(data=data):
                result = check(data)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b'')
                self.assertTrue(result.stderr)
                self.assertNotIn(b'private', result.stderr)
                self.assertNotIn(b'Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
