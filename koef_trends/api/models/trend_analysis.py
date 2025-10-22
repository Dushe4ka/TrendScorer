"""
Модели для анализа трендов
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date

class TrendAnalysisRequest(BaseModel):
    """Запрос на анализ трендов"""
    days_back: int = Field(default=30, ge=1, le=365, description="Количество дней назад для анализа")
    min_trend_score: float = Field(default=0.5, ge=0.0, le=1.0, description="Минимальный коэффициент тренда")
    algorithm: str = Field(default="ewma", description="Алгоритм анализа трендов")
    batch_size: int = Field(default=100, ge=1, le=500)

class TrendResult(BaseModel):
    """Результат анализа тренда"""
    word: str
    trend_score: float
    trend_direction: str  # "up", "down", "stable"
    confidence: float
    period_start: date
    period_end: date
    word_count: int
    growth_rate: float

class TrendAnalysisStats(BaseModel):
    """Статистика анализа трендов"""
    total_words_analyzed: int
    trending_words: int
    processing_time: float
    algorithm_used: str
    period_days: int

class TrendAnalysisResponse(BaseModel):
    """Ответ на запрос анализа трендов"""
    success: bool
    message: str
    task_id: str
    stats: Optional[TrendAnalysisStats] = None
    trending_words: Optional[List[TrendResult]] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class AssignTrendScoresRequest(BaseModel):
    """Запрос на присвоение коэффициентов трендовости"""
    collection_name: str = Field(..., description="Название коллекции новостей")
    batch_size: int = Field(default=100, ge=1, le=500)
    min_trend_score: float = Field(default=0.5, ge=0.0, le=1.0)
    filters: Optional[Dict[str, Any]] = Field(None, description="Фильтры для выборки")
