"""
Tests for example_analysis.py — ExampleAnalysis.

BUG IDENTIFIED:
    ExampleAnalysis.run() crashes with KeyError when the issues list is empty.
    pd.DataFrame.from_records([]) produces a DataFrame with no columns, so
    df['creator'] raises KeyError. The test `test_run_empty_issues_crashes`
    demonstrates this bug.
"""
import matplotlib
matplotlib.use('Agg')

import unittest
from unittest.mock import patch, MagicMock

import config
import data_loader
from model import Issue, Event
from example_analysis import ExampleAnalysis


# ------------------------------------------------------------------ #
# Helpers                                                              #
# ------------------------------------------------------------------ #

def make_issue(creator='alice', state='open', number=1, labels=None, events=None):
    jobj = {
        'url': f'https://github.com/issues/{number}',
        'creator': creator,
        'labels': labels or [],
        'state': state,
        'assignees': [],
        'title': f'Issue {number}',
        'text': 'body',
        'number': str(number),
        'created_date': '2022-05-01T00:00:00Z',
        'updated_date': '2022-06-01T00:00:00Z',
        'timeline_url': '',
        'events': events or []
    }
    return Issue(jobj)


def make_event(author='alice', event_type='commented'):
    return {
        'event_type': event_type,
        'author': author,
        'event_date': '2022-05-10T00:00:00Z',
        'label': None,
        'comment': 'A comment.'
    }


# ------------------------------------------------------------------ #
# Tests                                                                #
# ------------------------------------------------------------------ #

class TestExampleAnalysisInit(unittest.TestCase):

    def setUp(self):
        config._config = {'user': None}

    def tearDown(self):
        config._config = None

    def test_user_none_when_not_configured(self):
        with patch('config.get_parameter', return_value=None):
            analysis = ExampleAnalysis()
        self.assertIsNone(analysis.USER)

    def test_user_set_when_configured(self):
        with patch('config.get_parameter', return_value='alice'):
            analysis = ExampleAnalysis()
        self.assertEqual(analysis.USER, 'alice')


class TestExampleAnalysisRun(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'poetry.json', 'user': None}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    def _run(self, issues, user=None):
        with patch('config.get_parameter', return_value=user):
            analysis = ExampleAnalysis()
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis.run()

    def test_run_no_user_prints_total_events(self):
        issues = [
            make_issue(creator='alice', number=1,
                       events=[make_event('alice'), make_event('bob')]),
            make_issue(creator='bob', number=2,
                       events=[make_event('carol')]),
        ]
        captured = []
        with patch('config.get_parameter', return_value=None):
            analysis = ExampleAnalysis()
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis.run()
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('Found 3 events', output)

    def test_run_with_user_filters_events(self):
        issues = [
            make_issue(creator='alice', number=1,
                       events=[make_event('alice'), make_event('bob')]),
        ]
        captured = []
        with patch('config.get_parameter', return_value='alice'):
            analysis = ExampleAnalysis()
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis.run()
        output = '\n'.join(str(s) for s in captured)
        # Only alice's 1 event counted, not bob's
        self.assertIn('Found 1 events', output)
        self.assertIn('alice', output)

    def test_run_with_user_includes_username_in_output(self):
        issues = [make_issue(creator='dave', number=1, events=[make_event('dave')])]
        captured = []
        with patch('config.get_parameter', return_value='dave'):
            analysis = ExampleAnalysis()
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis.run()
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('dave', output)

    def test_run_no_events_counts_zero(self):
        issues = [make_issue(creator='alice', number=1, events=[])]
        captured = []
        with patch('config.get_parameter', return_value=None):
            analysis = ExampleAnalysis()
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis.run()
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('Found 0 events', output)

    def test_run_multiple_issues_and_creators(self):
        issues = [
            make_issue(creator=f'user{i}', number=i,
                       events=[make_event(f'user{i}')])
            for i in range(10)
        ]
        self._run(issues)

    # ------------------------------------------------------------------ #
    # BUG: run() crashes on an empty issues list                          #
    # ------------------------------------------------------------------ #

    def test_run_empty_issues_crashes(self):
        """BUG: ExampleAnalysis.run() raises KeyError when issues is empty.
        pd.DataFrame.from_records([]) creates a DataFrame with no columns,
        so df['creator'] raises KeyError: 'creator'.
        Fix: guard with `if not issues: return` before the DataFrame section."""
        with patch('config.get_parameter', return_value=None):
            analysis = ExampleAnalysis()
        with patch('data_loader.DataLoader.get_issues', return_value=[]), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            # This FAILS with KeyError: 'creator'
            analysis.run()


if __name__ == '__main__':
    unittest.main()
