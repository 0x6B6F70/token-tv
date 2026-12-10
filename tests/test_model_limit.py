"""Claude's weekly limit for one model (Fable): read beside the account's windows, kept while old, and only the panel's."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from token_tv import sources
from token_tv.display import STYLES, render_page
from token_tv.sample import D, snapshot
from token_tv.state import UsageStore
from token_tv.usage import model_limit, normalize_claude

PROFILE = {'account': {'email': 'user@example.com'}}
CLAUDE = {'key': 'claude_a', 'alias': 'CLAUDE A', 'provider': 'claude', 'email': 'user@example.com', 'source_home': '/unused'}
RESET = 2_000_000_000
FABLE = {'label': 'Fable', 'used_percent': 40.0, 'resets_at': RESET, 'duration_minutes': 10080}


def scoped(name, percent, **other):
    return {'kind': 'weekly_scoped', 'group': 'weekly', 'percent': percent, 'resets_at': '2033-05-18T03:33:20+00:00',
            'scope': {'model': {'id': None, 'display_name': name}, 'surface': None}, **other}


def reply(*limits):
    """A usage reply of an account with no 5-hour limit, in the shape Claude sends it."""
    return {'five_hour': None, 'seven_day': {'utilization': 16, 'resets_at': None},
            'limits': [{'kind': 'weekly_all', 'group': 'weekly', 'percent': 16, 'resets_at': None, 'scope': None}, *limits]}


class ModelLimitTests(unittest.TestCase):
    def test_the_models_weekly_limit_is_read_with_its_name(self):
        self.assertEqual(model_limit(reply(scoped('Fable', 40))), FABLE)

    def test_of_several_the_fullest(self):
        self.assertEqual(model_limit(reply(scoped('Fable', 40), scoped('Story', 70)))['label'], 'Story')

    def test_a_reply_without_one_has_none(self):
        self.assertIsNone(model_limit(reply()))
        self.assertIsNone(model_limit({'seven_day': {'utilization': 16}}))

    def test_an_odd_shape_is_left_out_and_costs_nothing_else(self):
        for limits in ('x', {'a': 1}, [None, 'x'], [scoped(None, 40)], [scoped(' ', 40)], [scoped('Fable', None)],
                       [scoped('Fable', True)], [scoped('Fable', 40, scope=None)], [scoped('Fable', 40, scope={'model': 'x'})]):
            data = dict(reply(), limits=limits)
            with self.subTest(limits=limits):
                self.assertIsNone(model_limit(data))
                self.assertEqual([w['label'] for w in normalize_claude(data)], ['WEEK'])


class StoreTests(unittest.TestCase):
    def read(self, store, **claude):
        with patch.object(sources, 'claude_payload', **claude):
            store.refresh()
        return store.snapshot()['accounts']['claude_a']

    def test_it_is_kept_beside_the_windows_and_stays_while_the_reading_is_old(self):
        store = UsageStore([dict(CLAUDE)])
        row = self.read(store, return_value=(PROFILE, reply(scoped('Fable', 40))))
        self.assertEqual((row['status'], [w['label'] for w in row['windows']], row['model_limit']), ('ok', ['WEEK'], FABLE))
        row = self.read(store, side_effect=OSError('offline'))
        self.assertEqual((row['status'], row['model_limit']), ('stale', FABLE))

    def test_a_new_reading_without_it_drops_it(self):
        store = UsageStore([dict(CLAUDE)])
        self.read(store, return_value=(PROFILE, reply(scoped('Fable', 40))))
        self.assertNotIn('model_limit', self.read(store, return_value=(PROFILE, reply())))


class ImportedTests(unittest.TestCase):
    def read(self, limit):
        row = {'alias': 'CLAUDE A', 'provider': 'claude', 'status': 'ok', 'fetched_at': time.time(),
               'windows': [{'label': 'WEEK', 'used_percent': 16}], 'model_limit': limit}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'snapshot.json'
            path.write_text(json.dumps({'accounts': {'claude_a': row}}), encoding='utf-8')
            return sources.fetch_account({'key': 'claude_a', 'alias': 'CLAUDE A', 'provider': 'claude',
                                          'snapshot_file': str(path)})

    def test_it_comes_across_from_another_computers_snapshot(self):
        self.assertEqual(self.read(FABLE)['model_limit'], FABLE)

    def test_an_odd_one_is_left_out(self):
        for limit in (None, 'x', dict(FABLE, label=7), dict(FABLE, used_percent=None)):
            with self.subTest(limit=limit):
                row = self.read(limit)
                self.assertNotIn('model_limit', row)
                self.assertEqual([w['label'] for w in row['windows']], ['WEEK'])


class OtherFacesTests(unittest.TestCase):
    def test_only_the_panel_changes(self):
        now = time.time()
        plain = snapshot(now, [('claude_a', 'CLAUDE A', 'claude', [('WEEK', 16, 2 * D)])])
        with_limit = snapshot(now, [('claude_a', 'CLAUDE A', 'claude', [('WEEK', 16, 2 * D)])])
        with_limit['accounts']['claude_a']['model_limit'] = dict(FABLE, used_percent=95.0)  # fuller than the week
        with patch('time.time', return_value=now):
            changed = [style for style in STYLES if render_page(plain, style=style) != render_page(with_limit, style=style)]
        self.assertEqual(changed, ['panel'])


if __name__ == '__main__':
    unittest.main()
