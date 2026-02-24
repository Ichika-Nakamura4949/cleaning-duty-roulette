"""DB接続管理・テーブル初期化"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "cleaning.db"

# 初期タスクデータ: (name, frequency, headcount, priority, skip_on_biweekly, upgrade_priority, normal_upgrade_priority)
# priority: 2週間日の1パス目の割り当て順序（小=高優先）
# upgrade_priority: 2週間日の2パス目で1人→2人に増やす順序（NULLは増やさない）
# normal_upgrade_priority: 通常日の2パス目で1人→2人に増やす順序
_INITIAL_TASKS = [
    ("掃除機", "daily", 2, 2, 0, None, 5),
    ("ゴミ捨て", "daily", 2, 3, 0, 1, 2),
    ("机ふき", "daily", 2, 5, 0, 2, 3),
    ("加湿器の水の入れ替え", "daily", 2, 99, 1, None, 1),  # 通常日は最優先で2人化
    ("会議室の掃除", "daily", 2, 4, 0, 3, 4),
    ("加湿器の掃除", "biweekly", 2, 1, 0, None, None),
    ("ダニシュッシュ", "biweekly", 1, 6, 0, None, None),
    ("窓際の拭き掃除", "biweekly", 1, 7, 0, None, None),
    ("本棚清掃", "biweekly", 1, 8, 0, None, None),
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
                frequency TEXT NOT NULL CHECK (frequency IN ('daily', 'biweekly')),
                headcount INTEGER NOT NULL DEFAULT 2,
                priority INTEGER NOT NULL DEFAULT 10,
                skip_on_biweekly INTEGER NOT NULL DEFAULT 0,
                upgrade_priority INTEGER,
                normal_upgrade_priority INTEGER,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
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
                "INSERT INTO tasks (name, frequency, headcount, priority, skip_on_biweekly, upgrade_priority, normal_upgrade_priority) VALUES (?, ?, ?, ?, ?, ?, ?)",
                _INITIAL_TASKS,
            )

        # 初期設定投入
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            ("biweekly_base_date", "2026-02-24"),
        )

        conn.commit()
    finally:
        conn.close()
