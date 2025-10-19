import os
import random
import base64
import streamlit as st

from src.logic import (
    bootstrap,
    add_url,
    get_playlist,
    set_order,
    remove_track,
    get_track_by_id,
)

# -------------------- 基本設定 --------------------
st.set_page_config(page_title="Music Player", page_icon="🎵", layout="wide")
bootstrap()

# 小樣式：緊湊、單行標題、當前曲目高亮
st.markdown(
    """
    <style>
      .block-container {padding-top: 1rem; padding-bottom: 2rem;}
      .row {padding:.35rem .25rem; border-bottom:1px solid rgba(255,255,255,0.08);}
      .title-clip {white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
      .now {background:rgba(255,255,255,0.04); border-radius:.5rem; padding:.5rem .75rem; margin-bottom:.75rem;}
      .btn-sm button {padding:.25rem .5rem; font-size:.9rem;}
      .pill {display:inline-block; padding:.125rem .5rem; border-radius:999px; background:rgba(255,255,255,0.08); font-size:.8rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------- 簡易登入 --------------------
if "authorized" not in st.session_state:
    st.session_state.authorized = False
if not st.session_state.authorized:
    st.title("🔒 Music Player")
    pwd = st.text_input("Password", type="password", placeholder="ting")
    if st.button("登入"):
        st.session_state.authorized = (pwd == "ting")
        st.rerun()
    st.stop()

# -------------------- 播放狀態 --------------------
ss = st.session_state
ss.setdefault("current_id", None)
ss.setdefault("shuffle", False)
ss.setdefault("repeat", "off")   # off | one | all
ss.setdefault("play_nonce", 0)   # 每次點擊播放/上下首時 +1，用來強制重建播放器

def _mime(ext: str) -> str | None:
    m = {"mp3": "audio/mpeg", "m4a": "audio/mp4", "webm": "audio/webm", "ogg": "audio/ogg", "opus": "audio/ogg"}
    return m.get((ext or "").lower())

def _idx_of(tid: str | None, items: list[dict]) -> int:
    if not tid: return -1
    for i, t in enumerate(items):
        if t["id"] == tid:
            return i
    return -1

def _b64_player(track: dict):
    """把檔案讀進 memory，使用 <audio autoplay>，確保一點即播。"""
    mime = _mime(track.get("ext")) or "audio/mpeg"
    with open(track["filepath"], "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    loop_attr = "loop" if ss.repeat == "one" else ""
    key = f"ap{ss.play_nonce}"  # 每次點擊都不同，強制重建
    html = f"""
    <audio id="{key}" controls {loop_attr} autoplay style="width:100%;">
      <source src="data:{mime};base64,{b64}" type="{mime}">
    </audio>
    <script>
      const a = document.getElementById("{key}");
      if (a) {{
        a.currentTime = 0;
        a.play().catch(()=>{{}});
      }}
    </script>
    """
    st.components.v1.html(html, height=66)

def _bump():
    ss.play_nonce += 1

def _play_if_empty(playlist: list[dict]):
    if not playlist: return
    if not ss.current_id:
        ss.current_id = (random.choice([t["id"] for t in playlist]) if ss.shuffle else playlist[0]["id"])
    _bump()

def _next_track(playlist: list[dict]):
    if not playlist: return
    if ss.shuffle:
        ids = [t["id"] for t in playlist]
        if ss.current_id in ids and len(ids) > 1:
            ids.remove(ss.current_id)
        ss.current_id = random.choice(ids); _bump(); return
    cur = _idx_of(ss.current_id, playlist)
    if cur == -1:
        ss.current_id = playlist[0]["id"]; _bump(); return
    nxt = cur + 1
    if nxt >= len(playlist):
        nxt = 0 if ss.repeat == "all" else cur
    ss.current_id = playlist[nxt]["id"]; _bump()

def _prev_track(playlist: list[dict]):
    if not playlist: return
    if ss.shuffle:
        ss.current_id = random.choice([t["id"] for t in playlist]); _bump(); return
    cur = _idx_of(ss.current_id, playlist)
    if cur == -1:
        ss.current_id = playlist[-1]["id"]; _bump(); return
    prv = cur - 1
    if prv < 0:
        prv = len(playlist) - 1 if ss.repeat == "all" else 0
    ss.current_id = playlist[prv]["id"]; _bump()

# -------------------- Sidebar（精簡控制） --------------------
with st.sidebar:
    st.header("播放設定")
    ss.shuffle = st.toggle("隨機播放", value=ss.shuffle)
    ss.repeat = st.radio("循環", ["off","one","all"], index=["off","one","all"].index(ss.repeat), horizontal=True)

# -------------------- Header + 新增連結 --------------------
st.title("🎵 Music Player")

c1, c2 = st.columns([5, 1])
with c1:
    new_url = st.text_input("貼上 YouTube 連結", placeholder="https://www.youtube.com/watch?v=...")
with c2:
    if st.button("新增", use_container_width=True):
        if new_url.strip():
            try:
                with st.spinner("下載中…"):
                    track = add_url(new_url.strip(), prefer_mp3=False)
                ss.current_id = track["id"]; _bump()
                st.rerun()
            except Exception as e:
                st.error(f"新增失敗：{e}")

# 取歌單
playlist = get_playlist()

# -------------------- 控制列 --------------------
b1, b2, b3 = st.columns([1, 1, 1])
with b1:
    if st.button("⏮️ 上一首", use_container_width=True):
        _prev_track(playlist); st.rerun()
with b2:
    if st.button("▶️ 播放", use_container_width=True):
        _play_if_empty(playlist); st.rerun()
with b3:
    if st.button("⏭️ 下一首", use_container_width=True):
        _next_track(playlist); st.rerun()

st.divider()

# -------------------- Now Playing（自動播放播放器） --------------------
current = get_track_by_id(ss.current_id) if ss.current_id else None
if current:
    st.markdown(
        f"<div class='now'><span class='pill'>Now Playing</span> "
        f"<span style='margin-left:.5rem' class='title-clip'>{current['title']}</span></div>",
        unsafe_allow_html=True,
    )
    _b64_player(current)   # 核心：自動播放
else:
    st.caption("尚未選擇歌曲。")

# -------------------- 歌單（單一區塊） --------------------
st.subheader("歌單")

if not playlist:
    st.caption("歌單為空，請先新增連結。")
else:
    for idx, t in enumerate(playlist):
        is_now = (t["id"] == (current["id"] if current else None))
        row = st.container()
        with row:
            c1, c2, c3, c4, c5 = st.columns([0.10, 0.08, 0.60, 0.11, 0.11])
            with c1:
                st.write(f"{idx+1:02d}")
            with c2:
                if st.button("▶", key=f"play_{t['id']}", help="播放", use_container_width=True):
                    ss.current_id = t["id"]; _bump(); st.rerun()
            with c3:
                mark = "  • 正在播放" if is_now else ""
                st.markdown(f"<div class='title-clip'>{t['title']}{mark}</div>", unsafe_allow_html=True)
            with c4:
                up_dis = (idx == 0)
                if st.button("↑", key=f"up_{t['id']}", disabled=up_dis, use_container_width=True):
                    new_ids = [x["id"] for x in playlist]
                    j = idx - 1
                    new_ids[idx], new_ids[j] = new_ids[j], new_ids[idx]
                    set_order(new_ids); st.rerun()
            with c5:
                c5a, c5b = st.columns([1, 1])
                with c5a:
                    down_dis = (idx == len(playlist) - 1)
                    if st.button("↓", key=f"down_{t['id']}", disabled=down_dis, use_container_width=True):
                        new_ids = [x["id"] for x in playlist]
                        j = idx + 1
                        new_ids[idx], new_ids[j] = new_ids[j], new_ids[idx]
                        set_order(new_ids); st.rerun()
                with c5b:
                    if st.button("🗑", key=f"del_{t['id']}", help="刪除此曲", use_container_width=True):
                        remove_track(t["id"])
                        if ss.current_id == t["id"]:
                            ss.current_id = None
                        st.rerun()
        st.markdown("<div class='row'></div>", unsafe_allow_html=True)
