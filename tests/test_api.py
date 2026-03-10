"""APIエンドポイントのテスト"""

import pytest
from fastapi.testclient import TestClient

from src.db import init_db
from src.main import app


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    """テスト用の一時DBを使用"""
    test_db = tmp_path / "test.db"
    monkeypatch.setattr("src.db.DB_PATH", test_db)
    init_db()
    yield


@pytest.fixture
def client():
    return TestClient(app)


def test_create_and_list_members(client):
    """メンバー作成・一覧取得"""
    res = client.post("/api/members", json={"name": "田中"})
    assert res.status_code == 201
    assert res.json()["name"] == "田中"

    res = client.get("/api/members")
    assert res.status_code == 200
    names = [m["name"] for m in res.json()]
    assert "田中" in names


def test_delete_member(client):
    """メンバー論理削除"""
    res = client.post("/api/members", json={"name": "佐藤"})
    member_id = res.json()["id"]

    res = client.delete(f"/api/members/{member_id}")
    assert res.status_code == 204

    res = client.get("/api/members")
    ids = [m["id"] for m in res.json()]
    assert member_id not in ids


def test_list_tasks_has_initial_data(client):
    """初期タスクデータが存在する"""
    res = client.get("/api/tasks")
    assert res.status_code == 200
    names = [t["name"] for t in res.json()]
    assert "掃除機係" in names
    assert "サポート係" in names
    assert "加湿器係" in names


def test_roulette_execution(client):
    """ルーレット実行"""
    # メンバーを追加
    member_ids = []
    for name in ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O"]:
        res = client.post("/api/members", json={"name": name})
        member_ids.append(res.json()["id"])

    # タスク取得
    res = client.get("/api/tasks")
    task_ids = [t["id"] for t in res.json()]

    # ルーレット実行
    res = client.post("/api/roulette", json={
        "member_ids": member_ids,
        "task_ids": task_ids,
    })
    assert res.status_code == 200
    data = res.json()
    assert data["assignment_id"] is not None
    assert data["is_rainy"] is False
    assert len(data["results"]) > 0
    # 15人: 全タスクにheadcount通り割り当て（サポートは0人なので結果に含まれない）
    total_assigned = sum(len(r["members"]) for r in data["results"])
    assert total_assigned == 15  # 1+2+2+2+2+2+2+2=15


def test_roulette_rainy(client):
    """雨の日ルーレット実行"""
    member_ids = []
    for name in ["A", "B", "C"]:
        res = client.post("/api/members", json={"name": name})
        member_ids.append(res.json()["id"])

    res = client.get("/api/tasks")
    task_ids = [t["id"] for t in res.json()]

    res = client.post("/api/roulette", json={
        "member_ids": member_ids,
        "task_ids": task_ids,
        "is_rainy": True,
    })
    assert res.status_code == 200
    assert res.json()["is_rainy"] is True


def test_roulette_empty_members(client):
    """参加者なしでエラー"""
    res = client.post("/api/roulette", json={"member_ids": [], "task_ids": [1]})
    assert res.status_code == 400


def test_history(client):
    """ルーレット実行後に履歴が残る"""
    member_ids = []
    for name in ["X", "Y"]:
        res = client.post("/api/members", json={"name": name})
        member_ids.append(res.json()["id"])

    res = client.get("/api/tasks")
    task_ids = [res.json()[0]["id"]]
    client.post("/api/roulette", json={
        "member_ids": member_ids,
        "task_ids": task_ids,
    })

    res = client.get("/api/history")
    assert res.status_code == 200
    assert len(res.json()) >= 1
    # is_rainyフィールドがある
    assert "is_rainy" in res.json()[0]
