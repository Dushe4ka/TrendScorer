import asyncio
import logging
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from bson import ObjectId
import os
from dotenv import load_dotenv

# Импортируем наши модули
from .word_counter import WordCounter
from core.trend_analysis.trend_data_provider import TrendDataProvider

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class IncrementalProcessor:
    """Класс для инкрементальной обработки новых новостей"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация класса для инкрементальной обработки
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.test_data_collection: Optional[AsyncIOMotorCollection] = None
        
        # Инициализируем компоненты
        self.word_counter = WordCounter(connection_string)
        self.trend_data_provider = TrendDataProvider(connection_string)
        
    async def connect(self):
        """Подключение к MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.test_data_collection = self.db.test_data
            
            # Подключаем компоненты
            await self.word_counter.connect()
            await self.trend_data_provider.connect()
            
            logger.info("Успешное подключение к MongoDB для IncrementalProcessor")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            await self.word_counter.disconnect()
            await self.trend_data_provider.disconnect()
            logger.info("Отключение от MongoDB")
    
    async def get_new_news_for_processing(self, batch_size: int = 50) -> List[Dict[str, Any]]:
        """
        Получение новых новостей для обработки (обработанные, но без подсчета слов)
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Список новых документов
        """
        try:
            # Ищем новости, которые обработаны, но еще не подсчитаны слова
            query = {
                "$and": [
                    {"processing_status": "completed"},
                    {"processed_metadata.lemma_keydata": {"$exists": True, "$ne": []}},
                    {"processed_metadata.lemma_keydata": {"$not": {"$size": 0}}},
                    {
                        "$or": [
                            {"counter_words": {"$exists": False}},
                            {"counter_words": {"$ne": True}}
                        ]
                    }
                ]
            }
            
            # Сортируем по дате создания для обработки в хронологическом порядке
            cursor = self.test_data_collection.find(query).sort("created_at", 1).limit(batch_size)
            documents = await cursor.to_list(length=batch_size)
            
            logger.info(f"Получено {len(documents)} новых новостей для обработки")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении новых новостей: {e}")
            raise
    
    async def process_new_news_batch(self, batch_size: int = 50) -> Dict[str, int]:
        """
        Обработка батча новых новостей
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Словарь со статистикой обработки
        """
        try:
            # Получаем новые новости
            new_news = await self.get_new_news_for_processing(batch_size)
            
            if not new_news:
                logger.info("Нет новых новостей для обработки")
                return {"processed": 0, "words_updated": 0, "news_marked": 0}
            
            # Обрабатываем через WordCounter
            stats = await self.word_counter.process_news_batch(batch_size)
            
            logger.info(f"Обработано новых новостей. Статистика: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при обработке новых новостей: {e}")
            return {"processed": 0, "words_updated": 0, "news_marked": 0}
    
    async def get_processing_status(self) -> Dict[str, Any]:
        """
        Получение статуса обработки
        
        Returns:
            Словарь со статусом обработки
        """
        try:
            # Получаем статистику от WordCounter
            word_stats = await self.word_counter.get_processing_stats()
            
            # Получаем информацию о качестве данных
            data_quality = await self.trend_data_provider.get_data_quality_info()
            
            # Получаем топ активные слова
            top_words = await self.trend_data_provider.get_top_words_by_frequency(limit=5)
            
            status = {
                "word_counting": word_stats,
                "data_quality": data_quality,
                "top_words": top_words,
                "last_check": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Статус обработки: {status}")
            return status
            
        except Exception as e:
            logger.error(f"Ошибка при получении статуса обработки: {e}")
            return {"error": str(e)}
    
    async def run_continuous_processing(self, batch_size: int = 50, sleep_interval: int = 300):
        """
        Запуск непрерывной обработки новых новостей
        
        Args:
            batch_size: Размер батча для обработки
            sleep_interval: Интервал между проверками в секундах
        """
        logger.info(f"Запуск непрерывной обработки (батч: {batch_size}, интервал: {sleep_interval}с)")
        
        try:
            while True:
                try:
                    # Обрабатываем новые новости
                    stats = await self.process_new_news_batch(batch_size)
                    
                    if stats["processed"] > 0:
                        logger.info(f"Обработано {stats['processed']} новостей")
                    else:
                        logger.info("Нет новых новостей для обработки")
                    
                    # Ждем перед следующей проверкой
                    await asyncio.sleep(sleep_interval)
                    
                except Exception as e:
                    logger.error(f"Ошибка в цикле обработки: {e}")
                    await asyncio.sleep(sleep_interval)
                    
        except KeyboardInterrupt:
            logger.info("Остановка непрерывной обработки по запросу пользователя")
        except Exception as e:
            logger.error(f"Критическая ошибка в непрерывной обработке: {e}")
    
    async def process_specific_news(self, news_ids: List[str]) -> Dict[str, int]:
        """
        Обработка конкретных новостей по ID
        
        Args:
            news_ids: Список ID новостей
            
        Returns:
            Словарь со статистикой обработки
        """
        try:
            # Получаем новости по ID
            object_ids = [ObjectId(id_str) for id_str in news_ids]
            cursor = self.test_data_collection.find({"_id": {"$in": object_ids}})
            news_documents = await cursor.to_list(length=len(news_ids))
            
            if not news_documents:
                logger.warning(f"Не найдено новостей с указанными ID: {news_ids}")
                return {"processed": 0, "words_updated": 0, "news_marked": 0}
            
            # Обрабатываем каждую новость
            processed_count = 0
            words_updated = 0
            
            for news in news_documents:
                try:
                    # Подсчитываем слова в новости
                    news_date, word_counts = self.word_counter.count_words_in_news(news)
                    
                    if news_date and word_counts:
                        # Обновляем счетчики
                        word_counts_by_date = {news_date: word_counts}
                        updated = await self.word_counter.update_word_counts(word_counts_by_date)
                        words_updated += updated
                        
                        # Отмечаем новость как обработанную
                        marked = await self.word_counter.mark_news_as_counted([str(news['_id'])])
                        processed_count += marked
                        
                except Exception as e:
                    logger.error(f"Ошибка при обработке новости {news.get('_id')}: {e}")
            
            stats = {
                "processed": processed_count,
                "words_updated": words_updated,
                "news_marked": processed_count
            }
            
            logger.info(f"Обработано конкретных новостей. Статистика: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при обработке конкретных новостей: {e}")
            return {"processed": 0, "words_updated": 0, "news_marked": 0}
    
    async def reset_word_counting_for_news(self, news_ids: List[str]) -> int:
        """
        Сброс флага подсчета слов для новостей (для повторной обработки)
        
        Args:
            news_ids: Список ID новостей
            
        Returns:
            Количество обновленных документов
        """
        try:
            object_ids = [ObjectId(id_str) for id_str in news_ids]
            
            result = await self.test_data_collection.update_many(
                {"_id": {"$in": object_ids}},
                {
                    "$unset": {
                        "counter_words": "",
                        "words_counted_at": ""
                    }
                }
            )
            
            logger.info(f"Сброшен флаг подсчета слов для {result.modified_count} новостей")
            return result.modified_count
            
        except OperationFailure as e:
            logger.error(f"Ошибка при сбросе флага подсчета слов: {e}")
            return 0
    
    async def get_ready_for_algorithm_words(self, days_back: int = 30, min_activity: int = 5) -> List[str]:
        """
        Получение слов, готовых для анализа алгоритмами
        
        Args:
            days_back: Количество дней назад для анализа
            min_activity: Минимальная активность слова
            
        Returns:
            Список слов, готовых для анализа
        """
        try:
            # Получаем активные слова
            active_words = await self.trend_data_provider.get_words_with_recent_activity(
                days_back=days_back, 
                min_activity=min_activity
            )
            
            # Фильтруем слова с достаточным количеством данных
            ready_words = []
            
            for word in active_words:
                try:
                    # Получаем статистику слова
                    stats = await self.trend_data_provider.get_word_statistics(word, days_back)
                    
                    # Проверяем, что у слова достаточно данных
                    if (stats.get('total_count', 0) >= min_activity and 
                        stats.get('days_with_activity', 0) >= 3):
                        ready_words.append(word)
                        
                except Exception as e:
                    logger.warning(f"Ошибка при проверке слова '{word}': {e}")
                    continue
            
            logger.info(f"Найдено {len(ready_words)} слов, готовых для анализа алгоритмами")
            return ready_words
            
        except Exception as e:
            logger.error(f"Ошибка при получении слов для алгоритмов: {e}")
            return []


# Функции для удобного использования
async def get_incremental_processor(connection_string: str = None) -> IncrementalProcessor:
    """
    Получение процессора инкрементальной обработки
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр IncrementalProcessor
    """
    processor = IncrementalProcessor(connection_string)
    await processor.connect()
    return processor


async def run_incremental_processing(connection_string: str = None, batch_size: int = 50, sleep_interval: int = 300):
    """
    Запуск инкрементальной обработки
    
    Args:
        connection_string: Строка подключения к MongoDB
        batch_size: Размер батча
        sleep_interval: Интервал между проверками в секундах
    """
    processor = await get_incremental_processor(connection_string)
    
    try:
        await processor.run_continuous_processing(batch_size, sleep_interval)
    finally:
        await processor.disconnect()


if __name__ == "__main__":
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Пример использования
    async def main():
        try:
            processor = await get_incremental_processor()
            
            # Получаем статус
            status = await processor.get_processing_status()
            print(f"Статус обработки: {status}")
            
            # Обрабатываем новые новости
            stats = await processor.process_new_news_batch()
            print(f"Статистика обработки: {stats}")
            
            # Получаем слова для алгоритмов
            ready_words = await processor.get_ready_for_algorithm_words()
            print(f"Слова для алгоритмов: {ready_words[:10]}")  # Показываем первые 10
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
        finally:
            await processor.disconnect()
    
    asyncio.run(main())

