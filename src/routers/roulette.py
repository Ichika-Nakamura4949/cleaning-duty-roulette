"""ルーレット実行API"""

from datetime import date

from fastapi import APIRouter, HTTPException

from src.db import get_connection
from src.models import RouletteRequest, RouletteResponse
from src.services.roulette import run_roulette
from src.services.scheduler import is_biweekly_day

router = APIRouter(prefix="/api/roulette", tags=["roulette"])


@router.post("", response_model=RouletteResponse)
def execute_roulette(body: RouletteRequest) -> dict:
    """ルーレットを実行し、結果をDBに保存する"""
    if not body.member_ids:
        raise HTTPException(status_code=400, detail="参加者を1人以上選択してください")
    if not body.task_ids:
        raise HTTPException(status_code=400, detail="タスクを1つ以上選択してください")

    conn = get_connection()
    try:
        # タスク情報を取得
        placeholders = ",".join("?" for _ in body.task_ids)
        task_rows = conn.execute(
            f"SELECT id, frequency, headcount, priority, skip_on_biweekly, upgrade_priority, normal_upgrade_priority FROM tasks WHERE id IN ({placeholders})",
            body.task_ids,
        ).fetchall()
        tasks = [dict(row) for row in task_rows]

        # 2週間タスク該当日かどうか判定
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'biweekly_base_date'"
        ).fetchone()
        base_date = date.fromisoformat(row["value"]) if row else date.today()
        today = date.today()
        is_biweekly = is_biweekly_day(base_date, today)

        # ルーレット実行
        roulette_results = run_roulette(conn, body.member_ids, tasks, is_biweekly)

        # 結果をDBに保存
        today_str = today.isoformat()
        cursor = conn.execute(
            "INSERT INTO assignments (date) VALUES (?)", (today_str,)
        )
        assignment_id = cursor.lastrowid

        for item in roulette_results:
            for member_id in item["member_ids"]:
                conn.execute(
                    "INSERT INTO assignment_details (assignment_id, member_id, task_id) VALUES (?, ?, ?)",
                    (assignment_id, member_id, item["task_id"]),
                )

        conn.commit()

        # レスポンス組み立て
        results = []
        for item in roulette_results:
            task_row = conn.execute(
                "SELECT id, name, frequency, headcount, priority, skip_on_biweekly, upgrade_priority, normal_upgrade_priority, is_active FROM tasks WHERE id = ?",
                (item["task_id"],),
            ).fetchone()

            members = []
            for mid in item["member_ids"]:
                member_row = conn.execute(
                    "SELECT id, name, is_active FROM members WHERE id = ?",
                    (mid,),
                ).fetchone()
                if member_row:
                    members.append(dict(member_row))

            if members:  # 担当者がいるタスクのみ結果に含める
                results.append({"task": dict(task_row), "members": members})

        return {
            "assignment_id": assignment_id,
            "date": today_str,
            "results": results,
        }
    finally:
        conn.close()
