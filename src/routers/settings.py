"""設定API"""

from fastapi import APIRouter, HTTPException

from src.db import get_connection
from src.models import SettingResponse, SettingUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=list[SettingResponse])
def list_settings() -> list[dict]:
    """設定一覧を取得"""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.put("/{key}", response_model=SettingResponse)
def update_setting(key: str, body: SettingUpdate) -> dict:
    """設定を更新"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE settings SET value = ? WHERE key = ?", (body.value, key)
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="設定キーが見つかりません")
        return {"key": key, "value": body.value}
    finally:
        conn.close()
