"""The panel face: what it says (used, reset times, dashes, OLD, who fits) and that it is a clock picture."""
import io
import time
import unittest

from PIL import Image

from token_tv import sample
from token_tv.display import STYLES, render_page
from token_tv.themes import panel_content

NOW = time.mktime((2026, 11, 30, 12, 0, 0, 0, 0, -1))  # Mon 30 Nov 2026, 12:00 local time


def at(month, day, hour, minute):
    return time.mktime((2026, month, day, hour, minute, 0, 0, 0, -1))


def window(label, used, resets_at=None):
    return {'label': label, 'used_percent': used, 'resets_at': resets_at}


def account(alias, provider, windows, status='ok'):
    return {'alias': alias, 'provider': provider, 'status': status, 'windows': windows}


def snapshot(*rows):
    return {'accounts': {f'k{i}': row for i, row in enumerate(rows)}}


CLAUDE = account('CLAUDE A', 'claude', [window('5H', 20, at(11, 30, 16, 20)), window('WEEK', 17, at(12, 4, 23, 0))])
CODEX = account('CODEX A', 'codex', [window('5H', 12, at(11, 30, 15, 0)), window('WEEK', 40, at(12, 3, 9, 0))])


class PanelContentTests(unittest.TestCase):
    def test_claude_in_full_with_used_shares_and_reset_times_like_claudes_own_panel(self):
        content = panel_content(snapshot(CLAUDE, CODEX), NOW)
        self.assertEqual(content['full'], {'label': 'CLAUDE A', 'note': None, 'lines': [
            ('Session (5hr)', 20, False, 'Resets 16:20'),
            ('Weekly (7 day)', 17, False, 'Resets Fri 4 Dec 23:00')]})
        self.assertEqual(content['rows'], [('CODEX A', [('5H', 12), ('WK', 40)], False, 'codex', None)])

    def test_a_reset_tomorrow_says_its_day(self):
        claude = account('CLAUDE A', 'claude', [window('5H', 90, at(12, 1, 0, 30)), window('WEEK', 3, None)])
        content = panel_content(snapshot(claude), NOW)
        self.assertEqual([line[3] for line in content['full']['lines']], ['Resets Tue 1 Dec 00:30', 'Resets --'])
        self.assertEqual(content['rows'], [])  # one account: no placeholder rows

    def test_unknown_is_a_dash_never_zero(self):
        signed_out = account('CLAUDE A', 'claude', [], status='auth_required')
        content = panel_content(snapshot(signed_out, dict(CODEX, windows=[], status='auth_required')), NOW)
        self.assertEqual(content['rows'], [('CODEX A', [], False, 'codex', 'LOGIN')])
        self.assertEqual(content['full'], {'label': 'CLAUDE A', 'note': 'LOGIN', 'lines': [
            ('Session (5hr)', None, False, 'Resets --'), ('Weekly (7 day)', None, False, 'Resets --')]})
        weekly_only = account('CLAUDE A', 'claude', [window('WEEK', 0, at(12, 4, 23, 0))])
        lines = panel_content(snapshot(weekly_only), NOW)['full']['lines']
        self.assertEqual([(line[0], line[1]) for line in lines], [('Weekly (7 day)', 0)])  # no 5-hour limit: no line

    def test_an_old_reading_is_marked_old(self):
        content = panel_content(snapshot(dict(CLAUDE, status='stale'), dict(CODEX, status='stale')), NOW)
        self.assertEqual([line[2] for line in content['full']['lines']], [True, True])
        self.assertEqual(content['rows'][0][2], True)

    def test_without_a_5_hour_limit_the_models_own_limit_takes_the_second_line(self):
        fable = window('Fable', 40, at(12, 4, 23, 0))
        claude = account('CLAUDE A', 'claude', [window('WEEK', 16, at(12, 4, 23, 0))])
        content = panel_content(snapshot(dict(claude, model_limit=fable), CODEX), NOW)
        self.assertEqual(content['full']['lines'], [('Weekly (7 day)', 16, False, 'Resets Fri 4 Dec 23:00'),
                                                    ('Fable limit', 40, False, 'Resets Fri 4 Dec 23:00')])
        self.assertEqual([row[0] for row in content['rows']], ['CODEX A'])
        old = panel_content(snapshot(dict(claude, model_limit=fable, status='stale')), NOW)['full']['lines']
        self.assertEqual([line[2] for line in old], [True, True])

    def test_with_a_5_hour_limit_the_panel_stays_session_and_weekly(self):
        with_limit = dict(CLAUDE, model_limit=window('Fable', 95, None))
        self.assertEqual(panel_content(snapshot(with_limit, CODEX), NOW), panel_content(snapshot(CLAUDE, CODEX), NOW))

    def test_used_is_clamped_to_the_gauge(self):
        claude = account('CLAUDE A', 'claude', [window('5H', 130, None), window('WEEK', -5, None)])
        self.assertEqual([line[1] for line in panel_content(snapshot(claude), NOW)['full']['lines']], [100, 0])

    def test_rows_like_the_other_faces_the_fullest_shown_in_service_order(self):
        rows = [account('GROK A', 'grok', [window('BUDGET', 61, None)]), CODEX,
                account('CLAUDE B', 'claude', [window('5H', 5, None), window('WEEK', 6, None)]), CLAUDE,
                account('COPILOT A', 'copilot', [window('MONTH', 50, None)]),
                account('ANTI A', 'antigravity', [window('WEEK', 50, None)])]
        content = panel_content(snapshot(*rows), NOW)
        self.assertEqual(content['full']['label'], 'CLAUDE B')  # setup order within a service
        self.assertEqual([row[0] for row in content['rows']], ['GROK A', 'COPILOT A', 'ANTI A'])
        self.assertEqual(content['rows'][0][1], [('BUD', 61)])

    def test_a_signed_out_account_does_not_push_a_working_one_off(self):
        rows = [CLAUDE, dict(CODEX, windows=[], status='auth_required'),
                account('CODEX B', 'codex', [window('WEEK', 1, None)]),
                account('GROK A', 'grok', [window('BUDGET', 61, None)]),
                account('COPILOT A', 'copilot', [window('MONTH', 50, None)])]
        content = panel_content(snapshot(*rows), NOW)
        self.assertEqual([row[0] for row in content['rows']], ['CODEX B', 'GROK A', 'COPILOT A'])

    def test_a_working_claude_gets_the_full_block_over_a_signed_out_one(self):
        signed_out = account('CLAUDE A', 'claude', [], status='auth_required')
        working = dict(CLAUDE, alias='CLAUDE B')
        content = panel_content(snapshot(signed_out, working, CODEX), NOW)
        self.assertEqual((content['full']['label'], content['full']['note']), ('CLAUDE B', None))
        self.assertEqual(content['rows'], [('CLAUDE A', [], False, 'claude', 'LOGIN'),
                                           ('CODEX A', [('5H', 12), ('WK', 40)], False, 'codex', None)])

    def test_without_claude_every_account_is_a_short_row(self):
        rows = [CODEX, account('GROK A', 'grok', [window('BUDGET', 61, None)]),
                account('COPILOT A', 'copilot', [window('MONTH', 50, None)]),
                account('ANTI A', 'antigravity', [window('WEEK', 50, None)]),
                account('CODEX B', 'codex', [window('WEEK', 1, None)])]
        content = panel_content(snapshot(*rows), NOW)
        self.assertIsNone(content['full'])
        self.assertEqual([row[0] for row in content['rows']], ['CODEX A', 'GROK A', 'COPILOT A', 'ANTI A'])

    def test_no_accounts_shows_placeholders(self):
        content = panel_content({'accounts': {}}, NOW)
        self.assertEqual((content['full']['label'], content['full']['note']), ('CLAUDE A', 'LOGIN'))
        self.assertEqual([row[0] for row in content['rows']], ['CODEX A', 'GROK A', 'COPILOT A'])
        self.assertTrue(all(row[1] == [] for row in content['rows']))


class PanelPictureTests(unittest.TestCase):
    def test_panel_is_a_listed_face_and_a_clock_sized_jpeg(self):
        self.assertIn('panel', STYLES)
        frame = render_page(sample.snapshot(), style='panel')
        image = Image.open(io.BytesIO(frame))
        self.assertEqual((image.format, image.size), ('JPEG', (240, 240)))
        self.assertLess(len(frame), 60000)

    def test_the_other_accounts_move_up_under_a_single_line(self):
        weekly_only = account('CLAUDE A', 'claude', [window('WEEK', 16, None)])
        image = Image.open(io.BytesIO(render_page(snapshot(weekly_only, CODEX), style='panel'))).convert('L')
        lit = lambda top, bottom: image.crop((12, top, 228, bottom)).getextrema()[1] > 120
        self.assertTrue(lit(96, 118))  # CODEX A, right under the one line
        self.assertFalse(lit(146, 240))  # where it stands under two lines

    def test_the_picture_changes_with_the_numbers(self):
        one = render_page(snapshot(CLAUDE, CODEX), style='panel')
        more = dict(CLAUDE, windows=[window('5H', 85, at(11, 30, 16, 20)), CLAUDE['windows'][1]])
        self.assertNotEqual(one, render_page(snapshot(more, CODEX), style='panel'))


if __name__ == '__main__':
    unittest.main()
