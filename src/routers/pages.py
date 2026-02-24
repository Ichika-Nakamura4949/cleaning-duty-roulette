"""HTMLページ配信"""

import time
from datetime import date

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from src.db import get_connection
from src.services.scheduler import is_biweekly_day

templates = Jinja2Templates(directory="src/templates")

router = APIRouter(tags=["pages"])


@router.get("/")
def index(request: Request):
    """メイン画面（ルーレット）"""
    conn = get_connection()
    try:
        members = conn.execute(
            "SELECT id, name FROM members WHERE is_active = 1 ORDER BY id"
        ).fetchall()

        # 2週間タスク該当判定
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'biweekly_base_date'"
        ).fetchone()
        base_date = date.fromisoformat(row["value"]) if row else date.today()
        today = date.today()
        include_biweekly = is_biweekly_day(base_date, today)

        if include_biweekly:
            # skip_on_biweekly=1のタスクを除外、biweeklyタスクを含める
            tasks = conn.execute(
                "SELECT id, name, frequency, headcount, priority FROM tasks WHERE is_active = 1 AND skip_on_biweekly = 0 ORDER BY priority, id"
            ).fetchall()
        else:
            tasks = conn.execute(
                "SELECT id, name, frequency, headcount, priority FROM tasks WHERE is_active = 1 AND frequency = 'daily' ORDER BY id"
            ).fetchall()

        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "members": [dict(m) for m in members],
                "tasks": [dict(t) for t in tasks],
                "is_biweekly_day": include_biweekly,
                "cache_bust": int(time.time()),
            },
        )
    finally:
        conn.close()


@router.get("/members")
def members_page(request: Request):
    """メンバー管理画面"""
    return templates.TemplateResponse("members.html", {"request": request})


@router.get("/history")
def history_page(request: Request):
    """履歴画面"""
    return templates.TemplateResponse("history.html", {"request": request})


@router.get("/settings")
def settings_page(request: Request):
    """設定画面"""
    return templates.TemplateResponse("settings.html", {"request": request})
