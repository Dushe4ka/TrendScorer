import asyncio
import logging
from datetime import datetime, date
from typing import List, Dict, Any, Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from pymongo import UpdateOne
from bson import ObjectId
import os
from dotenv import load_dotenv
from collections import defaultdict

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class WordCounter:
    """Класс для подсчета частоты слов по датам"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация класса для подсчета слов
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.test_data_collection: Optional[AsyncIOMotorCollection] = None
        self.keywords_count_collection: Optional[AsyncIOMotorCollection] = None
        
    async def connect(self):
        """Подключение к MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.test_data_collection = self.db.test_data
            self.keywords_count_collection = self.db.keywords_count
            logger.info("Успешное подключение к MongoDB для подсчета слов")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Отключение от MongoDB")
    
    async def get_news_for_word_counting(self, batch_size: int = 100) -> List[Dict[str, Any]]:
        """
        Получение новостей для подсчета слов (только обработанные, без флага counter_words)
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Список документов для подсчета слов
        """
        try:
            # Ищем документы, которые обработаны, но еще не подсчитаны слова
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
            
            cursor = self.test_data_collection.find(query).limit(batch_size)
            documents = await cursor.to_list(length=batch_size)
            
            logger.info(f"Получено {len(documents)} новостей для подсчета слов")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении данных для подсчета слов: {e}")
            raise
    
    def extract_date_from_news(self, news_doc: Dict[str, Any]) -> Optional[date]:
        """
        Извлечение даты из новости
        
        Args:
            news_doc: Документ новости
            
        Returns:
            Дата новости или None
        """
        try:
            # Пробуем разные поля с датой
            date_fields = ['date', 'created_at', 'last_updated']
            
            for field in date_fields:
                if field in news_doc and news_doc[field]:
                    date_value = news_doc[field]
                    
                    # Если это datetime объект
                    if isinstance(date_value, datetime):
                        return date_value.date()
                    
                    # Если это строка, пытаемся распарсить
                    if isinstance(date_value, str):
                        try:
                            parsed_date = datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                            return parsed_date.date()
                        except ValueError:
                            continue
            
            logger.warning(f"Не удалось извлечь дату из новости {news_doc.get('_id')}")
            return None
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении даты из новости {news_doc.get('_id')}: {e}")
            return None
    
    def count_words_in_news(self, news_doc: Dict[str, Any]) -> Tuple[Optional[date], Dict[str, int]]:
        """
        Подсчет слов в новости
        
        Args:
            news_doc: Документ новости
            
        Returns:
            Кортеж (дата, словарь {слово: количество})
        """
        try:
            # Извлекаем дату
            news_date = self.extract_date_from_news(news_doc)
            if not news_date:
                return None, {}
            
            # Получаем лемматизированные данные
            lemma_keydata = news_doc.get('processed_metadata', {}).get('lemma_keydata', [])
            if not lemma_keydata:
                return news_date, {}
            
            # Подсчитываем слова
            word_counts = defaultdict(int)
            for word in lemma_keydata:
                if isinstance(word, str) and word.strip():
                    word_counts[word.strip().lower()] += 1
            
            return news_date, dict(word_counts)
            
        except Exception as e:
            logger.error(f"Ошибка при подсчете слов в новости {news_doc.get('_id')}: {e}")
            return None, {}
    
    async def update_word_counts(self, word_counts_by_date: Dict[date, Dict[str, int]]) -> int:
        """
        Обновление счетчиков слов в коллекции keywords_count
        
        Args:
            word_counts_by_date: Словарь {дата: {слово: количество}}
            
        Returns:
            Количество обновленных записей
        """
        try:
            operations = []
            date_str = None
            
            for news_date, word_counts in word_counts_by_date.items():
                date_str = news_date.isoformat()
                
                for word, count in word_counts.items():
                    # Создаем или обновляем запись для слова
                    operations.append(
                        UpdateOne(
                            {"word": word},
                            {
                                "$inc": {f"counts.{date_str}": count},
                                "$set": {
                                    "last_updated": datetime.utcnow(),
                                    "total_count": {"$sum": f"$counts.{date_str}"}
                                }
                            },
                            upsert=True
                        )
                    )
            
            if operations:
                result = await self.keywords_count_collection.bulk_write(operations)
                logger.info(f"Обновлено {result.upserted_count + result.modified_count} записей слов")
                return result.upserted_count + result.modified_count
            else:
                logger.warning("Нет операций для обновления счетчиков слов")
                return 0
                
        except OperationFailure as e:
            logger.error(f"Ошибка при обновлении счетчиков слов: {e}")
            return 0
    
    async def mark_news_as_counted(self, news_ids: List[str]) -> int:
        """
        Отметка новостей как обработанных для подсчета слов
        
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
                    "$set": {
                        "counter_words": True,
                        "words_counted_at": datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"Отмечено как подсчитанные {result.modified_count} новостей")
            return result.modified_count
            
        except OperationFailure as e:
            logger.error(f"Ошибка при отметке новостей как подсчитанных: {e}")
            return 0
    
    async def process_news_batch(self, batch_size: int = 100) -> Dict[str, int]:
        """
        Обработка батча новостей для подсчета слов
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Словарь со статистикой обработки
        """
        try:
            # Получаем новости для обработки
            news_batch = await self.get_news_for_word_counting(batch_size)
            
            if not news_batch:
                logger.info("Нет новостей для подсчета слов")
                return {"processed": 0, "words_updated": 0, "news_marked": 0}
            
            # Подсчитываем слова по датам
            word_counts_by_date = defaultdict(lambda: defaultdict(int))
            processed_news_ids = []
            
            for news in news_batch:
                news_date, word_counts = self.count_words_in_news(news)
                
                if news_date and word_counts:
                    for word, count in word_counts.items():
                        word_counts_by_date[news_date][word] += count
                    processed_news_ids.append(str(news['_id']))
            
            # Обновляем счетчики в БД
            words_updated = 0
            if word_counts_by_date:
                words_updated = await self.update_word_counts(dict(word_counts_by_date))
            
            # Отмечаем новости как обработанные
            news_marked = 0
            if processed_news_ids:
                news_marked = await self.mark_news_as_counted(processed_news_ids)
            
            stats = {
                "processed": len(processed_news_ids),
                "words_updated": words_updated,
                "news_marked": news_marked
            }
            
            logger.info(f"Статистика обработки батча: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при обработке батча новостей: {e}")
            return {"processed": 0, "words_updated": 0, "news_marked": 0}
    
    async def get_word_counts_for_algorithm(self, word: str, start_date: date = None, end_date: date = None) -> List[int]:
        """
        Получение счетчиков слова для алгоритмов анализа трендов
        
        Args:
            word: Слово для получения данных
            start_date: Начальная дата (включительно)
            end_date: Конечная дата (включительно)
            
        Returns:
            Список счетчиков по датам в хронологическом порядке
        """
        try:
            # Получаем запись слова
            word_doc = await self.keywords_count_collection.find_one({"word": word})
            
            if not word_doc or 'counts' not in word_doc:
                logger.warning(f"Нет данных для слова '{word}'")
                return []
            
            counts = word_doc['counts']
            
            # Фильтруем по датам если указаны
            if start_date or end_date:
                filtered_counts = {}
                for date_str, count in counts.items():
                    try:
                        doc_date = datetime.fromisoformat(date_str).date()
                        
                        if start_date and doc_date < start_date:
                            continue
                        if end_date and doc_date > end_date:
                            continue
                            
                        filtered_counts[date_str] = count
                    except ValueError:
                        continue
                counts = filtered_counts
            
            # Сортируем по датам и возвращаем только значения
            sorted_dates = sorted(counts.keys())
            return [counts[date_str] for date_str in sorted_dates]
            
        except Exception as e:
            logger.error(f"Ошибка при получении счетчиков для слова '{word}': {e}")
            return []
    
    async def get_all_words(self) -> List[str]:
        """
        Получение списка всех слов в коллекции keywords_count
        
        Returns:
            Список слов
        """
        try:
            cursor = self.keywords_count_collection.find({}, {"word": 1, "_id": 0})
            words = await cursor.to_list(length=None)
            return [doc['word'] for doc in words]
            
        except Exception as e:
            logger.error(f"Ошибка при получении списка слов: {e}")
            return []
    
    async def get_processing_stats(self) -> Dict[str, int]:
        """
        Получение статистики обработки подсчета слов
        
        Returns:
            Словарь со статистикой
        """
        try:
            # Общее количество новостей
            total_news = await self.test_data_collection.count_documents({})
            
            # Новости с подсчитанными словами
            counted_news = await self.test_data_collection.count_documents({
                "counter_words": True
            })
            
            # Новости готовые для подсчета
            ready_for_counting = await self.test_data_collection.count_documents({
                "$and": [
                    {"processing_status": "completed"},
                    {"processed_metadata.lemma_keydata": {"$exists": True, "$ne": []}},
                    {
                        "$or": [
                            {"counter_words": {"$exists": False}},
                            {"counter_words": {"$ne": True}}
                        ]
                    }
                ]
            })
            
            # Количество уникальных слов
            unique_words = await self.keywords_count_collection.count_documents({})
            
            stats = {
                'total_news': total_news,
                'counted_news': counted_news,
                'ready_for_counting': ready_for_counting,
                'unique_words': unique_words,
                'progress_percent': round((counted_news / total_news * 100) if total_news > 0 else 0, 2)
            }
            
            logger.info(f"Статистика подсчета слов: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при получении статистики подсчета слов: {e}")
            return {'total_news': 0, 'counted_news': 0, 'ready_for_counting': 0, 'unique_words': 0, 'progress_percent': 0}


# Функции для удобного использования
async def get_word_counter_connection(connection_string: str = None) -> WordCounter:
    """
    Получение подключения к системе подсчета слов
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр WordCounter
    """
    counter = WordCounter(connection_string)
    await counter.connect()
    return counter


async def process_all_news_for_word_counting(connection_string: str = None, batch_size: int = 100) -> Dict[str, int]:
    """
    Обработка всех новостей для подсчета слов
    
    Args:
        connection_string: Строка подключения к MongoDB
        batch_size: Размер батча
        
    Returns:
        Общая статистика обработки
    """
    counter = await get_word_counter_connection(connection_string)
    
    try:
        total_stats = {"processed": 0, "words_updated": 0, "news_marked": 0}
        
        while True:
            batch_stats = await counter.process_news_batch(batch_size)
            
            if batch_stats["processed"] == 0:
                break
                
            total_stats["processed"] += batch_stats["processed"]
            total_stats["words_updated"] += batch_stats["words_updated"]
            total_stats["news_marked"] += batch_stats["news_marked"]
            
            logger.info(f"Обработано батчей. Общая статистика: {total_stats}")
        
        return total_stats
        
    finally:
        await counter.disconnect()


if __name__ == "__main__":
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Пример использования
    async def main():
        try:
            # Обрабатываем все новости для подсчета слов
            stats = await process_all_news_for_word_counting()
            print(f"Обработка завершена. Статистика: {stats}")
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
    
    asyncio.run(main())

