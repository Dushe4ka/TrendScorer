"""
Роутер для подсчета слов
"""

from fastapi import APIRouter, HTTPException
from api.models.word_counting import (
    WordCountingRequest, WordCountingResponse, WordCountingStats
)
from api.models.base import TaskResponse
from api.tasks.word_counting_tasks import count_words_collection, update_word_counts
from api.core.celery_app import celery_app
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/count", response_model=TaskResponse)
async def count_words(request: WordCountingRequest):
    """
    Подсчет слов в коллекции
    """
    try:
        task = count_words_collection.delay(
            collection_name=request.collection_name,
            batch_size=request.batch_size,
            filters=request.filters,
            min_word_length=request.min_word_length,
            exclude_stopwords=request.exclude_stopwords
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача подсчета слов создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи подсчета слов: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/task/{task_id}", response_model=WordCountingResponse)
async def get_word_counting_status(task_id: str):
    """
    Получение статуса задачи подсчета слов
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
            stats = WordCountingStats(
                total_words=result.get('total_words', 0),
                unique_words=result.get('unique_words', 0),
                total_documents=result.get('total_documents', 0),
                processing_time=result.get('processing_time', 0.0),
                batch_size=result.get('batch_size', 0),
                processed_batches=result.get('batch_count', 0)
            )
            
            return WordCountingResponse(
                success=True,
                message="Подсчет слов завершен успешно",
                task_id=task_id,
                stats=stats,
                top_words=result.get('top_words', [])
            )
        else:
            return WordCountingResponse(
                success=False,
                message="Ошибка подсчета слов",
                task_id=task_id,
                error=str(task_result.info) if task_result.failed() else None
            )
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса задачи подсчета слов: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats/{collection_name}")
async def get_word_counting_stats(collection_name: str):
    """
    Получение статистики подсчета слов для коллекции
    """
    try:
        # Здесь можно добавить логику получения статистики из базы данных
        return {
            "collection_name": collection_name,
            "message": "Статистика подсчета слов (функция в разработке)"
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения статистики: {e}")
        raise HTTPException(status_code=500, detail=str(e))
