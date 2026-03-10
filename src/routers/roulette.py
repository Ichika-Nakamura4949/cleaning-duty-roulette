"""ルーレット実行API"""

from datetime import date

from fastapi import APIRouter, HTTPException

from src.db import get_connection
from src.models import RouletteRequest, RouletteResponse
from src.services.roulette import run_roulette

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
            f"SELECT id, headcount, max_headcount, min_headcount, priority, is_overflow, upgrade_priority FROM tasks WHERE id IN ({placeholders})",
            body.task_ids,
        ).fetchall()
        tasks = [dict(row) for row in task_rows]

        # ルーレット実行
        roulette_results = run_roulette(conn, body.member_ids, tasks)

        # 結果をDBに保存
        today_str = date.today().isoformat()
        cursor = conn.execute(
            "INSERT INTO assignments (date, is_rainy) VALUES (?, ?)",
            (today_str, int(body.is_rainy)),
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
                "SELECT id, name, headcount, max_headcount, min_headcount, priority, is_overflow, description, rain_description, upgrade_priority, is_active FROM tasks WHERE id = ?",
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
            "is_rainy": body.is_rainy,
            "results": results,
        }
    finally:
        conn.close()
