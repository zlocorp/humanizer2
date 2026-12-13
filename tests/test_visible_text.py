"""Exercise the word checkers with complete drafts and literal code."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / 'skills' / 'humanizer2' / 'scripts'


class VisibleTextTests(unittest.TestCase):
    def check_html(self, draft, limit, anchors='', status=0):
        self.check_draft('--html', draft, limit, anchors, status)

    def check_draft(self, mode, draft, limit, anchors='', status=0):
        source = draft.encode('utf-8') if isinstance(draft, str) else draft
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / 'check-text.py'), mode, str(limit), anchors],
            input=source, capture_output=True,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertEqual(result.stdout, source if status == 0 else b'')
        if status:
            self.assertTrue(result.stderr)
            if source:
                self.assertNotIn(source, result.stderr)

    def test_plain_counts_literal_tags_and_preserves_bytes(self):
        draft = "Don’t touch <b>red</b>.\r\n"
        self.check_draft('--plain', draft, 5, '<b>red</b>')
        self.check_draft('--plain', draft, 4, status=1)
        self.check_html(draft, 3)
        self.check_draft('--plain', b'\xff', 1, status=2)
        self.check_draft('--unknown', draft, 5, status=2)

    def test_check_the_actual_revision_after_restoring_a_condition(self):
        for mode, action in [('--plain', 'Звоните'), ('--html', '<b>Звоните</b>')]:
            with self.subTest(mode=mode):
                first = action + ' нам завтра.'
                revised = action + ' нам только завтра.'
                final = action + ' только завтра.'
                self.check_draft(mode, first, 3)
                self.check_draft(mode, first, 3, 'только|завтра', status=1)
                self.check_draft(mode, revised, 3, 'только|завтра', status=1)
                self.check_draft(mode, final, 3, 'только|завтра')

    def test_decodes_entities_and_returns_original_bytes(self):
        draft = ('<P data-id="27">Ёл<b>к</b>а&nbsp;у\r\n'
                 '<a href="/garden">вор&#1086;т</a>.</P>')
        self.check_html(draft, 3, 'ёлка у ворот')
        self.check_html(draft, 2, status=1)

    def test_english_compounds_and_inline_markup(self):
        draft = "<p>We&rsquo;ll re-<em>open</em> O&#39;Neil&rsquo;s &amp; Co.</p>\n"
        self.check_html(draft, 4, "WE’LL|re-open|O'Neil’s & Co.")
        self.check_html(draft, 3, status=1)

    def test_omitted_head_end_tag_and_soft_hyphen(self):
        draft = '<!doctype html><head><title>Trips</title><body><p>Путе&shy;шествие</p></body>'
        self.check_html(draft, 1, 'путешествие')

    def test_markup_and_nonvisible_text_cannot_supply_anchors(self):
        draft = ('<head><title>Metadata</title></head><style>body { color: blue }</style>'
                 '<script>render()</script><template>Draft</template><!-- Notes -->'
                 '<a href="/sale" title="Shop">Open</a>'
                 '<span hidden><span>Old</span> stock</span>')
        self.check_html(draft, 1, 'open')
        for anchor in ('metadata', 'blue', 'render', 'draft', 'notes', 'sale', 'shop', 'stock'):
            with self.subTest(anchor=anchor):
                self.check_html(draft, '-', anchor, status=1)

    def test_separates_adjacent_blocks_and_line_breaks(self):
        draft = ('<p>Раз</p><p>два<br>три</p><ul><li>four</li><li>five</li></ul>'
                 '<table><tr><td>six</td><td>seven</td></tr></table>')
        self.check_html(draft, 7, 'раз два три four five six seven')
        self.check_html(draft, 6, status=1)

    def test_combining_marks_inside_words(self):
        self.check_html('<p>Е&#x308;<b>ж</b> сло&#769;во</p>', 2, 'ёж')
        self.check_html('<i>е</i>&#x308;ж', 1, 'ЁЖ')
        self.check_html('Два сло&#769;ва', 1, status=1)

    def test_implicit_ends_of_hidden_blocks(self):
        for source in ('<p>one</p><p hidden>old<p>two</p>',
                       '<ul><li>one<li hidden>old<li>two</ul>',
                       '<p>one</p><p hidden>old<section>two</section>',
                       '<ul><li hidden>old</ul><p>one<br>two</p>',
                       '<ul><li hidden>old<ul><li>more</li></ul></li><li>one two</ul>'):
            with self.subTest(source=source):
                self.check_html(source, 2, 'one two')
                self.check_html(source, 1, status=1)

    def test_escaped_markup_is_visible_code(self):
        self.check_html('<code>&lt;b&gt;red&lt;/b&gt;</code>', 3, '<b>red</b>')

    def test_rejects_empty_and_invalid_input(self):
        self.check_html('<br><img alt="caption"><!-- note -->', 0, status=1)
        self.check_html(b'<p>\xff</p>', 2, status=2)
        self.check_html('<p>One</p>', '-1', status=2)

    @unittest.skipUnless(shutil.which('awk'), 'optional AWK checker unavailable')
    def test_plain_checker_still_reads_literal_tags_as_code(self):
        code = '<b>red</b>'
        result = subprocess.run(
            ['awk', '-f', str(SCRIPTS / 'check-text.awk'), '3', '<b>', code],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, code + '\n')
