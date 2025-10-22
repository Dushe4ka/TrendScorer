"""
Роутер для инкрементальной обработки
"""

from fastapi import APIRouter, HTTPException
from api.models.base import TaskResponse
from api.tasks.incremental_processing_tasks import (
    process_incremental_word_counting,
    process_incremental_trend_analysis,
    process_specific_news,
    get_incremental_processing_status,
    get_trend_analysis_status,
    get_trending_news,
    process_incremental_full_cycle
)
from api.tasks.smart_processing_tasks import smart_full_processing
from api.core.celery_app import celery_app
from pydantic import BaseModel, Field
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

class IncrementalWordCountingRequest(BaseModel):
    """Запрос на инкрементальную обработку подсчета слов"""
    batch_size: int = Field(default=50, ge=1, le=500, description="Размер батча для обработки")

class IncrementalTrendAnalysisRequest(BaseModel):
    """Запрос на инкрементальную обработку анализа трендов"""
    batch_size: int = Field(default=100, ge=1, le=500, description="Размер батча для обработки")

class ProcessSpecificNewsRequest(BaseModel):
    """Запрос на обработку конкретных новостей"""
    news_ids: List[str] = Field(..., min_items=1, max_items=100, description="Список ID новостей для обработки")

class GetTrendingNewsRequest(BaseModel):
    """Запрос на получение трендовых новостей"""
    limit: int = Field(default=100, ge=1, le=1000, description="Максимальное количество новостей")
    min_trend_score: float = Field(default=0.5, ge=0.0, le=1.0, description="Минимальный коэффициент трендовости")

class FullCycleRequest(BaseModel):
    """Запрос на полный цикл инкрементальной обработки"""
    word_batch_size: int = Field(default=50, ge=1, le=500, description="Размер батча для подсчета слов")
    trend_batch_size: int = Field(default=100, ge=1, le=500, description="Размер батча для анализа трендов")

class SmartProcessingRequest(BaseModel):
    """Запрос на умную обработку"""
    force_full: bool = Field(default=False, description="Принудительная полная обработка всех данных")

@router.post("/word-counting", response_model=TaskResponse)
async def start_incremental_word_counting(request: IncrementalWordCountingRequest):
    """
    Запуск инкрементальной обработки подсчета слов
    """
    try:
        task = process_incremental_word_counting.delay(
            batch_size=request.batch_size
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача инкрементальной обработки подсчета слов создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи инкрементальной обработки: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/trend-analysis", response_model=TaskResponse)
async def start_incremental_trend_analysis(request: IncrementalTrendAnalysisRequest):
    """
    Запуск инкрементальной обработки анализа трендов
    """
    try:
        task = process_incremental_trend_analysis.delay(
            batch_size=request.batch_size
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача инкрементальной обработки анализа трендов создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи инкрементального анализа: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process-specific-news", response_model=TaskResponse)
async def start_process_specific_news(request: ProcessSpecificNewsRequest):
    """
    Обработка конкретных новостей по ID
    """
    try:
        task = process_specific_news.delay(
            news_ids=request.news_ids
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message=f"Задача обработки {len(request.news_ids)} новостей создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи обработки конкретных новостей: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status/word-counting", response_model=TaskResponse)
async def get_word_counting_status():
    """
    Получение статуса инкрементальной обработки подсчета слов
    """
    try:
        task = get_incremental_processing_status.delay()
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача получения статуса обработки создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи получения статуса: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status/trend-analysis", response_model=TaskResponse)
async def get_trend_analysis_status():
    """
    Получение статуса анализа трендов
    """
    try:
        task = get_trend_analysis_status.delay()
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача получения статуса анализа трендов создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи получения статуса анализа: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/trending-news", response_model=TaskResponse)
async def get_trending_news(request: GetTrendingNewsRequest):
    """
    Получение трендовых новостей
    """
    try:
        task = get_trending_news.delay(
            limit=request.limit,
            min_trend_score=request.min_trend_score
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача получения трендовых новостей создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи получения трендовых новостей: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/full-cycle", response_model=TaskResponse)
async def start_full_cycle_processing(request: FullCycleRequest):
    """
    Запуск полного цикла инкрементальной обработки: подсчет слов + анализ трендов
    """
    try:
        task = process_incremental_full_cycle.delay(
            word_batch_size=request.word_batch_size,
            trend_batch_size=request.trend_batch_size
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача полного цикла инкрементальной обработки создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи полного цикла: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/smart-processing", response_model=TaskResponse)
async def start_smart_processing(request: SmartProcessingRequest):
    """
    Умная обработка: автоматически определяет что нужно делать
    """
    try:
        task = smart_full_processing.delay(
            force_full=request.force_full
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача умной обработки создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи умной обработки: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/task/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """
    Получение статуса задачи инкрементальной обработки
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
        
        return TaskResponse(
            task_id=task_id,
            status=status,
            result=task_result.result if task_result.ready() else None,
            error=str(task_result.info) if task_result.failed() else None
        )
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса задачи: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/task/{task_id}")
async def cancel_task(task_id: str):
    """
    Отмена задачи инкрементальной обработки
    """
    try:
        celery_app.control.revoke(task_id, terminate=True)
        return {"message": "Задача отменена", "task_id": task_id}
        
    except Exception as e:
        logger.error(f"Ошибка отмены задачи: {e}")
        raise HTTPException(status_code=500, detail=str(e))
