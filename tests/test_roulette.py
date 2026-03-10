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
        CREATE TABLE assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            is_rainy INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE assignment_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            task_id INTEGER NOT NULL
        );
    """)
    # テストメンバー20人
    for i in range(1, 21):
        conn.execute("INSERT INTO members (name) VALUES (?)", (f"メンバー{i}",))
    # 本番と同じタスク構成
    #                              id, name,       hc, max, min, pri, overflow, desc, rain, upgrade, active, created
    conn.execute("INSERT INTO tasks VALUES (1,'掃除機係',  1,NULL,1,1,0,'掃除機がけ',        NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (2,'加湿器係',  2,NULL,2,2,0,'加湿器の水入れ',    'クエン酸',NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (3,'ゴミ捨て係',2,NULL,1,3,0,'ゴミ捨て',          NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (4,'会議室係',  2,3,   1,4,0,'机拭き等',          NULL,1,   1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (5,'飲食係',    2,NULL,1,5,0,'冷蔵庫等',          NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (6,'本棚係',    2,NULL,1,6,0,'本の整理',          NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (7,'受付係',    2,NULL,1,7,0,'受付掃除',          NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (8,'執務室係',  2,NULL,1,8,0,'執務室掃除',        NULL,NULL,1,datetime('now'))")
    conn.execute("INSERT INTO tasks VALUES (9,'サポート係',0,NULL,0,9,1,'サポート',          NULL,NULL,1,datetime('now'))")
    conn.commit()
    yield conn
    conn.close()


def _all_tasks() -> list[dict]:
    """全タスク（9つ）"""
    return [
        {"id": 1, "headcount": 1, "max_headcount": None, "min_headcount": 1, "priority": 1, "is_overflow": 0, "upgrade_priority": None},  # 掃除機
        {"id": 2, "headcount": 2, "max_headcount": None, "min_headcount": 2, "priority": 2, "is_overflow": 0, "upgrade_priority": None},  # 加湿器
        {"id": 3, "headcount": 2, "max_headcount": None, "min_headcount": 1, "priority": 3, "is_overflow": 0, "upgrade_priority": None},  # ゴミ捨て
        {"id": 4, "headcount": 2, "max_headcount": 3,    "min_headcount": 1, "priority": 4, "is_overflow": 0, "upgrade_priority": 1},     # 会議室
        {"id": 5, "headcount": 2, "max_headcount": None, "min_headcount": 1, "priority": 5, "is_overflow": 0, "upgrade_priority": None},  # 飲食
        {"id": 6, "headcount": 2, "max_headcount": None, "min_headcount": 1, "priority": 6, "is_overflow": 0, "upgrade_priority": None},  # 本棚
        {"id": 7, "headcount": 2, "max_headcount": None, "min_headcount": 1, "priority": 7, "is_overflow": 0, "upgrade_priority": None},  # 受付
        {"id": 8, "headcount": 2, "max_headcount": None, "min_headcount": 1, "priority": 8, "is_overflow": 0, "upgrade_priority": None},  # 執務室
        {"id": 9, "headcount": 0, "max_headcount": None, "min_headcount": 0, "priority": 9, "is_overflow": 1, "upgrade_priority": None},  # サポート
    ]


def _find(results: list[dict], task_id: int) -> dict:
    return next(r for r in results if r["task_id"] == task_id)


# ===========================
# 少人数モード（6〜15人）
# ===========================

def test_6_members(db):
    """6人 → 掃除機1, 加湿器2, ゴミ捨て1, 会議室1, 飲食1"""
    results = run_roulette(db, list(range(1, 7)), _all_tasks())
    assert len(_find(results, 1)["member_ids"]) == 1   # 掃除機
    assert len(_find(results, 2)["member_ids"]) == 2   # 加湿器
    assert len(_find(results, 3)["member_ids"]) == 1   # ゴミ捨て
    assert len(_find(results, 4)["member_ids"]) == 1   # 会議室
    assert len(_find(results, 5)["member_ids"]) == 1   # 飲食
    assert len(_find(results, 6)["member_ids"]) == 0   # 本棚: なし
    assert len(_find(results, 7)["member_ids"]) == 0   # 受付: なし
    assert len(_find(results, 8)["member_ids"]) == 0   # 執務室: なし
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 6


def test_7_members(db):
    """7人 → +本棚1"""
    results = run_roulette(db, list(range(1, 8)), _all_tasks())
    assert len(_find(results, 6)["member_ids"]) == 1   # 本棚: 1人
    assert len(_find(results, 7)["member_ids"]) == 0   # 受付: なし
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 7


def test_8_members(db):
    """8人 → +受付1"""
    results = run_roulette(db, list(range(1, 9)), _all_tasks())
    assert len(_find(results, 7)["member_ids"]) == 1   # 受付: 1人
    assert len(_find(results, 8)["member_ids"]) == 0   # 執務室: なし
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 8


def test_9_members(db):
    """9人 → 全タスクに最低1人ずつ（加湿器は2人）"""
    results = run_roulette(db, list(range(1, 10)), _all_tasks())
    assert len(_find(results, 1)["member_ids"]) == 1   # 掃除機
    assert len(_find(results, 2)["member_ids"]) == 2   # 加湿器
    assert len(_find(results, 3)["member_ids"]) == 1   # ゴミ捨て
    assert len(_find(results, 4)["member_ids"]) == 1   # 会議室
    assert len(_find(results, 5)["member_ids"]) == 1   # 飲食
    assert len(_find(results, 6)["member_ids"]) == 1   # 本棚
    assert len(_find(results, 7)["member_ids"]) == 1   # 受付
    assert len(_find(results, 8)["member_ids"]) == 1   # 執務室
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 9


def test_10_members(db):
    """10人 → ゴミ捨てが2人に"""
    results = run_roulette(db, list(range(1, 11)), _all_tasks())
    assert len(_find(results, 3)["member_ids"]) == 2   # ゴミ捨て: 2人
    assert len(_find(results, 4)["member_ids"]) == 1   # 会議室: まだ1人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 10


def test_11_members(db):
    """11人 → 会議室が2人に"""
    results = run_roulette(db, list(range(1, 12)), _all_tasks())
    assert len(_find(results, 3)["member_ids"]) == 2   # ゴミ捨て: 2人
    assert len(_find(results, 4)["member_ids"]) == 2   # 会議室: 2人
    assert len(_find(results, 5)["member_ids"]) == 1   # 飲食: まだ1人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 11


def test_12_members(db):
    """12人 → 飲食が2人に"""
    results = run_roulette(db, list(range(1, 13)), _all_tasks())
    assert len(_find(results, 5)["member_ids"]) == 2   # 飲食: 2人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 12


def test_13_members(db):
    """13人 → 本棚が2人に"""
    results = run_roulette(db, list(range(1, 14)), _all_tasks())
    assert len(_find(results, 6)["member_ids"]) == 2   # 本棚: 2人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 13


def test_14_members(db):
    """14人 → 受付が2人に"""
    results = run_roulette(db, list(range(1, 15)), _all_tasks())
    assert len(_find(results, 7)["member_ids"]) == 2   # 受付: 2人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 14


def test_15_members(db):
    """15人 → 全タスクがheadcount通り、サポート0人"""
    results = run_roulette(db, list(range(1, 16)), _all_tasks())
    assert len(_find(results, 1)["member_ids"]) == 1   # 掃除機: 1人
    assert len(_find(results, 2)["member_ids"]) == 2   # 加湿器: 2人
    assert len(_find(results, 3)["member_ids"]) == 2   # ゴミ捨て: 2人
    assert len(_find(results, 4)["member_ids"]) == 2   # 会議室: 2人
    assert len(_find(results, 5)["member_ids"]) == 2   # 飲食: 2人
    assert len(_find(results, 6)["member_ids"]) == 2   # 本棚: 2人
    assert len(_find(results, 7)["member_ids"]) == 2   # 受付: 2人
    assert len(_find(results, 8)["member_ids"]) == 2   # 執務室: 2人
    assert len(_find(results, 9)["member_ids"]) == 0   # サポート: 0人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 15


# ===========================
# 通常モード（16人以上）
# ===========================

def test_16_members_meeting_room_upgrade(db):
    """16人 → 会議室が3人に昇格"""
    results = run_roulette(db, list(range(1, 17)), _all_tasks())
    assert len(_find(results, 4)["member_ids"]) == 3   # 会議室: 3人
    assert len(_find(results, 9)["member_ids"]) == 0   # サポート: 0人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 16


def test_17_members_support(db):
    """17人 → 会議室3人 + サポート1人"""
    results = run_roulette(db, list(range(1, 18)), _all_tasks())
    assert len(_find(results, 4)["member_ids"]) == 3   # 会議室: 3人
    assert len(_find(results, 9)["member_ids"]) == 1   # サポート: 1人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 17


def test_20_members_support_gets_many(db):
    """20人 → サポートに4人"""
    results = run_roulette(db, list(range(1, 21)), _all_tasks())
    assert len(_find(results, 9)["member_ids"]) == 4   # サポート: 4人
    total = sum(len(r["member_ids"]) for r in results)
    assert total == 20


# ===========================
# 共通
# ===========================

def test_no_duplicate(db):
    """重複なし"""
    results = run_roulette(db, list(range(1, 18)), _all_tasks())
    all_ids = [m for r in results for m in r["member_ids"]]
    assert len(all_ids) == len(set(all_ids))


def test_all_members_assigned_large(db):
    """全員がどこかの係に割り当てられる（16人以上、サポート含む）"""
    member_ids = list(range(1, 21))
    results = run_roulette(db, member_ids, _all_tasks())
    all_ids = [m for r in results for m in r["member_ids"]]
    assert set(all_ids) == set(member_ids)


def test_all_members_assigned_small(db):
    """少人数モードでも全員が割り当てられる（15人以下）"""
    member_ids = list(range(1, 13))
    results = run_roulette(db, member_ids, _all_tasks())
    all_ids = [m for r in results for m in r["member_ids"]]
    assert set(all_ids) == set(member_ids)
