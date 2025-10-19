from .db import init_db, add_track, list_tracks, delete_track, update_order, get_track
from .downloader import download_audio

def bootstrap():
    init_db()

def add_url(url: str, prefer_mp3: bool = False) -> dict:
    meta = download_audio(url, prefer_mp3=prefer_mp3)
    return add_track(meta)

def get_playlist() -> list[dict]:
    return list_tracks()

def set_order(ids: list[str]) -> None:
    update_order(ids)

def remove_track(track_id: str) -> None:
    delete_track(track_id)

def get_track_by_id(track_id: str) -> dict | None:
    return get_track(track_id)
