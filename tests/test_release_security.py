import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('build_release', Path(__file__).resolve().parents[1] / 'server-tools/build_release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

class ReleaseSecurityTest(unittest.TestCase):
    def test_private_files_and_secrets_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ['smtp.json', '.env', 'private.zip', 'api/telegram-config-transfer.php']:
                file = root/name
                file.parent.mkdir(exist_ok=True)
                file.write_text('test')
                with self.assertRaises(ValueError):list(release.public_files(root))
                file.unlink()
            file = root/'app.js'
            file.write_text('const token="1234567890:'+'x'*35+'"')
            with self.assertRaises(ValueError):list(release.public_files(root))

    def test_source_docx_allowed_only_in_notebooks_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/'assets/notebooks/278.docx'
            source.parent.mkdir(parents=True)
            source.write_bytes(b'docx')
            self.assertEqual(len(list(release.public_files(root))),1)
            (root/'private.docx').write_bytes(b'private')
            with self.assertRaises(ValueError):list(release.public_files(root))

    def test_scans_excluded_and_symlinks_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root/'assets/urusvati/scan.png'
            file.parent.mkdir(parents=True)
            file.write_bytes(b'image')
            (root/'index.html').write_text('public')
            self.assertEqual([str(relative) for _,relative in release.public_files(root)], ['index.html'])
            (root/'link.html').symlink_to(root/'index.html')
            with self.assertRaises(ValueError):list(release.public_files(root))

if __name__ == '__main__': unittest.main()
