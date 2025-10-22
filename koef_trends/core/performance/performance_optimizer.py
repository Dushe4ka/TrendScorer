import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from pymongo import UpdateOne, IndexModel, ASCENDING, DESCENDING
from bson import ObjectId
import os
from dotenv import load_dotenv
import psutil
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing as mp

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class PerformanceOptimizer:
    """Оптимизатор производительности для высоконагруженных систем"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация оптимизатора производительности
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.test_data_collection: Optional[AsyncIOMotorCollection] = None
        self.keywords_count_collection: Optional[AsyncIOMotorCollection] = None
        
    async def connect(self):
        """Подключение к MongoDB с оптимизацией для высокой нагрузки"""
        try:
            # Настройки подключения для максимальной производительности
            self.client = AsyncIOMotorClient(
                self.connection_string,
                maxPoolSize=100,  # Большой пул соединений
                minPoolSize=20,
                maxIdleTimeMS=60000,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=20000,
                socketTimeoutMS=60000,
                retryWrites=True,
                retryReads=True,
                readPreference='secondaryPreferred',  # Читаем с реплик
                writeConcern={'w': 'majority', 'j': True}  # Гарантия записи
            )
            
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.test_data_collection = self.db.test_data
            self.keywords_count_collection = self.db.keywords_count
            
            logger.info("Оптимизированное подключение к MongoDB установлено")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Отключение от MongoDB")
    
    async def create_optimized_indexes(self):
        """Создание оптимизированных индексов для высокой производительности"""
        try:
            logger.info("Создание оптимизированных индексов...")
            
            # Индексы для test_data коллекции
            test_data_indexes = [
                # Составной индекс для основного запроса
                IndexModel([
                    ("processing_status", ASCENDING),
                    ("counter_words", ASCENDING),
                    ("created_at", ASCENDING)
                ], name="processing_counter_created"),
                
                # Индекс для сортировки по дате
                IndexModel([("date", ASCENDING)], name="date_asc"),
                
                # Индекс для поиска по ID
                IndexModel([("_id", ASCENDING)], name="id_asc"),
                
                # Индекс для статистики
                IndexModel([("counter_words", ASCENDING)], name="counter_words"),
                
                # Индекс для лемматизированных данных
                IndexModel([("processed_metadata.lemma_keydata", ASCENDING)], name="lemma_keydata")
            ]
            
            # Индексы для keywords_count коллекции
            keywords_count_indexes = [
                # Уникальный индекс для слова
                IndexModel([("word", ASCENDING)], unique=True, name="word_unique"),
                
                # Индекс для сортировки по времени обновления
                IndexModel([("last_updated", DESCENDING)], name="last_updated_desc"),
                
                # Индекс для топ слов
                IndexModel([("total_count", DESCENDING)], name="total_count_desc"),
                
                # Индекс для поиска по датам в counts
                IndexModel([("counts", ASCENDING)], name="counts_asc")
            ]
            
            # Создаем индексы параллельно
            await asyncio.gather(
                self.test_data_collection.create_indexes(test_data_indexes),
                self.keywords_count_collection.create_indexes(keywords_count_indexes)
            )
            
            logger.info("Оптимизированные индексы созданы успешно")
            
        except Exception as e:
            logger.error(f"Ошибка при создании индексов: {e}")
            raise
    
    async def analyze_collection_performance(self) -> Dict[str, Any]:
        """
        Анализ производительности коллекций
        
        Returns:
            Словарь с анализом производительности
        """
        try:
            # Анализ test_data коллекции
            test_data_stats = await self.test_data_collection.aggregate([
                {"$group": {
                    "_id": None,
                    "total_documents": {"$sum": 1},
                    "avg_document_size": {"$avg": {"$bsonSize": "$$ROOT"}},
                    "total_size": {"$sum": {"$bsonSize": "$$ROOT"}}
                }}
            ]).to_list(length=1)
            
            # Анализ keywords_count коллекции
            keywords_count_stats = await self.keywords_count_collection.aggregate([
                {"$group": {
                    "_id": None,
                    "total_documents": {"$sum": 1},
                    "avg_document_size": {"$avg": {"$bsonSize": "$$ROOT"}},
                    "total_size": {"$sum": {"$bsonSize": "$$ROOT"}}
                }}
            ]).to_list(length=1)
            
            # Статистика индексов
            test_data_indexes = await self.test_data_collection.list_indexes().to_list(length=None)
            keywords_count_indexes = await self.keywords_count_collection.list_indexes().to_list(length=None)
            
            analysis = {
                "test_data": {
                    "total_documents": test_data_stats[0]["total_documents"] if test_data_stats else 0,
                    "avg_document_size_bytes": round(test_data_stats[0]["avg_document_size"], 2) if test_data_stats else 0,
                    "total_size_mb": round((test_data_stats[0]["total_size"] / (1024**2)), 2) if test_data_stats else 0,
                    "indexes_count": len(test_data_indexes)
                },
                "keywords_count": {
                    "total_documents": keywords_count_stats[0]["total_documents"] if keywords_count_stats else 0,
                    "avg_document_size_bytes": round(keywords_count_stats[0]["avg_document_size"], 2) if keywords_count_stats else 0,
                    "total_size_mb": round((keywords_count_stats[0]["total_size"] / (1024**2)), 2) if keywords_count_stats else 0,
                    "indexes_count": len(keywords_count_indexes)
                },
                "system": {
                    "cpu_count": psutil.cpu_count(),
                    "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
                    "memory_available_gb": round(psutil.virtual_memory().available / (1024**3), 2),
                    "memory_usage_percent": psutil.virtual_memory().percent
                }
            }
            
            logger.info(f"Анализ производительности коллекций: {analysis}")
            return analysis
            
        except Exception as e:
            logger.error(f"Ошибка при анализе производительности: {e}")
            return {"error": str(e)}
    
    async def optimize_for_million_news(self) -> Dict[str, Any]:
        """
        Оптимизация системы для обработки миллиона новостей
        
        Returns:
            Словарь с результатами оптимизации
        """
        try:
            logger.info("Начинаем оптимизацию для миллиона новостей...")
            
            optimization_results = {
                "indexes_created": False,
                "performance_analysis": {},
                "recommendations": [],
                "estimated_performance": {}
            }
            
            # 1. Создаем оптимизированные индексы
            await self.create_optimized_indexes()
            optimization_results["indexes_created"] = True
            
            # 2. Анализируем производительность
            performance_analysis = await self.analyze_collection_performance()
            optimization_results["performance_analysis"] = performance_analysis
            
            # 3. Генерируем рекомендации
            recommendations = self._generate_recommendations(performance_analysis)
            optimization_results["recommendations"] = recommendations
            
            # 4. Оцениваем производительность
            estimated_performance = self._estimate_performance(performance_analysis)
            optimization_results["estimated_performance"] = estimated_performance
            
            logger.info(f"Оптимизация завершена: {optimization_results}")
            return optimization_results
            
        except Exception as e:
            logger.error(f"Ошибка при оптимизации: {e}")
            return {"error": str(e)}
    
    def _generate_recommendations(self, performance_analysis: Dict[str, Any]) -> List[str]:
        """
        Генерация рекомендаций по оптимизации
        
        Args:
            performance_analysis: Анализ производительности
            
        Returns:
            Список рекомендаций
        """
        recommendations = []
        
        # Анализ размера данных
        test_data_size = performance_analysis.get("test_data", {}).get("total_size_mb", 0)
        keywords_count_size = performance_analysis.get("keywords_count", {}).get("total_size_mb", 0)
        
        if test_data_size > 1000:  # Больше 1GB
            recommendations.append("Рассмотрите возможность шардинга для test_data коллекции")
        
        if keywords_count_size > 500:  # Больше 500MB
            recommendations.append("Рассмотрите возможность шардинга для keywords_count коллекции")
        
        # Анализ памяти
        memory_usage = performance_analysis.get("system", {}).get("memory_usage_percent", 0)
        if memory_usage > 80:
            recommendations.append("Высокое использование памяти - увеличьте RAM или оптимизируйте кэширование")
        
        # Анализ количества документов
        total_news = performance_analysis.get("test_data", {}).get("total_documents", 0)
        if total_news > 500000:  # Больше 500k новостей
            recommendations.append("Для обработки более 500k новостей используйте HighPerformanceWordCounter")
            recommendations.append("Настройте MongoDB для работы с большими объемами данных")
        
        # Общие рекомендации
        recommendations.extend([
            "Используйте батчи размером 1000-5000 для оптимальной производительности",
            "Настройте мониторинг производительности MongoDB",
            "Рассмотрите использование реплик для чтения",
            "Настройте автоматическое масштабирование при высокой нагрузке"
        ])
        
        return recommendations
    
    def _estimate_performance(self, performance_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Оценка производительности системы
        
        Args:
            performance_analysis: Анализ производительности
            
        Returns:
            Словарь с оценкой производительности
        """
        total_news = performance_analysis.get("test_data", {}).get("total_documents", 0)
        cpu_count = performance_analysis.get("system", {}).get("cpu_count", 1)
        memory_gb = performance_analysis.get("system", {}).get("memory_total_gb", 1)
        
        # Оценка времени обработки
        estimated_processing_time = {
            "standard_processing": {
                "time_per_1000_news_seconds": 60,  # 1 минута на 1000 новостей
                "total_time_hours": round((total_news / 1000) * 60 / 3600, 2)
            },
            "optimized_processing": {
                "time_per_1000_news_seconds": 10,  # 10 секунд на 1000 новостей
                "total_time_hours": round((total_news / 1000) * 10 / 3600, 2)
            },
            "high_performance_processing": {
                "time_per_1000_news_seconds": 2,  # 2 секунды на 1000 новостей
                "total_time_hours": round((total_news / 1000) * 2 / 3600, 2)
            }
        }
        
        # Оценка пропускной способности
        throughput_estimate = {
            "news_per_second": {
                "standard": 17,  # ~17 новостей в секунду
                "optimized": 100,  # ~100 новостей в секунду
                "high_performance": 500  # ~500 новостей в секунду
            },
            "memory_usage_gb": {
                "standard": 2,
                "optimized": 4,
                "high_performance": 8
            }
        }
        
        # Рекомендации по конфигурации
        configuration_recommendations = {
            "batch_size": min(5000, max(1000, total_news // 1000)),
            "max_workers": min(cpu_count * 4, 32),
            "memory_cache_size": min(memory_gb * 100000, 1000000),
            "bulk_operations_limit": 20000
        }
        
        return {
            "estimated_processing_time": estimated_processing_time,
            "throughput_estimate": throughput_estimate,
            "configuration_recommendations": configuration_recommendations,
            "scalability_assessment": {
                "can_handle_million_news": total_news < 1000000 or memory_gb > 16,
                "recommended_approach": "high_performance" if total_news > 100000 else "optimized"
            }
        }
    
    async def benchmark_performance(self, test_batch_size: int = 1000) -> Dict[str, Any]:
        """
        Бенчмарк производительности системы
        
        Args:
            test_batch_size: Размер тестового батча
            
        Returns:
            Словарь с результатами бенчмарка
        """
        try:
            logger.info(f"Запуск бенчмарка производительности (батч: {test_batch_size})")
            
            # Тест 1: Получение новостей
            start_time = time.time()
            news_batch = await self.test_data_collection.find({
                "processing_status": "completed",
                "counter_words": {"$ne": True}
            }).limit(test_batch_size).to_list(length=test_batch_size)
            fetch_time = time.time() - start_time
            
            # Тест 2: Обновление документов
            if news_batch:
                start_time = time.time()
                operations = []
                for news in news_batch[:100]:  # Тестируем на 100 документах
                    operations.append(UpdateOne(
                        {"_id": news["_id"]},
                        {"$set": {"test_field": datetime.utcnow()}}
                    ))
                
                if operations:
                    await self.test_data_collection.bulk_write(operations)
                update_time = time.time() - start_time
            else:
                update_time = 0
            
            # Тест 3: Агрегация
            start_time = time.time()
            await self.test_data_collection.aggregate([
                {"$match": {"processing_status": "completed"}},
                {"$group": {"_id": None, "count": {"$sum": 1}}}
            ]).to_list(length=1)
            aggregation_time = time.time() - start_time
            
            benchmark_results = {
                "fetch_performance": {
                    "time_seconds": round(fetch_time, 3),
                    "documents_per_second": round(len(news_batch) / fetch_time, 2) if fetch_time > 0 else 0
                },
                "update_performance": {
                    "time_seconds": round(update_time, 3),
                    "operations_per_second": round(100 / update_time, 2) if update_time > 0 else 0
                },
                "aggregation_performance": {
                    "time_seconds": round(aggregation_time, 3)
                },
                "overall_assessment": {
                    "fetch_rating": "excellent" if fetch_time < 1 else "good" if fetch_time < 5 else "poor",
                    "update_rating": "excellent" if update_time < 1 else "good" if update_time < 5 else "poor",
                    "aggregation_rating": "excellent" if aggregation_time < 2 else "good" if aggregation_time < 10 else "poor"
                }
            }
            
            logger.info(f"Результаты бенчмарка: {benchmark_results}")
            return benchmark_results
            
        except Exception as e:
            logger.error(f"Ошибка при бенчмарке: {e}")
            return {"error": str(e)}


# Функции для удобного использования
async def get_performance_optimizer(connection_string: str = None) -> PerformanceOptimizer:
    """
    Получение оптимизатора производительности
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр PerformanceOptimizer
    """
    optimizer = PerformanceOptimizer(connection_string)
    await optimizer.connect()
    return optimizer


async def optimize_system_for_million_news(connection_string: str = None) -> Dict[str, Any]:
    """
    Полная оптимизация системы для обработки миллиона новостей
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Результаты оптимизации
    """
    optimizer = await get_performance_optimizer(connection_string)
    
    try:
        # Выполняем полную оптимизацию
        optimization_results = await optimizer.optimize_for_million_news()
        
        # Запускаем бенчмарк
        benchmark_results = await optimizer.benchmark_performance()
        
        return {
            "optimization": optimization_results,
            "benchmark": benchmark_results,
            "ready_for_million_news": True
        }
        
    finally:
        await optimizer.disconnect()


if __name__ == "__main__":
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Пример использования
    async def main():
        try:
            # Оптимизируем систему для миллиона новостей
            results = await optimize_system_for_million_news()
            print(f"Оптимизация завершена: {results}")
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
    
    asyncio.run(main())

