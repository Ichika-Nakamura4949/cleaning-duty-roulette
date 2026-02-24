"""FastAPIアプリのエントリーポイント"""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.db import init_db
from src.routers import history, members, pages, roulette, settings, tasks


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """起動時にDB初期化"""
    init_db()
    yield


app = FastAPI(title="掃除当番ルーレット", lifespan=lifespan)

# 静的ファイル配信
app.mount("/static", StaticFiles(directory="src/static"), name="static")

# ルーター登録
app.include_router(pages.router)
app.include_router(members.router)
app.include_router(tasks.router)
app.include_router(roulette.router)
app.include_router(history.router)
app.include_router(settings.router)
