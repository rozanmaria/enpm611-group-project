"""
Tests for model.py — State, Event, and Issue classes.
"""
import unittest
from datetime import datetime
from model import State, Event, Issue


class TestState(unittest.TestCase):

    def test_open_value_equals_string(self):
        self.assertEqual(State.open, 'open')

    def test_closed_value_equals_string(self):
        self.assertEqual(State.closed, 'closed')

    def test_state_is_str_subclass(self):
        # State(str, Enum) — instances are also strings
        self.assertIsInstance(State.open, str)
        self.assertIsInstance(State.closed, str)

    def test_enum_access_by_key(self):
        self.assertEqual(State['open'], State.open)
        self.assertEqual(State['closed'], State.closed)

    def test_state_enum_members(self):
        members = list(State)
        self.assertIn(State.open, members)
        self.assertIn(State.closed, members)


class TestEvent(unittest.TestCase):

    def test_init_with_none_leaves_all_attributes_none(self):
        event = Event(None)
        self.assertIsNone(event.event_type)
        self.assertIsNone(event.author)
        self.assertIsNone(event.event_date)
        self.assertIsNone(event.label)
        self.assertIsNone(event.comment)

    def test_init_with_full_dict(self):
        jobj = {
            'event_type': 'closed',
            'author': 'alice',
            'event_date': '2023-05-15T10:30:00Z',
            'label': 'bug',
            'comment': 'Fixed in PR #42.'
        }
        event = Event(jobj)
        self.assertEqual(event.event_type, 'closed')
        self.assertEqual(event.author, 'alice')
        self.assertIsInstance(event.event_date, datetime)
        self.assertEqual(event.label, 'bug')
        self.assertEqual(event.comment, 'Fixed in PR #42.')

    def test_init_with_null_event_date_stays_none(self):
        event = Event({'event_type': 'labeled', 'author': 'bot', 'event_date': None})
        self.assertIsNone(event.event_date)

    def test_init_with_invalid_date_string_stays_none(self):
        event = Event({'event_type': 'labeled', 'event_date': 'not-a-date!'})
        self.assertIsNone(event.event_date)

    def test_init_with_empty_dict_all_none(self):
        event = Event({})
        self.assertIsNone(event.event_type)
        self.assertIsNone(event.author)
        self.assertIsNone(event.label)
        self.assertIsNone(event.comment)

    def test_from_json_called_for_non_none(self):
        event = Event({'event_type': 'commented'})
        self.assertEqual(event.event_type, 'commented')

    def test_various_event_types(self):
        for et in ('labeled', 'commented', 'closed', 'reopened', 'assigned'):
            event = Event({'event_type': et})
            self.assertEqual(event.event_type, et)

    def test_event_date_parsed_correctly(self):
        event = Event({'event_date': '2021-03-10T08:00:00+00:00'})
        self.assertIsNotNone(event.event_date)
        self.assertEqual(event.event_date.year, 2021)
        self.assertEqual(event.event_date.month, 3)
        self.assertEqual(event.event_date.day, 10)


class TestIssue(unittest.TestCase):

    def _base_dict(self, **overrides):
        d = {
            'url': 'https://github.com/python-poetry/poetry/issues/1',
            'creator': 'alice',
            'labels': [],
            'state': 'open',
            'assignees': [],
            'title': 'Something broke',
            'text': 'Here is the description.',
            'number': '1',
            'created_date': '2023-01-01T00:00:00Z',
            'updated_date': '2023-06-01T00:00:00Z',
            'timeline_url': 'https://api.github.com/repos/issues/1/timeline',
            'events': []
        }
        d.update(overrides)
        return d

    def test_default_constructor_all_none_or_empty(self):
        issue = Issue()
        self.assertIsNone(issue.url)
        self.assertIsNone(issue.creator)
        self.assertEqual(issue.labels, [])
        self.assertIsNone(issue.state)
        self.assertEqual(issue.assignees, [])
        self.assertIsNone(issue.title)
        self.assertIsNone(issue.text)
        self.assertEqual(issue.number, -1)
        self.assertIsNone(issue.created_date)
        self.assertIsNone(issue.updated_date)
        self.assertIsNone(issue.timeline_url)
        self.assertEqual(issue.events, [])

    def test_from_json_open_state(self):
        issue = Issue(self._base_dict(state='open'))
        self.assertEqual(issue.state, State.open)

    def test_from_json_closed_state(self):
        issue = Issue(self._base_dict(state='closed'))
        self.assertEqual(issue.state, State.closed)

    def test_from_json_url(self):
        issue = Issue(self._base_dict(url='https://github.com/test/2'))
        self.assertEqual(issue.url, 'https://github.com/test/2')

    def test_from_json_creator(self):
        issue = Issue(self._base_dict(creator='bob'))
        self.assertEqual(issue.creator, 'bob')

    def test_from_json_title_and_text(self):
        issue = Issue(self._base_dict(title='My title', text='My body'))
        self.assertEqual(issue.title, 'My title')
        self.assertEqual(issue.text, 'My body')

    def test_from_json_number_as_string(self):
        issue = Issue(self._base_dict(number='99'))
        self.assertEqual(issue.number, 99)

    def test_from_json_invalid_number_stays_negative_one(self):
        issue = Issue(self._base_dict(number='not-a-number'))
        self.assertEqual(issue.number, -1)

    def test_from_json_labels_list(self):
        issue = Issue(self._base_dict(labels=['bug', 'help wanted']))
        self.assertEqual(issue.labels, ['bug', 'help wanted'])

    def test_from_json_labels_defaults_to_empty_list_when_missing(self):
        d = self._base_dict()
        del d['labels']
        issue = Issue(d)
        self.assertEqual(issue.labels, [])

    def test_from_json_assignees(self):
        issue = Issue(self._base_dict(assignees=['maintainer1', 'reviewer2']))
        self.assertEqual(issue.assignees, ['maintainer1', 'reviewer2'])

    def test_from_json_created_date_parsed(self):
        issue = Issue(self._base_dict(created_date='2022-07-04T12:00:00Z'))
        self.assertIsNotNone(issue.created_date)
        self.assertEqual(issue.created_date.year, 2022)
        self.assertEqual(issue.created_date.month, 7)

    def test_from_json_invalid_created_date_stays_none(self):
        issue = Issue(self._base_dict(created_date='INVALID'))
        self.assertIsNone(issue.created_date)

    def test_from_json_null_created_date_stays_none(self):
        issue = Issue(self._base_dict(created_date=None))
        self.assertIsNone(issue.created_date)

    def test_from_json_invalid_updated_date_stays_none(self):
        issue = Issue(self._base_dict(updated_date='INVALID'))
        self.assertIsNone(issue.updated_date)

    def test_from_json_updated_date_parsed(self):
        issue = Issue(self._base_dict(updated_date='2023-12-31T23:59:59Z'))
        self.assertIsNotNone(issue.updated_date)
        self.assertEqual(issue.updated_date.year, 2023)

    def test_from_json_timeline_url(self):
        issue = Issue(self._base_dict(timeline_url='https://timeline/url'))
        self.assertEqual(issue.timeline_url, 'https://timeline/url')

    def test_from_json_events_parsed(self):
        events = [
            {'event_type': 'labeled', 'author': 'bot', 'event_date': '2023-01-02T00:00:00Z',
             'label': 'bug', 'comment': None},
            {'event_type': 'closed', 'author': 'maintainer', 'event_date': '2023-03-01T00:00:00Z',
             'label': None, 'comment': None}
        ]
        issue = Issue(self._base_dict(events=events))
        self.assertEqual(len(issue.events), 2)
        self.assertEqual(issue.events[0].event_type, 'labeled')
        self.assertEqual(issue.events[1].event_type, 'closed')

    def test_from_json_empty_events(self):
        issue = Issue(self._base_dict(events=[]))
        self.assertEqual(issue.events, [])

    def test_from_json_events_missing_defaults_to_empty(self):
        d = self._base_dict()
        del d['events']
        issue = Issue(d)
        self.assertEqual(issue.events, [])

    def test_from_json_none_jobj_skips_from_json(self):
        issue = Issue(None)
        self.assertIsNone(issue.creator)


if __name__ == '__main__':
    unittest.main()
