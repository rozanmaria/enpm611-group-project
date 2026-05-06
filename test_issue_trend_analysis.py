"""
Tests for issue_trend_analysis.py — IssueTrendAnalysis.

BUG IDENTIFIED:
    IssueTrendAnalysis.run() crashes with ValueError when there are no issues
    (or all issues have a None created_date), because max([]) raises ValueError.
    The test `test_run_with_no_issues_crashes` demonstrates this bug.
"""
import matplotlib
matplotlib.use('Agg')

import unittest
from unittest.mock import patch, MagicMock

import config
import data_loader
from model import Issue
from issue_trend_analysis import IssueTrendAnalysis


# ------------------------------------------------------------------ #
# Helpers                                                              #
# ------------------------------------------------------------------ #

def make_issue(state='open', created='2022-06-01T00:00:00Z', number=1, creator='user1',
               labels=None):
    jobj = {
        'url': f'https://github.com/issues/{number}',
        'creator': creator,
        'labels': labels or [],
        'state': state,
        'assignees': [],
        'title': f'Issue {number}',
        'text': 'body',
        'number': str(number),
        'created_date': created,
        'updated_date': created,
        'timeline_url': '',
        'events': []
    }
    return Issue(jobj)


def _run_analysis(issues):
    """Set up the singleton, create the analysis, and call run() with mocked plt."""
    data_loader._ISSUES = issues
    with patch('matplotlib.pyplot.show'), \
         patch('matplotlib.pyplot.savefig'), \
         patch('matplotlib.pyplot.tight_layout'):
        analysis = IssueTrendAnalysis()
        analysis.run()


# ------------------------------------------------------------------ #
# Tests                                                                #
# ------------------------------------------------------------------ #

class TestIssueTrendAnalysisInit(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'poetry.json'}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    def test_init_stores_issues(self):
        issues = [make_issue(number=1), make_issue(state='closed', number=2)]
        data_loader._ISSUES = issues
        with patch('config.get_parameter', return_value='poetry.json'):
            analysis = IssueTrendAnalysis()
        self.assertEqual(len(analysis.issues), 2)


class TestIssueTrendAnalysisRun(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'poetry.json'}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    def test_run_basic_open_and_closed(self):
        issues = [
            make_issue(state='open', created='2021-03-01T00:00:00Z', number=1),
            make_issue(state='closed', created='2021-07-01T00:00:00Z', number=2),
            make_issue(state='open', created='2022-01-15T00:00:00Z', number=3),
        ]
        _run_analysis(issues)  # should not raise

    def test_run_all_open_issues(self):
        issues = [
            make_issue(state='open', created=f'202{y}-06-01T00:00:00Z', number=y)
            for y in range(1, 5)
        ]
        _run_analysis(issues)

    def test_run_all_closed_issues(self):
        issues = [
            make_issue(state='closed', created=f'202{y}-03-10T00:00:00Z', number=y)
            for y in range(1, 4)
        ]
        _run_analysis(issues)

    def test_run_multiple_years(self):
        issues = []
        for year in range(2019, 2024):
            issues.append(make_issue(state='open',
                                     created=f'{year}-04-01T00:00:00Z',
                                     number=year))
            issues.append(make_issue(state='closed',
                                     created=f'{year}-10-15T00:00:00Z',
                                     number=year * 100))
        _run_analysis(issues)

    def test_run_skips_none_created_date(self):
        issues = [
            make_issue(state='open', created=None, number=1),    # skipped
            make_issue(state='closed', created='2022-05-01T00:00:00Z', number=2),
        ]
        _run_analysis(issues)

    def test_run_prints_table_output(self):
        issues = [make_issue(state='open', created='2021-09-01T00:00:00Z', number=1)]
        captured = []
        data_loader._ISSUES = issues
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.savefig'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis = IssueTrendAnalysis()
            analysis.run()
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('2021', output)

    def test_run_reports_peak_year(self):
        issues = [
            make_issue(state='open', created='2020-01-01T00:00:00Z', number=i)
            for i in range(5)
        ] + [
            make_issue(state='open', created='2021-01-01T00:00:00Z', number=100 + i)
            for i in range(2)
        ]
        captured = []
        data_loader._ISSUES = issues
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.savefig'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis = IssueTrendAnalysis()
            analysis.run()
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('2020', output)

    # ------------------------------------------------------------------ #
    # BUG: run() crashes with ValueError on empty data                     #
    # ------------------------------------------------------------------ #

    def test_run_with_no_issues_crashes(self):
        """BUG: IssueTrendAnalysis.run() raises ValueError when there are no issues
        with a valid created_date, because `max([])` is called on an empty list.
        The fix would be to guard against empty `opened` before computing peak_year."""
        data_loader._ISSUES = []
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.savefig'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis = IssueTrendAnalysis()
            # This call FAILS with ValueError: max() arg is an empty sequence
            analysis.run()

    def test_run_with_all_none_created_dates_crashes(self):
        """BUG: Same crash when all issues have None created_date — they are all
        skipped, leaving opened_per_year empty, and max([]) raises ValueError."""
        issues = [make_issue(state='open', created=None, number=i) for i in range(3)]
        data_loader._ISSUES = issues
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.savefig'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis = IssueTrendAnalysis()
            # This call also FAILS with ValueError
            analysis.run()


if __name__ == '__main__':
    unittest.main()
