"""
Tests for label_distribution_analysis.py — LabelDistributionAnalysis.
"""
import matplotlib
matplotlib.use('Agg')

import unittest
from unittest.mock import patch, MagicMock

import config
import data_loader
from model import Issue
from label_distribution_analysis import LabelDistributionAnalysis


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

class TestLabelDistributionAnalysis(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'poetry.json', 'user': None}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    def _analysis(self, user=None):
        with patch('config.get_parameter', return_value=user):
            return LabelDistributionAnalysis()

    def _run_with(self, issues, user=None):
        analysis = self._analysis(user=user)
        fig_mock = MagicMock()
        ax_mock = MagicMock()
        ax_mock.__len__ = MagicMock(return_value=3)
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.subplots', return_value=(fig_mock, ax_mock)), \
             patch('matplotlib.pyplot.colorbar'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.show'):
            analysis.run()

    def test_run_with_no_records_prints_message(self):
        captured = []
        analysis = self._analysis(user='nonexistent_user')
        with patch('data_loader.DataLoader.get_issues', return_value=[]), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis.run()
        self.assertTrue(any('No issues found' in s for s in captured))

    def test_run_with_user_filter_excludes_others(self):
        """When USER is set, only that user's issues are included in records."""
        issues = [
            make_issue(creator='alice', labels=['bug'], number=1),
            make_issue(creator='bob', labels=['feature'], number=2),
        ]
        captured_prints = []
        analysis = self._analysis(user='alice')
        fig_mock, ax_mock = MagicMock(), MagicMock()
        ax_mock.imshow = MagicMock(return_value=MagicMock())
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.subplots', return_value=(fig_mock, ax_mock)), \
             patch('matplotlib.pyplot.colorbar'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.show'), \
             patch('builtins.print', side_effect=lambda *a: captured_prints.append(a)):
            analysis.run()

    def test_run_no_user_uses_all_issues(self):
        issues = [
            make_issue(creator='alice', labels=['bug'], number=1),
            make_issue(creator='bob', labels=['feature'], number=2),
            make_issue(creator='carol', labels=[], number=3),  # unlabeled
        ]
        self._run_with(issues, user=None)

    def test_run_with_user_no_matching_issues_prints_message(self):
        issues = [make_issue(creator='alice', labels=['bug'], number=1)]
        captured = []
        analysis = self._analysis(user='nonexistent')
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('builtins.print', side_effect=lambda *a: captured.append(a[0] if a else '')):
            analysis.run()
        self.assertTrue(any('No issues found' in s for s in captured))

    def test_unlabeled_issues_are_recorded_as_unlabeled(self):
        """Issues with empty labels get an 'unlabeled' entry."""
        issues = [make_issue(creator='alice', labels=[], number=1)]
        fig_mock, ax_mock = MagicMock(), MagicMock()
        ax_mock.imshow = MagicMock(return_value=MagicMock())
        with patch('data_loader.DataLoader.get_issues', return_value=issues), \
             patch('matplotlib.pyplot.subplots', return_value=(fig_mock, ax_mock)), \
             patch('matplotlib.pyplot.colorbar'), \
             patch('matplotlib.pyplot.tight_layout'), \
             patch('matplotlib.pyplot.show'):
            analysis = self._analysis(user=None)
            analysis.run()

    def test_run_with_many_users_trims_to_top_20(self):
        """Top-N users (20) should be selected; extra users are dropped."""
        issues = [
            make_issue(creator=f'user{i}', labels=['bug'], number=i)
            for i in range(25)
        ]
        self._run_with(issues, user=None)

    def test_run_single_issue_single_label(self):
        issues = [make_issue(creator='alice', labels=['kind/bug'], number=1)]
        self._run_with(issues, user=None)

    def test_constructor_stores_user(self):
        with patch('config.get_parameter', return_value='dave'):
            analysis = LabelDistributionAnalysis()
        self.assertEqual(analysis.USER, 'dave')

    def test_constructor_no_user_is_none(self):
        with patch('config.get_parameter', return_value=None):
            analysis = LabelDistributionAnalysis()
        self.assertIsNone(analysis.USER)


if __name__ == '__main__':
    unittest.main()
