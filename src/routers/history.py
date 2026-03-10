"""履歴API"""

from fastapi import APIRouter, HTTPException, Query

from src.db import get_connection
from src.models import AssignmentDetail, AssignmentSummary

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[AssignmentSummary])
def list_history(
    date_from: str | None = Query(None, alias="from"),
    date_to: str | None = Query(None, alias="to"),
) -> list[dict]:
    """履歴一覧を取得（日付で絞り込み可能）"""
    conn = get_connection()
    try:
        query = "SELECT id, date, is_rainy FROM assignments"
        params: list[str] = []
        conditions: list[str] = []

        if date_from:
            conditions.append("date >= ?")
            params.append(date_from)
        if date_to:
            conditions.append("date <= ?")
            params.append(date_to)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY date DESC, id DESC"

        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/{assignment_id}", response_model=AssignmentDetail)
def get_history_detail(assignment_id: int) -> dict:
    """特定の割り当て詳細を取得"""
    conn = get_connection()
    try:
        assignment = conn.execute(
            "SELECT id, date, is_rainy FROM assignments WHERE id = ?",
            (assignment_id,),
        ).fetchone()
        if not assignment:
            raise HTTPException(status_code=404, detail="履歴が見つかりません")

        details = conn.execute(
            """
            SELECT ad.task_id, ad.member_id,
                   t.id as t_id, t.name as t_name,
                   t.headcount, t.max_headcount, t.min_headcount, t.priority, t.is_overflow,
                   t.description, t.rain_description, t.upgrade_priority,
                   t.is_active as t_active,
                   m.id as m_id, m.name as m_name, m.is_active as m_active
            FROM assignment_details ad
            JOIN tasks t ON t.id = ad.task_id
            JOIN members m ON m.id = ad.member_id
            WHERE ad.assignment_id = ?
            ORDER BY t.priority, t.id, m.id
            """,
            (assignment_id,),
        ).fetchall()

        task_map: dict[int, dict] = {}
        for row in details:
            tid = row["t_id"]
            if tid not in task_map:
                task_map[tid] = {
                    "task": {
                        "id": tid,
                        "name": row["t_name"],
                        "headcount": row["headcount"],
                        "max_headcount": row["max_headcount"],
                        "min_headcount": row["min_headcount"],
                        "priority": row["priority"],
                        "is_overflow": row["is_overflow"],
                        "description": row["description"],
                        "rain_description": row["rain_description"],
                        "upgrade_priority": row["upgrade_priority"],
                        "is_active": bool(row["t_active"]),
                    },
                    "members": [],
                }
            task_map[tid]["members"].append({
                "id": row["m_id"],
                "name": row["m_name"],
                "is_active": bool(row["m_active"]),
            })

        return {
            "id": assignment["id"],
            "date": assignment["date"],
            "is_rainy": assignment["is_rainy"],
            "results": list(task_map.values()),
        }
    finally:
        conn.close()
