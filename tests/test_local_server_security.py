import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import serve

class LocalServerSecurityTest(unittest.TestCase):
    def test_import_does_not_start_accounts_or_servers(self):
        self.assertIsNone(serve.accounts)

    def test_hidden_sources_archives_and_symlink_escape_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            public = root/'public'
            public.mkdir()
            (root/'secret.txt').write_text('not public')
            (public/'escape.txt').symlink_to(root/'secret.txt')
            handler = serve.Handler.__new__(serve.Handler)
            handler.directory = str(public)
            before = serve.DIST
            serve.DIST = public
            try:
                for path in ['/api/account.php', '/.env', '/.git/config', '/release.zip', '/accounts.sqlite3', '/escape.txt']:
                    handler.path = path
                    self.assertFalse(handler.static_allowed(), path)
                for path in ['/index.html', '/app.js', '/data/67.json', '/assets/scan.png']:
                    handler.path = path
                    self.assertTrue(handler.static_allowed(), path)
            finally:
                serve.DIST = before

if __name__ == '__main__': unittest.main()
