"""The window itself: title bar, tabs, blurred background and theme."""

import os
import sys
from ctypes import sizeof

# Load win32more's lists of Windows features only once they're used. There are hundreds, which
# would add about half a second to starting the app.
FEATURES = "win32more.Microsoft.", "win32more.Windows."
sys.set_lazy_imports("all")
sys.set_lazy_imports_filter(lambda importer, *_: importer.startswith(FEATURES))

from win32more import appsdk

IS_BUILT = hasattr(sys, "_MEIPASS")
if IS_BUILT:
    # The built app comes with its own Windows App Runtime (see build.py), unpacked in this folder.
    # The runtime ignores the folder unless it's also told which process that is for.
    os.environ["MICROSOFT_WINDOWSAPPRUNTIME_BASE_DIRECTORY"] = sys._MEIPASS + os.sep
    os.environ["MICROSOFT_WINDOWSAPPRUNTIME_BASE_DIRECTORY_PID"] = str(os.getpid())

try:
    appsdk.initialize()  # must run before the WinUI imports below
except appsdk.RuntimeNotFoundError as error:
    error.show_dialog()  # offers to download the Windows App Runtime
    sys.exit(1)

from win32more.Microsoft.UI.Composition import ICompositionSupportsSystemBackdrop
from win32more.Microsoft.UI.Composition.SystemBackdrops import (
    DesktopAcrylicController,
    SystemBackdropConfiguration,
    SystemBackdropTheme,
)
from win32more.Microsoft.UI.Windowing import DisplayArea, DisplayAreaFallback, OverlappedPresenter
from win32more.Microsoft.UI.Xaml import ElementTheme, Visibility, Window
from win32more.Microsoft.Windows.ApplicationModel.Resources import ResourceManager
from win32more.Windows.Graphics import SizeInt32
from win32more.Windows.System import DispatcherQueueController
from win32more.Windows.UI import Color
from win32more.Windows.Win32.System.WinRT import (
    DQTAT_COM_NONE,
    DQTYPE_THREAD_CURRENT,
    CreateDispatcherQueueController,
    DispatcherQueueOptions,
)
from win32more.Windows.Win32.UI.HiDpi import GetDpiForWindow
from win32more.winui3 import XamlApplication, XamlLoader

from pages import PAGES, build_layout
from settings import DEFAULT_OPACITY, HEIGHT, ICON_FILE, MIN_HEIGHT, MIN_WIDTH, TITLE, WIDTH


class AppWindow(XamlApplication):
    def OnLaunched(self, args):
        """Runs once when the app starts."""
        self.window = Window()
        self.window.Title = TITLE
        self.window.AppWindow.SetIcon(str(ICON_FILE))
        self.window.ExtendsContentIntoTitleBar = True
        self.window.Closed += self.on_window_closed

        self.root = XamlLoader.Load(self, build_layout())
        self.window.Content = self.root

        self.acrylic = None
        self.opacity = DEFAULT_OPACITY
        self.create_dispatcher_queue()
        self.set_minimum_size()
        self.resize_window(WIDTH, HEIGHT)
        self.before_showing()
        self.apply_theme()
        self.window.Activate()

    def OnResourceManagerRequested(self, sender, args):
        """Tells WinUI where the look of its controls is stored."""
        if not IS_BUILT:
            return super().OnResourceManagerRequested(sender, args)
        manager = ResourceManager()  # reads resources.pri from the folder set above
        manager.ResourceNotFound += self.OnResourceNotFound
        args.CustomResourceManager = manager

    def before_showing(self):
        """Runs once the controls exist, just before the window appears. Used by app.py."""

    def get_scale(self):
        """The display scaling: 1.5 means 150%. Windows expects sizes in physical pixels."""
        return GetDpiForWindow(self.window.AppWindow.Id.Value) / 96

    def resize_window(self, width, height):
        """Resize the window, but keep it small enough for the screen."""
        screen = DisplayArea.GetFromWindowId(self.window.AppWindow.Id, DisplayAreaFallback.Nearest)
        width = min(round(width * self.get_scale()), screen.WorkArea.Width)
        height = min(round(height * self.get_scale()), screen.WorkArea.Height)
        self.window.AppWindow.Resize(SizeInt32(width, height))

    def set_minimum_size(self):
        self.minimum_scale = self.get_scale()
        presenter = self.window.AppWindow.Presenter.as_(OverlappedPresenter)
        presenter.PreferredMinimumWidth = round(MIN_WIDTH * self.get_scale())
        presenter.PreferredMinimumHeight = round(MIN_HEIGHT * self.get_scale())

    def on_size_changed(self, sender, args):
        if self.minimum_scale != self.get_scale():  # moved to a screen with other scaling
            self.set_minimum_size()

    def on_tab_changed(self, sender, args):
        selected = str(sender.SelectedItem.Text)
        for number, name in enumerate(PAGES):
            page = getattr(self, f"page_{number}")
            page.Visibility = Visibility.Visible if name == selected else Visibility.Collapsed

    def on_theme_changed(self, sender, args):
        """Runs when the theme changes, from the dropdown or from Windows itself."""
        self.apply_theme()

    def on_window_closed(self, sender, args):
        self.acrylic.Close()
        self.acrylic = None

    def apply_theme(self):
        dark = self.root.ActualTheme == ElementTheme.Dark
        self.create_background(dark)
        self.color_window_buttons(dark)

    def create_background(self, dark):
        """Create the blurred background, using Windows' own Acrylic material."""
        # Acrylic only loads its theme colors when first attached, so replace the old one.
        if self.acrylic:
            self.acrylic.Close()

        config = SystemBackdropConfiguration()
        config.Theme = SystemBackdropTheme.Dark if dark else SystemBackdropTheme.Light
        config.IsInputActive = True  # keep the blur when the window loses focus

        self.acrylic = DesktopAcrylicController()
        self.acrylic.SetSystemBackdropConfiguration(config)
        self.acrylic.AddSystemBackdropTarget(self.window.as_(ICompositionSupportsSystemBackdrop))
        self.set_background_opacity(self.opacity)

    def set_background_opacity(self, percent):
        self.opacity = percent
        # Windows has no setting for the blur strength, only for the tint over it.
        if self.acrylic:
            self.acrylic.TintOpacity = percent / 100
            self.acrylic.LuminosityOpacity = percent / 100

    def color_window_buttons(self, dark):
        """Make the minimize, maximize and close buttons match the theme."""
        shade = 255 if dark else 0  # white on dark, black on light
        solid = Color(A=255, R=shade, G=shade, B=shade)
        gray = Color(A=255, R=128, G=128, B=128)

        title_bar = self.window.AppWindow.TitleBar
        title_bar.ButtonForegroundColor = solid
        title_bar.ButtonHoverForegroundColor = solid
        title_bar.ButtonPressedForegroundColor = gray
        title_bar.ButtonInactiveForegroundColor = gray
        title_bar.ButtonHoverBackgroundColor = Color(A=24, R=shade, G=shade, B=shade)
        title_bar.ButtonPressedBackgroundColor = Color(A=12, R=shade, G=shade, B=shade)

    def create_dispatcher_queue(self):
        """Acrylic needs a Windows dispatcher queue to exist on this thread."""
        options = DispatcherQueueOptions(
            dwSize=sizeof(DispatcherQueueOptions),
            threadType=DQTYPE_THREAD_CURRENT,
            apartmentType=DQTAT_COM_NONE,
        )
        self.dispatcher_queue = DispatcherQueueController(own=True)
        CreateDispatcherQueueController(options, self.dispatcher_queue)
