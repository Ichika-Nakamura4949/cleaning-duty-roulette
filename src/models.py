"""Pydanticモデル（リクエスト/レスポンス）"""

from pydantic import BaseModel


# --- メンバー ---
class MemberCreate(BaseModel):
    name: str


class MemberUpdate(BaseModel):
    name: str


class MemberResponse(BaseModel):
    id: int
    name: str
    is_active: bool


# --- タスク ---
class TaskCreate(BaseModel):
    name: str
    frequency: str  # "daily" or "biweekly"
    headcount: int = 2
    priority: int = 10
    skip_on_biweekly: bool = False
    upgrade_priority: int | None = None
    normal_upgrade_priority: int | None = None


class TaskUpdate(BaseModel):
    name: str
    frequency: str
    headcount: int = 2
    priority: int = 10
    skip_on_biweekly: bool = False
    upgrade_priority: int | None = None
    normal_upgrade_priority: int | None = None


class TaskResponse(BaseModel):
    id: int
    name: str
    frequency: str
    headcount: int
    priority: int
    skip_on_biweekly: bool
    upgrade_priority: int | None
    normal_upgrade_priority: int | None
    is_active: bool


# --- ルーレット ---
class RouletteRequest(BaseModel):
    member_ids: list[int]
    task_ids: list[int]


class RouletteResultItem(BaseModel):
    task: TaskResponse
    members: list[MemberResponse]


class RouletteResponse(BaseModel):
    assignment_id: int
    date: str
    results: list[RouletteResultItem]


# --- 履歴 ---
class AssignmentSummary(BaseModel):
    id: int
    date: str


class AssignmentDetail(BaseModel):
    id: int
    date: str
    results: list[RouletteResultItem]


# --- 設定 ---
class SettingUpdate(BaseModel):
    value: str


class SettingResponse(BaseModel):
    key: str
    value: str
