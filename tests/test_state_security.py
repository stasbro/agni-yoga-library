import copy
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from account_backend import AccountError, AccountService

class StateSecurityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.service = AccountService(self.temp.name, lambda message: None)
        self.state = {'favorites': [{'url': '/paragraph', 'hash': '#read/67/2', 'text': 'Текст'}],
                      'library': {'categories': [], 'removedCategories': [], 'items': {}}}

    def assert_invalid(self, state):
        with self.assertRaises(AccountError) as caught:
            self.service.validate_state(state)
        self.assertEqual(caught.exception.status, 400)

    def test_revision_conflict_preserves_remote_changes_and_account_isolation(self):
        first={'id':'reader-a'};other={'id':'reader-b'}
        self.assertEqual(self.service.save_state(first,{'revision':0,'state':self.state})['revision'],1)
        with self.assertRaises(AccountError) as conflict:
            self.service.save_state(first,{'revision':0,'state':{**self.state,'favorites':[]}})
        self.assertEqual(conflict.exception.status,409)
        self.assertEqual(self.service.state(first)['state']['favorites'],self.state['favorites'])
        self.assertEqual(self.service.state(other)['state']['favorites'],[])

    def test_route_and_map_keys(self):
        for route in ['#read/67/2\" onclick=\"alert(1)', '#read/../../private', '#notebook/javascript:alert(1)']:
            state = copy.deepcopy(self.state)
            state['favorites'][0]['hash'] = route
            self.assert_invalid(state)
        state = copy.deepcopy(self.state)
        state['library']['items']['__proto__'] = {'annotations': []}
        self.assert_invalid(state)

    def test_collection_favorite_links_are_narrowly_validated(self):
        state = copy.deepcopy(self.state)
        state['favorites'][0]['hash'] = '#collection/244/post%3D4160'
        self.service.validate_state(state)
        for link in ['#collection/244/post%3D<script>', '#collection/244/post%3D4160%26q%3Danything', '#collection/../post%3D4160']:
            state['favorites'][0]['hash'] = link
            self.assert_invalid(state)

    def test_annotation_limits(self):
        for start, end in [(-1, 5), (5, 4), (False, 5), (0, 10000001)]:
            state = copy.deepcopy(self.state)
            state['library']['items']['/paragraph'] = {'annotations': [
                {'id': 'n', 'start': start, 'end': end, 'quote': 'Текст', 'comment': 'Заметка'}]}
            self.assert_invalid(state)

    def test_account_header_mismatch(self):
        request = self.service.request_code({'email': 'reader@example.test', 'name': 'Тест', 'mode': 'register'}, '127.0.0.1')
        # Session inserted directly to avoid extracting an OTP from mail in this boundary test.
        with self.service.db() as db:
            db.execute('INSERT INTO users VALUES(?,?,?,?)', ('reader-a','reader@example.test','Тест',1))
            db.execute('INSERT INTO sessions VALUES(?,?,?,?)', (self.service.digest('session'), 'reader-a', 'csrf', self.service.clock()+600))
        with self.assertRaises(AccountError) as caught:
            self.service.require({'Cookie': 'ay_session=session', 'X-Account-Id': 'reader-b'}, False)
        self.assertEqual(caught.exception.status, 409)


class AuthThrottleTest(unittest.TestCase):
    def test_unknown_email_lookups_are_rate_limited(self):
        with tempfile.TemporaryDirectory() as directory:
            service = AccountService(directory, lambda message: None)
            for index in range(15):
                with self.assertRaises(AccountError) as caught:
                    service.request_code({'email': f'absent{index}@example.test', 'mode': 'login'}, '127.0.0.1')
                self.assertEqual(caught.exception.status, 404)
            with self.assertRaises(AccountError) as caught:
                service.request_code({'email': 'absent@example.test', 'mode': 'login'}, '127.0.0.1')
            self.assertEqual(caught.exception.status, 429)

if __name__ == "__main__": unittest.main()
