<div align="center">

<img src="screenshots/icon.png" width="96" alt="">

# Querytone

**Find out what song is playing on your PC.**

A small Windows app that identifies music from your speakers or your microphone.

<img src="screenshots/found.png" width="420" alt="Querytone showing a song it found, with its album cover, artist, album, genre and release date">

</div>

## What it does

- **Listens to your PC or your microphone.** Name a song in a video, game or stream, or one playing in the room.
- **Shows the details:** cover, title, artist, album, genre and release date.
- **Plays a short clip**, when there is one, so you can check it's the right song.
- **Opens the song** in Apple Music, Spotify or YouTube.
- **Remembers what you found**, sorted by date. You can delete single songs or clear the whole list.
- **Looks at home on Windows**, with a blurred background and light and dark themes.

There are no accounts, ads or recommendations.

| History | Settings |
| :---: | :---: |
| <img src="screenshots/history.png" width="380" alt="The History tab, listing found songs by date"> | <img src="screenshots/settings.png" width="380" alt="The Settings tab, with theme, background opacity and audio device choices"> |

## Download

Get `Querytone.exe` from the [latest release](../../releases/latest) and open it. There's nothing to install.

You need 64-bit Windows and an internet connection. Querytone is developed on Windows 11 and hasn't been tested on Windows 10.

- **"Windows protected your PC"** may appear because the app isn't signed. Click **More info**, then **Run anyway**.
- **The first start can take about 10 seconds.** After that it takes a few seconds.

## How to use it

1. Play some music.
2. Click **Listen to desktop** for sound from your PC, or **Listen to microphone** for sound around you.
3. Wait a few seconds for the song to show up.

If nothing is found, try a louder or clearer part of the song. If the wrong device is being used, pick another one under **Settings > Audio**.

## Privacy

- Querytone only listens after you click a button, and stops when it finds a song, gives up or you click **Stop listening**.
- Recordings aren't saved. To identify a song, a fingerprint of the sound is sent to Shazam, not the recording itself.
- Covers and clips are loaded from the internet.
- Your history, settings and error log stay on your PC, in `%LOCALAPPDATA%\querytone`. Delete that folder to remove them.

## Run it from the code

You need Python (made with 3.15) and the [Windows App Runtime](https://learn.microsoft.com/windows/apps/windows-app-sdk/downloads) 2.6 or a newer 2.x version.

```
pip install -r requirements.txt
python main.py
```

To build `build\Querytone.exe`, which includes Python and the runtime:

```
python build.py
```

The first build downloads its tools and takes a few minutes. The top of [main.py](main.py) explains what each file is for.

## Good to know

Querytone is an unofficial project. It isn't made or endorsed by Shazam or Apple, and it relies on an unofficial way of reaching Shazam, so searches could stop working if Shazam changes something.

## Credits

- [ShazamIO](https://github.com/shazamio/ShazamIO) for talking to Shazam
- [win32more](https://github.com/ynkdir/py-win32more) for using WinUI 3 from Python
- [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch) for recording what the PC plays
- [PyInstaller](https://pyinstaller.org) for building the exe

The built app includes parts of Microsoft's Windows App SDK, which are covered by [Microsoft's own license](https://www.nuget.org/packages/Microsoft.WindowsAppSDK.Runtime/2.6.5).
