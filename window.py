"""The window itself: title bar, tabs, blurred background and theme."""

from ctypes import sizeof

from win32more import appsdk

appsdk.initialize()  # must run before the WinUI imports below

from win32more.Microsoft.UI.Composition import ICompositionSupportsSystemBackdrop
from win32more.Microsoft.UI.Composition.SystemBackdrops import (
    DesktopAcrylicController,
    SystemBackdropConfiguration,
    SystemBackdropTheme,
)
from win32more.Microsoft.UI.Xaml import ElementTheme, Visibility, Window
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
from settings import DEFAULT_OPACITY, HEIGHT, ICON_FILE, TITLE, WIDTH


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
        self.resize_window(WIDTH, HEIGHT)
        self.before_showing()
        self.apply_theme()
        self.window.Activate()

    def before_showing(self):
        """Runs once the controls exist, just before the window appears. Used by app.py."""

    def resize_window(self, width, height):
        # Windows expects physical pixels, so allow for display scaling.
        scale = GetDpiForWindow(self.window.AppWindow.Id.Value) / 96
        self.window.AppWindow.Resize(SizeInt32(round(width * scale), round(height * scale)))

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
