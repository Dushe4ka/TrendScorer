"""
Celery задачи для обработки текста
"""

from celery import current_task
from api.core.celery_app import celery_app
from api.core.database import get_database
from core.text_processing.optimized_text_processor import OptimizedTextProcessor
from api.models.text_processing import TextProcessingResult
import logging
import time
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name='process_single_text')
def process_single_text(self, text: str, language: str = None, 
                       extract_entities: bool = True, extract_keywords: bool = True, 
                       lemmatize: bool = True) -> Dict[str, Any]:
    """
    Обработка одного текста
    """
    try:
        start_time = time.time()
        
        # Обновление статуса задачи
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Инициализация обработчика текста...'}
        )
        
        # Инициализация процессора
        processor = OptimizedTextProcessor()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'status': 'Обработка текста...'}
        )
        
        # Обработка текста
        result = processor.process_text(
            text=text,
            language=language,
            extract_entities=extract_entities,
            extract_keywords=extract_keywords,
            lemmatize=lemmatize
        )
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'result': {
                'original_text': text,
                'cleaned_text': result.get('cleaned_text', ''),
                'language': result.get('language', 'unknown'),
                'entities': result.get('entities', []),
                'keywords': result.get('keywords', []),
                'lemmatized_text': result.get('lemmatized_text', ''),
                'processing_time': processing_time
            }
        }
        
    except Exception as e:
        logger.error(f"Ошибка обработки текста: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='process_batch_texts')
def process_batch_texts(self, texts: List[str], batch_size: int = 100,
                       language: str = None, extract_entities: bool = True,
                       extract_keywords: bool = True, lemmatize: bool = True) -> Dict[str, Any]:
    """
    Батчевая обработка текстов
    """
    try:
        start_time = time.time()
        total_texts = len(texts)
        processed_count = 0
        results = []
        
        # Инициализация процессора
        processor = OptimizedTextProcessor()
        
        for i in range(0, total_texts, batch_size):
            batch = texts[i:i + batch_size]
            
            current_task.update_state(
                state='PROGRESS',
                meta={
                    'status': f'Обработка батча {i//batch_size + 1}',
                    'processed': processed_count,
                    'total': total_texts,
                    'progress': (processed_count / total_texts) * 100
                }
            )
            
            # Обработка батча
            batch_results = []
            for text in batch:
                try:
                    result = processor.process_text(
                        text=text,
                        language=language,
                        extract_entities=extract_entities,
                        extract_keywords=extract_keywords,
                        lemmatize=lemmatize
                    )
                    batch_results.append(result)
                    processed_count += 1
                except Exception as e:
                    logger.error(f"Ошибка обработки текста в батче: {e}")
                    batch_results.append({'error': str(e)})
                    processed_count += 1
            
            results.extend(batch_results)
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'total_processed': processed_count,
            'total_texts': total_texts,
            'processing_time': processing_time,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"Ошибка батчевой обработки: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise

@celery_app.task(bind=True, name='process_news_collection')
def process_news_collection(self, collection_name: str, batch_size: int = 100,
                           filters: Dict[str, Any] = None, 
                           processing_options: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Обработка коллекции новостей
    """
    try:
        start_time = time.time()
        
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
                'status': 'Начало обработки новостей...',
                'total_documents': total_docs,
                'processed': 0
            }
        )
        
        processed_count = 0
        batch_count = 0
        
        # Инициализация процессора
        processor = OptimizedTextProcessor()
        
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
            
            # Обработка документов в батче
            for doc in batch:
                try:
                    # Обработка текста новости
                    if 'text' in doc:
                        processed_text = processor.process_text(
                            text=doc['text'],
                            **processing_options or {}
                        )
                        
                        # Обновление документа
                        collection.update_one(
                            {'_id': doc['_id']},
                            {
                                '$set': {
                                    'processed_text': processed_text.get('cleaned_text', ''),
                                    'language': processed_text.get('language', 'unknown'),
                                    'entities': processed_text.get('entities', []),
                                    'keywords': processed_text.get('keywords', []),
                                    'lemmatized_text': processed_text.get('lemmatized_text', ''),
                                    'processed_at': time.time()
                                }
                            }
                        )
                    
                    processed_count += 1
                    
                except Exception as e:
                    logger.error(f"Ошибка обработки документа {doc.get('_id')}: {e}")
                    continue
        
        processing_time = time.time() - start_time
        
        return {
            'success': True,
            'total_documents': total_docs,
            'processed_documents': processed_count,
            'batch_count': batch_count,
            'processing_time': processing_time
        }
        
    except Exception as e:
        logger.error(f"Ошибка обработки коллекции новостей: {e}")
        current_task.update_state(
            state='FAILURE',
            meta={'error': str(e)}
        )
        raise
