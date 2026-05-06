"""
Tests for data_loader.py — DataLoader class and module-level singleton.
"""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import config
import data_loader
from data_loader import DataLoader
from model import Issue


def _write_json(data):
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
    json.dump(data, f)
    f.close()
    return f.name


class TestDataLoader(unittest.TestCase):

    def setUp(self):
        data_loader._ISSUES = None
        config._config = {'ENPM611_PROJECT_DATA_PATH': 'dummy.json'}

    def tearDown(self):
        data_loader._ISSUES = None
        config._config = None

    # ------------------------------------------------------------------ #
    # Constructor                                                          #
    # ------------------------------------------------------------------ #

    def test_constructor_reads_data_path_from_config(self):
        with patch('config.get_parameter', return_value='/path/to/data.json'):
            loader = DataLoader()
        self.assertEqual(loader.data_path, '/path/to/data.json')

    # ------------------------------------------------------------------ #
    # get_issues — loading                                                 #
    # ------------------------------------------------------------------ #

    def test_get_issues_returns_list_of_issue_objects(self):
        raw = [
            {'state': 'open', 'creator': 'alice', 'labels': [], 'assignees': [],
             'events': [], 'number': '1', 'created_date': '2023-01-01T00:00:00Z',
             'updated_date': '2023-06-01T00:00:00Z', 'url': '', 'title': 't', 'text': 'b',
             'timeline_url': ''}
        ]
        tmpfile = _write_json(raw)
        try:
            with patch('config.get_parameter', return_value=tmpfile):
                loader = DataLoader()
                issues = loader.get_issues()
            self.assertEqual(len(issues), 1)
            self.assertIsInstance(issues[0], Issue)
            self.assertEqual(issues[0].creator, 'alice')
        finally:
            os.unlink(tmpfile)

    def test_get_issues_empty_file_returns_empty_list(self):
        tmpfile = _write_json([])
        try:
            with patch('config.get_parameter', return_value=tmpfile):
                loader = DataLoader()
                issues = loader.get_issues()
            self.assertEqual(issues, [])
        finally:
            os.unlink(tmpfile)

    def test_get_issues_multiple_records(self):
        raw = [
            {'state': 'open' if i % 2 == 0 else 'closed', 'creator': f'user{i}',
             'labels': [], 'assignees': [], 'events': [], 'number': str(i)}
            for i in range(10)
        ]
        tmpfile = _write_json(raw)
        try:
            with patch('config.get_parameter', return_value=tmpfile):
                loader = DataLoader()
                issues = loader.get_issues()
            self.assertEqual(len(issues), 10)
        finally:
            os.unlink(tmpfile)

    # ------------------------------------------------------------------ #
    # Singleton caching                                                    #
    # ------------------------------------------------------------------ #

    def test_get_issues_returns_same_object_on_second_call(self):
        raw = [{'state': 'open', 'creator': 'bob', 'labels': [], 'assignees': [],
                'events': [], 'number': '2'}]
        tmpfile = _write_json(raw)
        try:
            with patch('config.get_parameter', return_value=tmpfile):
                loader = DataLoader()
                first = loader.get_issues()
                second = loader.get_issues()
            self.assertIs(first, second)
        finally:
            os.unlink(tmpfile)

    def test_get_issues_singleton_shared_across_instances(self):
        raw = [{'state': 'closed', 'creator': 'carol', 'labels': [], 'assignees': [],
                'events': [], 'number': '3'}]
        tmpfile = _write_json(raw)
        try:
            with patch('config.get_parameter', return_value=tmpfile):
                r1 = DataLoader().get_issues()
                r2 = DataLoader().get_issues()
            self.assertIs(r1, r2)
        finally:
            os.unlink(tmpfile)

    def test_pre_populated_singleton_is_returned_immediately(self):
        sentinel = [Issue()]
        data_loader._ISSUES = sentinel
        with patch('config.get_parameter', return_value='irrelevant.json'):
            loader = DataLoader()
            result = loader.get_issues()
        self.assertIs(result, sentinel)

    # ------------------------------------------------------------------ #
    # __main__ guard (covered by importing)                               #
    # ------------------------------------------------------------------ #

    def test_module_defines_data_loader_class(self):
        self.assertTrue(hasattr(data_loader, 'DataLoader'))


if __name__ == '__main__':
    unittest.main()
