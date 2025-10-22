"""
Роутер для обработки текста
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from api.models.text_processing import (
    TextProcessingRequest, TextProcessingResult, BatchTextProcessingRequest,
    NewsProcessingRequest
)
from api.models.base import TaskResponse, BatchResponse
from api.tasks.text_processing_tasks import (
    process_single_text, process_batch_texts, process_news_collection
)
from api.core.celery_app import celery_app
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/process", response_model=TaskResponse)
async def process_text(request: TextProcessingRequest):
    """
    Обработка одного текста
    """
    try:
        task = process_single_text.delay(
            text=request.text,
            language=request.language,
            extract_entities=request.extract_entities,
            extract_keywords=request.extract_keywords,
            lemmatize=request.lemmatize
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача обработки текста создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи обработки текста: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process-batch", response_model=TaskResponse)
async def process_batch_texts(request: BatchTextProcessingRequest):
    """
    Батчевая обработка текстов
    """
    try:
        task = process_batch_texts.delay(
            texts=request.texts,
            batch_size=request.batch_size,
            language=request.language,
            extract_entities=request.extract_entities,
            extract_keywords=request.extract_keywords,
            lemmatize=request.lemmatize
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача батчевой обработки текстов создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи батчевой обработки: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process-news", response_model=TaskResponse)
async def process_news_collection(request: NewsProcessingRequest):
    """
    Обработка коллекции новостей
    """
    try:
        task = process_news_collection.delay(
            collection_name=request.collection_name,
            batch_size=request.batch_size,
            filters=request.filters,
            processing_options=request.processing_options
        )
        
        return TaskResponse(
            task_id=task.id,
            status="pending",
            message="Задача обработки коллекции новостей создана"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания задачи обработки коллекции: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/task/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """
    Получение статуса задачи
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
    Отмена задачи
    """
    try:
        celery_app.control.revoke(task_id, terminate=True)
        return {"message": "Задача отменена", "task_id": task_id}
        
    except Exception as e:
        logger.error(f"Ошибка отмены задачи: {e}")
        raise HTTPException(status_code=500, detail=str(e))
