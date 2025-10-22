"""
Роутер для анализа трендов
"""

from fastapi import APIRouter, HTTPException
from api.models.trend_analysis import (
    TrendAnalysisRequest, TrendAnalysisResponse, AssignTrendScoresRequest
)
from api.models.base import TaskResponse
from api.tasks.trend_analysis_tasks import analyze_word_trends, assign_trend_scores
from api.core.celery_app import celery_app
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/analyze", response_model=TaskResponse)
async def analyze_trends(request: TrendAnalysisRequest):
    """
    Анализ трендов слов
    """
    try:
        task = analyze_word_trends.delay(
            days_back=request.days_back,
            min_trend_score=request.min_trend_score,
            algorithm=request.algorithm,
            batch_size=request.batch_size
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача анализа трендов создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи анализа трендов: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/assign-scores", response_model=TaskResponse)
async def assign_trend_scores_to_news(request: AssignTrendScoresRequest):
    """
    Присвоение коэффициентов трендовости новостям
    """
    try:
        task = assign_trend_scores.delay(
            collection_name=request.collection_name,
            batch_size=request.batch_size,
            min_trend_score=request.min_trend_score,
            filters=request.filters
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача присвоения коэффициентов трендовости создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи присвоения коэффициентов: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/task/{task_id}", response_model=TrendAnalysisResponse)
async def get_trend_analysis_status(task_id: str):
    """
    Получение статуса задачи анализа трендов
    """
    try:
        task_result = celery_app.AsyncResult(task_id)
        
        if task_result.state == 'PENDING':
            status = "pending"
        elif task_result.state == 'PROGRESS':
            status = "started"
        elif task_result.state == 'SUCCESS':
            status = "success"
        elif task_result.state == 'FAILURE':
            status = "failure"
        else:
            status = task_result.state.lower()
        
        result = task_result.result if task_result.ready() else None
        
        if result and result.get('success'):
            return TrendAnalysisResponse(
                success=True,
                message="Анализ трендов завершен успешно",
                task_id=task_id,
                stats={
                    "total_words_analyzed": result.get('total_words_analyzed', 0),
                    "trending_words": result.get('trending_words', 0),
                    "processing_time": result.get('processing_time', 0.0),
                    "algorithm_used": result.get('algorithm_used', ''),
                    "period_days": result.get('period_days', 0)
                },
                trending_words=result.get('trending_words', [])
            )
        else:
            return TrendAnalysisResponse(
                success=False,
                message="Ошибка анализа трендов",
                task_id=task_id,
                error=str(task_result.info) if task_result.failed() else None
            )
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса задачи анализа трендов: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/trending-words")
async def get_trending_words(limit: int = 50):
    """
    Получение списка трендовых слов
    """
    try:
        # Здесь можно добавить логику получения трендовых слов из базы данных
        return {
            "message": "Получение трендовых слов (функция в разработке)",
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения трендовых слов: {e}")
        raise HTTPException(status_code=500, detail=str(e))
