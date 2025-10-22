"""
Роутер для обработки новостей
"""

from fastapi import APIRouter, HTTPException
from api.models.base import TaskResponse, BatchResponse
from api.tasks.news_processing_tasks import process_news_pipeline, get_processing_status
from api.core.celery_app import celery_app
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/process-pipeline", response_model=TaskResponse)
async def process_full_pipeline(
    collection_name: str,
    batch_size: int = 100,
    filters: Dict[str, Any] = None
):
    """
    Запуск полного пайплайна обработки новостей
    """
    try:
        task = process_news_pipeline.delay(
            collection_name=collection_name,
            batch_size=batch_size,
            filters=filters
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача полного пайплайна обработки создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи пайплайна: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/task/{task_id}", response_model=TaskResponse)
async def get_pipeline_status(task_id: str):
    """
    Получение статуса пайплайна обработки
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
        logger.error(f"Ошибка получения статуса пайплайна: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/status", response_model=Dict[str, Any])
async def get_multiple_task_status(task_ids: List[str]):
    """
    Получение статуса нескольких задач
    """
    try:
        task = get_processing_status.delay(task_ids)
        result = task.get()
        
        return result
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса задач: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """
    Проверка состояния системы обработки новостей
    """
    try:
        # Проверка подключения к Celery
        celery_stats = celery_app.control.inspect().stats()
        
        return {
            "status": "healthy",
            "celery_workers": len(celery_stats) if celery_stats else 0,
            "message": "Система обработки новостей работает"
        }
        
    except Exception as e:
        logger.error(f"Ошибка проверки состояния: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
