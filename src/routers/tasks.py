"""タスクCRUD API"""

from fastapi import APIRouter, HTTPException

from src.db import get_connection
from src.models import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

_TASK_COLUMNS = "id, name, headcount, max_headcount, min_headcount, priority, is_overflow, description, rain_description, upgrade_priority, is_active"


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


@router.post("", response_model=TaskResponse, status_code=201)
def create_task(body: TaskCreate) -> dict:
    """タスクを追加"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO tasks (name, headcount, max_headcount, min_headcount, priority, is_overflow, description, rain_description, upgrade_priority) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (body.name, body.headcount, body.max_headcount, body.min_headcount, body.priority, int(body.is_overflow), body.description, body.rain_description, body.upgrade_priority),
        )
        conn.commit()
        return {
            "id": cursor.lastrowid,
            "name": body.name,
            "headcount": body.headcount,
            "max_headcount": body.max_headcount,
            "min_headcount": body.min_headcount,
            "priority": body.priority,
            "is_overflow": body.is_overflow,
            "description": body.description,
            "rain_description": body.rain_description,
            "upgrade_priority": body.upgrade_priority,
            "is_active": True,
        }
    except Exception:
        raise HTTPException(status_code=400, detail="タスク名が重複しています")
    finally:
        conn.close()


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, body: TaskUpdate) -> dict:
    """タスクを編集"""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE tasks SET name = ?, headcount = ?, max_headcount = ?, min_headcount = ?, priority = ?, is_overflow = ?, description = ?, rain_description = ?, upgrade_priority = ? WHERE id = ? AND is_active = 1",
            (body.name, body.headcount, body.max_headcount, body.min_headcount, body.priority, int(body.is_overflow), body.description, body.rain_description, body.upgrade_priority, task_id),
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
