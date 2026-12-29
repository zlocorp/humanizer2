"""Exercise local edit checks and optional proofreading without any model or network access."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'humanizer2'
CHECK = SKILL / 'scripts' / 'check-review.py'


def invoke(data, *args):
    return subprocess.run([sys.executable, str(CHECK), *args], input=data, capture_output=True)


def check(source, draft=None, review=None, restore=False):
    data = dict(source=source, draft=source if draft is None else draft)
    if review is not None:
        data['review'] = review
    result = invoke(json.dumps(data).encode(), *(['--restore-link'] if restore else []))
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def fixes(*pairs):
    return {'fix': [[old, new, 'defect'] for old, new in pairs]}


class IndependentReviewTests(unittest.TestCase):
    def test_alignment_preserves_both_documents_and_task(self):
        examples = [
            ('', ''), ('', 'Intro'), ('Intro', ''), ('A\nA\n', 'A\nA\n'),
            ('Зал\r\nСвет\r\nОкно', 'Зал\r\nНовый свет\r\nОкно'),
            ('One\nTwo\nThree\n', 'Three\nOne\n'),
            ('{"draft":"a"}\n\nB', '{"draft":"a"}\n\nC\nD\n'),
        ]
        for source, draft in examples:
            with self.subTest(source=source):
                data = dict(task='Keep my voice.\nСохрани шутки.', source=source, draft=draft)
                result = invoke(json.dumps(data).encode(), '--align')
                self.assertEqual(result.returncode, 0, result.stderr)
                obj = json.loads(result.stdout)
                self.assertEqual(set(obj), {'task', 'segments'})
                self.assertEqual(obj['task'], data['task'])
                for key in ('source', 'draft'):
                    text = ''.join(s if isinstance(s, str) else s[key] for s in obj['segments'])
                    self.assertEqual(text, data[key])

    def test_changed_passages_are_paired_without_hints(self):
        data = dict(task='Edit', source='A\nold\nC', draft='A\nnew\nC')
        result = invoke(json.dumps(data).encode(), '--align')
        self.assertEqual(json.loads(result.stdout)['segments'],
                         ['A\n', {'source': 'old\n', 'draft': 'new\n'}, 'C'])

    def test_alignment_rejects_mixed_operations_and_incomplete_data(self):
        for obj, extra in [({'source': '', 'draft': ''}, []),
                           ({'source': '', 'draft': '', 'task': []}, []),
                           ({'source': '', 'draft': '', 'task': '', 'review': {}}, []),
                           ({'source': '', 'draft': '', 'task': ''}, ['--restore-link'])]:
            result = invoke(json.dumps(obj).encode(), '--align', *extra)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b'')

    def test_local_comparison_is_shared_but_reviewer_is_opt_in(self):
        skill = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        start = skill.index('### Optional independent review')
        end = skill.index('\n## ', start)
        light = skill[skill.index('### Light edit only'):skill.index('### Completing the requested operation')]
        reviewer = 'references/independent-review.md'
        script = 'scripts/check-review.py'
        for path in (reviewer, script):
            self.assertTrue((SKILL / path).is_file())
            self.assertIn('(' + path + ')', skill[start:end])
        self.assertNotIn(reviewer, skill[:start] + skill[end:])
        self.assertIn(script + ' --light-edit', light)
        self.assertNotIn('--align', light)
        self.assertNotIn('--restore-link', light)

    def test_light_edit_reports_differences_without_rewriting(self):
        source = '«Нет» [зал](#hall) 8 часов `id` А+Б А+Б'
        draft = '«Да» [залы](#room) 8 минут `ID` А+Б'
        data = dict(source=source, draft=draft, protected=['А+Б'])
        result = invoke(json.dumps(data).encode(), '--light-edit')
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(set(output), {'differences'})
        fields = {d['field']: d for d in output['differences']}
        self.assertEqual(set(fields), {'quotes', 'links', 'labels', 'units', 'code', 'protected'})
        self.assertEqual(fields['protected']['source'], ['А+Б'])
        self.assertEqual(fields['protected']['draft'], [])

    def test_light_edit_tracks_order_overlap_and_permits_surrounding_edits(self):
        for text, changed in [('Now, aaa B', False), ('Now aa B', True), ('Now B aaa', True)]:
            data = dict(source='Now aaa B', draft=text, protected=['aa', 'B', 'aa'])
            result = invoke(json.dumps(data).encode(), '--light-edit')
            self.assertEqual(bool(json.loads(result.stdout)['differences']), changed)

    def test_wording_signals_are_local_to_light_edit(self):
        for source, draft in [
            ('Не отправлять', 'Отправлять'), ('Платить можно', 'Платить нужно'),
            ('Только утром', 'Утром'), ('Реже', 'Чаще'), ('Из-за отмены', 'После отмены'),
            ('They might leave', 'They leave'), ("Don't go", 'Go'),
            ('It froze because it rained', 'It froze after it rained'),
        ]:
            with self.subTest(source=source):
                data = json.dumps(dict(source=source, draft=draft)).encode()
                result = json.loads(invoke(data, '--light-edit').stdout)
                self.assertIn('qualifier', [d['field'] for d in result['differences']])
                self.assertEqual(check(source, draft)['differences'], [])

    def test_wording_signals_skip_formatting_and_protected_content(self):
        source = 'May I? «Нельзя» `must` [ok](#never)'
        draft = 'may I! «Можно» `might` [ok](#always)'
        data = json.dumps(dict(source=source, draft=draft)).encode()
        result = json.loads(invoke(data, '--light-edit').stdout)
        self.assertEqual({d['field'] for d in result['differences']}, {'quotes', 'code', 'links'})

    def test_omissions_include_short_sentences_and_long_fragments(self):
        for deleted, flagged in [('Ждите. ', True), ('Снег идёт. ', True),
                                 ('вход со стороны старого парка ', True), ('просто ', False)]:
            data = dict(source='Старт. ' + deleted + 'Финиш.', draft='Старт. Финиш.')
            result = json.loads(invoke(json.dumps(data).encode(), '--light-edit').stdout)
            found = [d for d in result['differences'] if d['field'] == 'omission']
            self.assertEqual(bool(found), flagged)
            if flagged:
                self.assertEqual(found[0]['source_index'], 2)

    def test_light_edit_rejects_bad_locks_and_mixed_modes(self):
        for extra in [{'protected': x} for x in ('a', [1], [''], ['b'])] + [{'review': {}}, {'task': 'x'}]:
            raw = json.dumps(dict(source='a', draft='a', **extra)).encode()
            result = invoke(raw, '--light-edit')
            self.assertEqual((result.returncode, result.stdout), (2, b''))
        for flag in ['--align', '--restore-link']:
            self.assertEqual(invoke(b'{}', '--light-edit', flag).returncode, 2)

    def test_only_local_repairs(self):
        text = 'We we leave.\r\nВ окне в окне гавань. **Свет **в оокне.\n'
        result = check(text, review=fixes(
            ('В окне в окне', 'В окне'), ('оокне', 'окне'), ('We we', 'We'),
            ('**Свет **в', '**Свет** в'), ('leave.', 'stay.')))
        self.assertEqual(result['text'], 'We leave.\r\nВ окне гавань. **Свет** в окне.\n')
        self.assertEqual(result['accepted'], [1, 2, 3, 4])
        self.assertEqual(result['blocked'], [{'index': 5, 'reason': ['wording']}])

    def test_no_guessing_or_overlapping_edits(self):
        result = check('A red red kite. A red boat.', review=fixes(
            ('red', 'Red'), ('blue', 'Blue'), ('red red', 'red'),
            ('red kite.', 'red kite!'), ('boat.', 'boat.')))
        self.assertEqual(result['text'], 'A red kite. A red boat.')
        self.assertEqual([x['index'] for x in result['blocked']], [1, 2, 4, 5])

    def test_annotations_do_not_edit_even_when_anchored(self):
        source = 'I may walk. I sing and I sing again.'
        draft = source.replace('may', 'must')
        report = fixes(('I sing and I sing', 'I sing and'), ('must', 'may'))
        report.update(ask=[['I may', 'I must', 'obligation'], ['I can', 'I must', 'absent']],
                      repeats=[['I sing', 'ambiguous'], ['I sing and I sing', 'echo']])
        result = check(source, draft, report)
        self.assertEqual(result['text'], draft)
        self.assertEqual(result['unverified'], [dict(group='ask', index=2), dict(group='repeats', index=1)])

    def test_protected_spans(self):
        for text in ('«Helo»', '“Helo”', '"Helo"', '`Helo`', '``Helo``', '<code>Helo</code>',
                     '~~~\nHelo\n~~~', '```txt\nHelo\n```', '<pre>Helo</pre>', '<i title="Helo">',
                     '[Helo](#start)', '[x](#start "Helo")', '[x][Helo]', '[Helo]: /path', 'https://example.org/Helo',
                     '[x](https://example.org/Helo)', '<img src="/Helo">'):
            with self.subTest(text=text):
                r = check(text, review=fixes(('Helo', 'Hello')))
                self.assertEqual(r['text'], text)
                self.assertEqual(len(r['blocked']), 1)

    def test_number_unit_and_period_differences(self):
        for a, b, field in [('70+', '70', 'numbers'), ('+4%', '4%', 'numbers'),
                            ('1,2', '1,3', 'numbers'), ('500 ₽', '500 €', 'units'),
                            ('8 часов', '8 часов в неделю', 'units'), ('5kg', '5mg', 'units'),
                            ('3 hours', '3 hours per day', 'units'), ('9 млн', '9 млн человек', 'units')]:
            with self.subTest(source=a):
                self.assertIn(field, [d['field'] for d in check(a, b)['differences']])
                self.assertEqual(check(a, review=fixes((a, b)))['text'], a)

    def test_link_repair_needs_opt_in_and_stable_context(self):
        source = '[A](#a)\n[B](https://example.org/ferry?q=1&v=2)\n[C](/c)'
        draft = source.replace('ferry', 'ferr')
        r = check(source, draft)
        self.assertEqual(r['text'], draft)
        self.assertEqual([d['field'] for d in r['differences']], ['links'])
        r = check(source, draft, restore=True)
        self.assertEqual(r['text'], source)
        self.assertEqual(r['restored']['index'], 2)
        self.assertFalse(r['differences'])
        for other in (draft.replace('[B]', '[D]'), draft.replace('[B]', 'See [B]'),
                      draft.replace('#a', '#d'), draft + ' [E](#e)', '\n' + draft,
                      draft.replace('https:', 'ftp:'), draft.split('\n')[1]):
            self.assertEqual(check(source, other, restore=True)['text'], other)
        for wrap in ('«{}»', '```\n{}\n```'):
            self.assertIsNone(check(wrap.format(source), wrap.format(draft), restore=True)['restored'])

    def test_document_comparison_without_reviewer(self):
        a = '«Порт» [дом](#home) <a href="/a">ok</a> `a`\n'
        b = '«Форт» [сад](#home) <a href="/b">ok</a> `b`'
        fields = {d['field'] for d in check(a, b)['differences']}
        self.assertTrue({'links', 'labels', 'quotes', 'code', 'structure', 'tags'} <= fields)

    def test_malformed_or_ambiguous_json_returns_no_document(self):
        for data in (b'\xff', b'{}', b'{"source":"","draft":"","draft":"abc"}',
                     b'{"source":"x","draft":"x","review":{"fix":[["x","y"]]}}',
                     b'{"source":"x","draft":"x","review":{"unknown":[]}}'):
            result = invoke(data)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b'')


if __name__ == '__main__':
    unittest.main()
