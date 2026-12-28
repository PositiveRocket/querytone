"""Links for a song: the "Open in" menu's music services, and the clip to play."""

import webbrowser
from urllib.parse import quote


def open_in(service, title, artist, apple_music=None):
    """Open a song in the browser. The names of the services match the menu in pages.py."""
    webbrowser.open(make_links(title, artist, apple_music)[service])


def make_links(title, artist, apple_music):
    search = quote(f"{title} {artist}", safe="")
    return {
        # Shazam only knows the song's own page on Apple Music, so the others are searches.
        "Apple Music": apple_music or f"https://music.apple.com/search?term={search}",
        "Spotify": f"https://open.spotify.com/search/{search}",
        "YouTube": f"https://www.youtube.com/results?search_query={search}",
    }


def find_clip(song):
    """Return the address of a short clip of the song, or None if Shazam didn't give one."""
    for action in song.get("hub", {}).get("actions", []):
        link = action.get("uri", "")
        if link.startswith("https://"):
            return link
    return None


def find_apple_music(song):
    """Return the song's page on Apple Music, or None if Shazam didn't give one."""
    for option in song.get("hub", {}).get("options", []):
        for action in option.get("actions", []):
            link = action.get("uri", "")
            if link.startswith("https://music.apple.com/"):
                return link.split("&")[0]  # leave out Shazam's tracking codes
    return None
