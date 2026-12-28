# Querytone

Shazam for Windows. Identifies songs from your desktop audio or your mic.

Saves what you find, plays a preview, and opens songs in Apple Music, Spotify or YouTube.

<p align="center">
  <img src="screenshots/found.png" width="32%" alt="Querytone showing a song it found">
  <img src="screenshots/history.png" width="32%" alt="History tab">
  <img src="screenshots/settings.png" width="32%" alt="Settings tab">
</p>

## Download

`Querytone.exe` from [Releases](../../releases/latest). 64-bit Windows, only tested on 11.

Windows will probably warn you because it isn't signed: More info > Run anyway. The first start is slow.

## Run from source

```
pip install -r requirements.txt
python main.py
```

Needs Python 3.15 and the [Windows App Runtime](https://learn.microsoft.com/windows/apps/windows-app-sdk/downloads) 2.6 or a newer 2.x. `python build.py` makes the exe.

## Notes

Unofficial, not affiliated with Shazam or Apple. It could break if Shazam changes something.

Only an audio fingerprint gets sent to Shazam. History and settings stay in `%LOCALAPPDATA%\querytone`.

Uses [ShazamIO](https://github.com/shazamio/ShazamIO), [win32more](https://github.com/ynkdir/py-win32more), [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch) and [PyInstaller](https://pyinstaller.org). The exe includes parts of Microsoft's Windows App SDK, under [Microsoft's license](https://www.nuget.org/packages/Microsoft.WindowsAppSDK.Runtime/2.6.5).

Free to use, change and share, just keep the credit ([MIT license](LICENSE)).
