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


IDENTIFY_PAGE = f"""
<Grid MaxHeight="600" RowSpacing="20">  <!-- stays in the middle of taller windows -->
    <Grid.RowDefinitions>
        <RowDefinition Height="*"/>     <!-- logo: shrinks to make room for the rest -->
        <RowDefinition Height="Auto"/>  <!-- everything else -->
    </Grid.RowDefinitions>

    <Viewbox MaxHeight="140" AutomationProperties.Name="Querytone logo">
        {load_logo()}
    </Viewbox>

<StackPanel Grid.Row="1" Spacing="20" HorizontalAlignment="Center">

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
    <StackPanel Orientation="Horizontal" Spacing="24" HorizontalAlignment="Center"
                MinHeight="230">  <!-- keeps the space, so that nothing moves when a song appears -->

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
</Grid>
"""

HISTORY_PAGE = """
<ScrollViewer Margin="-8,0">  <!-- room for the highlight around a song -->
<Grid>
<Grid.ColumnDefinitions>
    <ColumnDefinition MaxWidth="1000"/>  <!-- in wide windows, stops here -->
</Grid.ColumnDefinitions>
<StackPanel>
    <TextBlock x:Name="history_text" Margin="8,0" TextWrapping="Wrap"
               Foreground="{ThemeResource TextFillColorSecondaryBrush}"
               AutomationProperties.LiveSetting="Polite"/>
    <StackPanel x:Name="history_list" Spacing="20"/>
</StackPanel>
</Grid>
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

def settings_group(title, *rows):
    """A heading with a card under it. The rows are made with settings_row."""
    line = '<Border Height="1" Background="{ThemeResource DividerStrokeColorDefaultBrush}"/>'
    return f"""
        <StackPanel Spacing="8">
            <TextBlock Text="{title}" FontWeight="SemiBold"/>
            <Border CornerRadius="8" BorderThickness="1"
                    Background="{{ThemeResource CardBackgroundFillColorDefaultBrush}}"
                    BorderBrush="{{ThemeResource CardStrokeColorDefaultBrush}}">
                <StackPanel>{line.join(rows)}</StackPanel>
            </Border>
        </StackPanel>
    """


def settings_row(label, control):
    """A label on the left, with its control on the right."""
    return f"""
        <Grid Padding="16,12" ColumnSpacing="16">
            <Grid.ColumnDefinitions>
                <ColumnDefinition Width="*"/>
                <ColumnDefinition Width="Auto"/>
            </Grid.ColumnDefinitions>
            <TextBlock Text="{label}" VerticalAlignment="Center" TextWrapping="Wrap"/>
            <Grid Grid.Column="1">{control}</Grid>
        </Grid>
    """


THEME = """
<ComboBox x:Name="theme_box" Width="320" SelectedIndex="2"
          AutomationProperties.Name="Theme" SelectionChanged="on_theme_selected">
    <ComboBoxItem Content="Dark"/>
    <ComboBoxItem Content="Light"/>
    <ComboBoxItem Content="System"/>
</ComboBox>
"""

OPACITY = f"""
<Grid Width="320" ColumnSpacing="16">
    <Grid.ColumnDefinitions>
        <ColumnDefinition Width="*"/>
        <ColumnDefinition Width="72"/>
    </Grid.ColumnDefinitions>
    <Slider x:Name="opacity_slider" VerticalAlignment="Center"
            Minimum="0" Maximum="100" Value="{DEFAULT_OPACITY}"
            AutomationProperties.Name="Background opacity"
            ValueChanged="on_opacity_slider_changed"/>
    <NumberBox x:Name="opacity_box" Grid.Column="1" VerticalAlignment="Center"
               Minimum="0" Maximum="100" Value="{DEFAULT_OPACITY}"
               AutomationProperties.Name="Background opacity value"
               ValueChanged="on_opacity_box_changed"/>
</Grid>
"""

# app.py fills in these two with the devices that are connected.
DESKTOP_AUDIO = """
<ComboBox x:Name="desktop_box" Width="320" AutomationProperties.Name="Desktop audio"
          SelectionChanged="on_device_selected"/>
"""
MICROPHONE = """
<ComboBox x:Name="microphone_box" Width="320" AutomationProperties.Name="Microphone"
          SelectionChanged="on_device_selected"/>
"""

CLEAR_HISTORY = """
<Button x:Name="clear_button" Content="Clear history">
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
"""

SETTINGS_PAGE = f"""
<ScrollViewer>
<Grid>
<Grid.ColumnDefinitions>
    <ColumnDefinition MaxWidth="1000"/>  <!-- in wide windows, stops here -->
</Grid.ColumnDefinitions>
<StackPanel Spacing="24">
    {settings_group(
        "Appearance",
        settings_row("Theme", THEME),
        settings_row("Background opacity", OPACITY),
    )}
    {settings_group(
        "Audio",
        settings_row("Desktop audio", DESKTOP_AUDIO),
        settings_row("Microphone", MICROPHONE),
    )}
    {settings_group(
        "History",
        settings_row("Songs you've found", CLEAR_HISTORY),
    )}
</StackPanel>
</Grid>
</ScrollViewer>
"""

# The tabs, from left to right. To add one, write a page above and list it here.
PAGES = {
    "Identify": IDENTIFY_PAGE,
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
              ActualThemeChanged="on_theme_changed" SizeChanged="on_size_changed">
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
