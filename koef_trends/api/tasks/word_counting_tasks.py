"""
Celery задачи для подсчета слов
"""

from celery import current_task
from api.core.celery_app import celery_app
from api.core.database import get_database
from core.word_counting.high_performance_word_counter import HighPerformanceWordCounter
import logging
import time
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name='count_words_collection')
def count_words_collection(self, collection_name: str, batch_size: int = 100,
                          filters: Dict[str, Any] = None, min_word_length: int = 3,
                          exclude_stopwords: bool = True) -> Dict[str, Any]:
    """
    Подсчет слов в коллекции
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация подсчета слов...'}
        )
        
        # Инициализация счетчика слов
        word_counter = HighPerformanceWordCounter(
            min_word_length=min_word_length,
            exclude_stopwords=exclude_stopwords
        )
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Подключение к базе данных...'}
        )
        
        # Получение базы данных
        database = get_database()
        collection = database[collection_name]
        
        # Подсчет общего количества документов
        total_docs = collection.count_documents(filters or {})
        
        current_task.update_state(
            state='PROGRESS',
            meta={
                'status': 'Начало подсчета слов...',
                'total_documents': total_docs,
                'processed': 0
            }
        )
        
        processed_count = 0
        batch_count = 0
        
        # Обработка батчами
        for batch in collection.find(filters or {}).batch_size(batch_size):
            batch_count += 1
            
            current_task.update_state(
                state='PROGRESS',
                meta={
                    'status': f'Обработка батча {batch_count}',
                    'total_documents': total_docs,
                    'processed': processed_count,
                    'progress': (processed_count / total_docs) * 100
                }
            )
            
            # Подсчет слов в батче
            batch_texts = []
            for doc in batch:
                if 'processed_text' in doc:
                    batch_texts.append(doc['processed_text'])
                elif 'text' in doc:
                    batch_texts.append(doc['text'])
            
            if batch_texts:
                word_counter.process_batch(batch_texts)
                processed_count += len(batch_texts)
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Финализация подсчета...'}
        )
        
        # Получение результатов
        word_counts = word_counter.get_word_counts()
        top_words = word_counter.get_top_words(100)
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'total_documents': total_docs,
            'processed_documents': processed_count,
            'unique_words': len(word_counts),
            'total_words': sum(word_counts.values()),
            'processing_time': processing_time,
            'batch_count': batch_count,
            'top_words': [
                {
                    'word': word,
                    'count': count,
                    'frequency': count / sum(word_counts.values())
                }
                for word, count in top_words
            ]
        }
        
    except Exception as e:
        logger.error(f"Ошибка подсчета слов: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='update_word_counts')
def update_word_counts(self, collection_name: str, word_counts: Dict[str, int]) -> Dict[str, Any]:
    """
    Обновление счетчиков слов в базе данных
    """
    try:
        start_time = time.time()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Обновление счетчиков слов...'}
        )
        
        # Получение базы данных
        database = get_database()
        word_counts_collection = database['word_counts']
        
        # Пакетное обновление счетчиков
        operations = []
        for word, count in word_counts.items():
            operations.append({
                'updateOne': {
                    'filter': {'word': word},
                    'update': {
                        '$inc': {'count': count},
                        '$set': {'last_updated': time.time()}
                    },
                    'upsert': True
                }
            })
        
        # Выполнение операций
        if operations:
            word_counts_collection.bulk_write(operations)
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'updated_words': len(word_counts),
            'processing_time': processing_time
        }
        
    except Exception as e:
        logger.error(f"Ошибка обновления счетчиков слов: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise
