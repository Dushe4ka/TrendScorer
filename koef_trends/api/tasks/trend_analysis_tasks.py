"""
Celery задачи для анализа трендов
"""

from celery import current_task
from api.core.celery_app import celery_app
from api.core.database import get_database
from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor
from algorithms.trend_coefficient import TrendCoefficientCalculator
import logging
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name='analyze_word_trends')
def analyze_word_trends(self, days_back: int = 30, min_trend_score: float = 0.5,
                       algorithm: str = "ewma", batch_size: int = 100) -> Dict[str, Any]:
    """
    Анализ трендов слов
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация анализа трендов...'}
        )
        
        # Инициализация процессора трендов
        trend_processor = TrendCoefficientProcessor()
        
        # Получение базы данных
        database = get_database()
        word_counts_collection = database['word_counts']
        
        # Определение периода анализа
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': 'Получение данных для анализа...',
                'period_start': start_date.isoformat(),
                'period_end': end_date.isoformat()
            }
        )
        
        # Получение слов для анализа
        words_cursor = word_counts_collection.find({
            'count': {'$gte': 10}  # Минимальная частота
        }).limit(1000)
        
        words_to_analyze = list(words_cursor)
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': 'Анализ трендов слов...',
                'words_to_analyze': len(words_to_analyze),
                'processed': 0
            }
        )
        
        trending_words = []
        processed_count = 0
        
        # Инициализация анализатора трендов
        trend_analyzer = TrendCoefficientCalculator()
        
        for word_data in words_to_analyze:
            word = word_data['word']
            
            current_task.update_state(
                state='PROGRESS',
                meta={
                    'status': f'Анализ слова: {word}',
                    'words_to_analyze': len(words_to_analyze),
                    'processed': processed_count,
                    'progress': (processed_count / len(words_to_analyze)) * 100
                }
            )
            
            try:
                # Получение временных данных для слова
                time_series_data = trend_processor.get_word_time_series(
                    word=word,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if time_series_data and len(time_series_data) > 7:  # Минимум неделя данных
                    # Анализ тренда
                    trend_result = trend_analyzer.calculate_trend_coefficient(time_series_data)
                    
                    if trend_result['trend_coefficient'] >= min_trend_score:
                        trending_words.append({
                            'word': word,
                            'trend_score': trend_result['trend_coefficient'],
                            'trend_direction': 'up' if trend_result['trend_coefficient'] > 0.5 else 'down',
                            'confidence': trend_result['trend_coefficient'],
                            'period_start': start_date.isoformat(),
                            'period_end': end_date.isoformat(),
                            'word_count': word_data['count'],
                            'growth_rate': trend_result['trend_coefficient']
                        })
                
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Ошибка анализа тренда для слова {word}: {e}")
                continue
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'total_words_analyzed': processed_count,
            'trending_words': len(trending_words),
            'processing_time': processing_time,
            'algorithm_used': algorithm,
            'period_days': days_back,
            'trending_words': sorted(trending_words, key=lambda x: x['trend_score'], reverse=True)
        }
        
    except Exception as e:
        logger.error(f"Ошибка анализа трендов: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='assign_trend_scores')
def assign_trend_scores(self, collection_name: str, batch_size: int = 100,
                       min_trend_score: float = 0.5, filters: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Присвоение коэффициентов трендовости новостям
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация присвоения коэффициентов...'}
        )
        
        # Получение базы данных
        database = get_database()
        news_collection = database[collection_name]
        word_counts_collection = database['word_counts']
        
        # Получение трендовых слов
        trending_words_cursor = word_counts_collection.find({
            'trend_score': {'$gte': min_trend_score}
        })
        
        trending_words = list(trending_words_cursor)
        trending_words_dict = {word['word']: word['trend_score'] for word in trending_words}
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': 'Обработка новостей...',
                'trending_words_count': len(trending_words_dict),
                'processed': 0
            }
        )
        
        processed_count = 0
        updated_count = 0
        
        # Обработка новостей батчами
        for batch in news_collection.find(filters or {}).batch_size(batch_size):
            current_task.update_state(
                state='PROGRESS',
                meta={
                    'status': f'Обработка батча новостей...',
                    'processed': processed_count,
                    'updated': updated_count
                }
            )
            
            for news_doc in batch:
                try:
                    # Получение текста новости
                    text = news_doc.get('processed_text') or news_doc.get('text', '')
                    
                    if text:
                        # Подсчет коэффициента трендовости
                        trend_score = 0.0
                        word_count = 0
                        
                        words = text.lower().split()
                        for word in words:
                            if word in trending_words_dict:
                                trend_score += trending_words_dict[word]
                                word_count += 1
                        
                        if word_count > 0:
                            trend_score = trend_score / word_count
                        
                        # Обновление документа
                        news_collection.update_one(
                            {'_id': news_doc['_id']},
                            {
                                '$set': {
                                    'trend_score': trend_score,
                                    'trend_words_count': word_count,
                                    'trend_updated_at': time.time()
                                }
                            }
                        )
                        updated_count += 1
                    
                    processed_count += 1
                    
                except Exception as e:
                    logger.error(f"Ошибка обработки новости {news_doc.get('_id')}: {e}")
                    continue
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'total_processed': processed_count,
            'updated_news': updated_count,
            'trending_words_used': len(trending_words_dict),
            'processing_time': processing_time
        }
        
    except Exception as e:
        logger.error(f"Ошибка присвоения коэффициентов трендовости: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise
