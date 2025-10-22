import asyncio
import logging
from datetime import datetime, date
from typing import List, Dict, Any, Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from pymongo import UpdateOne, IndexModel
from bson import ObjectId
import os
from dotenv import load_dotenv
from collections import defaultdict
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import time
import psutil

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class HighPerformanceWordCounter:
    """Высокопроизводительный класс для подсчета слов по датам (для миллионов новостей)"""
    
    def __init__(self, connection_string: str = None, max_workers: int = None):
        """
        Инициализация высокопроизводительного счетчика слов
        
        Args:
            connection_string: Строка подключения к MongoDB
            max_workers: Максимальное количество воркеров (по умолчанию CPU * 2)
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.max_workers = max_workers or (psutil.cpu_count() * 2)
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.test_data_collection: Optional[AsyncIOMotorCollection] = None
        self.keywords_count_collection: Optional[AsyncIOMotorCollection] = None
        
        # Настройки производительности
        self.batch_size = 1000  # Большие батчи для MongoDB
        self.bulk_operations_limit = 10000  # Лимит bulk операций
        self.memory_cache_size = 100000  # Размер кэша в памяти
        
        # Кэш для оптимизации
        self._word_cache = {}
        self._date_cache = {}
        
    async def connect(self):
        """Подключение к MongoDB с оптимизацией"""
        try:
            # Настройки подключения для высокой производительности
            self.client = AsyncIOMotorClient(
                self.connection_string,
                maxPoolSize=50,  # Большой пул соединений
                minPoolSize=10,
                maxIdleTimeMS=30000,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000,
                socketTimeoutMS=20000,
                retryWrites=True,
                retryReads=True
            )
            
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.test_data_collection = self.db.test_data
            self.keywords_count_collection = self.db.keywords_count
            
            # Создаем индексы для оптимизации
            await self._create_indexes()
            
            logger.info(f"Высокопроизводительное подключение к MongoDB установлено (воркеров: {self.max_workers})")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def _create_indexes(self):
        """Создание индексов для оптимизации производительности"""
        try:
            # Индексы для test_data коллекции
            test_data_indexes = [
                IndexModel([("processing_status", 1), ("counter_words", 1)]),
                IndexModel([("created_at", 1)]),
                IndexModel([("date", 1)]),
                IndexModel([("counter_words", 1), ("processing_status", 1)])
            ]
            
            # Индексы для keywords_count коллекции
            keywords_count_indexes = [
                IndexModel([("word", 1)], unique=True),
                IndexModel([("last_updated", 1)]),
                IndexModel([("total_count", -1)])
            ]
            
            # Создаем индексы параллельно
            await asyncio.gather(
                self.test_data_collection.create_indexes(test_data_indexes),
                self.keywords_count_collection.create_indexes(keywords_count_indexes)
            )
            
            logger.info("Индексы для оптимизации производительности созданы")
            
        except Exception as e:
            logger.warning(f"Ошибка при создании индексов: {e}")
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Отключение от MongoDB")
    
    async def get_news_for_processing_optimized(self, batch_size: int = None) -> List[Dict[str, Any]]:
        """
        Оптимизированное получение новостей для обработки
        
        Args:
            batch_size: Размер батча (по умолчанию self.batch_size)
            
        Returns:
            Список документов для обработки
        """
        try:
            batch_size = batch_size or self.batch_size
            
            # Оптимизированный запрос с использованием индексов
            query = {
                "processing_status": "completed",
                "processed_metadata.lemma_keydata": {"$exists": True, "$ne": []},
                "counter_words": {"$ne": True}
            }
            
            # Используем projection для получения только нужных полей
            projection = {
                "_id": 1,
                "date": 1,
                "created_at": 1,
                "processed_metadata.lemma_keydata": 1
            }
            
            cursor = self.test_data_collection.find(
                query, 
                projection
            ).sort("created_at", 1).limit(batch_size)
            
            documents = await cursor.to_list(length=batch_size)
            
            logger.info(f"Получено {len(documents)} новостей для обработки (оптимизированно)")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении данных: {e}")
            raise
    
    def extract_date_from_news_optimized(self, news_doc: Dict[str, Any]) -> Optional[date]:
        """
        Оптимизированное извлечение даты из новости
        
        Args:
            news_doc: Документ новости
            
        Returns:
            Дата новости или None
        """
        try:
            # Кэшируем результат для повторного использования
            doc_id = str(news_doc.get('_id'))
            if doc_id in self._date_cache:
                return self._date_cache[doc_id]
            
            # Пробуем разные поля с датой в порядке приоритета
            date_fields = ['date', 'created_at']
            
            for field in date_fields:
                if field in news_doc and news_doc[field]:
                    date_value = news_doc[field]
                    
                    # Если это datetime объект
                    if isinstance(date_value, datetime):
                        result_date = date_value.date()
                        self._date_cache[doc_id] = result_date
                        return result_date
                    
                    # Если это строка, пытаемся распарсить
                    if isinstance(date_value, str):
                        try:
                            parsed_date = datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                            result_date = parsed_date.date()
                            self._date_cache[doc_id] = result_date
                            return result_date
                        except ValueError:
                            continue
            
            # Кэшируем None результат
            self._date_cache[doc_id] = None
            return None
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении даты: {e}")
            return None
    
    def count_words_in_news_optimized(self, news_doc: Dict[str, Any]) -> Tuple[Optional[date], Dict[str, int]]:
        """
        Оптимизированный подсчет слов в новости
        
        Args:
            news_doc: Документ новости
            
        Returns:
            Кортеж (дата, словарь {слово: количество})
        """
        try:
            # Извлекаем дату
            news_date = self.extract_date_from_news_optimized(news_doc)
            if not news_date:
                return None, {}
            
            # Получаем лемматизированные данные
            lemma_keydata = news_doc.get('processed_metadata', {}).get('lemma_keydata', [])
            if not lemma_keydata:
                return news_date, {}
            
            # Оптимизированный подсчет слов
            word_counts = defaultdict(int)
            for word in lemma_keydata:
                if isinstance(word, str) and word.strip():
                    word_counts[word.strip().lower()] += 1
            
            return news_date, dict(word_counts)
            
        except Exception as e:
            logger.error(f"Ошибка при подсчете слов: {e}")
            return None, {}
    
    async def update_word_counts_bulk_optimized(self, word_counts_by_date: Dict[date, Dict[str, int]]) -> int:
        """
        Оптимизированное массовое обновление счетчиков слов
        
        Args:
            word_counts_by_date: Словарь {дата: {слово: количество}}
            
        Returns:
            Количество обновленных записей
        """
        try:
            operations = []
            current_time = datetime.utcnow()
            
            for news_date, word_counts in word_counts_by_date.items():
                date_str = news_date.isoformat()
                
                for word, count in word_counts.items():
                    operations.append(
                        UpdateOne(
                            {"word": word},
                            {
                                "$inc": {f"counts.{date_str}": count},
                                "$set": {
                                    "last_updated": current_time
                                }
                            },
                            upsert=True
                        )
                    )
                    
                    # Ограничиваем количество операций в одном bulk_write
                    if len(operations) >= self.bulk_operations_limit:
                        result = await self.keywords_count_collection.bulk_write(operations)
                        logger.info(f"Выполнено {len(operations)} bulk операций")
                        operations = []
            
            # Выполняем оставшиеся операции
            if operations:
                result = await self.keywords_count_collection.bulk_write(operations)
                logger.info(f"Выполнено {len(operations)} bulk операций")
            
            total_operations = len(word_counts_by_date) * sum(len(wc) for wc in word_counts_by_date.values())
            logger.info(f"Обновлено {total_operations} записей слов (оптимизированно)")
            return total_operations
                
        except OperationFailure as e:
            logger.error(f"Ошибка при обновлении счетчиков слов: {e}")
            return 0
    
    async def mark_news_as_counted_bulk(self, news_ids: List[str]) -> int:
        """
        Массовая отметка новостей как обработанных
        
        Args:
            news_ids: Список ID новостей
            
        Returns:
            Количество обновленных документов
        """
        try:
            object_ids = [ObjectId(id_str) for id_str in news_ids]
            current_time = datetime.utcnow()
            
            # Разбиваем на батчи для bulk операций
            batch_size = self.bulk_operations_limit
            total_updated = 0
            
            for i in range(0, len(object_ids), batch_size):
                batch_ids = object_ids[i:i + batch_size]
                
                result = await self.test_data_collection.update_many(
                    {"_id": {"$in": batch_ids}},
                    {
                        "$set": {
                            "counter_words": True,
                            "words_counted_at": current_time
                        }
                    }
                )
                
                total_updated += result.modified_count
                logger.info(f"Отмечено {result.modified_count} новостей в батче {i//batch_size + 1}")
            
            logger.info(f"Всего отмечено как подсчитанные {total_updated} новостей")
            return total_updated
            
        except OperationFailure as e:
            logger.error(f"Ошибка при отметке новостей: {e}")
            return 0
    
    async def process_news_batch_parallel(self, batch_size: int = None) -> Dict[str, int]:
        """
        Параллельная обработка батча новостей
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Словарь со статистикой обработки
        """
        try:
            batch_size = batch_size or self.batch_size
            
            # Получаем новости для обработки
            news_batch = await self.get_news_for_processing_optimized(batch_size)
            
            if not news_batch:
                logger.info("Нет новостей для подсчета слов")
                return {"processed": 0, "words_updated": 0, "news_marked": 0}
            
            start_time = time.time()
            
            # Параллельная обработка новостей
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Создаем задачи для параллельного выполнения
                tasks = []
                for news in news_batch:
                    task = executor.submit(self.count_words_in_news_optimized, news)
                    tasks.append((news, task))
                
                # Собираем результаты
                word_counts_by_date = defaultdict(lambda: defaultdict(int))
                processed_news_ids = []
                
                for news, task in tasks:
                    try:
                        news_date, word_counts = task.result()
                        
                        if news_date and word_counts:
                            for word, count in word_counts.items():
                                word_counts_by_date[news_date][word] += count
                            processed_news_ids.append(str(news['_id']))
                            
                    except Exception as e:
                        logger.error(f"Ошибка при обработке новости {news.get('_id')}: {e}")
            
            processing_time = time.time() - start_time
            logger.info(f"Параллельная обработка {len(news_batch)} новостей заняла {processing_time:.2f} секунд")
            
            # Обновляем счетчики в БД
            words_updated = 0
            if word_counts_by_date:
                words_updated = await self.update_word_counts_bulk_optimized(dict(word_counts_by_date))
            
            # Отмечаем новости как обработанные
            news_marked = 0
            if processed_news_ids:
                news_marked = await self.mark_news_as_counted_bulk(processed_news_ids)
            
            stats = {
                "processed": len(processed_news_ids),
                "words_updated": words_updated,
                "news_marked": news_marked,
                "processing_time": round(processing_time, 2),
                "news_per_second": round(len(processed_news_ids) / processing_time, 2) if processing_time > 0 else 0
            }
            
            logger.info(f"Статистика параллельной обработки: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при параллельной обработке батча: {e}")
            return {"processed": 0, "words_updated": 0, "news_marked": 0}
    
    async def process_all_news_high_performance(self, total_batches: int = None) -> Dict[str, Any]:
        """
        Высокопроизводительная обработка всех новостей
        
        Args:
            total_batches: Максимальное количество батчей (None = все)
            
        Returns:
            Общая статистика обработки
        """
        try:
            logger.info("Запуск высокопроизводительной обработки всех новостей")
            
            total_stats = {
                "processed": 0, 
                "words_updated": 0, 
                "news_marked": 0,
                "total_processing_time": 0,
                "batches_processed": 0,
                "average_news_per_second": 0
            }
            
            start_time = time.time()
            batch_count = 0
            
            while True:
                if total_batches and batch_count >= total_batches:
                    break
                
                batch_stats = await self.process_news_batch_parallel()
                
                if batch_stats["processed"] == 0:
                    break
                
                # Обновляем общую статистику
                total_stats["processed"] += batch_stats["processed"]
                total_stats["words_updated"] += batch_stats["words_updated"]
                total_stats["news_marked"] += batch_stats["news_marked"]
                total_stats["batches_processed"] += 1
                
                batch_count += 1
                
                # Логируем прогресс каждые 10 батчей
                if batch_count % 10 == 0:
                    elapsed_time = time.time() - start_time
                    news_per_second = total_stats["processed"] / elapsed_time
                    logger.info(f"Обработано {batch_count} батчей, {total_stats['processed']} новостей, "
                              f"{news_per_second:.2f} новостей/сек")
            
            total_processing_time = time.time() - start_time
            total_stats["total_processing_time"] = round(total_processing_time, 2)
            total_stats["average_news_per_second"] = round(
                total_stats["processed"] / total_processing_time, 2
            ) if total_processing_time > 0 else 0
            
            logger.info(f"Высокопроизводительная обработка завершена: {total_stats}")
            return total_stats
            
        except Exception as e:
            logger.error(f"Ошибка при высокопроизводительной обработке: {e}")
            return {"error": str(e)}
    
    async def get_performance_stats(self) -> Dict[str, Any]:
        """
        Получение статистики производительности
        
        Returns:
            Словарь со статистикой производительности
        """
        try:
            # Статистика системы
            system_stats = {
                "cpu_count": psutil.cpu_count(),
                "max_workers": self.max_workers,
                "memory_usage_percent": psutil.virtual_memory().percent,
                "available_memory_gb": round(psutil.virtual_memory().available / (1024**3), 2)
            }
            
            # Статистика БД
            db_stats = {
                "total_news": await self.test_data_collection.count_documents({}),
                "counted_news": await self.test_data_collection.count_documents({"counter_words": True}),
                "unique_words": await self.keywords_count_collection.count_documents({})
            }
            
            # Статистика кэша
            cache_stats = {
                "date_cache_size": len(self._date_cache),
                "word_cache_size": len(self._word_cache)
            }
            
            performance_stats = {
                "system": system_stats,
                "database": db_stats,
                "cache": cache_stats,
                "settings": {
                    "batch_size": self.batch_size,
                    "bulk_operations_limit": self.bulk_operations_limit,
                    "memory_cache_size": self.memory_cache_size
                }
            }
            
            logger.info(f"Статистика производительности: {performance_stats}")
            return performance_stats
            
        except Exception as e:
            logger.error(f"Ошибка при получении статистики производительности: {e}")
            return {"error": str(e)}
    
    def clear_cache(self):
        """Очистка кэша для освобождения памяти"""
        self._word_cache.clear()
        self._date_cache.clear()
        logger.info("Кэш очищен")


# Функции для удобного использования
async def get_high_performance_word_counter(connection_string: str = None, max_workers: int = None) -> HighPerformanceWordCounter:
    """
    Получение высокопроизводительного счетчика слов
    
    Args:
        connection_string: Строка подключения к MongoDB
        max_workers: Максимальное количество воркеров
        
    Returns:
        Экземпляр HighPerformanceWordCounter
    """
    counter = HighPerformanceWordCounter(connection_string, max_workers)
    await counter.connect()
    return counter


async def process_million_news(connection_string: str = None, max_workers: int = None) -> Dict[str, Any]:
    """
    Обработка миллиона новостей с высокой производительностью
    
    Args:
        connection_string: Строка подключения к MongoDB
        max_workers: Максимальное количество воркеров
        
    Returns:
        Статистика обработки
    """
    counter = await get_high_performance_word_counter(connection_string, max_workers)
    
    try:
        # Получаем статистику производительности
        perf_stats = await counter.get_performance_stats()
        logger.info(f"Начальная статистика производительности: {perf_stats}")
        
        # Запускаем высокопроизводительную обработку
        stats = await counter.process_all_news_high_performance()
        
        # Финальная статистика
        final_perf_stats = await counter.get_performance_stats()
        logger.info(f"Финальная статистика производительности: {final_perf_stats}")
        
        return {
            "processing_stats": stats,
            "initial_performance": perf_stats,
            "final_performance": final_perf_stats
        }
        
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
            # Обрабатываем все новости с высокой производительностью
            stats = await process_million_news()
            print(f"Обработка завершена. Статистика: {stats}")
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
    
    asyncio.run(main())

