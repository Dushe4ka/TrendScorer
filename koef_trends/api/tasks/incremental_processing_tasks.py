"""
Celery задачи для инкрементальной обработки
"""

from celery import current_task
from api.core.celery_app import celery_app
from core.word_counting.incremental_processor import IncrementalProcessor
from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor
import logging
import time
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name='process_incremental_word_counting')
def process_incremental_word_counting(self, batch_size: int = 50) -> Dict[str, Any]:
    """
    Инкрементальная обработка подсчета слов для новых данных
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация инкрементальной обработки...'}
        )
        
        # Инициализация процессора
        processor = IncrementalProcessor()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Подключение к базе данных...'}
        )
        
        # Подключение к базе данных
        import asyncio
        asyncio.run(processor.connect())
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Обработка новых новостей...'}
        )
        
        # Обработка новых новостей
        stats = asyncio.run(processor.process_new_news_batch(batch_size))
        
        # Отключение от базы данных
        asyncio.run(processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'processed_news': stats.get('processed', 0),
            'words_updated': stats.get('words_updated', 0),
            'news_marked': stats.get('news_marked', 0),
            'processing_time': processing_time,
            'batch_size': batch_size
        }
        
    except Exception as e:
        logger.error(f"Ошибка инкрементальной обработки подсчета слов: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='process_incremental_trend_analysis')
def process_incremental_trend_analysis(self, batch_size: int = 100) -> Dict[str, Any]:
    """
    Инкрементальная обработка анализа трендов для новых данных
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация анализа трендов...'}
        )
        
        # Инициализация процессора
        processor = TrendCoefficientProcessor()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Подключение к базе данных...'}
        )
        
        # Подключение к базе данных
        import asyncio
        asyncio.run(processor.connect())
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Обработка новостей для анализа трендов...'}
        )
        
        # Обработка новостей для анализа трендов
        stats = asyncio.run(processor.process_news_batch_trend_analysis(batch_size))
        
        # Отключение от базы данных
        asyncio.run(processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'processed_news': stats.get('processed', 0),
            'trend_scores_updated': stats.get('trend_scores_updated', 0),
            'words_analyzed': stats.get('words_analyzed', 0),
            'words_saved': stats.get('words_saved', 0),
            'processing_time': processing_time,
            'batch_size': batch_size
        }
        
    except Exception as e:
        logger.error(f"Ошибка инкрементального анализа трендов: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='process_specific_news')
def process_specific_news(self, news_ids: List[str]) -> Dict[str, Any]:
    """
    Обработка конкретных новостей по ID
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация обработки конкретных новостей...'}
        )
        
        # Инициализация процессора
        processor = IncrementalProcessor()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Подключение к базе данных...'}
        )
        
        # Подключение к базе данных
        import asyncio
        asyncio.run(processor.connect())
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': f'Обработка {len(news_ids)} новостей...'}
        )
        
        # Обработка конкретных новостей
        stats = asyncio.run(processor.process_specific_news(news_ids))
        
        # Отключение от базы данных
        asyncio.run(processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'processed_news': stats.get('processed', 0),
            'words_updated': stats.get('words_updated', 0),
            'news_marked': stats.get('news_marked', 0),
            'processing_time': processing_time,
            'news_ids': news_ids
        }
        
    except Exception as e:
        logger.error(f"Ошибка обработки конкретных новостей: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='get_incremental_processing_status')
def get_incremental_processing_status(self) -> Dict[str, Any]:
    """
    Получение статуса инкрементальной обработки
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Получение статуса обработки...'}
        )
        
        # Инициализация процессора
        processor = IncrementalProcessor()
        
        # Подключение к базе данных
        import asyncio
        asyncio.run(processor.connect())
        
        # Получение статуса
        status = asyncio.run(processor.get_processing_status())
        
        # Отключение от базы данных
        asyncio.run(processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'status': status,
            'processing_time': processing_time
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса обработки: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='get_trend_analysis_status')
def get_trend_analysis_status(self) -> Dict[str, Any]:
    """
    Получение статуса анализа трендов
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Получение статуса анализа трендов...'}
        )
        
        # Инициализация процессора
        processor = TrendCoefficientProcessor()
        
        # Подключение к базе данных
        import asyncio
        asyncio.run(processor.connect())
        
        # Получение статуса
        status = asyncio.run(processor.get_processing_stats())
        
        # Отключение от базы данных
        asyncio.run(processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'status': status,
            'processing_time': processing_time
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса анализа трендов: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='get_trending_news')
def get_trending_news(self, limit: int = 100, min_trend_score: float = 0.5) -> Dict[str, Any]:
    """
    Получение трендовых новостей
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Получение трендовых новостей...'}
        )
        
        # Инициализация процессора
        processor = TrendCoefficientProcessor()
        
        # Подключение к базе данных
        import asyncio
        asyncio.run(processor.connect())
        
        # Получение трендовых новостей
        trending_news = asyncio.run(processor.get_trending_news(limit, min_trend_score))
        
        # Отключение от базы данных
        asyncio.run(processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'trending_news': trending_news,
            'count': len(trending_news),
            'limit': limit,
            'min_trend_score': min_trend_score,
            'processing_time': processing_time
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения трендовых новостей: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='process_incremental_full_cycle')
def process_incremental_full_cycle(self, word_batch_size: int = 50, trend_batch_size: int = 100) -> Dict[str, Any]:
    """
    Полный цикл инкрементальной обработки: подсчет слов + анализ трендов
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Начало полного цикла инкрементальной обработки...'}
        )
        
        # Этап 1: Инкрементальный подсчет слов
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Этап 1: Инкрементальный подсчет слов...'}
        )
        
        word_processor = IncrementalProcessor()
        import asyncio
        asyncio.run(word_processor.connect())
        
        word_stats = asyncio.run(word_processor.process_new_news_batch(word_batch_size))
        asyncio.run(word_processor.disconnect())
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': 'Этап 2: Анализ трендов...',
                'word_counting_completed': True,
                'words_processed': word_stats.get('processed', 0),
                'words_updated': word_stats.get('words_updated', 0)
            }
        )
        
        # Этап 2: Инкрементальный анализ трендов
        trend_processor = TrendCoefficientProcessor()
        asyncio.run(trend_processor.connect())
        
        trend_stats = asyncio.run(trend_processor.process_news_batch_trend_analysis(trend_batch_size))
        asyncio.run(trend_processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'full_cycle_completed': True,
            'processing_time': processing_time,
            'stages': {
                'word_counting': {
                    'processed_news': word_stats.get('processed', 0),
                    'words_updated': word_stats.get('words_updated', 0),
                    'news_marked': word_stats.get('news_marked', 0),
                    'batch_size': word_batch_size
                },
                'trend_analysis': {
                    'processed_news': trend_stats.get('processed', 0),
                    'trend_scores_updated': trend_stats.get('trend_scores_updated', 0),
                    'words_analyzed': trend_stats.get('words_analyzed', 0),
                    'words_saved': trend_stats.get('words_saved', 0),
                    'batch_size': trend_batch_size
                }
            },
            'total_processed': word_stats.get('processed', 0) + trend_stats.get('processed', 0),
            'total_words_updated': word_stats.get('words_updated', 0),
            'total_trend_scores_updated': trend_stats.get('trend_scores_updated', 0)
        }
        
    except Exception as e:
        logger.error(f"Ошибка полного цикла инкрементальной обработки: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise
