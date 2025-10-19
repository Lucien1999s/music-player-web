import os
import sqlite3
import datetime as dt

ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(ROOT, "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "app.db")

DDL = """
CREATE TABLE IF NOT EXISTS tracks(
  id TEXT PRIMARY KEY,
  title TEXT,
  url TEXT,
  filepath TEXT,
  ext TEXT,
  duration REAL,
  added_at TEXT,
  order_index INTEGER
);
"""

def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _conn() as c:
        c.execute(DDL)

def add_track(meta: dict) -> dict:
    with _conn() as c:
        # 若已存在同 id，就直接回傳既有資料
        row = c.execute("SELECT * FROM tracks WHERE id=?", (meta["id"],)).fetchone()
        if row:
            return dict(row)
        max_idx = c.execute("SELECT COALESCE(MAX(order_index), -1) FROM tracks").fetchone()[0]
        order_index = (max_idx if max_idx is not None else -1) + 1
        c.execute(
            """INSERT OR REPLACE INTO tracks
               (id, title, url, filepath, ext, duration, added_at, order_index)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                meta["id"], meta["title"], meta["url"], meta["filepath"],
                meta["ext"], meta["duration"], dt.datetime.utcnow().isoformat(), order_index
            )
        )
        row = c.execute("SELECT * FROM tracks WHERE id=?", (meta["id"],)).fetchone()
        return dict(row)

def list_tracks() -> list:
    with _conn() as c:
        rows = c.execute("SELECT * FROM tracks ORDER BY order_index ASC").fetchall()
    return [dict(r) for r in rows]

def get_track(track_id: str) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM tracks WHERE id=?", (track_id,)).fetchone()
    return dict(row) if row else None

def update_order(new_order_ids: list[str]) -> None:
    with _conn() as c:
        for idx, tid in enumerate(new_order_ids):
            c.execute("UPDATE tracks SET order_index=? WHERE id=?", (idx, tid))

def delete_track(track_id: str) -> None:
    # 先拿路徑，再刪檔與資料
    with _conn() as c:
        row = c.execute("SELECT filepath FROM tracks WHERE id=?", (track_id,)).fetchone()
        if row:
            path = row["filepath"]
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except Exception:
                pass
        c.execute("DELETE FROM tracks WHERE id=?", (track_id,))
