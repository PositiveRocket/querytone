"""Plays a short clip of the song that was found, using Windows' own media player."""

import asyncio

import window  # noqa: F401  (must come before the Windows imports below)

from win32more.Windows.Foundation import Uri
from win32more.Windows.Media.Playback import MediaPlayer

from settings import CLIP_VOLUME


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
