"""ルーレットロジックのテスト"""

import sqlite3

import pytest

from src.services.roulette import run_roulette


@pytest.fixture
def db():
    """テスト用のインメモリDB"""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            frequency TEXT NOT NULL,
            headcount INTEGER NOT NULL DEFAULT 2,
            priority INTEGER NOT NULL DEFAULT 10,
            skip_on_biweekly INTEGER NOT NULL DEFAULT 0,
            upgrade_priority INTEGER,
            normal_upgrade_priority INTEGER,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE assignment_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            task_id INTEGER NOT NULL
        );
    """)
    for i in range(1, 16):
        conn.execute("INSERT INTO members (name) VALUES (?)", (f"メンバー{i}",))
    # 本番と同じタスク構成
    conn.execute("INSERT INTO tasks VALUES (1,'掃除機','daily',2,2,0,NULL,5,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (2,'ゴミ捨て','daily',2,3,0,1,2,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (3,'机ふき','daily',2,5,0,2,3,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (4,'加湿器の水の入れ替え','daily',2,99,1,NULL,1,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (5,'会議室の掃除','daily',2,4,0,3,4,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (6,'加湿器の掃除','biweekly',2,1,0,NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (7,'ダニシュッシュ','biweekly',1,6,0,NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (8,'窓際の拭き掃除','biweekly',1,7,0,NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (9,'本棚清掃','biweekly',1,8,0,NULL,NULL,1,datetime('now'))")
    conn.commit()
    yield conn
    conn.close()


def _daily_tasks() -> list[dict]:
    """通常日のタスク（5つ）"""
    return [
        {"id": 1, "frequency": "daily", "headcount": 2, "priority": 2, "upgrade_priority": None, "normal_upgrade_priority": 5},   # 掃除機
        {"id": 2, "frequency": "daily", "headcount": 2, "priority": 3, "upgrade_priority": 1, "normal_upgrade_priority": 2},      # ゴミ捨て
        {"id": 3, "frequency": "daily", "headcount": 2, "priority": 5, "upgrade_priority": 2, "normal_upgrade_priority": 3},      # 机ふき
        {"id": 4, "frequency": "daily", "headcount": 2, "priority": 99, "upgrade_priority": None, "normal_upgrade_priority": 1},  # 加湿器の水
        {"id": 5, "frequency": "daily", "headcount": 2, "priority": 4, "upgrade_priority": 3, "normal_upgrade_priority": 4},      # 会議室
    ]


def _biweekly_day_tasks() -> list[dict]:
    """2週間タスク該当日のタスク（skip_on_biweekly除外済み、8つ）"""
    return [
        {"id": 1, "frequency": "daily", "headcount": 2, "priority": 2, "upgrade_priority": None, "normal_upgrade_priority": 5},
        {"id": 2, "frequency": "daily", "headcount": 2, "priority": 3, "upgrade_priority": 1, "normal_upgrade_priority": 2},
        {"id": 3, "frequency": "daily", "headcount": 2, "priority": 5, "upgrade_priority": 2, "normal_upgrade_priority": 3},
        {"id": 5, "frequency": "daily", "headcount": 2, "priority": 4, "upgrade_priority": 3, "normal_upgrade_priority": 4},
        {"id": 6, "frequency": "biweekly", "headcount": 2, "priority": 1, "upgrade_priority": None, "normal_upgrade_priority": None},
        {"id": 7, "frequency": "biweekly", "headcount": 1, "priority": 6, "upgrade_priority": None, "normal_upgrade_priority": None},
        {"id": 8, "frequency": "biweekly", "headcount": 1, "priority": 7, "upgrade_priority": None, "normal_upgrade_priority": None},
        {"id": 9, "frequency": "biweekly", "headcount": 1, "priority": 8, "upgrade_priority": None, "normal_upgrade_priority": None},
    ]


def _find(results: list[dict], task_id: int) -> dict:
    return next(r for r in results if r["task_id"] == task_id)


# ===========================
# 通常日: 基本パターン
# ===========================

def test_normal_5_members(db):
    """通常日: 5人 → 全タスク1人ずつ"""
    results = run_roulette(db, list(range(1, 6)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 5
    for r in results:
        assert len(r["member_ids"]) == 1


def test_normal_10_members(db):
    """通常日: 10人 → 全タスク2人ずつ"""
    results = run_roulette(db, list(range(1, 11)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 10
    for r in results:
        assert len(r["member_ids"]) == 2


def test_normal_15_members(db):
    """通常日: 15人 → 10人割り当て、5人タスクなし"""
    results = run_roulette(db, list(range(1, 16)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 10


# ===========================
# 通常日: 段階的スケーリング
# ===========================

def test_normal_6_members(db):
    """通常日: 6人 → 加湿器の水が2人に"""
    results = run_roulette(db, list(range(1, 7)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 6
    assert len(_find(results, 4)["member_ids"]) == 2  # 加湿器の水


def test_normal_7_members(db):
    """通常日: 7人 → 加湿器の水+ゴミ捨てが2人に"""
    results = run_roulette(db, list(range(1, 8)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 7
    assert len(_find(results, 4)["member_ids"]) == 2  # 加湿器の水
    assert len(_find(results, 2)["member_ids"]) == 2  # ゴミ捨て


def test_normal_8_members(db):
    """通常日: 8人 → +机ふきが2人に"""
    results = run_roulette(db, list(range(1, 9)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 8
    assert len(_find(results, 4)["member_ids"]) == 2  # 加湿器の水
    assert len(_find(results, 2)["member_ids"]) == 2  # ゴミ捨て
    assert len(_find(results, 3)["member_ids"]) == 2  # 机ふき


def test_normal_9_members(db):
    """通常日: 9人 → +会議室が2人に"""
    results = run_roulette(db, list(range(1, 10)), _daily_tasks(), is_biweekly=False)
    assert sum(len(r["member_ids"]) for r in results) == 9
    assert len(_find(results, 5)["member_ids"]) == 2  # 会議室
    assert len(_find(results, 1)["member_ids"]) == 1  # 掃除機はまだ1人


# ===========================
# 2週間タスク該当日（既存テスト）
# ===========================

def test_biweekly_5_members(db):
    """2週間日: 5人"""
    results = run_roulette(db, list(range(1, 6)), _biweekly_day_tasks(), is_biweekly=True)
    assert sum(len(r["member_ids"]) for r in results) == 5
    assert len(_find(results, 6)["member_ids"]) == 2


def test_biweekly_9_members(db):
    """2週間日: 9人 → 全タスク最小で埋まる"""
    results = run_roulette(db, list(range(1, 10)), _biweekly_day_tasks(), is_biweekly=True)
    assert sum(len(r["member_ids"]) for r in results) == 9


def test_biweekly_10_members(db):
    """2週間日: 10人 → ゴミ捨てが2人に"""
    results = run_roulette(db, list(range(1, 11)), _biweekly_day_tasks(), is_biweekly=True)
    assert sum(len(r["member_ids"]) for r in results) == 10
    assert len(_find(results, 2)["member_ids"]) == 2


def test_biweekly_12_members(db):
    """2週間日: 12人 → ゴミ捨て+机ふき+会議室が2人に"""
    results = run_roulette(db, list(range(1, 13)), _biweekly_day_tasks(), is_biweekly=True)
    assert sum(len(r["member_ids"]) for r in results) == 12
    assert len(_find(results, 2)["member_ids"]) == 2
    assert len(_find(results, 3)["member_ids"]) == 2
    assert len(_find(results, 5)["member_ids"]) == 2


def test_biweekly_15_members(db):
    """2週間日: 15人 → 最大12人割り当て"""
    results = run_roulette(db, list(range(1, 16)), _biweekly_day_tasks(), is_biweekly=True)
    assert sum(len(r["member_ids"]) for r in results) == 12


# ===========================
# 共通
# ===========================

def test_no_duplicate_normal(db):
    """通常日: 重複なし"""
    results = run_roulette(db, list(range(1, 11)), _daily_tasks(), is_biweekly=False)
    all_ids = [m for r in results for m in r["member_ids"]]
    assert len(all_ids) == len(set(all_ids))


def test_no_duplicate_biweekly(db):
    """2週間日: 重複なし"""
    results = run_roulette(db, list(range(1, 13)), _biweekly_day_tasks(), is_biweekly=True)
    all_ids = [m for r in results for m in r["member_ids"]]
    assert len(all_ids) == len(set(all_ids))
