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
    headcount: int = 2
    max_headcount: int | None = None
    min_headcount: int = 1
    priority: int = 10
    is_overflow: bool = False
    description: str = ""
    rain_description: str | None = None
    upgrade_priority: int | None = None


class TaskUpdate(BaseModel):
    name: str
    headcount: int = 2
    max_headcount: int | None = None
    min_headcount: int = 1
    priority: int = 10
    is_overflow: bool = False
    description: str = ""
    rain_description: str | None = None
    upgrade_priority: int | None = None


class TaskResponse(BaseModel):
    id: int
    name: str
    headcount: int
    max_headcount: int | None
    min_headcount: int
    priority: int
    is_overflow: bool
    description: str
    rain_description: str | None
    upgrade_priority: int | None
    is_active: bool


# --- ルーレット ---
class RouletteRequest(BaseModel):
    member_ids: list[int]
    task_ids: list[int]
    is_rainy: bool = False


class RouletteResultItem(BaseModel):
    task: TaskResponse
    members: list[MemberResponse]


class RouletteResponse(BaseModel):
    assignment_id: int
    date: str
    is_rainy: bool
    results: list[RouletteResultItem]


# --- 履歴 ---
class AssignmentSummary(BaseModel):
    id: int
    date: str
    is_rainy: bool


class AssignmentDetail(BaseModel):
    id: int
    date: str
    is_rainy: bool
    results: list[RouletteResultItem]


# --- 設定 ---
class SettingUpdate(BaseModel):
    value: str


class SettingResponse(BaseModel):
    key: str
    value: str
