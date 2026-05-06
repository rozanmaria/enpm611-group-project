"""
Tests for user_label_comparison_analysis.py — UserLabelComparisonAnalysis.
"""
import matplotlib
matplotlib.use('Agg')

import unittest
from unittest.mock import patch, MagicMock

import config
import data_loader
from model import Issue
from user_label_comparison_analysis import UserLabelComparisonAnalysis


# ------------------------------------------------------------------ #
# Helpers                                                              #
# ------------------------------------------------------------------ #

def make_issue(creator='alice', labels=None, state='open', number=1):
    jobj = {
        'url': f'https://github.com/issues/{number}',
        'creator': creator,
        'labels': labels if labels is not None else [],
        'state': state,
        'assignees': [],
        'title': f'Issue {number}',
        'text': 'body',
        'number': str(number),
        'created_date': '2022-06-01T00:00:00Z',
        'updated_date': '2022-07-01T00:00:00Z',
        'timeline_url': '',
        'events': []
    }
    return Issue(jobj)


# ------------------------------------------------------------------ #
# Tests                                                                #
# ------------------------------------------------------------------ #

class TestUserLabelComparisonRun(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'poetry.json'}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    def _analysis(self, user=None):
        with patch('config.get_parameter', return_value=user):
            return UserLabelComparisonAnalysis()

    def test_run_without_user_prints_message(self):
        analysis = self._analysis(user=None)
        captured = []
        with patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis.run()
        self.assertTrue(any('requires --user' in s for s in captured))

    def test_run_with_user_not_in_issues_prints_message(self):
        issues = [make_issue(creator='bob', labels=['bug'], number=1)]
        analysis = self._analysis(user='alice')
        captured = []
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis.run()
        self.assertTrue(any("No issues found" in s and "alice" in s for s in captured))

    def test_run_with_matching_user(self):
        issues = [
            make_issue(creator='alice', labels=['bug'], number=1),
            make_issue(creator='alice', labels=['feature'], number=2),
            make_issue(creator='bob', labels=['bug'], number=3),
        ]
        analysis = self._analysis(user='alice')
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), MagicMock())):
            analysis.run()

    def test_run_with_user_who_has_no_labels(self):
        issues = [make_issue(creator='alice', labels=[], number=1)]
        analysis = self._analysis(user='alice')
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), MagicMock())):
            analysis.run()


class TestLabelDistribution(unittest.TestCase):

    def setUp(self):
        config._config = {'user': 'alice'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='alice'):
            return UserLabelComparisonAnalysis()

    def test_empty_issues_returns_empty_dict(self):
        analysis = self._analysis()
        result = analysis._label_distribution([])
        self.assertEqual(result, {})

    def test_single_issue_single_label(self):
        analysis = self._analysis()
        issues = [make_issue(labels=['bug'])]
        result = analysis._label_distribution(issues)
        self.assertAlmostEqual(result['bug'], 100.0)

    def test_two_issues_two_labels_fifty_fifty(self):
        analysis = self._analysis()
        issues = [
            make_issue(labels=['bug'], number=1),
            make_issue(labels=['feature'], number=2),
        ]
        result = analysis._label_distribution(issues)
        self.assertAlmostEqual(result['bug'], 50.0)
        self.assertAlmostEqual(result['feature'], 50.0)

    def test_unlabeled_counted_when_no_labels(self):
        analysis = self._analysis()
        issues = [make_issue(labels=[], number=1)]
        result = analysis._label_distribution(issues)
        self.assertIn('unlabeled', result)

    def test_dict_label_name_extracted(self):
        analysis = self._analysis()
        issues = [make_issue(labels=[{'name': 'kind/bug'}], number=1)]
        result = analysis._label_distribution(issues)
        self.assertIn('kind/bug', result)

    def test_multiple_labels_per_issue(self):
        analysis = self._analysis()
        issues = [make_issue(labels=['bug', 'high-priority'], number=1)]
        result = analysis._label_distribution(issues)
        # 2 labels → each 50%
        self.assertAlmostEqual(result['bug'], 50.0)
        self.assertAlmostEqual(result['high-priority'], 50.0)

    def test_percentages_sum_to_100(self):
        analysis = self._analysis()
        issues = [
            make_issue(labels=['a', 'b'], number=1),
            make_issue(labels=['c'], number=2),
        ]
        result = analysis._label_distribution(issues)
        total = sum(result.values())
        self.assertAlmostEqual(total, 100.0, places=5)


class TestPrintSummary(unittest.TestCase):

    def setUp(self):
        config._config = {'user': 'alice'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='alice'):
            return UserLabelComparisonAnalysis()

    def test_print_summary_empty_user_dist(self):
        analysis = self._analysis()
        captured = []
        with patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis._print_summary({}, {'bug': 50.0}, 0, 10)
        self.assertTrue(any('No label data' in s for s in captured))

    def test_print_summary_with_data(self):
        analysis = self._analysis()
        user_dist = {'bug': 80.0, 'feature': 20.0}
        overall_dist = {'bug': 40.0, 'feature': 60.0}
        captured = []
        with patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis._print_summary(user_dist, overall_dist, 5, 100)
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('alice', output)
        self.assertIn('bug', output)

    def test_print_summary_shows_higher_than_average(self):
        analysis = self._analysis()
        user_dist = {'bug': 90.0}
        overall_dist = {'bug': 50.0}
        captured = []
        with patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis._print_summary(user_dist, overall_dist, 5, 100)
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('higher', output)

    def test_print_summary_shows_lower_than_average(self):
        analysis = self._analysis()
        user_dist = {'bug': 10.0}
        overall_dist = {'bug': 50.0}
        captured = []
        with patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis._print_summary(user_dist, overall_dist, 5, 100)
        output = '\n'.join(str(s) for s in captured)
        self.assertIn('lower', output)


class TestPlotComparison(unittest.TestCase):

    def setUp(self):
        config._config = {'user': 'alice'}

    def tearDown(self):
        config._config = None

    def _analysis(self):
        with patch('config.get_parameter', return_value='alice'):
            return UserLabelComparisonAnalysis()

    def test_plot_comparison_with_data(self):
        analysis = self._analysis()
        user_dist = {'bug': 60.0, 'feature': 40.0}
        overall_dist = {'bug': 50.0, 'feature': 50.0}
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), MagicMock())):
            analysis._plot_comparison(user_dist, overall_dist)

    def test_plot_comparison_empty_user_dist(self):
        analysis = self._analysis()
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), MagicMock())):
            analysis._plot_comparison({}, {'bug': 100.0})

    def test_plot_comparison_empty_overall_dist(self):
        analysis = self._analysis()
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), MagicMock())):
            analysis._plot_comparison({'bug': 100.0}, {})

    def test_plot_comparison_both_empty(self):
        analysis = self._analysis()
        with patch('matplotlib.pyplot.show'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.subplots',
                   return_value=(MagicMock(), MagicMock())):
            analysis._plot_comparison({}, {})


if __name__ == '__main__':
    unittest.main()
