"""Opening a song in a music service, and playing a short clip of it."""

import asyncio
import webbrowser
from urllib.parse import quote

import window  # noqa: F401  (must come before the Windows imports below)

from win32more.Microsoft.UI.Xaml.Controls import MenuFlyoutItem
from win32more.Windows.Foundation import Uri
from win32more.Windows.Media.Playback import MediaPlayer

from settings import CLIP_VOLUME


def open_in(menu_item, title, artist, apple_music=None):
    """Open a song in the service that was clicked in the "Open in" menu (see pages.py)."""
    search = quote(f"{title} {artist}", safe="")
    links = {
        # Shazam only knows the song's own page on Apple Music, so the others are searches.
        "Apple Music": apple_music or f"https://music.apple.com/search?term={search}",
        "Spotify": f"https://open.spotify.com/search/{search}",
        "YouTube": f"https://www.youtube.com/results?search_query={search}",
    }
    webbrowser.open(links[str(menu_item.as_(MenuFlyoutItem).Text)])


def find_clip(song):
    """Return the address of a short clip of the song, or None if Shazam didn't give one."""
    for action in song.get("hub", {}).get("actions", []):
        link = action.get("uri", "")
        if link.startswith("https://"):
            return link
    return None


def find_apple_music(song):
    """Return the song's page on Apple Music, or None if Shazam didn't give one."""
    for option in song.get("hub", {}).get("options", []):
        for action in option.get("actions", []):
            link = action.get("uri", "")
            if link.startswith("https://music.apple.com/"):
                return link.split("&")[0]  # leave out Shazam's tracking codes
    return None


class ClipPlayer:
    def __init__(self, on_finished):
        """on_finished(worked) is called when a clip ends or can't be played."""
        self.on_finished = on_finished
        self.player = None

    @property
    def is_playing(self):
        return self.player is not None

    def play(self, url):
        self.stop()
        player = self.player = MediaPlayer()
        player.CommandManager.IsEnabled = False  # leave the media keys to your music app
        player.Volume = CLIP_VOLUME / 100

        # Windows reports these on another thread, but only this one may touch the window.
        loop = asyncio.get_running_loop()
        player.MediaEnded += lambda *_: loop.call_soon_threadsafe(self.finish, player, True)
        player.MediaFailed += lambda *_: loop.call_soon_threadsafe(self.finish, player, False)

        player.SetUriSource(Uri(url))
        player.Play()

    def stop(self):
        if self.player:
            self.player.Close()
            self.player = None

    def finish(self, player, worked):
        if player is self.player:  # otherwise it was already stopped
            self.stop()
            self.on_finished(worked)
