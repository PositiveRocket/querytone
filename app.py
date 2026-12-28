"""What happens when controls are used.

The on_... methods are the ones named in pages.py. Each receives (self, sender, args).
"""

import asyncio
import logging
import math
from datetime import timedelta
from threading import Thread

from window import AppWindow  # must come before the WinUI imports below

from win32more.Microsoft.UI.Dispatching import DispatcherQueuePriority
from win32more.Microsoft.UI.Xaml import ElementTheme, FocusState, Visibility
from win32more.Microsoft.UI.Xaml.Automation import AutomationProperties
from win32more.Microsoft.UI.Xaml.Controls import ComboBoxItem, MenuFlyoutItem
from win32more.Microsoft.UI.Xaml.Media.Imaging import BitmapImage
from win32more.Windows.Foundation import Uri

from animations import COVER_FINISHED, SHOW_TEXT_AFTER, LoadingCircle, fade_in
import history
import storage
from links import find_apple_music, find_clip, open_in
from player import ClipPlayer
from recognition import Recorder, find_song, get_details, is_offline, list_device_names, load_shazam
from settings import COVER_TIMEOUT, MAX_TRIES, SECONDS_PER_TRY, SETTINGS_FILE

# The themes in the settings page's dropdown, in the same order.
THEMES = {
    "Dark": ElementTheme.Dark,
    "Light": ElementTheme.Light,
    "System": ElementTheme.Default,
}
DEFAULT_DEVICE = {  # the first choice in the audio dropdowns
    "desktop": "Automatic (whatever is playing)",
    "microphone": "Windows default",
}
DETAILS_GAP = 24  # between the cover and the details; also set in pages.py
PLAY_ICON = "\uf5b0"
STOP_ICON = "\uee95"


class App(AppWindow):
    listen_task = None  # the search in progress, if any
    recorder = None
    play_button_timer = None
    mouse_over_cover = False
    history_is_open = False
    history_problem = ""

    # --- Identify page ---

    async def on_microphone_click(self, sender, args):
        await self.listen_or_stop("microphone", self.microphone_button)

    async def on_desktop_click(self, sender, args):
        await self.listen_or_stop("desktop", self.desktop_button)

    async def listen_or_stop(self, source, button):
        if self.listen_task:  # already listening, so this click means stop
            self.listen_task.cancel()
            return

        self.listen_task = asyncio.current_task()
        self.hide_play_button()  # also stops the clip, so that it isn't what gets heard
        original_text = button.Content
        other_button = self.desktop_button if source == "microphone" else self.microphone_button
        button.Content = "Stop listening"
        other_button.IsEnabled = False
        self.song_panel.Visibility = Visibility.Collapsed
        self.status_text.Text = f"Listening to your {source}..."
        self.cover_area.Visibility = Visibility.Visible
        self.loading_circle.start()
        try:
            self.status_text.Text = await self.listen(source)
        except asyncio.CancelledError:
            self.status_text.Text = ""
        finally:
            button.Content = original_text
            other_button.IsEnabled = True
            if self.song_panel.Visibility == Visibility.Collapsed:  # no song was found
                self.hide_cover_area()
            self.listen_task = None

    async def listen(self, source):
        """Listen until a song is found. Returns the message to show."""
        try:
            self.recorder = Recorder(source, self.devices[source])
        except (OSError, LookupError) as error:
            return f"Could not open your {source} audio: {error}"

        heard_sound = False
        no_answer = False
        try:
            for _ in range(MAX_TRIES):
                await asyncio.sleep(SECONDS_PER_TRY)
                for wav in self.recorder.latest_audio():  # usually just one
                    heard_sound = True
                    # Runs on another thread, so that the window doesn't freeze.
                    try:
                        song = await asyncio.to_thread(find_song, wav)
                    except Exception as error:
                        logging.warning("Shazam didn't answer: %r", error)
                        if is_offline():
                            return "You're not connected to the internet."
                        # It turns down searches when it's busy, so listen on and try again.
                        no_answer = True
                        self.status_text.Text = "Shazam is busy. Still trying..."
                        break
                    no_answer = False
                    if song:
                        await self.show_song(song)
                        return ""
        finally:
            self.recorder.close()

        if no_answer:
            return "Shazam isn't answering. Try again in a minute."
        if heard_sound:
            return "No match found. Try a louder or clearer part of the song."
        return f"No sound came from your {source}."

    async def show_song(self, song):
        details = get_details(song)
        cover = song.get("images", {}).get("coverart")
        apple_music = find_apple_music(song)
        self.change_history(history.add_song, details, cover, apple_music)
        self.found_song = details["title"], details["artist"], apple_music

        self.song_title.Text = details.pop("title")
        for name, text in details.items():
            getattr(self, f"song_{name}").Text = text
            row = getattr(self, f"song_{name}_row")
            row.Visibility = Visibility.Visible if text else Visibility.Collapsed

        # The circle keeps spinning until the cover has loaded.
        has_cover = await self.load_cover(cover)
        self.status_text.Text = ""
        self.song_panel.Visibility = Visibility.Visible
        if has_cover:
            self.root.UpdateLayout()  # works out how much space the details take
            moved = (self.song_panel.ActualWidth + DETAILS_GAP) / 2
            self.loading_circle.become_cover(moved)
            fade_in(self.song_panel, delay=SHOW_TEXT_AFTER)
            self.clip = find_clip(song)
            if self.clip:
                loop = asyncio.get_running_loop()
                self.play_button_timer = loop.call_later(COVER_FINISHED, self.show_play_button)
        else:
            self.hide_cover_area()
            fade_in(self.song_panel)

    async def load_cover(self, url):
        """Load the album cover. Returns whether that worked."""
        if not url:
            return False
        self.cover_result = asyncio.get_running_loop().create_future()
        self.song_cover.Source = BitmapImage(Uri(url))
        try:
            return await asyncio.wait_for(self.cover_result, COVER_TIMEOUT)
        except TimeoutError:
            return False

    def on_cover_loaded(self, sender, args):
        if not self.cover_result.done():
            self.cover_result.set_result(True)

    def on_cover_failed(self, sender, args):
        if not self.cover_result.done():
            self.cover_result.set_result(False)

    def on_open_in_click(self, sender, args):
        service = str(sender.as_(MenuFlyoutItem).Text)
        open_in(service, *self.found_song)

    def hide_cover_area(self):
        self.loading_circle.stop()
        self.cover_area.Visibility = Visibility.Collapsed

    # --- Playing a clip ---

    async def on_play_click(self, sender, args):
        self.status_text.Text = ""
        if self.clip_player.is_playing:
            self.clip_player.stop()
        else:
            self.clip_player.play(self.clip)
        self.update_play_button()

    def on_clip_finished(self, worked):
        if not worked:
            self.status_text.Text = "Could not play the clip."
        self.update_play_button()

    def on_cover_hover(self, sender, args):
        self.mouse_over_cover = True
        self.update_play_button()

    def on_cover_hover_end(self, sender, args):
        self.mouse_over_cover = False
        self.update_play_button()

    def on_play_focus_changed(self, sender, args):
        self.update_play_button()

    def update_play_button(self):
        playing = self.clip_player.is_playing
        self.play_icon.Glyph = STOP_ICON if playing else PLAY_ICON
        name = "Stop the clip" if playing else "Play a clip"
        AutomationProperties.SetName(self.play_button, name)

        # It stays visible while playing, and when reached with the Tab key.
        has_focus = self.play_button.FocusState == FocusState.Keyboard
        self.play_button.Opacity = 1 if playing or self.mouse_over_cover or has_focus else 0

    def show_play_button(self):
        self.play_button.Visibility = Visibility.Visible
        self.update_play_button()

    def hide_play_button(self):
        if self.play_button_timer:
            self.play_button_timer.cancel()
        self.clip_player.stop()
        self.mouse_over_cover = False
        self.play_button.Visibility = Visibility.Collapsed
        self.update_play_button()

    # --- History ---

    def on_tab_changed(self, sender, args):
        super().on_tab_changed(sender, args)
        self.history_is_open = str(sender.SelectedItem.Text) == "History"
        if self.history_is_open:
            self.show_history()
        elif str(sender.SelectedItem.Text) == "Settings":
            self.show_devices()

    def change_history(self, change, *details):
        """Add, delete or clear songs, using one of the functions in history.py."""
        self.history_problem = ""
        try:
            change(*details)
        except OSError as error:
            self.history_problem = f"Could not save your history: {error}"
        if self.history_is_open:  # otherwise it is drawn when the tab is opened
            self.show_history()

    def show_history(self):
        try:
            songs = history.load_songs()
        except OSError as error:
            songs = []
            self.history_problem = f"Could not open your history: {error}"
        self.song_list.show(songs)

        message = self.history_problem or ("" if songs else "Songs you find will show up here.")
        self.history_text.Text = message
        self.history_text.Visibility = Visibility.Visible if message else Visibility.Collapsed

    def on_delete_song(self, song):
        self.change_history(history.delete_song, song)

    def on_clear_history_click(self, sender, args):
        self.clear_question.Hide()
        self.change_history(history.clear_songs)

    # --- Settings page ---

    def on_opacity_slider_changed(self, sender, args):
        value = self.opacity_slider.Value
        self.set_background_opacity(value)
        self.save_timer.Start()
        if self.opacity_box.Value != value:
            self.opacity_box.Value = value

    def on_opacity_box_changed(self, sender, args):
        value = self.opacity_box.Value
        if math.isnan(value):  # the box was cleared, so put the old value back
            self.opacity_box.Value = self.opacity_slider.Value
        else:
            self.opacity_slider.Value = value  # this also updates the background

    def on_theme_selected(self, sender, args):
        self.root.RequestedTheme = list(THEMES.values())[self.theme_box.SelectedIndex]
        self.save_timer.Start()

    def show_devices(self):
        """Fill in the audio dropdowns with what is connected right now."""
        self.device_choices = {}
        connected = list_device_names()
        for source, box in self.device_boxes.items():
            chosen = self.devices[source]
            names = connected[source]
            labels = [DEFAULT_DEVICE[source], *names]
            if chosen and chosen not in names:  # keep it, for when it's plugged in again
                names.append(chosen)
                labels.append(f"{chosen} (not connected)")

            box.Items.Clear()
            for label in labels:
                item = ComboBoxItem()
                item.Content = label
                box.Items.Append(item)
            self.device_choices[source] = ["", *names]  # "" is the first choice
            box.SelectedIndex = self.device_choices[source].index(chosen)

    def on_device_selected(self, sender, args):
        for source, box in self.device_boxes.items():
            if source in self.device_choices and box.SelectedIndex >= 0:
                self.devices[source] = self.device_choices[source][box.SelectedIndex]
        self.save_timer.Start()

    def load_settings(self):
        """Put the controls back to what was saved, which also applies it."""
        # Waits until the slider rests for a moment, instead of saving at every step.
        self.save_timer = self.root.DispatcherQueue.CreateTimer()
        self.save_timer.Interval = timedelta(seconds=0.5)
        self.save_timer.IsRepeating = False
        self.save_timer.Tick += lambda *_: self.save_settings()

        try:
            saved = storage.load(SETTINGS_FILE, {})
        except OSError:
            return  # can't be read, so keep the defaults
        if isinstance(saved.get("opacity"), (int, float)):
            self.opacity_slider.Value = saved["opacity"]
        if saved.get("theme") in THEMES:
            self.theme_box.SelectedIndex = list(THEMES).index(saved["theme"])
        for source in self.devices:
            if isinstance(saved.get(source), str):
                self.devices[source] = saved[source]

    def save_settings(self):
        saved = {
            "opacity": self.opacity_slider.Value,
            "theme": list(THEMES)[self.theme_box.SelectedIndex],
            **self.devices,
        }
        try:
            storage.save(SETTINGS_FILE, saved)
        except OSError:
            pass  # not worth interrupting anyone for

    # --- Window ---

    def OnLaunched(self, args):
        super().OnLaunched(args)
        # Once the window has been drawn, get ready for the first search in the background.
        self.root.DispatcherQueue.TryEnqueueWithPriority(
            DispatcherQueuePriority.Low, Thread(target=load_shazam, daemon=True).start
        )

    def before_showing(self):
        self.loading_circle = LoadingCircle(self.cover_area, self.circle_area, self.song_cover)
        self.clip_player = ClipPlayer(self.on_clip_finished)
        self.song_list = history.HistoryList(self.history_list, self.on_delete_song)
        self.devices = {"desktop": "", "microphone": ""}  # names; "" means the first choice
        self.device_boxes = {"desktop": self.desktop_box, "microphone": self.microphone_box}
        self.device_choices = {}
        self.load_settings()

    def on_theme_changed(self, sender, args):
        if self.acrylic:  # otherwise the window has just closed
            super().on_theme_changed(sender, args)
            self.loading_circle.match_theme()

    def on_window_closed(self, sender, args):
        if self.recorder:
            self.recorder.close()
        self.clip_player.stop()
        self.save_timer.Stop()
        self.song_list.stop_drawing()
        self.save_settings()
        super().on_window_closed(sender, args)
