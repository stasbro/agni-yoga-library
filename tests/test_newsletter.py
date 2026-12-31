import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from serve import save_newsletter_email


class NewsletterTests(unittest.TestCase):
    def test_valid_addresses_are_stored_once(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / 'subscriptions.sqlite3'
            for address in (' Test+news@example.test ', 'test+news@EXAMPLE.TEST'):
                save_newsletter_email(address, db)
            for address in ('no-domain', 'a..b@example.test', 'a@example.test\nignored@example.test'):
                with self.subTest(address=address), self.assertRaises(ValueError):
                    save_newsletter_email(address, db)
            with closing(sqlite3.connect(db)) as connection:
                self.assertEqual(connection.execute('SELECT email FROM subscribers').fetchall(),
                                 [('test+news@example.test',)])
            save_newsletter_email('test+news@example.test', db, 'Анна')
            with closing(sqlite3.connect(db)) as connection:
                self.assertEqual(connection.execute('SELECT name FROM subscribers').fetchone()[0], 'Анна')
