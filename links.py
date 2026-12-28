"""Links for a song: the "Open in" menu's music services, and the clip to play."""

from urllib.parse import quote


def make_links(song):
    """Return a web address for each service. The names match the menu in pages.py."""
    search = quote(f"{song.get('title', '')} {song.get('subtitle', '')}".strip(), safe="")
    return {
        # Shazam only knows the song's own page on Apple Music, so the others are searches.
        "Apple Music": find_apple_music(song) or f"https://music.apple.com/search?term={search}",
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
