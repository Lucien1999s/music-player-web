import os
from yt_dlp import YoutubeDL

# 下載到專案根目錄下的 media/
ROOT = os.path.dirname(os.path.dirname(__file__))
MEDIA_DIR = os.path.join(ROOT, "media")
os.makedirs(MEDIA_DIR, exist_ok=True)

def download_audio(url: str, prefer_mp3: bool = False) -> dict:
    """
    下載 YouTube 連結為「音檔」並回傳中繼資料
    - 預設抓 m4a（避免 ffmpeg 依賴）
    - prefer_mp3=True 時才用 ffmpeg 轉 mp3
    回傳: {id, title, url, duration, ext, filepath, thumbnail}
    """
    outtmpl = os.path.join(MEDIA_DIR, "%(id)s.%(ext)s")

    if prefer_mp3:
        # 需要系統有 ffmpeg；若在雲端，請確保有 ffmpeg 或設定 ffmpeg_location
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            "noplaylist": True,
        }
    else:
        # 不轉檔，優先抓 m4a，盡量避免 ffmpeg 需求
        ydl_opts = {
            "format": "bestaudio[ext=m4a]/bestaudio/best",
            "outtmpl": outtmpl,
            "noplaylist": True,
        }

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    # 轉檔時輸出會固定成 mp3；否則用來源音軌副檔名
    ext = "mp3" if prefer_mp3 else info.get("ext", "m4a")
    filepath = os.path.join(MEDIA_DIR, f"{info['id']}.{ext}")

    meta = {
        "id": info["id"],
        "title": info.get("title", info["id"]),
        "url": info.get("webpage_url", url),
        "duration": info.get("duration", 0),
        "ext": ext,
        "filepath": filepath,
        "thumbnail": info.get("thumbnail"),
    }
    return meta
