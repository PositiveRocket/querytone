"""Values you can change."""

import os
from pathlib import Path

TITLE = "Querytone"
WIDTH = 600
HEIGHT = 800
MIN_WIDTH = 580  # the window can't be made smaller than this
MIN_HEIGHT = 640
COVER_SIZE = 200  # width and height of the album cover
DEFAULT_OPACITY = 25  # background opacity until you pick one: 0 = no tint, 100 = solid
LOGO_FILE = Path(__file__).with_name("querytone.svg")
ICON_FILE = Path(__file__).with_name("querytone.ico")  # for the taskbar and desktop shortcut

SECONDS_PER_TRY = 5  # ask Shazam after this many seconds of listening...
MAX_TRIES = 4  # ...and give up after this many tries
SAMPLE_SECONDS = 10  # send at most this much of the latest audio
SHAZAM_TIMEOUT = 15  # seconds to wait for an answer
COVER_TIMEOUT = 5  # seconds to wait for the album cover

# Where the app saves your history, your choices on the Settings tab, and errors
DATA_FOLDER = Path(os.environ["LOCALAPPDATA"]) / "querytone"
HISTORY_FILE = DATA_FOLDER / "history.json"
SETTINGS_FILE = DATA_FOLDER / "settings.json"
LOG_FILE = DATA_FOLDER / "log.txt"

CLIP_VOLUME = 50  # volume of the song clip, from 0 to 100
