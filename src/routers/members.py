"""メンバーCRUD API"""

from fastapi import APIRouter, HTTPException

from src.db import get_connection
from src.models import MemberCreate, MemberResponse, MemberUpdate

router = APIRouter(prefix="/api/members", tags=["members"])


@router.get("", response_model=list[MemberResponse])
def list_members() -> list[dict]:
    """有効なメンバー一覧を取得"""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, name, is_active FROM members WHERE is_active = 1 ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.post("", response_model=MemberResponse, status_code=201)
def create_member(body: MemberCreate) -> dict:
    """メンバーを追加（削除済みの同名メンバーがいれば再アクティブ化）"""
    conn = get_connection()
    try:
        # 論理削除済みの同名メンバーがいれば再アクティブ化
        existing = conn.execute(
            "SELECT id FROM members WHERE name = ? AND is_active = 0", (body.name,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE members SET is_active = 1 WHERE id = ?", (existing["id"],)
            )
            conn.commit()
            return {"id": existing["id"], "name": body.name, "is_active": True}

        cursor = conn.execute(
            "INSERT INTO members (name) VALUES (?)", (body.name,)
        )
        conn.commit()
        member_id = cursor.lastrowid
        return {"id": member_id, "name": body.name, "is_active": True}
    except Exception:
        raise HTTPException(status_code=400, detail="メンバー名が重複しています")
    finally:
        conn.close()


@router.put("/{member_id}", response_model=MemberResponse)
def update_member(member_id: int, body: MemberUpdate) -> dict:
    """メンバー名を編集"""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE members SET name = ? WHERE id = ? AND is_active = 1",
            (body.name, member_id),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, name, is_active FROM members WHERE id = ?", (member_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="メンバーが見つかりません")
        return dict(row)
    finally:
        conn.close()


@router.delete("/{member_id}", status_code=204)
def delete_member(member_id: int) -> None:
    """メンバーを論理削除"""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE members SET is_active = 0 WHERE id = ?", (member_id,)
        )
        conn.commit()
    finally:
        conn.close()
