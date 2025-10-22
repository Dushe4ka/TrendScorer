"""
FastAPI главное приложение
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from api.routers import text_processing, word_counting, trend_analysis, news_processing, incremental_processing
from api.core.celery_app import celery_app
from api.core.database import init_db
from config.logging_config import setup_logging

# Настройка логирования
setup_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Инициализация при запуске
    logger.info("🚀 Запуск FastAPI приложения TrendScorer")
    await init_db()
    yield
    # Очистка при завершении
    logger.info("🛑 Завершение FastAPI приложения")

# Создание FastAPI приложения
app = FastAPI(
    title="TrendScorer API",
    description="API для анализа трендов в новостях",
    version="1.0.0",
    lifespan=lifespan
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров
app.include_router(text_processing.router, prefix="/api/v1/text-processing", tags=["text-processing"])
app.include_router(word_counting.router, prefix="/api/v1/word-counting", tags=["word-counting"])
app.include_router(trend_analysis.router, prefix="/api/v1/trend-analysis", tags=["trend-analysis"])
app.include_router(news_processing.router, prefix="/api/v1/news", tags=["news"])
app.include_router(incremental_processing.router, prefix="/api/v1/processing", tags=["processing"])

@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "message": "TrendScorer API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """Проверка состояния системы"""
    return {
        "status": "healthy",
        "celery": "connected" if celery_app else "disconnected"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
