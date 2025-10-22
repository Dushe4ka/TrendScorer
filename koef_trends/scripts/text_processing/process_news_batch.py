import asyncio
import logging
import sys
import os
from datetime import datetime
from typing import List, Dict, Any

# Добавляем путь к модулям проекта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.test_db import TestDatabase, get_db_connection
from core.text_processing.optimized_text_processor import get_processor

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('news_processing.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NewsProcessor:
    """Класс для обработки новостей с использованием оптимизированного text_processor"""
    
    def __init__(self, db: TestDatabase):
        """
        Инициализация процессора новостей
        
        Args:
            db: Экземпляр TestDatabase для работы с БД
        """
        self.db = db
        self.text_processor = get_processor()
        
    def extract_text_from_news(self, news_item: Dict[str, Any]) -> str:
        """
        Извлечение текста из новости для обработки
        
        Args:
            news_item: Документ новости из БД
            
        Returns:
            Текст для обработки
        """
        # Пробуем разные поля, которые могут содержать текст
        text_fields = ['text', 'content', 'body', 'description', 'title']
        
        for field in text_fields:
            if field in news_item and news_item[field]:
                return str(news_item[field])
        
        # Если не нашли текст в стандартных полях, ищем в других
        for key, value in news_item.items():
            if isinstance(value, str) and len(value) > 50:  # Предполагаем, что это может быть текст
                return value
        
        logger.warning(f"Не удалось найти текст в новости {news_item.get('_id', 'unknown')}")
        return ""
    
    def process_news_item(self, news_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Обработка одной новости
        
        Args:
            news_item: Документ новости из БД
            
        Returns:
            Словарь с метаданными для сохранения
        """
        try:
            # Извлекаем текст
            text = self.extract_text_from_news(news_item)
            
            if not text:
                logger.warning(f"Пустой текст в новости {news_item.get('_id', 'unknown')}")
                return {
                    'keywords': [],
                    'keyphrases': [],
                    'entities': [],
                    'lemma_keydata': [],
                    'processing_error': 'Empty text',
                    'processed_at': datetime.utcnow().isoformat()
                }
            
            # Обрабатываем текст
            result = self.text_processor.process_text(text, verbose=False)
            
            # Формируем метаданные для сохранения
            metadata = {
                'keywords': result.get('keywords', []),
                'keyphrases': result.get('keyphrases', []),
                'entities': result.get('entities', []),
                'lemma_keydata': result.get('all_lemmatized', []),
                'lang': result.get('lang', 'unknown'),
                'lang_confidence': result.get('lang_confidence', 0.0),
                'processed_at': result.get('processed_at', datetime.utcnow().isoformat()),
                'text_length': len(text),
                'lemmatized_count': len(result.get('all_lemmatized', []))
            }
            
            logger.info(f"Обработана новость {news_item.get('_id', 'unknown')}: "
                       f"язык={metadata['lang']}, лемм={metadata['lemmatized_count']}")
            
            return metadata
            
        except Exception as e:
            logger.error(f"Ошибка при обработке новости {news_item.get('_id', 'unknown')}: {e}")
            return {
                'keywords': [],
                'keyphrases': [],
                'entities': [],
                'lemma_keydata': [],
                'processing_error': str(e),
                'processed_at': datetime.utcnow().isoformat()
            }
    
    async def process_batch(self, batch_size: int = 20) -> int:
        """
        Обработка одного батча новостей (оптимизированная версия)
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Количество обработанных новостей
        """
        try:
            # Получаем батч необработанных новостей
            news_batch = await self.db.get_unprocessed_news_batch(batch_size)
            
            if not news_batch:
                logger.info("Нет необработанных новостей")
                return 0
            
            logger.info(f"Начинаем оптимизированную обработку батча из {len(news_batch)} новостей")
            
            # Отмечаем новости как обрабатываемые
            news_ids = [str(news_item['_id']) for news_item in news_batch]
            await self.db.mark_as_processing(news_ids)
            
            # Извлекаем тексты из всех новостей
            texts = []
            news_items = []
            for news_item in news_batch:
                text = self.extract_text_from_news(news_item)
                if text:
                    texts.append(text)
                    news_items.append(news_item)
                else:
                    # Если нет текста, создаем результат с ошибкой
                    news_id = str(news_item['_id'])
                    error_metadata = {
                        'keywords': [],
                        'keyphrases': [],
                        'entities': [],
                        'lemma_keydata': [],
                        'processing_error': 'Empty text',
                        'processed_at': datetime.utcnow().isoformat()
                    }
                    await self.db.update_news_metadata(news_id, error_metadata)
            
            if not texts:
                logger.warning("Нет текстов для обработки в батче")
                return 0
            
            # Обрабатываем все тексты батчем
            logger.info(f"Обрабатываем {len(texts)} текстов батчем...")
            processing_results = self.text_processor.process_texts_batch(texts, verbose=False)
            
            # Сопоставляем результаты с новостями
            results = []
            for i, (news_item, processing_result) in enumerate(zip(news_items, processing_results)):
                news_id = str(news_item['_id'])
                
                try:
                    # Формируем метаданные из результата обработки
                    metadata = {
                        'keywords': processing_result.get('keywords', []),
                        'keyphrases': processing_result.get('keyphrases', []),
                        'entities': processing_result.get('entities', []),
                        'lemma_keydata': processing_result.get('all_lemmatized', []),
                        'lang': processing_result.get('lang', 'unknown'),
                        'lang_confidence': processing_result.get('lang_confidence', 0.0),
                        'processed_at': processing_result.get('processed_at', datetime.utcnow().isoformat()),
                        'text_length': len(processing_result.get('original_text', '')),
                        'lemmatized_count': len(processing_result.get('all_lemmatized', []))
                    }
                    
                    # Добавляем ошибку если есть
                    if 'processing_error' in processing_result:
                        metadata['processing_error'] = processing_result['processing_error']
                    
                    # Валидируем результаты
                    if await self.db.validate_processing_results(news_id, metadata):
                        results.append({
                            'id': news_id,
                            'metadata': metadata
                        })
                    else:
                        # Если валидация не прошла, помечаем как ошибку
                        error_metadata = {
                            'keywords': [],
                            'keyphrases': [],
                            'entities': [],
                            'lemma_keydata': [],
                            'processing_error': 'Validation failed',
                            'processed_at': datetime.utcnow().isoformat()
                        }
                        results.append({
                            'id': news_id,
                            'metadata': error_metadata
                        })
                        
                except Exception as e:
                    logger.error(f"Ошибка при формировании метаданных для новости {news_id}: {e}")
                    # Создаем метаданные с ошибкой
                    error_metadata = {
                        'keywords': [],
                        'keyphrases': [],
                        'entities': [],
                        'lemma_keydata': [],
                        'processing_error': str(e),
                        'processed_at': datetime.utcnow().isoformat()
                    }
                    results.append({
                        'id': news_id,
                        'metadata': error_metadata
                    })
            
            # Сохраняем результаты в БД
            updated_count = await self.db.update_multiple_news_metadata(results)
            
            logger.info(f"Батч обработан: {updated_count} из {len(news_batch)} новостей обновлено")
            return updated_count
            
        except Exception as e:
            logger.error(f"Ошибка при обработке батча: {e}")
            return 0
    
    async def process_all_news(self, batch_size: int = 20, max_batches: int = None) -> Dict[str, int]:
        """
        Обработка всех необработанных новостей
        
        Args:
            batch_size: Размер батча
            max_batches: Максимальное количество батчей (None = без ограничений)
            
        Returns:
            Словарь со статистикой обработки
        """
        total_processed = 0
        batch_count = 0
        
        logger.info("Начинаем обработку всех необработанных новостей")
        
        # Получаем начальную статистику
        initial_stats = await self.db.get_processing_stats()
        logger.info(f"Начальная статистика: {initial_stats}")
        
        while True:
            # Проверяем лимит батчей
            if max_batches and batch_count >= max_batches:
                logger.info(f"Достигнут лимит батчей: {max_batches}")
                break
            
            # Обрабатываем батч
            processed_in_batch = await self.process_batch(batch_size)
            
            if processed_in_batch == 0:
                logger.info("Нет больше необработанных новостей")
                break
            
            total_processed += processed_in_batch
            batch_count += 1
            
            logger.info(f"Обработано батчей: {batch_count}, новостей: {total_processed}")
            
            # Небольшая пауза между батчами
            await asyncio.sleep(0.1)
        
        # Получаем финальную статистику
        final_stats = await self.db.get_processing_stats()
        logger.info(f"Финальная статистика: {final_stats}")
        
        return {
            'total_processed': total_processed,
            'batches_processed': batch_count,
            'initial_unprocessed': initial_stats['unprocessed'],
            'final_unprocessed': final_stats['unprocessed'],
            'progress_percent': final_stats['progress_percent']
        }


async def main():
    """Основная функция для запуска обработки новостей"""
    db = None
    
    try:
        # Подключаемся к базе данных
        logger.info("Подключение к базе данных...")
        db = await get_db_connection()
        
        # Создаем процессор новостей
        processor = NewsProcessor(db)
        
        # Получаем статистику
        stats = await db.get_processing_stats()
        logger.info(f"Текущая статистика: {stats}")
        
        if stats['unprocessed'] == 0:
            logger.info("Все новости уже обработаны!")
            return
        
        # Обрабатываем все новости
        result = await processor.process_all_news(batch_size=20)
        
        logger.info("="*50)
        logger.info("ОБРАБОТКА ЗАВЕРШЕНА!")
        logger.info(f"Обработано новостей: {result['total_processed']}")
        logger.info(f"Обработано батчей: {result['batches_processed']}")
        logger.info(f"Прогресс: {result['progress_percent']}%")
        logger.info("="*50)
        
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        raise
    
    finally:
        # Отключаемся от базы данных
        if db:
            await db.disconnect()


async def process_single_batch():
    """Функция для обработки одного батча (для тестирования)"""
    db = None
    
    try:
        logger.info("Подключение к базе данных...")
        db = await get_db_connection()
        
        processor = NewsProcessor(db)
        
        # Обрабатываем один батч
        processed_count = await processor.process_batch(batch_size=20)
        
        logger.info(f"Обработано {processed_count} новостей в одном батче")
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise
    
    finally:
        if db:
            await db.disconnect()


async def show_stats():
    """Функция для показа статистики"""
    db = None
    
    try:
        logger.info("Подключение к базе данных...")
        db = await get_db_connection()
        
        stats = await db.get_processing_stats()
        
        print("\n" + "="*60)
        print("СТАТИСТИКА ОБРАБОТКИ НОВОСТЕЙ")
        print("="*60)
        print(f"Всего новостей: {stats['total']}")
        print(f"Успешно обработано: {stats['completed']}")
        print(f"С ошибками: {stats['error']}")
        print(f"В процессе: {stats['processing']}")
        print(f"Не обработано: {stats['unprocessed']}")
        print(f"Прогресс: {stats['progress_percent']}%")
        print("="*60)
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise
    
    finally:
        if db:
            await db.disconnect()


async def reset_processing():
    """Функция для сброса статуса обработки всех новостей"""
    db = None
    
    try:
        logger.info("Подключение к базе данных...")
        db = await get_db_connection()
        
        # Показываем текущую статистику
        stats_before = await db.get_processing_stats()
        print(f"\nСтатистика ДО сброса: {stats_before}")
        
        # Сбрасываем статус
        reset_count = await db.reset_processing_status()
        
        # Показываем статистику после сброса
        stats_after = await db.get_processing_stats()
        print(f"Статистика ПОСЛЕ сброса: {stats_after}")
        
        print(f"\nСброшен статус обработки для {reset_count} документов")
        print("Теперь все новости можно обработать заново")
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise
    
    finally:
        if db:
            await db.disconnect()


async def retry_failed():
    """Функция для повторной обработки новостей с ошибками"""
    db = None
    
    try:
        logger.info("Подключение к базе данных...")
        db = await get_db_connection()
        
        # Получаем новости с ошибками
        error_news = await db.test_data_collection.find({
            "processing_status": "error"
        }).to_list(length=None)
        
        if not error_news:
            print("Нет новостей с ошибками для повторной обработки")
            return
        
        print(f"Найдено {len(error_news)} новостей с ошибками")
        
        # Сбрасываем статус только для новостей с ошибками
        error_ids = [str(news['_id']) for news in error_news]
        from bson import ObjectId
        
        result = await db.test_data_collection.update_many(
            {"_id": {"$in": [ObjectId(id_str) for id_str in error_ids]}},
            {
                "$unset": {
                    "processed_metadata": "",
                    "processing_status": "",
                    "processing_error": "",
                    "last_updated": ""
                }
            }
        )
        
        print(f"Сброшен статус для {result.modified_count} новостей с ошибками")
        print("Теперь эти новости можно обработать заново")
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise
    
    finally:
        if db:
            await db.disconnect()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Обработка новостей с помощью text_processor')
    parser.add_argument('--mode', choices=['all', 'batch', 'stats', 'reset', 'retry'], default='all',
                       help='Режим работы: all (все новости), batch (один батч), stats (статистика), reset (сброс), retry (повтор ошибок)')
    parser.add_argument('--batch-size', type=int, default=20,
                       help='Размер батча (по умолчанию: 20)')
    parser.add_argument('--max-batches', type=int, default=None,
                       help='Максимальное количество батчей (только для режима all)')
    
    args = parser.parse_args()
    
    if args.mode == 'all':
        asyncio.run(main())
    elif args.mode == 'batch':
        asyncio.run(process_single_batch())
    elif args.mode == 'stats':
        asyncio.run(show_stats())
    elif args.mode == 'reset':
        asyncio.run(reset_processing())
    elif args.mode == 'retry':
        asyncio.run(retry_failed())
