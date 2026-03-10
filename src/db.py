"""DB接続管理・テーブル初期化"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "cleaning.db"

# スキーマバージョン（タスク構成変更時にインクリメント）
_SCHEMA_VERSION = "3"

# 初期タスクデータ: (name, headcount, max_headcount, min_headcount, priority, is_overflow, description, rain_description, upgrade_priority)
# min_headcount: 少人数モード（15人以下）での最低割り当て人数
_INITIAL_TASKS = [
    ("掃除機係", 1, None, 1, 1, 0, "掃除機がけ", None, None),
    ("加湿器係", 2, None, 2, 2, 0, "加湿器の水入れ", "クエン酸で加湿器を掃除（雨の日は水入れ不要）", None),
    ("ゴミ捨て係", 2, None, 1, 3, 0, "ゴミ捨て", None, None),
    ("会議室係", 2, 3, 1, 4, 0, "机拭き、ホワイトボード拭き、窓際拭き", None, 1),
    ("飲食係", 2, None, 1, 5, 0, "冷蔵庫の飲み物補充、冷蔵庫拭き、ウォーターサーバー拭き", None, None),
    ("本棚係", 2, None, 1, 6, 0, "本の整理や本棚拭き", None, None),
    ("受付係", 2, None, 1, 7, 0, "受付室の台座拭き、ドア拭き、傘の整理など", None, None),
    ("執務室係", 2, None, 1, 8, 0, "窓際やホワイトボードなど執務室全体の拭き掃除やスプレーの散布（※各自のデスクは含まない）", None, None),
    ("サポート係", 0, None, 0, 9, 1, "人手が足りなそうな所をサポート", None, None),
]


def get_connection() -> sqlite3.Connection:
    """DB接続を取得する。Row型で結果を返す。"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """テーブル作成と初期データ投入"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    try:
        # スキーマバージョン確認（バージョンが異なればDB再作成）
        needs_recreate = False
        try:
            row = conn.execute(
                "SELECT value FROM settings WHERE key = 'schema_version'"
            ).fetchone()
            if row is None or row["value"] != _SCHEMA_VERSION:
                needs_recreate = True
        except sqlite3.OperationalError:
            # settingsテーブルが存在しない
            needs_recreate = True

        if needs_recreate:
            conn.executescript("""
                DROP TABLE IF EXISTS assignment_details;
                DROP TABLE IF EXISTS assignments;
                DROP TABLE IF EXISTS tasks;
                DROP TABLE IF EXISTS members;
                DROP TABLE IF EXISTS settings;
            """)

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                headcount INTEGER NOT NULL DEFAULT 2,
                max_headcount INTEGER,
                min_headcount INTEGER NOT NULL DEFAULT 1,
                priority INTEGER NOT NULL DEFAULT 10,
                is_overflow INTEGER NOT NULL DEFAULT 0,
                description TEXT NOT NULL DEFAULT '',
                rain_description TEXT,
                upgrade_priority INTEGER,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                is_rainy INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS assignment_details (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assignment_id INTEGER NOT NULL REFERENCES assignments(id),
                member_id INTEGER NOT NULL REFERENCES members(id),
                task_id INTEGER NOT NULL REFERENCES tasks(id)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        # 初期タスク投入（テーブルが空の場合のみ）
        count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO tasks (name, headcount, max_headcount, min_headcount, priority, is_overflow, description, rain_description, upgrade_priority) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                _INITIAL_TASKS,
            )

        # スキーマバージョン設定
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            ("schema_version", _SCHEMA_VERSION),
        )

        conn.commit()
    finally:
        conn.close()
