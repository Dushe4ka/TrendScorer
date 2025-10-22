"""
Celery задачи для обработки новостей
"""

from celery import current_task
from api.core.celery_app import celery_app
from api.core.database import get_database
import logging
import time
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name='process_news_pipeline')
def process_news_pipeline(self, collection_name: str, batch_size: int = 100,
                         filters: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Полный пайплайн обработки новостей
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Запуск полного пайплайна обработки...'}
        )
        
        # Этап 1: Обработка текста
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Этап 1: Обработка текста новостей...'}
        )
        
        text_processing_task = process_news_collection.delay(
            collection_name=collection_name,
            batch_size=batch_size,
            filters=filters
        )
        
        # Ожидание завершения обработки текста
        text_processing_result = text_processing_task.get()
        
        if not text_processing_result['success']:
            raise Exception("Ошибка обработки текста")
        
        # Этап 2: Подсчет слов
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Этап 2: Подсчет слов...'}
        )
        
        word_counting_task = count_words_collection.delay(
            collection_name=collection_name,
            batch_size=batch_size,
            filters=filters
        )
        
        word_counting_result = word_counting_task.get()
        
        if not word_counting_result['success']:
            raise Exception("Ошибка подсчета слов")
        
        # Этап 3: Анализ трендов
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Этап 3: Анализ трендов...'}
        )
        
        trend_analysis_task = analyze_word_trends.delay(
            days_back=30,
            min_trend_score=0.5
        )
        
        trend_analysis_result = trend_analysis_task.get()
        
        if not trend_analysis_result['success']:
            raise Exception("Ошибка анализа трендов")
        
        # Этап 4: Присвоение коэффициентов трендовости
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Этап 4: Присвоение коэффициентов трендовости...'}
        )
        
        assign_scores_task = assign_trend_scores.delay(
            collection_name=collection_name,
            batch_size=batch_size,
            min_trend_score=0.5,
            filters=filters
        )
        
        assign_scores_result = assign_scores_task.get()
        
        if not assign_scores_result['success']:
            raise Exception("Ошибка присвоения коэффициентов")
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'pipeline_completed': True,
            'processing_time': processing_time,
            'stages': {
                'text_processing': text_processing_result,
                'word_counting': word_counting_result,
                'trend_analysis': trend_analysis_result,
                'assign_scores': assign_scores_result
            }
        }
        
    except Exception as e:
        logger.error(f"Ошибка пайплайна обработки новостей: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='get_processing_status')
def get_processing_status(self, task_ids: List[str]) -> Dict[str, Any]:
    """
    Получение статуса обработки по ID задач
    """
    try:
        results = {}
        
        for task_id in task_ids:
            try:
                task_result = celery_app.AsyncResult(task_id)
                results[task_id] = {
                    'status': task_result.status,
                    'result': task_result.result if task_result.ready() else None,
                    'info': task_result.info
                }
            except Exception as e:
                results[task_id] = {
                    'status': 'ERROR',
                    'error': str(e)
                }
        
        return {
            'success': True,
            'task_statuses': results
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса задач: {e}")
        return {
            'success': False,
            'error': str(e)
        }
