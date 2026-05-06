"""
Tests for run.py — command-line entry point.

run.py executes module-level code at import time, so each test:
  1. Patches sys.argv with the desired --feature flag.
  2. Mocks all analysis .run() methods and IssueTrendAnalysis.__init__
     to prevent side effects.
  3. Deletes the cached module from sys.modules so the module-level
     code re-executes with the new sys.argv.

These tests provide statement coverage of all branches in run.py.
"""
import sys
import unittest
from unittest.mock import patch

import config
import data_loader


def _invoke_run(feature_str, extra_argv=None):
    """Import run.py fresh with a patched sys.argv and all analyses mocked."""
    sys.modules.pop('run', None)

    argv = ['run.py', '--feature', str(feature_str)]
    if extra_argv:
        argv.extend(extra_argv)

    config._config = {
        'ENPM611_PROJECT_DATA_PATH': 'poetry.json',
        'user': None,
        'label': None
    }
    data_loader._ISSUES = []   # pre-populate so IssueTrendAnalysis.__init__ works

    with patch.object(sys, 'argv', argv), \
         patch('example_analysis.ExampleAnalysis.run'), \
         patch('label_resolution_analysis.LabelResolutionAnalysis.run'), \
         patch('label_distribution_analysis.LabelDistributionAnalysis.run'), \
         patch('user_label_comparison_analysis.UserLabelComparisonAnalysis.run'), \
         patch('issue_trend_analysis.IssueTrendAnalysis.run'), \
         patch('issue_trend_analysis.IssueTrendAnalysis.__init__', return_value=None):
        import run   # noqa: F401


class TestRunFeatures(unittest.TestCase):

    def tearDown(self):
        sys.modules.pop('run', None)
        config._config = None
        data_loader._ISSUES = None

    def test_feature_0_runs_without_error(self):
        _invoke_run(0)

    def test_feature_1_runs_without_error(self):
        _invoke_run(1, ['--label', 'bug'])

    def test_feature_2_runs_without_error(self):
        _invoke_run(2)

    def test_feature_3_runs_without_error(self):
        _invoke_run(3, ['--user', 'alice'])

    def test_feature_4_runs_without_error(self):
        _invoke_run(4)

    def test_invalid_feature_prints_message(self):
        captured = []
        sys.modules.pop('run', None)
        config._config = {
            'ENPM611_PROJECT_DATA_PATH': 'poetry.json',
            'user': None,
            'label': None
        }
        data_loader._ISSUES = []
        with patch.object(sys, 'argv', ['run.py', '--feature', '999']), \
             patch('example_analysis.ExampleAnalysis.run'), \
             patch('label_resolution_analysis.LabelResolutionAnalysis.run'), \
             patch('label_distribution_analysis.LabelDistributionAnalysis.run'), \
             patch('user_label_comparison_analysis.UserLabelComparisonAnalysis.run'), \
             patch('issue_trend_analysis.IssueTrendAnalysis.run'), \
             patch('issue_trend_analysis.IssueTrendAnalysis.__init__', return_value=None), \
             patch('builtins.print',
                   side_effect=lambda *a: captured.append(a[0] if a else '')):
            import run  # noqa: F401
        self.assertTrue(any('feature' in str(s).lower() for s in captured))


if __name__ == '__main__':
    unittest.main()
