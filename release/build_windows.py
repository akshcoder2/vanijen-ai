"""Build the windowed Windows app from an explicit public asset allowlist."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = (
    'jansen-anime.png', 'jansen-clean-cutout.png', 'jansen-cutout.png',
    'jansen-eyes.png', 'jansen-soft-cutout.png', 'jansen-thinking.png',
    'vaani-clean-cutout.png', 'vaani-cutout.png', 'vaani-eyes.png',
    'vaani-portrait.png', 'vaani-soft-cutout.png', 'vanijen-icon.ico', 'widget-icon.png',
)


def main():
    if sys.platform != 'win32':
        raise SystemExit('Build on Windows.')
    # Never package user-modified files from the output of a previous build.
    target = ROOT / 'dist' / 'Vanijen AI'
    if target.exists():
        raise SystemExit('Move or remove dist/Vanijen AI before building again.')
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed',
            '--onedir', '--name', 'Vanijen AI', '--icon', 'assets/vanijen-icon.ico',
            '--hidden-import', '_sounddevice_data', '--collect-data', '_sounddevice_data']
    for asset in ASSETS:
        args.extend(['--add-data', f'assets/{asset}{os.pathsep}assets'])
    subprocess.run([*args, 'jarvis.py'], cwd=ROOT, check=True)
    if not (target / 'Vanijen AI.exe').is_file():
        raise SystemExit('Expected executable was not produced.')
    import certifi

    for file in target.rglob('*'):
        # certifi ships a public HTTPS CA bundle, not a private key.
        if (file.relative_to(target).as_posix() == '_internal/certifi/cacert.pem'
                and file.is_file() and file.read_bytes() == Path(certifi.where()).read_bytes()):
            continue
        if file.is_file() and (file.name.lower() in {'.env', 'google-desktop-client.json', 'widget.preference'}
                               or file.suffix.lower() in {'.mp4', '.sqlite3', '.pem', '.key'}):
            raise SystemExit(f'Unexpected private file type in package: {file.relative_to(target)}')


if __name__ == '__main__':
    main()
