from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import html
import re

from fetchtune import Resolver, ResolverError
from fetchtune.providers.spotify import SpotifyProvider
from yt_dlp import YoutubeDL

from app.services.youtube import _thumbnail_from_info


class FetchTuneMetadataError(RuntimeError):
    pass


def get_spotify_track_metadata(track_id: str) -> dict[str, Any]:
    spotify_url = f"https://open.spotify.com/track/{track_id}"
    resolver = Resolver(
        providers=[SpotifyProvider()],
        enrichment=False,
    )

    try:
        track = resolver.resolve(spotify_url)
    except ResolverError as exc:
        raise FetchTuneMetadataError(
            "Não foi possível consultar os metadados da faixa no Spotify."
        ) from exc

    title = getattr(track, "title", None)
    if not isinstance(title, str) or not title.strip():
        raise FetchTuneMetadataError(
            "O FetchTune retornou metadados incompletos para a faixa."
        )

    raw_artists = getattr(track, "artist_names", [])
    artists = [
        artist.strip()
        for artist in raw_artists
        if isinstance(artist, str) and artist.strip()
    ] if isinstance(raw_artists, list) else []
    if not artists:
        raise FetchTuneMetadataError(
            "O FetchTune não encontrou o artista da faixa."
        )

    album = getattr(track, "album", None)
    album_name = getattr(album, "name", None)
    cover_url = getattr(track, "cover_url", None)
    duration_ms = getattr(track, "duration_ms", None)
    duration = (
        duration_ms // 1000
        if isinstance(duration_ms, int)
        and not isinstance(duration_ms, bool)
        and duration_ms >= 0
        else None
    )
    search_query = f"{title.strip()} {' '.join(artists)}"

    return {
        "title": title.strip(),
        "artists": artists,
        "album": album_name if isinstance(album_name, str) else None,
        "thumbnail": cover_url if isinstance(cover_url, str) else None,
        "duration": duration,
        "spotify_url": spotify_url,
        "youtube_search_url": (
            "https://www.youtube.com/results?"
            f"{urlencode({'search_query': search_query})}"
        ),
    }


def get_spotify_playlist_metadata(playlist_id: str) -> dict[str, Any]:
    """Read the playlist embed, then resolve every listed track with FetchTune."""
    playlist_url = f"https://open.spotify.com/playlist/{playlist_id}"
    embed_url = f"https://open.spotify.com/embed/playlist/{playlist_id}"
    request = Request(
        embed_url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            page = response.read().decode("utf-8", errors="replace")
    except Exception as exc:
        raise FetchTuneMetadataError(
            "Não foi possível consultar os metadados da playlist no Spotify."
        ) from exc

    page = html.unescape(page).replace(r"\/", "/")
    title_match = re.search(r'"name"\s*:\s*"((?:[^"\\]|\\.)*)"', page)
    title = "Playlist do Spotify"
    if title_match:
        try:
            import json
            title = json.loads(f'"{title_match.group(1)}"').strip() or title
        except (ValueError, TypeError):
            pass
    track_ids = list(dict.fromkeys(re.findall(
        r'(?:spotify(?::|%3[Aa])track(?::|%3[Aa])|/track/)([A-Za-z0-9]{22})',
        page,
    )))
    if not track_ids:
        raise FetchTuneMetadataError(
            "O Spotify não retornou faixas disponíveis para esta playlist."
        )
    tracks = [get_spotify_track_metadata(track_id) for track_id in track_ids]
    first_track = tracks[0]
    first_title = first_track.get("title")
    first_artists = first_track.get("artists")
    thumbnail = None
    if isinstance(first_title, str) and isinstance(first_artists, list):
        artist_names = [artist for artist in first_artists if isinstance(artist, str)]
        if artist_names:
            try:
                with YoutubeDL(
                    {"quiet": True, "no_warnings": True, "extract_flat": True}
                ) as youtube_dl:
                    search_result = youtube_dl.extract_info(
                        f"ytsearch1:{first_title} {' '.join(artist_names)}",
                        download=False,
                    )
                entries = search_result.get("entries") if isinstance(search_result, dict) else None
                first_result = next(
                    (entry for entry in entries or [] if isinstance(entry, dict)),
                    None,
                )
                if first_result:
                    thumbnail = _thumbnail_from_info(first_result)
            except Exception:
                pass
    return {
        "title": title,
        "thumbnail": thumbnail,
        "item_count": len(tracks),
        "is_playlist": True,
        "spotify_url": playlist_url,
        "tracks": tracks,
    }
