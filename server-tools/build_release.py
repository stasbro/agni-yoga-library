"""Create a public release from dist/ only; never package project roots or private data."""
import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'dist'
EXTENSIONS = {'.html', '.js', '.css', '.json', '.jsonl', '.xml', '.txt', '.webmanifest', '.svg', '.ttf', '.otf', '.woff', '.woff2', '.png', '.jpg', '.jpeg', '.webp', '.pdf'}
PHP_FILES = {'account.php', 'smtp.php', 'search.php', 'morphology.php', 'text.php', 'backup-cli.php', 'public-cache.php'}
FORBIDDEN_NAMES = {'accounts.json', 'secret.json', 'smtp.json', 'config.php', 'telegram-setup-status.json', 'telegram-clock.txt'}
TOKEN = re.compile(rb'\b[0-9]{7,12}:[A-Za-z0-9_-]{30,}\b')


def public_files(directory=PUBLIC, include_scans=False):
    directory = Path(directory).resolve()
    for file in sorted(directory.rglob('*')):
        if file.is_symlink():
            raise ValueError('Symbolic link in public release: ' + str(file.relative_to(directory)))
        if not file.is_file():
            continue
        relative = file.relative_to(directory)
        if file.name in FORBIDDEN_NAMES or 'transfer' in file.name.lower() or file.name.startswith('backup-status'):
            raise ValueError('Private or temporary file in public directory: ' + str(relative))
        if any(part.startswith('.') and part != '.htaccess' for part in relative.parts):
            raise ValueError('Hidden file in public directory: ' + str(relative))
        if not include_scans and relative.parts[:2] == ('assets', 'urusvati'):
            continue
        if file.suffix == '.php':
            if not (relative.parts[0] == 'api' and file.name in PHP_FILES or relative.parts[:2] == ('vendor', 'phpmailer')):
                raise ValueError('Unexpected executable in release: ' + str(relative))
        elif file.suffix.lower()=='.docx' and relative.parts[:2]==('assets','notebooks'):
            pass
        elif file.name not in {'.htaccess', 'LICENSE'} and file.suffix.lower() not in EXTENSIONS:
            raise ValueError('Unexpected file type in release: ' + str(relative))
        if file.suffix.lower() in {'.php', '.js', '.json', '.html', '.txt'} and TOKEN.search(file.read_bytes()):
            raise ValueError('Possible secret in public content: ' + str(relative))
        yield file, relative


def build_release(output, include_scans=False):
    output = Path(output).resolve()
    if output == PUBLIC.resolve() or PUBLIC.resolve() in output.parents:
        raise ValueError('The archive must be stored outside dist/')
    # Validate the entire file list before creating an archive.
    files = list(public_files(include_scans=include_scans))
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for file, relative in files:
            archive.write(file, str(Path('ay') / relative))
    return len(files)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--include-scans', action='store_true')
    args = parser.parse_args()
    print('Public files packaged:', build_release(args.output, args.include_scans))
