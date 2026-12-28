"""Querytone: identifies the song playing on your PC or near your microphone.

Setup:  pip install -r requirements.txt
Run:    python main.py
Build:  python build.py  (makes an app that runs without Python)

Where to make changes:
    settings.py      window title, size, defaults and listening times
    pages.py         what each tab looks like
    app.py           what happens when controls are used
    recognition.py   recording audio and asking Shazam about it
    links.py         where the "Open in" menu goes for each music service
    history.py       remembering the songs that were found, and listing them
    storage.py       reading and writing the saved history and settings
    log.py           writing errors to a file
    player.py        playing a clip of the song
    animations.py    the loading circle turning into the album cover
    globs.py         the liquid that oozes into the loading circle
    window.py        title bar, tabs, background and theme (rarely needs editing)
"""

import log

log.start()  # comes first, so that it also catches errors while loading

from app import App

if __name__ == "__main__":
    App.Start(App)
