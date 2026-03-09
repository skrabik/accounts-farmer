"""
Точка входа: запуск API (FastAPI). Все данные аккаунта передаются в теле запроса POST /post-article.
Параметры host, port, reload задаются в .env (API_HOST, API_PORT, API_RELOAD).
"""

import os

from dotenv import load_dotenv
import uvicorn

load_dotenv()

if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=os.getenv("API_RELOAD", "true").lower() in ("true", "1", "yes"),
    )
