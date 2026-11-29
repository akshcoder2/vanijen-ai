import os
from pathlib import Path
import sys

APP_HOME = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent


# Optional clips are outside the app bundle, so upgrades do not replace them.
if sys.platform == 'win32':
    _local = Path(os.getenv('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    VAANI_CLIPS = _local / 'Vanijen AI' / 'private-media' / 'vaani'
elif sys.platform == 'darwin':
    VAANI_CLIPS = Path.home() / 'Library' / 'Application Support' / 'Vanijen AI' / 'private-media' / 'vaani'
else:
    VAANI_CLIPS = Path(os.getenv('XDG_DATA_HOME') or Path.home() / '.local' / 'share') / 'vanijen-ai' / 'private-media' / 'vaani'
