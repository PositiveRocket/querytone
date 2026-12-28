"""Recording audio and asking Shazam what song it is."""

import asyncio
import io
import wave
from array import array

import pyaudiowpatch as pyaudio
from win32more.Windows.Networking.Connectivity import NetworkConnectivityLevel, NetworkInformation

from settings import SAMPLE_SECONDS, SHAZAM_TIMEOUT


SILENCE = 10  # sound this quiet is ignored; the loudest possible is 32768
LOOPBACK = " [Loopback]"  # added to the names of speakers and headphones we can record


def find_devices(audio, source):
    """Return the devices for "microphone" or "desktop", as {name: details}."""
    wasapi = audio.get_host_api_info_by_type(pyaudio.paWASAPI)["index"]  # Windows' own audio system
    devices = {}
    for number in range(audio.get_device_count()):
        device = audio.get_device_info_by_index(number)
        is_desktop = device["isLoopbackDevice"]
        if (
            device["hostApi"] == wasapi
            and device["maxInputChannels"] > 0
            and is_desktop == (source == "desktop")
        ):
            devices[device["name"].removesuffix(LOOPBACK)] = device
    return devices


def list_device_names():
    """Return the names of the connected devices, as {"desktop": [...], "microphone": [...]}."""
    sources = ["desktop", "microphone"]
    try:
        with pyaudio.PyAudio() as audio:
            return {source: list(find_devices(audio, source)) for source in sources}
    except OSError:  # Windows has no working audio
        return {source: [] for source in sources}


def choose_devices(audio, source, name):
    """Return the devices to record. Without a name, this chooses automatically.

    For the desktop, that is every speaker and headphone, as music isn't always sent to
    the one set as default in Windows. That one comes first.
    """
    if name:
        device = find_devices(audio, source).get(name)
        if not device:
            raise LookupError(f"{name} isn't connected. You can change it in Settings.")
        return [device]
    if source == "microphone":
        return [audio.get_default_wasapi_device(d_in=True)]

    devices = list(find_devices(audio, source).values())
    try:
        default = audio.get_default_wasapi_loopback()["index"]
    except (OSError, LookupError):  # there is no default
        return devices
    return sorted(devices, key=lambda device: device["index"] != default)


class Recorder:
    """Records the microphone, or whatever the PC is playing, into memory."""

    def __init__(self, source, device_name=""):
        self.audio = pyaudio.PyAudio()
        self.recordings = []
        problem = LookupError("no device was found.")
        try:
            for device in choose_devices(self.audio, source, device_name):
                try:
                    self.recordings.append(Recording(self.audio, device))
                except OSError as error:  # the other devices may still work
                    problem = error
            if not self.recordings:
                raise problem
        except Exception:
            self.audio.terminate()
            raise

    def latest_audio(self):
        """Return the last few seconds of each device that made a sound, as WAV files."""
        return [wav for recording in self.recordings if (wav := recording.latest_audio())]

    def close(self):
        if self.audio:
            for recording in self.recordings:
                recording.stream.close()
            self.audio.terminate()
            self.audio = None


class Recording:
    """The sound from one device."""

    def __init__(self, audio, device):
        self.chunks = []
        self.channels = device["maxInputChannels"]
        self.rate = int(device["defaultSampleRate"])
        self.stream = audio.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.rate,
            input=True,
            input_device_index=device["index"],
            stream_callback=self.on_audio,
        )

    def on_audio(self, data, frame_count, time_info, status):
        self.chunks.append(data)
        return None, pyaudio.paContinue

    def latest_audio(self):
        """Return the last few seconds as a WAV file, or None if there was only silence."""
        bytes_per_second = self.rate * self.channels * 2  # 16-bit audio
        sound = b"".join(self.chunks)[-SAMPLE_SECONDS * bytes_per_second :]
        # Checking some of the samples is enough. Idle devices can make a faint noise.
        samples = array("h", sound)[::11]
        if not samples or max(max(samples), -min(samples)) <= SILENCE:
            return None

        file = io.BytesIO()
        with wave.open(file, "wb") as wav:
            wav.setnchannels(self.channels)
            wav.setsampwidth(2)
            wav.setframerate(self.rate)
            wav.writeframes(sound)
        return file.getvalue()


def is_offline():
    network = NetworkInformation.GetInternetConnectionProfile()
    levels = [NetworkConnectivityLevel.None_, NetworkConnectivityLevel.LocalAccess]
    return not network or network.GetNetworkConnectivityLevel() in levels


def get_details(song):
    """Return the song's title, artist, album, genre and release date. Unknown ones are ""."""
    more = {}
    for section in song.get("sections", []):
        for item in section.get("metadata", []):
            more[item.get("title")] = item.get("text")
    return {
        "title": song.get("title") or "Unknown title",
        "artist": song.get("subtitle") or "Unknown artist",
        "album": more.get("Album") or "",
        "genre": song.get("genres", {}).get("primary") or "",
        "released": more.get("Released") or "",
    }


def load_shazam():
    """Load the Shazam package. It takes a moment, so this isn't done until it's needed."""
    from shazamio import Shazam

    return Shazam


def find_song(wav):
    """Ask Shazam about a recording. Returns the song's details, or None if there is no match.

    Only an audio fingerprint is sent, not the recording itself.
    """

    async def ask_shazam():
        async with load_shazam()() as shazam:
            return await asyncio.wait_for(shazam.recognize(wav), SHAZAM_TIMEOUT)

    return asyncio.run(ask_shazam()).get("track")
