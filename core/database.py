import sqlite3
import os
from datetime import datetime

class ChannelDatabase:
    """
    Isolated, thread-safe SQLite database manager for each channel.
    Operates with Write-Ahead Logging (WAL) mode to prevent lock contention.
    Tracks both Published Reels and Hunted Reels sent to Raj for review.
    """
    def __init__(self, db_path):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def get_connection(self):
        """Public connection accessor for external callers."""
        return self._get_connection()

    def _init_db(self):
        conn = self._get_connection()
        try:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS processed_reels (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        shortcode TEXT UNIQUE,
                        username TEXT,
                        title TEXT,
                        permalink TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS hunted_reels (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        shortcode TEXT UNIQUE,
                        creator TEXT,
                        source_query TEXT,
                        views_text TEXT,
                        has_comment_cta INTEGER DEFAULT 0,
                        sent_to_raj INTEGER DEFAULT 0,
                        approved_by_raj INTEGER DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS processed_stories (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        slot_index INTEGER,
                        date_str TEXT,
                        title TEXT,
                        media_id TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(slot_index, date_str)
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS auto_replied_comments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        comment_id TEXT UNIQUE,
                        media_id TEXT,
                        username TEXT,
                        comment_text TEXT,
                        dm_status TEXT,
                        public_reply_status TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
        finally:
            conn.close()

    def is_reel_processed(self, shortcode):
        if not shortcode:
            return False
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM processed_reels WHERE shortcode = ?", (shortcode,))
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def is_reel_hunted(self, shortcode):
        if not shortcode:
            return False
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM hunted_reels WHERE shortcode = ?", (shortcode,))
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def mark_reel_hunted(self, shortcode, creator="", source_query="", views_text="", has_comment_cta=0, sent_to_raj=1):
        conn = self._get_connection()
        try:
            now_ist = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO hunted_reels 
                    (shortcode, creator, source_query, views_text, has_comment_cta, sent_to_raj, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (shortcode, creator or "", source_query or "", views_text or "", int(has_comment_cta), int(sent_to_raj), now_ist)
                )
            return True
        except Exception as e:
            print(f"Error marking hunted reel {shortcode}: {e}")
            return False
        finally:
            conn.close()

    def mark_reel_approved(self, shortcode):
        conn = self._get_connection()
        try:
            with conn:
                conn.execute("UPDATE hunted_reels SET approved_by_raj = 1 WHERE shortcode = ?", (shortcode,))
            return True
        except:
            return False
        finally:
            conn.close()

    def mark_reel_processed(self, shortcode, username, title, permalink=None):
        conn = self._get_connection()
        try:
            now_ist = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO processed_reels (shortcode, username, title, permalink, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (shortcode, username or "creator", title or "", permalink or "", now_ist)
                )
            return True
        except Exception as e:
            print(f"Error marking reel {shortcode} in DB: {e}")
            return False
        finally:
            conn.close()

    def get_today_count(self):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            today_prefix = datetime.now().strftime("%Y-%m-%d")
            cursor.execute(
                "SELECT COUNT(*) FROM processed_reels WHERE created_at LIKE ? AND permalink LIKE 'http%'",
                (f"{today_prefix}%",)
            )
            return cursor.fetchone()[0]
        except:
            return 0
        finally:
            conn.close()

    def get_today_hunted_count(self):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            today_prefix = datetime.now().strftime("%Y-%m-%d")
            cursor.execute(
                "SELECT COUNT(*) FROM hunted_reels WHERE created_at LIKE ? AND sent_to_raj = 1",
                (f"{today_prefix}%",)
            )
            return cursor.fetchone()[0]
        except:
            return 0
        finally:
            conn.close()

    def get_recent_posts(self, limit=10):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT shortcode, username, title, permalink, created_at FROM processed_reels WHERE permalink LIKE 'http%' ORDER BY id DESC LIMIT ?",
                (limit,)
            )
            return cursor.fetchall()
        finally:
            conn.close()

    def get_recent_hunted(self, limit=10):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT shortcode, creator, source_query, views_text, has_comment_cta, created_at FROM hunted_reels ORDER BY id DESC LIMIT ?",
                (limit,)
            )
            return cursor.fetchall()
        finally:
            conn.close()

    def get_unprocessed_hunted_reels(self, limit=10):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT shortcode, creator, views_text 
                FROM hunted_reels 
                WHERE shortcode NOT IN (SELECT shortcode FROM processed_reels)
                ORDER BY has_comment_cta DESC, id DESC 
                LIMIT ?
                """,
                (limit,)
            )
            return cursor.fetchall()
        finally:
            conn.close()

    def is_story_processed(self, slot_index: int, date_str: str) -> bool:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM processed_stories WHERE slot_index = ? AND date_str = ?", (slot_index, date_str))
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def mark_story_processed(self, slot_index: int, date_str: str, title: str = "", media_id: str = ""):
        conn = self._get_connection()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO processed_stories (slot_index, date_str, title, media_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (slot_index, date_str, title, media_id)
                )
        finally:
            conn.close()

    def get_stories_posted_today_count(self, date_str: str) -> int:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM processed_stories WHERE date_str = ?", (date_str,))
            row = cursor.fetchone()
            return row[0] if row else 0
        finally:
            conn.close()

    def is_reel_processed_globally(self, shortcode):
        """Checks if this reel was processed on this channel OR any other channel."""
        return is_reel_processed_globally(shortcode)


def get_all_database_paths():
    """Returns absolute paths to all channel history databases."""
    import glob
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_dir = os.path.join(base_dir, "databases")
    return glob.glob(os.path.join(db_dir, "*_history.db"))


def is_reel_processed_globally(shortcode, skip_db_names=None):
    """
    Checks if a shortcode has been processed/published on ANY channel database.
    Prevents cross-channel duplicate postings.
    """
    if not shortcode:
        return False
    
    skip_set = set(skip_db_names or [])
    db_paths = get_all_database_paths()
    for db_path in db_paths:
        if os.path.basename(db_path) in skip_set:
            continue
        try:
            conn = sqlite3.connect(db_path, timeout=5.0)
            try:
                cur = conn.cursor()
                cur.execute("SELECT id FROM processed_reels WHERE shortcode = ?", (shortcode,))
                if cur.fetchone() is not None:
                    return True
            finally:
                conn.close()
        except Exception:
            continue
    return False


def get_all_queued_shortcodes():
    """
    Scans all channel queue directories (C:/reel_cache/*/tomorrow_reels/ready_*.json)
    and returns a set of all shortcodes currently baked in queues across all channels.
    Prevents queue slot duplication and multi-slot duplicate baking.
    """
    import glob
    import json
    queued = set()
    root_cache = "C:/reel_cache"
    if not os.path.exists(root_cache):
        return queued

    pattern = os.path.join(root_cache, "*", "tomorrow_reels", "ready_*.json")
    for jf in glob.glob(pattern):
        if "archive" in jf or "claiming_" in os.path.basename(jf):
            continue
        try:
            with open(jf, "r", encoding="utf-8") as f:
                data = json.load(f)
                sc = data.get("shortcode")
                if sc:
                    queued.add(sc)
        except Exception:
            continue
    return queued


def is_shortcode_used_anywhere(shortcode):
    """
    Returns True if shortcode has already been published globally OR is currently queued.
    Ultimate idempotency guard before hunting, baking, or posting.
    """
    if not shortcode:
        return True
    if is_reel_processed_globally(shortcode):
        return True
    if shortcode in get_all_queued_shortcodes():
        return True
    return False

