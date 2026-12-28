"""What the window looks like.

Pages are written in XAML, Microsoft's layout language for WinUI.
    x:Name="my_button"   lets you use the control in app.py as self.my_button
    Click="on_my_click"  runs the method called on_my_click in app.py
"""

import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

from settings import COVER_SIZE, DEFAULT_OPACITY, LOGO_FILE, TITLE


def load_logo():
    """Turn the logo's shapes into XAML, so that it takes on the theme's text color."""
    fill = 'Fill="{ThemeResource TextFillColorPrimaryBrush}"'
    shapes = ""
    for shape in ET.parse(LOGO_FILE).iter():
        if shape.get("class") == "cls-1":  # a layer that is hidden in the SVG
            continue
        if shape.tag.endswith("}path"):
            shapes += f'<Path Data="F1 {shape.get("d")}" {fill}/>'
        elif shape.tag.endswith("}polygon"):
            shapes += f'<Polygon Points="{shape.get("points")}" FillRule="Nonzero" {fill}/>'
    return f'<Canvas Width="1000" Height="1000">{shapes}</Canvas>'


def detail_row(label, name):
    """A line about the song. In app.py, self.<name> is its text and self.<name>_row the line."""
    return f"""
        <Grid x:Name="{name}_row">
            <Grid.ColumnDefinitions>
                <ColumnDefinition Width="100"/>
                <ColumnDefinition Width="*"/>
            </Grid.ColumnDefinitions>
            <TextBlock Text="{label}" Foreground="{{ThemeResource TextFillColorSecondaryBrush}}"/>
            <TextBlock x:Name="{name}" Grid.Column="1" FontWeight="SemiBold"
                       TextWrapping="Wrap" MaxLines="2" TextTrimming="CharacterEllipsis"/>
        </Grid>
    """


def device_row(label, name):
    """A dropdown of audio devices. app.py fills it in."""
    return f"""
        <Grid ColumnSpacing="16">
            <TextBlock Text="{label}" VerticalAlignment="Center"/>
            <ComboBox x:Name="{name}" HorizontalAlignment="Right" Width="320"
                      AutomationProperties.Name="{label}"
                      SelectionChanged="on_device_selected"/>
        </Grid>
    """


def open_in_button(menu_placement, menu_events=""):
    """The "Open in" button and its menu. The names in the menu match the ones in links.py."""
    return f"""
        <Button x:Name="open_in_button" CornerRadius="8" HorizontalAlignment="Left"
                AutomationProperties.Name="Open in">
            <StackPanel Orientation="Horizontal" Spacing="12">
                <TextBlock Text="Open in"/>
                <FontIcon Glyph="&#xE712;" FontSize="14" RenderTransformOrigin="0.5,0.5">
                    <FontIcon.RenderTransform>
                        <RotateTransform Angle="90"/>  <!-- stands the three dots upright -->
                    </FontIcon.RenderTransform>
                </FontIcon>
            </StackPanel>
            <Button.Flyout>
                <MenuFlyout Placement="{menu_placement}" {menu_events}>
                    <MenuFlyoutItem Text="Apple Music" Click="on_open_in_click"/>
                    <MenuFlyoutItem Text="Spotify" Click="on_open_in_click"/>
                    <MenuFlyoutItem Text="YouTube" Click="on_open_in_click"/>
                </MenuFlyout>
            </Button.Flyout>
        </Button>
    """


MAIN_PAGE = f"""
<ScrollViewer>
<StackPanel Spacing="20" Margin="0,8,0,0" HorizontalAlignment="Center">

    <Viewbox Width="140" Height="140" AutomationProperties.Name="shazamnt logo">
        {load_logo()}
    </Viewbox>

    <Button x:Name="microphone_button" Content="Listen to microphone"
            Width="280" Height="64" FontSize="16" CornerRadius="12" HorizontalAlignment="Center"
            Click="on_microphone_click"/>
    <Button x:Name="desktop_button" Content="Listen to desktop"
            Width="280" Height="64" FontSize="16" CornerRadius="12" HorizontalAlignment="Center"
            Click="on_desktop_click"/>

    <TextBlock x:Name="status_text" MaxWidth="480" HorizontalAlignment="Center"
               TextAlignment="Center" TextWrapping="Wrap"
               AutomationProperties.LiveSetting="Polite"/>

    <!-- The song that was found: cover on the left, details on the right -->
    <StackPanel Orientation="Horizontal" Spacing="24" HorizontalAlignment="Center">

        <!-- The loading circle, which turns into the album cover (see animations.py) -->
        <Grid x:Name="cover_area" Width="{COVER_SIZE}" Height="{COVER_SIZE}"
              VerticalAlignment="Top" Visibility="Collapsed">
            <Grid x:Name="circle_area"/>
            <Image x:Name="song_cover" Stretch="UniformToFill"
                   ImageOpened="on_cover_loaded" ImageFailed="on_cover_failed"/>

            <!-- Plays a clip. Invisible until the mouse is over the cover. -->
            <Button x:Name="play_button" Width="{COVER_SIZE}" Height="{COVER_SIZE}" CornerRadius="24"
                    BorderThickness="0" Opacity="0" Visibility="Collapsed"
                    Click="on_play_click"
                    PointerEntered="on_cover_hover" PointerExited="on_cover_hover_end"
                    GotFocus="on_play_focus_changed" LostFocus="on_play_focus_changed">
                <Button.OpacityTransition>
                    <ScalarTransition/>  <!-- fades instead of switching -->
                </Button.OpacityTransition>
                <Button.Resources>  <!-- see-through black, in both themes -->
                    <SolidColorBrush x:Key="ButtonBackground" Color="#80000000"/>
                    <SolidColorBrush x:Key="ButtonBackgroundPointerOver" Color="#80000000"/>
                    <SolidColorBrush x:Key="ButtonBackgroundPressed" Color="#A0000000"/>
                </Button.Resources>
                <FontIcon x:Name="play_icon" FontSize="40" Foreground="White"/>
            </Button>
        </Grid>

        <StackPanel x:Name="song_panel" Spacing="8" MaxWidth="300" VerticalAlignment="Center"
                    Visibility="Collapsed">
            <TextBlock x:Name="song_title" FontSize="28" FontWeight="SemiBold"
                       TextWrapping="Wrap" MaxLines="2" TextTrimming="CharacterEllipsis"/>
            {detail_row("Artist", "song_artist")}
            {detail_row("Album", "song_album")}
            {detail_row("Genre", "song_genre")}
            {detail_row("Release Date", "song_released")}

            <Grid Margin="0,4,0,0">{open_in_button("RightEdgeAlignedBottom")}</Grid>
        </StackPanel>
    </StackPanel>

</StackPanel>
</ScrollViewer>
"""

HISTORY_PAGE = """
<ScrollViewer Margin="-8,0">  <!-- room for the highlight around a song -->
<StackPanel>
    <TextBlock x:Name="history_text" Margin="8,0" TextWrapping="Wrap"
               Foreground="{ThemeResource TextFillColorSecondaryBrush}"
               AutomationProperties.LiveSetting="Polite"/>
    <StackPanel x:Name="history_list" Spacing="20"/>
</StackPanel>
</ScrollViewer>
"""

# history.py makes one of these for each date...
HISTORY_DATE = """
<StackPanel xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
            xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" Spacing="4">
    <TextBlock x:Name="date_text" Margin="8,0" FontWeight="SemiBold"/>
    <Border Height="1" Margin="8,4" Background="{ThemeResource DividerStrokeColorDefaultBrush}"/>
    <StackPanel x:Name="day_songs"/>
</StackPanel>
"""

# ...and one of these for each song.
HISTORY_SONG = """
<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
      xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
      Background="Transparent" PointerEntered="on_hover" PointerExited="on_hover_end"
      IsTabStop="True" UseSystemFocusVisuals="True" CornerRadius="8"
      GotFocus="on_focus_changed" LostFocus="on_focus_changed">

    <!-- The highlight and the buttons only show while the mouse is over the song -->
    <Border x:Name="highlight" CornerRadius="8" Opacity="0"
            Background="{ThemeResource SubtleFillColorSecondaryBrush}"/>

    <Grid Padding="8" ColumnSpacing="12">
        <Grid.ColumnDefinitions>
            <ColumnDefinition Width="48"/>
            <ColumnDefinition Width="*"/>
            <ColumnDefinition Width="Auto"/>
        </Grid.ColumnDefinitions>

        <Border Height="48" CornerRadius="6" Background="{ThemeResource ControlFillColorDefaultBrush}">
            <Border CornerRadius="6">
                <Border.Background>
                    <ImageBrush x:Name="row_cover" Stretch="UniformToFill"/>
                </Border.Background>
            </Border>
        </Border>
        <StackPanel Grid.Column="1" VerticalAlignment="Center">
            <TextBlock x:Name="row_title" FontWeight="SemiBold" TextTrimming="CharacterEllipsis"/>
            <TextBlock x:Name="row_details" FontSize="12" TextTrimming="CharacterEllipsis"
                       Foreground="{ThemeResource TextFillColorSecondaryBrush}"/>
        </StackPanel>
        <Grid x:Name="button_area" Grid.Column="2" VerticalAlignment="Center"/>
    </Grid>
</Grid>
"""

# The buttons for a song, which are made when they are first needed.
HISTORY_BUTTONS = f"""
<StackPanel xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
            xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
            Orientation="Horizontal" Spacing="4">
    {open_in_button("BottomEdgeAlignedRight", 'Opened="on_menu_opened" Closed="on_menu_closed"')}
    <Button x:Name="delete_button" Width="36" Height="32" Padding="0"
            Background="Transparent" BorderThickness="0" Click="on_delete_click">
        <FontIcon Glyph="&#xE74D;" FontSize="14"
                  Foreground="{{ThemeResource TextFillColorSecondaryBrush}}"/>  <!-- a trash can -->
    </Button>
</StackPanel>
"""

SETTINGS_PAGE = f"""
<StackPanel Spacing="16">

    <!-- Background opacity: label, slider, number box -->
    <Grid ColumnSpacing="16">
        <Grid.ColumnDefinitions>
            <ColumnDefinition Width="Auto"/>
            <ColumnDefinition Width="*"/>
            <ColumnDefinition Width="80"/>
        </Grid.ColumnDefinitions>

        <TextBlock Grid.Column="0" Text="Background opacity" VerticalAlignment="Center"/>
        <Slider x:Name="opacity_slider" Grid.Column="1" VerticalAlignment="Center"
                Minimum="0" Maximum="100" Value="{DEFAULT_OPACITY}"
                AutomationProperties.Name="Background opacity"
                ValueChanged="on_opacity_slider_changed"/>
        <NumberBox x:Name="opacity_box" Grid.Column="2" VerticalAlignment="Center"
                   Minimum="0" Maximum="100" Value="{DEFAULT_OPACITY}"
                   AutomationProperties.Name="Background opacity value"
                   ValueChanged="on_opacity_box_changed"/>
    </Grid>

    <!-- Theme: label, dropdown -->
    <Grid>
        <TextBlock Text="Theme" VerticalAlignment="Center"/>
        <ComboBox x:Name="theme_box" HorizontalAlignment="Right" MinWidth="120"
                  SelectedIndex="2"
                  AutomationProperties.Name="Theme"
                  SelectionChanged="on_theme_selected">
            <ComboBoxItem Content="Dark"/>
            <ComboBoxItem Content="Light"/>
            <ComboBoxItem Content="System"/>
        </ComboBox>
    </Grid>

    <!-- What to listen to -->
    {device_row("Desktop audio", "desktop_box")}
    {device_row("Microphone", "microphone_box")}

    <!-- History: label, button that asks before clearing -->
    <Grid>
        <TextBlock Text="History" VerticalAlignment="Center"/>
        <Button x:Name="clear_button" Content="Clear history" HorizontalAlignment="Right" MinWidth="120">
            <Button.Flyout>
                <Flyout x:Name="clear_question" Placement="BottomEdgeAlignedRight">
                    <StackPanel Spacing="12">
                        <TextBlock Text="Delete every song from your history?"/>
                        <Button Content="Delete all" HorizontalAlignment="Right"
                                Click="on_clear_history_click"/>
                    </StackPanel>
                </Flyout>
            </Button.Flyout>
        </Button>
    </Grid>

</StackPanel>
"""

# The tabs, from left to right. To add one, write a page above and list it here.
PAGES = {
    "Main": MAIN_PAGE,
    "History": HISTORY_PAGE,
    "Settings": SETTINGS_PAGE,
}


def build_layout():
    """Combine the title, the tab bar and every page into the window's XAML."""
    tabs = ""
    pages = ""
    for number, (name, content) in enumerate(PAGES.items()):
        is_first = number == 0
        tabs += f'<SelectorBarItem Text={quoteattr(name)} IsSelected="{is_first}"/>'
        pages += f"""
            <Grid x:Name="page_{number}" Grid.Row="2" Padding="16"
                  Visibility="{'Visible' if is_first else 'Collapsed'}">
                {content}
            </Grid>
        """

    return f"""
        <Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
              xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
              ActualThemeChanged="on_theme_changed">
            <Grid.RowDefinitions>
                <RowDefinition Height="32"/>    <!-- title bar -->
                <RowDefinition Height="Auto"/>  <!-- tabs -->
                <RowDefinition Height="*"/>     <!-- current page -->
            </Grid.RowDefinitions>

            <TextBlock Grid.Row="0" Text={quoteattr(TITLE)} FontSize="12"
                       Margin="16,0" VerticalAlignment="Center"/>
            <SelectorBar Grid.Row="1" Margin="4,0" SelectionChanged="on_tab_changed">
                {tabs}
            </SelectorBar>
            {pages}
        </Grid>
    """
