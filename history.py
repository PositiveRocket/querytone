"""Remembers the songs that were found, and draws the list on the History tab.

The songs are kept in HISTORY_FILE (see settings.py), newest first.
"""

from datetime import datetime
from itertools import groupby, islice

import window  # noqa: F401  (must come before the WinUI imports below)

from win32more.Microsoft.UI.Dispatching import DispatcherQueuePriority
from win32more.Microsoft.UI.Xaml import FocusState, Visibility
from win32more.Microsoft.UI.Xaml.Automation import AutomationProperties
from win32more.Microsoft.UI.Xaml.Controls import MenuFlyoutItem
from win32more.Microsoft.UI.Xaml.Media.Imaging import BitmapImage
from win32more.Windows.Foundation import Uri
from win32more.winui3 import XamlLoader

import storage
from links import open_in
from pages import HISTORY_BUTTONS, HISTORY_DATE, HISTORY_SONG
from settings import HISTORY_FILE

# =============================================================================
# The saved songs
# =============================================================================


def load_songs():
    return storage.load(HISTORY_FILE, [])


def save_songs(songs):
    storage.save(HISTORY_FILE, songs)


def add_song(details, cover, apple_music=None):
    """Put a song at the top. Finding it again on the same day moves it back up."""
    new = {
        "found": datetime.now().isoformat(),
        "title": details["title"],
        "artist": details["artist"],
        "album": details["album"],
        "cover": cover,
        "apple_music": apple_music,
    }

    def is_repeat(song):
        same_song = (song["title"], song["artist"]) == (new["title"], new["artist"])
        return same_song and get_date(song) == get_date(new)

    save_songs([new] + [song for song in load_songs() if not is_repeat(song)])


def delete_song(deleted):
    save_songs([song for song in load_songs() if song != deleted])


def clear_songs():
    save_songs([])


def get_date(song):
    return datetime.fromisoformat(song["found"]).date()


# =============================================================================
# The list on the History tab
# =============================================================================


FIRST_BATCH = 12  # songs drawn straight away, enough to fill the window
NEXT_BATCH = 4  # songs drawn at a time after that, so that the window doesn't freeze


class HistoryList:
    def __init__(self, area, on_delete):
        """Draw in the area element. on_delete(song) is called to delete a song."""
        self.area = area
        self.on_delete = on_delete
        self.songs = []  # the ones on screen
        self.drawing = None

    def show(self, songs):
        if songs != self.songs:
            self.songs = songs
            self.area.Children.Clear()
            self.drawing = self.draw(list(songs))
            self.draw_batch(self.drawing, FIRST_BATCH)

    def draw(self, songs):
        """Draw one song each time this is asked for the next step."""
        for date, group in groupby(songs, get_date):
            day = HistoryDay(date)
            self.area.Children.Append(day.element)
            for song in group:
                day.add(HistoryRow(song, day, self.delete))
                yield song

    def stop_drawing(self):
        self.drawing = None

    def draw_batch(self, drawing, size):
        if drawing is not self.drawing:  # the list has changed since, or the window closed
            return
        if len(list(islice(drawing, size))) == size:  # there may be more
            self.area.DispatcherQueue.TryEnqueueWithPriority(
                DispatcherQueuePriority.Low, lambda: self.draw_batch(drawing, NEXT_BATCH)
            )

    def delete(self, row):
        row.element.Visibility = Visibility.Collapsed
        row.day.remove()
        self.songs.remove(row.song)
        self.on_delete(row.song)


class HistoryDay:
    """A date, with the songs found on it."""

    def __init__(self, date):
        self.element = XamlLoader.Load(self, HISTORY_DATE)
        self.date_text.Text = f"{date.day} {date:%B %Y}"
        self.count = 0

    def add(self, row):
        self.count += 1
        self.day_songs.Children.Append(row.element)

    def remove(self):
        self.count -= 1
        if self.count == 0:
            self.element.Visibility = Visibility.Collapsed


class HistoryRow:
    """One song: its cover, title, artist, album and buttons."""

    def __init__(self, song, day, on_delete):
        self.song = song
        self.day = day
        self.on_delete = on_delete
        self.mouse_over = False
        self.menu_open = False
        self.buttons = None
        self.element = XamlLoader.Load(self, HISTORY_SONG)
        self.row_title.Text = song["title"]
        self.row_details.Text = " · ".join(filter(None, [song["artist"], song["album"]]))
        AutomationProperties.SetName(self.element, f"{song['title']}, {song['artist']}")
        if song["cover"]:
            image = BitmapImage()
            image.DecodePixelWidth = 96  # no need to keep the full-size cover in memory
            image.UriSource = Uri(song["cover"])
            self.row_cover.ImageSource = image

    def on_hover(self, sender, args):
        self.mouse_over = True
        self.update_buttons()

    def on_hover_end(self, sender, args):
        self.mouse_over = False
        self.update_buttons()

    def on_menu_opened(self, sender, args):
        self.menu_open = True
        self.update_buttons()

    def on_menu_closed(self, sender, args):
        self.menu_open = False
        self.update_buttons()

    def on_focus_changed(self, sender, args):
        self.update_buttons()

    def update_buttons(self):
        """Show the buttons under the mouse, or if the menu is open or the Tab key got here."""
        visible = self.mouse_over or self.menu_open or self.has_focus()
        self.highlight.Opacity = 1 if visible else 0
        if visible and not self.buttons:
            self.buttons = XamlLoader.Load(self, HISTORY_BUTTONS)
            self.button_area.Children.Append(self.buttons)
            AutomationProperties.SetName(self.delete_button, f"Delete {self.song['title']}")
        self.button_area.Visibility = Visibility.Visible if visible else Visibility.Collapsed

    def has_focus(self):
        controls = [self.element]
        if self.buttons:
            controls += [self.open_in_button, self.delete_button]
        return any(control.FocusState == FocusState.Keyboard for control in controls)

    def on_open_in_click(self, sender, args):
        service = str(sender.as_(MenuFlyoutItem).Text)
        # Songs saved by older versions have no Apple Music link, so that becomes a search.
        open_in(service, self.song["title"], self.song["artist"], self.song.get("apple_music"))

    def on_delete_click(self, sender, args):
        self.on_delete(self)
