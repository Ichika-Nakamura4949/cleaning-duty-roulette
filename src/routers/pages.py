"""HTMLページ配信"""

import time

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from src.db import get_connection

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

        tasks = conn.execute(
            "SELECT id, name, headcount, max_headcount, priority, is_overflow, description, rain_description FROM tasks WHERE is_active = 1 ORDER BY priority, id"
        ).fetchall()

        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "members": [dict(m) for m in members],
                "tasks": [dict(t) for t in tasks],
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
