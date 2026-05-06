"""
Tests for config.py — parameter loading, env-var override, typed conversion.

BUG IDENTIFIED:
    get_parameter(name, default=<falsy>) does not return the default because the
    check uses `if default:` instead of `if default is not None:`.
    Affected cases: default=0, default=False, default='', default=[].
    Tests marked # BUG will FAIL, demonstrating the defect.
"""
import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import config


class TestConvertToTypedValue(unittest.TestCase):

    def test_none_returns_none(self):
        self.assertIsNone(config.convert_to_typed_value(None))

    def test_integer_string_becomes_int(self):
        self.assertEqual(config.convert_to_typed_value('42'), 42)

    def test_float_string_becomes_float(self):
        self.assertAlmostEqual(config.convert_to_typed_value('3.14'), 3.14)

    def test_true_string_becomes_bool(self):
        self.assertIs(config.convert_to_typed_value('true'), True)

    def test_false_string_becomes_bool(self):
        self.assertIs(config.convert_to_typed_value('false'), False)

    def test_plain_string_stays_string(self):
        self.assertEqual(config.convert_to_typed_value('hello world'), 'hello world')

    def test_empty_string_stays_string(self):
        # json.loads('') raises an error → falls back to string
        self.assertEqual(config.convert_to_typed_value(''), '')

    def test_json_list_string_becomes_list(self):
        self.assertEqual(config.convert_to_typed_value('[1, 2, 3]'), [1, 2, 3])

    def test_json_dict_string_becomes_dict(self):
        result = config.convert_to_typed_value('{"key": "val"}')
        self.assertEqual(result, {'key': 'val'})

    def test_non_string_int_passes_through(self):
        self.assertEqual(config.convert_to_typed_value(99), 99)

    def test_non_string_list_passes_through(self):
        lst = [1, 2, 3]
        self.assertEqual(config.convert_to_typed_value(lst), lst)

    def test_non_string_dict_passes_through(self):
        d = {'a': 1}
        self.assertEqual(config.convert_to_typed_value(d), d)


class TestGetParameter(unittest.TestCase):

    def setUp(self):
        config._config = None
        for key in ['_TEST_PARAM_A', '_TEST_PARAM_B']:
            os.environ.pop(key, None)

    def tearDown(self):
        config._config = None
        for key in ['_TEST_PARAM_A', '_TEST_PARAM_B']:
            os.environ.pop(key, None)

    def test_reads_plain_string_from_env(self):
        config._config = {}
        os.environ['_TEST_PARAM_A'] = 'hello'
        self.assertEqual(config.get_parameter('_TEST_PARAM_A'), 'hello')

    def test_reads_json_prefixed_int_from_env(self):
        config._config = {}
        os.environ['_TEST_PARAM_A'] = 'json:7'
        self.assertEqual(config.get_parameter('_TEST_PARAM_A'), 7)

    def test_reads_json_prefixed_bool_from_env(self):
        config._config = {}
        os.environ['_TEST_PARAM_A'] = 'json:true'
        self.assertIs(config.get_parameter('_TEST_PARAM_A'), True)

    def test_reads_value_from_config_dict(self):
        config._config = {'MY_KEY': 'from_config'}
        self.assertEqual(config.get_parameter('MY_KEY'), 'from_config')

    def test_missing_key_returns_none(self):
        config._config = {}
        self.assertIsNone(config.get_parameter('DOES_NOT_EXIST'))

    def test_missing_key_with_truthy_string_default(self):
        config._config = {}
        self.assertEqual(config.get_parameter('DOES_NOT_EXIST', default='fallback'), 'fallback')

    def test_missing_key_with_truthy_int_default(self):
        config._config = {}
        self.assertEqual(config.get_parameter('DOES_NOT_EXIST', default=5), 5)

    def test_env_overrides_config_file(self):
        config._config = {'_TEST_PARAM_A': 'from_config'}
        os.environ['_TEST_PARAM_A'] = 'from_env'
        self.assertEqual(config.get_parameter('_TEST_PARAM_A'), 'from_env')

    # ------------------------------------------------------------------ #
    # BUG: `if default:` should be `if default is not None:`             #
    # The following tests FAIL due to this bug, demonstrating the defect. #
    # ------------------------------------------------------------------ #

    def test_default_zero_bug(self):
        """BUG: get_parameter with default=0 returns None instead of 0.
        The guard `if default:` treats 0 as falsy so the default is skipped."""
        config._config = {}
        result = config.get_parameter('DOES_NOT_EXIST', default=0)
        self.assertEqual(result, 0)   # FAILS — actual result is None

    def test_default_false_bug(self):
        """BUG: get_parameter with default=False returns None instead of False."""
        config._config = {}
        result = config.get_parameter('DOES_NOT_EXIST', default=False)
        self.assertIs(result, False)  # FAILS — actual result is None

    def test_default_empty_string_bug(self):
        """BUG: get_parameter with default='' returns None instead of ''."""
        config._config = {}
        result = config.get_parameter('DOES_NOT_EXIST', default='')
        self.assertEqual(result, '')  # FAILS — actual result is None


class TestSetParameter(unittest.TestCase):

    def setUp(self):
        config._config = {}
        os.environ.pop('_SET_KEY', None)

    def tearDown(self):
        config._config = None
        os.environ.pop('_SET_KEY', None)

    def test_set_string_writes_to_env_as_is(self):
        config.set_parameter('_SET_KEY', 'my_value')
        self.assertEqual(os.environ.get('_SET_KEY'), 'my_value')

    def test_set_int_serialises_with_json_prefix(self):
        config.set_parameter('_SET_KEY', 42)
        val = os.environ.get('_SET_KEY')
        self.assertTrue(val.startswith('json:'))
        self.assertEqual(val, 'json:42')

    def test_set_bool_serialises_with_json_prefix(self):
        config.set_parameter('_SET_KEY', True)
        val = os.environ.get('_SET_KEY')
        self.assertTrue(val.startswith('json:'))

    def test_set_dict_serialises_with_json_prefix(self):
        config.set_parameter('_SET_KEY', {'a': 1})
        val = os.environ.get('_SET_KEY')
        self.assertTrue(val.startswith('json:'))
        decoded = json.loads(val[5:])
        self.assertEqual(decoded, {'a': 1})


class TestInitConfig(unittest.TestCase):

    def setUp(self):
        config._config = None

    def tearDown(self):
        config._config = None

    def test_already_set_returns_without_reloading(self):
        config._config = {'already': 'loaded'}
        config._init_config()
        self.assertEqual(config._config, {'already': 'loaded'})

    def test_no_file_produces_empty_dict(self):
        with patch('config._get_default_path', return_value=None):
            config._init_config()
        self.assertEqual(config._config, {})

    def test_file_is_loaded_into_config(self):
        test_data = {'FOO': 'bar', 'NUM': 42}
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            tmp = f.name
        try:
            with patch('config._get_default_path', return_value=tmp):
                config._init_config()
            self.assertEqual(config._config['FOO'], 'bar')
            self.assertEqual(config._config['NUM'], 42)
        finally:
            os.unlink(tmp)
            config._config = None


class TestGetDefaultPath(unittest.TestCase):

    def test_returns_none_when_config_not_in_tree(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            deep = os.path.join(tmpdir, 'x', 'y', 'z')
            os.makedirs(deep)
            with patch('os.getcwd', return_value=deep):
                result = config._get_default_path()
        # No config.json in that temp tree → None
        self.assertIsNone(result)

    def test_finds_config_json_in_ancestor(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, 'config.json')
            with open(cfg_path, 'w') as f:
                json.dump({}, f)
            subdir = os.path.join(tmpdir, 'subproject')
            os.makedirs(subdir)
            with patch('os.getcwd', return_value=subdir):
                result = config._get_default_path()
        self.assertIsNotNone(result)
        self.assertTrue(result.endswith('config.json'))


class TestOverwriteFromArgs(unittest.TestCase):

    def setUp(self):
        config._config = {}
        for k in ['feature', 'user', 'label']:
            os.environ.pop(k, None)

    def tearDown(self):
        config._config = None
        for k in ['feature', 'user', 'label']:
            os.environ.pop(k, None)

    def test_non_none_args_written_to_env(self):
        args = MagicMock()
        args.__dict__ = {'feature': 2, 'user': 'carol', 'label': None}
        config.overwrite_from_args(args)
        self.assertEqual(config.get_parameter('feature'), 2)
        self.assertEqual(config.get_parameter('user'), 'carol')

    def test_none_values_are_skipped(self):
        args = MagicMock()
        args.__dict__ = {'user': None, 'label': None}
        config.overwrite_from_args(args)
        self.assertIsNone(config.get_parameter('user'))
        self.assertIsNone(config.get_parameter('label'))

    def test_does_not_raise_on_empty_dict(self):
        args = MagicMock()
        args.__dict__ = {}
        config.overwrite_from_args(args)  # should not raise


if __name__ == '__main__':
    unittest.main()
