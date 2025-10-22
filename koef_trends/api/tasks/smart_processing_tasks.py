"""
Умные задачи обработки, которые сами определяют что нужно делать
"""

from celery import current_task
from api.core.celery_app import celery_app
from core.word_counting.incremental_processor import IncrementalProcessor
from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor
import logging
import time
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name='smart_full_processing')
def smart_full_processing(self, force_full: bool = False) -> Dict[str, Any]:
    """
    Умная обработка: автоматически определяет что нужно делать
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Анализ состояния данных...'}
        )
        
        # Инициализация процессоров
        word_processor = IncrementalProcessor()
        trend_processor = TrendCoefficientProcessor()
        
        import asyncio
        asyncio.run(word_processor.connect())
        asyncio.run(trend_processor.connect())
        
        # Анализ состояния данных
        word_status = asyncio.run(word_processor.get_processing_status())
        trend_status = asyncio.run(trend_processor.get_processing_stats())
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': 'Определение стратегии обработки...',
                'word_status': word_status,
                'trend_status': trend_status
            }
        )
        
        # Определяем стратегию обработки
        strategy = determine_processing_strategy(word_status, trend_status, force_full)
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': f'Выполнение стратегии: {strategy["name"]}',
                'strategy': strategy
            }
        )
        
        results = {}
        
        # Выполняем обработку в зависимости от стратегии
        if strategy['need_word_counting']:
            current_task.update_state(
                state='PROGRESS',
                meta={'status': 'Этап 1: Обработка подсчета слов...'}
            )
            
            if strategy['word_counting_type'] == 'incremental':
                word_stats = asyncio.run(word_processor.process_new_news_batch(50))
            else:
                # Полная обработка всех данных
                word_stats = asyncio.run(process_all_word_counting(word_processor))
            
            results['word_counting'] = word_stats
        
        if strategy['need_trend_analysis']:
            current_task.update_state(
                state='PROGRESS',
                meta={'status': 'Этап 2: Анализ трендов...'}
            )
            
            if strategy['trend_analysis_type'] == 'incremental':
                trend_stats = asyncio.run(trend_processor.process_news_batch_trend_analysis(100))
            else:
                # Полная обработка всех данных
                trend_stats = asyncio.run(process_all_trend_analysis(trend_processor))
            
            results['trend_analysis'] = trend_stats
        
        # Отключение от базы данных
        asyncio.run(word_processor.disconnect())
        asyncio.run(trend_processor.disconnect())
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'strategy_used': strategy,
            'processing_time': processing_time,
            'results': results,
            'recommendations': generate_recommendations(results, strategy)
        }
        
    except Exception as e:
        logger.error(f"Ошибка умной обработки: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

def determine_processing_strategy(word_status: Dict, trend_status: Dict, force_full: bool) -> Dict[str, Any]:
    """
    Определение стратегии обработки на основе состояния данных
    """
    # Анализируем состояние подсчета слов
    total_news = word_status.get('data_quality', {}).get('total_documents', 0)
    processed_news = word_status.get('data_quality', {}).get('processed_documents', 0)
    word_counting_progress = (processed_news / total_news * 100) if total_news > 0 else 0
    
    # Анализируем состояние анализа трендов
    news_with_trends = trend_status.get('news_with_trends', 0)
    trend_analysis_progress = trend_status.get('progress_percent', 0)
    
    strategy = {
        'name': '',
        'need_word_counting': False,
        'need_trend_analysis': False,
        'word_counting_type': 'incremental',
        'trend_analysis_type': 'incremental',
        'reasoning': []
    }
    
    if force_full or word_counting_progress < 50:
        # Нужна полная обработка подсчета слов
        strategy['need_word_counting'] = True
        strategy['word_counting_type'] = 'full'
        strategy['reasoning'].append(f'Прогресс подсчета слов: {word_counting_progress:.1f}% - нужна полная обработка')
    elif word_counting_progress < 100:
        # Нужна инкрементальная обработка подсчета слов
        strategy['need_word_counting'] = True
        strategy['word_counting_type'] = 'incremental'
        strategy['reasoning'].append(f'Прогресс подсчета слов: {word_counting_progress:.1f}% - нужна инкрементальная обработка')
    
    if force_full or trend_analysis_progress < 50:
        # Нужна полная обработка анализа трендов
        strategy['need_trend_analysis'] = True
        strategy['trend_analysis_type'] = 'full'
        strategy['reasoning'].append(f'Прогресс анализа трендов: {trend_analysis_progress:.1f}% - нужна полная обработка')
    elif trend_analysis_progress < 100:
        # Нужна инкрементальная обработка анализа трендов
        strategy['need_trend_analysis'] = True
        strategy['trend_analysis_type'] = 'incremental'
        strategy['reasoning'].append(f'Прогресс анализа трендов: {trend_analysis_progress:.1f}% - нужна инкрементальная обработка')
    
    # Определяем название стратегии
    if strategy['need_word_counting'] and strategy['need_trend_analysis']:
        if strategy['word_counting_type'] == 'full' or strategy['trend_analysis_type'] == 'full':
            strategy['name'] = 'Полная обработка всех данных'
        else:
            strategy['name'] = 'Инкрементальная обработка новых данных'
    elif strategy['need_word_counting']:
        strategy['name'] = f'Обработка подсчета слов ({strategy["word_counting_type"]})'
    elif strategy['need_trend_analysis']:
        strategy['name'] = f'Анализ трендов ({strategy["trend_analysis_type"]})'
    else:
        strategy['name'] = 'Все данные уже обработаны'
    
    return strategy

async def process_all_word_counting(processor) -> Dict[str, Any]:
    """
    Полная обработка подсчета слов для всех данных
    """
    # Здесь должна быть логика полной обработки
    # Пока возвращаем заглушку
    return {
        'processed': 0,
        'words_updated': 0,
        'news_marked': 0,
        'type': 'full'
    }

async def process_all_trend_analysis(processor) -> Dict[str, Any]:
    """
    Полная обработка анализа трендов для всех данных
    """
    # Здесь должна быть логика полной обработки
    # Пока возвращаем заглушку
    return {
        'processed': 0,
        'trend_scores_updated': 0,
        'words_analyzed': 0,
        'words_saved': 0,
        'type': 'full'
    }

def generate_recommendations(results: Dict, strategy: Dict) -> List[str]:
    """
    Генерация рекомендаций на основе результатов
    """
    recommendations = []
    
    if strategy['name'] == 'Все данные уже обработаны':
        recommendations.append('✅ Все данные обработаны. Рекомендуется запускать обработку при добавлении новых данных.')
    elif 'инкрементальная' in strategy['name'].lower():
        recommendations.append('🔄 Рекомендуется настроить автоматический запуск при добавлении новых данных.')
    elif 'полная' in strategy['name'].lower():
        recommendations.append('🚀 Рекомендуется запустить полную обработку для всех данных.')
    
    return recommendations
