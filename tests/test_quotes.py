"""Exercise the bundled literal quotation checker with synthetic text."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / 'skills' / 'humanizer2' / 'scripts' / 'check-quotes.py'


def check(payload, *args):
    if not isinstance(payload, bytes):
        payload = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=payload, capture_output=True)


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

    def test_source_file_preserves_exact_line_endings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'Лист 8.txt'
            original = 'Гул.\r\nСлёт птиц.'.encode()
            path.write_bytes(original)
            result = check({'quotes': ['Гул.\r\nСлёт']}, '--source', path)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'', b''))
            result = check({'quotes': ['Гул.\nСлёт']}, '--source', path)
            self.assertEqual((result.returncode, result.stdout), (1, b''))
            self.assertEqual(path.read_bytes(), original)

    def test_pairs_render_in_requested_order_with_duplicates(self):
        pairs = [['ssee', 'see'], ['Плаан  №8', 'План №8'], ['ssee', 'see']]
        source = 'Плаан  №8\r\nWe ssee it.'
        expected = '«ssee» → «see»\n«Плаан  №8» → «План №8»\n«ssee» → «see»\n'.encode()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'note.txt'
            path.write_bytes(source.encode())
            for result in (check({'source': source, 'pairs': pairs}, '--pairs'),
                           check({'pairs': pairs}, '--pairs', '--source', path)):
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, expected, b''))
            self.assertEqual(path.read_bytes(), source.encode())

    def test_mismatched_pairs_do_not_print_even_valid_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'note.txt'
            path.write_bytes('Коот  идёт.'.encode())
            pairs = [['Коот', 'Кот'], ['Коот идёт', 'Кот идёт'], ['идет', 'идёт']]
            result = check({'pairs': pairs}, '--source', path, '--pairs')
            self.assertEqual((result.returncode, result.stdout), (1, b''))
            self.assertEqual(result.stderr, b'Quotes missing from source: 2, 3.\n')

    def assert_invalid(self, data, *args):
        result = check(data, *args)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b'')
        self.assertTrue(result.stderr)
        self.assertNotIn(b'private', result.stderr)
        self.assertNotIn(b'Traceback', result.stderr)

    def test_conflicting_or_unreadable_source_never_uses_inline_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'private-note.txt'
            self.assert_invalid({'quotes': ['private']}, '--source', path)
            path.write_bytes(b'private\xff')
            self.assert_invalid({'pairs': [['private', 'word']]}, '--source', path, '--pairs')
            path.write_bytes(b'original')
            self.assert_invalid({'source': 'private', 'quotes': ['private']}, '--source', path)
            self.assert_invalid({'source': 'private', 'pairs': [['private', 'word']]},
                                '--source', path, '--pairs')

    def test_invalid_pairs_fail_without_partial_output(self):
        for pairs in (None, [], 'ab', ['ab'], [['a']], [['a', 'b', 'c']], [['', 'b']],
                      [['a', '']], [[None, 'b']], [['a', 1]], [['a', 'b'], ['a', 'b\nc']],
                      [['a\r', 'b']], [['a\n', 'b']], [['a', 'b\r']]):
            with self.subTest(pairs=pairs):
                self.assert_invalid({'source': 'private a\r a\n', 'pairs': pairs}, '--pairs')
        self.assert_invalid({'source': 'private', 'quotes': ['private']}, '--pairs')
        self.assert_invalid({'source': 'private', 'pairs': [['private', 'word']]})
        self.assert_invalid({'pairs': [['private', 'word']]}, '--pairs')

    def test_invalid_input_does_not_disclose_content(self):
        for data in (b'\xff', b'{"source":', [], {'source': 'private'},
                     b'{"source":"private","quotes":["private"],"quotes":[]}',
                     {'source': None, 'quotes': []}, {'source': 'private', 'quotes': 'private'},
                     {'source': 'private', 'quotes': ['']}, {'source': 'private', 'quotes': [0]},
                     {'source': 'private', 'quotes': [], 'extra': 1}):
            with self.subTest(data=data):
                self.assert_invalid(data)


if __name__ == '__main__':
    unittest.main()
