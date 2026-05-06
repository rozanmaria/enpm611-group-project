"""
Tests for label_resolution_analysis.py — LabelResolutionAnalysis.

Covers all methods including edge cases for the plotting helpers.
"""
import matplotlib
matplotlib.use('Agg')

import unittest
from unittest.mock import patch, MagicMock

import config
import data_loader
from model import Issue, State, Event
from label_resolution_analysis import LabelResolutionAnalysis


# ------------------------------------------------------------------ #
# Helpers                                                              #
# ------------------------------------------------------------------ #

def make_issue(state='open', labels=None, creator='user1', number=1,
               created='2022-01-01T00:00:00Z', updated='2022-06-01T00:00:00Z',
               events=None):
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
        'updated_date': updated,
        'timeline_url': '',
        'events': events or []
    }
    return Issue(jobj)


def make_closed_issue(label=None, number=1,
                      created='2022-01-01T00:00:00Z',
                      closed_event_date='2022-03-01T00:00:00Z'):
    events = [{'event_type': 'closed', 'author': 'maintainer',
               'event_date': closed_event_date, 'label': None, 'comment': None}]
    return make_issue(state='closed', labels=[label] if label else [],
                      number=number, created=created,
                      updated=closed_event_date, events=events)


# ------------------------------------------------------------------ #
# Tests                                                                #
# ------------------------------------------------------------------ #

class TestLabelResolutionAnalysisRun(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'poetry.json', 'label': None}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    def _make_analysis(self, label=None):
        with patch('config.get_parameter', return_value=label):
            return LabelResolutionAnalysis()

    def test_run_without_label_prints_message(self):
        analysis = self._make_analysis(label=None)
        with patch('builtins.print') as mock_print:
            analysis.run()
        args = [call.args[0] for call in mock_print.call_args_list]
        self.assertTrue(any('requires --label' in a for a in args))

    def test_run_with_empty_issues_list(self):
        data_loader._ISSUES = []
        analysis = self._make_analysis(label='bug')
        with patch('data_loader.DataLoader.get_issues', return_value=[]), \
             patch('builtins.print') as mock_print, \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis.run()
        args = [call.args[0] for call in mock_print.call_args_list]
        self.assertTrue(any('No issues found' in a for a in args))

    def test_run_with_label_no_matching_issues(self):
        issues = [make_issue(state='open', labels=['feature'], number=1)]
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), [MagicMock(), MagicMock()])), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis = self._make_analysis(label='bug')
            analysis.run()

    def test_run_with_matching_closed_issues_shows_median(self):
        issues = [
            make_closed_issue(label='bug', number=1,
                               created='2022-01-01T00:00:00Z',
                               closed_event_date='2022-01-11T00:00:00Z'),  # 10 days
            make_closed_issue(label='bug', number=2,
                               created='2022-02-01T00:00:00Z',
                               closed_event_date='2022-02-21T00:00:00Z'),  # 20 days
        ]
        captured = []
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), [MagicMock(), MagicMock()])), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis = self._make_analysis(label='bug')
            analysis.run()
        output = '\n'.join(str(x) for x in captured)
        self.assertIn('Median time', output)

    def test_run_no_resolved_issues_with_label(self):
        """Open issues with the label → no resolved durations → unavailable message."""
        issues = [make_issue(state='open', labels=['feature'], number=1)]
        captured = []
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), [MagicMock(), MagicMock()])), \
             patch('matplotlib.pyplot.tight_layout'):
            analysis = self._make_analysis(label='feature')
            analysis.run()
        output = '\n'.join(str(x) for x in captured)
        self.assertIn('unavailable', output)


class TestIssueHasLabel(unittest.TestCase):

    def _make(self, label):
        return LabelResolutionAnalysis.__new__(LabelResolutionAnalysis)

    def setUp(self):
        config._config = {'label': 'bug'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='bug'):
            return LabelResolutionAnalysis()

    def test_string_label_matches(self):
        analysis = self._analysis()
        issue = make_issue(labels=['bug'])
        self.assertTrue(analysis._issue_has_label(issue, 'bug'))

    def test_string_label_case_insensitive(self):
        analysis = self._analysis()
        issue = make_issue(labels=['BUG'])
        self.assertTrue(analysis._issue_has_label(issue, 'bug'))

    def test_string_label_no_match(self):
        analysis = self._analysis()
        issue = make_issue(labels=['feature'])
        self.assertFalse(analysis._issue_has_label(issue, 'bug'))

    def test_dict_label_matches(self):
        analysis = self._analysis()
        issue = make_issue(labels=[{'name': 'bug'}])
        self.assertTrue(analysis._issue_has_label(issue, 'bug'))

    def test_dict_label_missing_name_key(self):
        analysis = self._analysis()
        issue = make_issue(labels=[{'other': 'bug'}])
        self.assertFalse(analysis._issue_has_label(issue, 'bug'))

    def test_no_labels_returns_false(self):
        analysis = self._analysis()
        issue = make_issue(labels=[])
        self.assertFalse(analysis._issue_has_label(issue, 'bug'))

    def test_label_with_whitespace_stripped(self):
        analysis = self._analysis()
        issue = make_issue(labels=['  bug  '])
        self.assertTrue(analysis._issue_has_label(issue, '  bug  '))


class TestResolutionDays(unittest.TestCase):

    def setUp(self):
        config._config = {'label': 'bug'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='bug'):
            return LabelResolutionAnalysis()

    def test_open_issue_skipped(self):
        analysis = self._analysis()
        issues = [make_issue(state='open')]
        self.assertEqual(analysis._resolution_days(issues), [])

    def test_closed_issue_with_none_created_date_skipped(self):
        analysis = self._analysis()
        issues = [make_issue(state='closed', created=None)]
        self.assertEqual(analysis._resolution_days(issues), [])

    def test_closed_issue_returns_delta(self):
        analysis = self._analysis()
        issues = [make_closed_issue(number=1,
                                    created='2022-01-01T00:00:00Z',
                                    closed_event_date='2022-01-11T00:00:00Z')]
        days = analysis._resolution_days(issues)
        self.assertEqual(len(days), 1)
        self.assertAlmostEqual(days[0], 10.0, places=1)

    def test_negative_delta_skipped(self):
        """closed_event_date before created_date → negative delta → skip."""
        analysis = self._analysis()
        # created after the closed event date
        events = [{'event_type': 'closed', 'author': 'x',
                   'event_date': '2022-01-01T00:00:00Z', 'label': None, 'comment': None}]
        issue = make_issue(state='closed', created='2022-06-01T00:00:00Z',
                           updated='2022-06-01T00:00:00Z', events=events)
        days = analysis._resolution_days([issue])
        self.assertEqual(days, [])

    def test_multiple_closed_issues(self):
        analysis = self._analysis()
        issues = [
            make_closed_issue(number=i,
                               created='2022-01-01T00:00:00Z',
                               closed_event_date=f'2022-01-{10+i}T00:00:00Z')
            for i in range(1, 4)
        ]
        days = analysis._resolution_days(issues)
        self.assertEqual(len(days), 3)


class TestResolvedDate(unittest.TestCase):

    def setUp(self):
        config._config = {'label': 'bug'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='bug'):
            return LabelResolutionAnalysis()

    def test_open_issue_returns_none(self):
        analysis = self._analysis()
        issue = make_issue(state='open')
        self.assertIsNone(analysis._resolved_date(issue))

    def test_closed_with_closed_event_returns_event_date(self):
        analysis = self._analysis()
        issue = make_closed_issue(created='2022-01-01T00:00:00Z',
                                   closed_event_date='2022-04-01T00:00:00Z')
        resolved = analysis._resolved_date(issue)
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.month, 4)

    def test_closed_no_events_falls_back_to_updated_date(self):
        analysis = self._analysis()
        issue = make_issue(state='closed', updated='2022-08-15T00:00:00Z')
        resolved = analysis._resolved_date(issue)
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.month, 8)

    def test_closed_no_events_and_no_updated_date_returns_none(self):
        analysis = self._analysis()
        issue = make_issue(state='closed', updated=None)
        resolved = analysis._resolved_date(issue)
        self.assertIsNone(resolved)

    def test_multiple_closed_events_picks_earliest(self):
        analysis = self._analysis()
        events = [
            {'event_type': 'closed', 'author': 'x',
             'event_date': '2022-05-01T00:00:00Z', 'label': None, 'comment': None},
            {'event_type': 'closed', 'author': 'y',
             'event_date': '2022-03-01T00:00:00Z', 'label': None, 'comment': None},
        ]
        issue = make_issue(state='closed', events=events)
        resolved = analysis._resolved_date(issue)
        self.assertEqual(resolved.month, 3)  # earliest

    def test_event_with_none_date_is_ignored(self):
        analysis = self._analysis()
        events = [
            {'event_type': 'closed', 'author': 'x',
             'event_date': None, 'label': None, 'comment': None},
        ]
        issue = make_issue(state='closed', updated='2022-09-01T00:00:00Z', events=events)
        resolved = analysis._resolved_date(issue)
        # Falls back to updated_date since event date was None
        self.assertEqual(resolved.month, 9)


class TestSharedBins(unittest.TestCase):

    def setUp(self):
        config._config = {'label': 'bug'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='bug'):
            return LabelResolutionAnalysis()

    def test_empty_combined_returns_one(self):
        analysis = self._analysis()
        result = analysis._shared_bins([], [])
        self.assertEqual(result, 1)

    def test_zero_max_returns_one(self):
        analysis = self._analysis()
        result = analysis._shared_bins([0.0], [0.0])
        self.assertEqual(result, 1)

    def test_normal_case_returns_array(self):
        import numpy as np
        analysis = self._analysis()
        result = analysis._shared_bins([10.0, 20.0], [5.0, 15.0, 30.0])
        self.assertIsInstance(result, np.ndarray)
        self.assertGreater(len(result), 1)


class TestPlotSingleHist(unittest.TestCase):

    def setUp(self):
        config._config = {'label': 'bug'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='bug'):
            return LabelResolutionAnalysis()

    def test_empty_days_shows_no_data_message(self):
        import matplotlib.pyplot as plt
        analysis = self._analysis()
        fig, ax = plt.subplots()
        analysis._plot_single_hist(ax, [], 10, 'Test title')
        plt.close(fig)

    def test_non_empty_days_creates_histogram(self):
        import matplotlib.pyplot as plt
        analysis = self._analysis()
        import numpy as np
        bins = np.linspace(0, 50, 11)
        fig, ax = plt.subplots()
        analysis._plot_single_hist(ax, [5.0, 10.0, 20.0, 30.0], bins, 'Test')
        plt.close(fig)


if __name__ == '__main__':
    unittest.main()
