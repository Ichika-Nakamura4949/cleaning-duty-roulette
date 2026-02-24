"""タスクCRUD API"""

from datetime import date

from fastapi import APIRouter, HTTPException

from src.db import get_connection
from src.models import TaskCreate, TaskResponse, TaskUpdate
from src.services.scheduler import is_biweekly_day

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

_TASK_COLUMNS = "id, name, frequency, headcount, priority, skip_on_biweekly, upgrade_priority, normal_upgrade_priority, is_active"


@router.get("", response_model=list[TaskResponse])
def list_tasks() -> list[dict]:
    """有効なタスク一覧を取得"""
    conn = get_connection()
    try:
        rows = conn.execute(
            f"SELECT {_TASK_COLUMNS} FROM tasks WHERE is_active = 1 ORDER BY priority, id"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/today", response_model=list[TaskResponse])
def list_today_tasks() -> list[dict]:
    """本日のタスク一覧（2週間タスク該当判定・スキップ処理込み）"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'biweekly_base_date'"
        ).fetchone()
        base_date = date.fromisoformat(row["value"]) if row else date.today()

        today = date.today()
        include_biweekly = is_biweekly_day(base_date, today)

        if include_biweekly:
            # 2週間タスク該当日: skip_on_biweekly=1のタスクを除外、biweeklyタスクを含める
            rows = conn.execute(
                f"SELECT {_TASK_COLUMNS} FROM tasks WHERE is_active = 1 AND skip_on_biweekly = 0 ORDER BY priority, id"
            ).fetchall()
        else:
            # 通常日: dailyタスクのみ
            rows = conn.execute(
                f"SELECT {_TASK_COLUMNS} FROM tasks WHERE is_active = 1 AND frequency = 'daily' ORDER BY id"
            ).fetchall()

        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.post("", response_model=TaskResponse, status_code=201)
def create_task(body: TaskCreate) -> dict:
    """タスクを追加"""
    if body.frequency not in ("daily", "biweekly"):
        raise HTTPException(status_code=400, detail="frequencyはdailyまたはbiweeklyです")
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO tasks (name, frequency, headcount, priority, skip_on_biweekly, upgrade_priority, normal_upgrade_priority) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (body.name, body.frequency, body.headcount, body.priority, int(body.skip_on_biweekly), body.upgrade_priority, body.normal_upgrade_priority),
        )
        conn.commit()
        return {
            "id": cursor.lastrowid,
            "name": body.name,
            "frequency": body.frequency,
            "headcount": body.headcount,
            "priority": body.priority,
            "skip_on_biweekly": body.skip_on_biweekly,
            "upgrade_priority": body.upgrade_priority,
            "normal_upgrade_priority": body.normal_upgrade_priority,
            "is_active": True,
        }
    except Exception:
        raise HTTPException(status_code=400, detail="タスク名が重複しています")
    finally:
        conn.close()


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, body: TaskUpdate) -> dict:
    """タスクを編集"""
    if body.frequency not in ("daily", "biweekly"):
        raise HTTPException(status_code=400, detail="frequencyはdailyまたはbiweeklyです")
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE tasks SET name = ?, frequency = ?, headcount = ?, priority = ?, skip_on_biweekly = ?, upgrade_priority = ?, normal_upgrade_priority = ? WHERE id = ? AND is_active = 1",
            (body.name, body.frequency, body.headcount, body.priority, int(body.skip_on_biweekly), body.upgrade_priority, body.normal_upgrade_priority, task_id),
        )
        conn.commit()
        row = conn.execute(
            f"SELECT {_TASK_COLUMNS} FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="タスクが見つかりません")
        return dict(row)
    finally:
        conn.close()


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int) -> None:
    """タスクを論理削除"""
    conn = get_connection()
    try:
        conn.execute("UPDATE tasks SET is_active = 0 WHERE id = ?", (task_id,))
        conn.commit()
    finally:
        conn.close()
