FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 依存関係を先にコピーしてキャッシュを活用
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --frozen

# アプリケーションコードをコピー
COPY src/ src/

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
