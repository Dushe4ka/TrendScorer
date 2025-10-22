import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from pymongo import UpdateOne
from bson import ObjectId
import os
from dotenv import load_dotenv
import sys

# Добавляем путь к модулям алгоритмов
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from algorithms.trend_coefficient import TrendCoefficientCalculator
from .trend_data_provider import TrendDataProvider

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class TrendCoefficientProcessor:
    """Процессор для расчета коэффициентов трендовости слов и присвоения их новостям"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация процессора коэффициентов трендовости
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.test_data_collection: Optional[AsyncIOMotorCollection] = None
        self.keywords_count_collection: Optional[AsyncIOMotorCollection] = None
        
        # Инициализируем компоненты
        self.trend_calculator = TrendCoefficientCalculator()
        self.trend_data_provider = TrendDataProvider(connection_string)
        
    async def connect(self):
        """Подключение к MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.test_data_collection = self.db.test_data
            self.keywords_count_collection = self.db.keywords_count
            
            # Подключаем компоненты
            await self.trend_data_provider.connect()
            
            logger.info("Успешное подключение к MongoDB для TrendCoefficientProcessor")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            await self.trend_data_provider.disconnect()
            logger.info("Отключение от MongoDB")
    
    async def calculate_word_trend_coefficients(self, words: List[str], days_back: int = 30) -> Dict[str, Dict[str, Any]]:
        """
        Расчет коэффициентов трендовости для списка слов
        
        Args:
            words: Список слов для анализа
            days_back: Количество дней назад для анализа
            
        Returns:
            Словарь с коэффициентами трендовости для каждого слова
        """
        try:
            results = {}
            
            for word in words:
                try:
                    # Получаем временной ряд для слова
                    dates, values = await self.trend_data_provider.get_word_timeseries(word, days_back)
                    
                    if len(values) < 3:
                        logger.warning(f"Недостаточно данных для слова '{word}': {len(values)} < 3")
                        results[word] = {
                            "trend_coefficient": 0.0,
                            "level": "insufficient_data",
                            "error": "Недостаточно данных"
                        }
                        continue
                    
                    # Рассчитываем коэффициент трендовости
                    trend_result = self.trend_calculator.calculate_trend_coefficient(values)
                    
                    # Добавляем метаданные
                    trend_result["word"] = word
                    trend_result["data_points"] = len(values)
                    trend_result["analysis_date"] = datetime.utcnow().isoformat()
                    trend_result["days_analyzed"] = days_back
                    
                    results[word] = trend_result
                    
                    logger.info(f"Рассчитан коэффициент трендовости для '{word}': {trend_result['trend_coefficient']}")
                    
                except Exception as e:
                    logger.error(f"Ошибка при расчете коэффициента для слова '{word}': {e}")
                    results[word] = {
                        "word": word,
                        "trend_coefficient": 0.0,
                        "level": "error",
                        "error": str(e)
                    }
            
            logger.info(f"Рассчитаны коэффициенты трендовости для {len(words)} слов")
            return results
            
        except Exception as e:
            logger.error(f"Ошибка при расчете коэффициентов трендовости: {e}")
            return {}
    
    async def save_word_trend_coefficients(self, trend_coefficients: Dict[str, Dict[str, Any]]) -> int:
        """
        Сохранение коэффициентов трендовости в коллекцию keywords_count
        
        Args:
            trend_coefficients: Словарь с коэффициентами трендовости
            
        Returns:
            Количество обновленных записей
        """
        try:
            operations = []
            current_time = datetime.utcnow()
            
            for word, coefficients in trend_coefficients.items():
                # Подготавливаем данные для сохранения
                trend_data = {
                    "trend_coefficient": coefficients.get("trend_coefficient", 0.0),
                    "trend_level": coefficients.get("level", "unknown"),
                    "trend_recommendation": coefficients.get("recommendation", "ignore"),
                    "trend_components": coefficients.get("components", {}),
                    "trend_details": coefficients.get("details", {}),
                    "analysis_date": coefficients.get("analysis_date", current_time.isoformat()),
                    "data_points": coefficients.get("data_points", 0),
                    "days_analyzed": coefficients.get("days_analyzed", 0)
                }
                
                operations.append(
                    UpdateOne(
                        {"word": word},
                        {
                            "$set": {
                                "trend_analysis": trend_data,
                                "trend_updated_at": current_time
                            }
                        },
                        upsert=True
                    )
                )
            
            if operations:
                result = await self.keywords_count_collection.bulk_write(operations)
                logger.info(f"Сохранены коэффициенты трендовости для {result.modified_count + result.upserted_count} слов")
                return result.modified_count + result.upserted_count
            else:
                logger.warning("Нет операций для сохранения коэффициентов трендовости")
                return 0
                
        except OperationFailure as e:
            logger.error(f"Ошибка при сохранении коэффициентов трендовости: {e}")
            return 0
    
    async def get_news_batch_for_trend_analysis(self, batch_size: int = 100) -> List[Dict[str, Any]]:
        """
        Получение батча новостей для анализа трендов
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Список новостей для анализа
        """
        try:
            # Ищем новости, которые обработаны и имеют лемматизированные данные
            query = {
                "$and": [
                    {"processing_status": "completed"},
                    {"processed_metadata.lemma_keydata": {"$exists": True, "$ne": []}},
                    {"processed_metadata.lemma_keydata": {"$not": {"$size": 0}}},
                    {
                        "$or": [
                            {"trend_analysis": {"$exists": False}},
                            {"trend_analysis": None},
                            {"trend_analysis": {}}
                        ]
                    }
                ]
            }
            
            cursor = self.test_data_collection.find(query).limit(batch_size)
            documents = await cursor.to_list(length=batch_size)
            
            logger.info(f"Получено {len(documents)} новостей для анализа трендов")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении новостей для анализа трендов: {e}")
            raise
    
    def extract_words_from_news(self, news_doc: Dict[str, Any]) -> List[str]:
        """
        Извлечение слов из новости для анализа трендов
        
        Args:
            news_doc: Документ новости
            
        Returns:
            Список слов для анализа
        """
        try:
            # Получаем лемматизированные данные
            lemma_keydata = news_doc.get('processed_metadata', {}).get('lemma_keydata', [])
            
            if not lemma_keydata:
                return []
            
            # Фильтруем и очищаем слова
            words = []
            for word in lemma_keydata:
                if isinstance(word, str) and word.strip():
                    clean_word = word.strip().lower()
                    if len(clean_word) > 2:  # Исключаем слишком короткие слова
                        words.append(clean_word)
            
            return words
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении слов из новости {news_doc.get('_id')}: {e}")
            return []
    
    async def calculate_news_trend_score(self, news_doc: Dict[str, Any]) -> Dict[str, Any]:
        """
        Расчет коэффициента трендовости для новости
        
        Args:
            news_doc: Документ новости
            
        Returns:
            Словарь с коэффициентом трендовости новости
        """
        try:
            # Извлекаем слова из новости
            words = self.extract_words_from_news(news_doc)
            
            if not words:
                return {
                    "trend_score": 0.0,
                    "trend_level": "no_data",
                    "trending_words": [],
                    "analysis_date": datetime.utcnow().isoformat()
                }
            
            # Получаем коэффициенты трендовости для слов
            word_trends = await self.calculate_word_trend_coefficients(words, days_back=30)
            
            # Фильтруем трендовые слова (коэффициент > 0.3)
            trending_words = []
            trend_scores = []
            
            for word, trend_data in word_trends.items():
                if trend_data.get("trend_coefficient", 0) > 0.3:
                    trending_words.append({
                        "word": word,
                        "trend_coefficient": trend_data.get("trend_coefficient", 0),
                        "trend_level": trend_data.get("level", "unknown")
                    })
                    trend_scores.append(trend_data.get("trend_coefficient", 0))
            
            # Рассчитываем общий коэффициент трендовости новости
            if trend_scores:
                # Используем максимальный коэффициент среди трендовых слов
                max_trend_score = max(trend_scores)
                avg_trend_score = sum(trend_scores) / len(trend_scores)
                
                # Комбинируем максимальный и средний коэффициенты
                trend_score = (max_trend_score * 0.7) + (avg_trend_score * 0.3)
                
                # Определяем уровень трендовости
                if trend_score >= 0.8:
                    trend_level = "very_high"
                elif trend_score >= 0.6:
                    trend_level = "high"
                elif trend_score >= 0.4:
                    trend_level = "medium"
                elif trend_score >= 0.2:
                    trend_level = "low"
                else:
                    trend_level = "very_low"
            else:
                trend_score = 0.0
                trend_level = "no_trend"
            
            return {
                "trend_score": round(trend_score, 4),
                "trend_level": trend_level,
                "trending_words": trending_words,
                "total_words_analyzed": len(words),
                "trending_words_count": len(trending_words),
                "analysis_date": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Ошибка при расчете коэффициента трендовости новости {news_doc.get('_id')}: {e}")
            return {
                "trend_score": 0.0,
                "trend_level": "error",
                "trending_words": [],
                "error": str(e),
                "analysis_date": datetime.utcnow().isoformat()
            }
    
    async def update_news_with_trend_scores(self, news_batch: List[Dict[str, Any]]) -> int:
        """
        Обновление новостей с коэффициентами трендовости
        
        Args:
            news_batch: Батч новостей для обновления
            
        Returns:
            Количество обновленных новостей
        """
        try:
            operations = []
            current_time = datetime.utcnow()
            
            for news in news_batch:
                try:
                    # Рассчитываем коэффициент трендовости для новости
                    trend_analysis = await self.calculate_news_trend_score(news)
                    
                    # Подготавливаем операцию обновления
                    operations.append(
                        UpdateOne(
                            {"_id": news["_id"]},
                            {
                                "$set": {
                                    "trend_analysis": trend_analysis,
                                    "trend_updated_at": current_time
                                }
                            }
                        )
                    )
                    
                except Exception as e:
                    logger.error(f"Ошибка при обработке новости {news.get('_id')}: {e}")
                    continue
            
            if operations:
                result = await self.test_data_collection.bulk_write(operations)
                logger.info(f"Обновлены коэффициенты трендовости для {result.modified_count} новостей")
                return result.modified_count
            else:
                logger.warning("Нет операций для обновления коэффициентов трендовости")
                return 0
                
        except OperationFailure as e:
            logger.error(f"Ошибка при обновлении коэффициентов трендовости: {e}")
            return 0
    
    async def process_news_batch_trend_analysis(self, batch_size: int = 100) -> Dict[str, int]:
        """
        Обработка батча новостей для анализа трендов
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Словарь со статистикой обработки
        """
        try:
            # Получаем новости для анализа
            news_batch = await self.get_news_batch_for_trend_analysis(batch_size)
            
            if not news_batch:
                logger.info("Нет новостей для анализа трендов")
                return {"processed": 0, "trend_scores_updated": 0}
            
            # Собираем все уникальные слова из новостей
            all_words = set()
            for news in news_batch:
                words = self.extract_words_from_news(news)
                all_words.update(words)
            
            # Рассчитываем коэффициенты трендовости для всех слов
            word_trend_coefficients = {}
            if all_words:
                logger.info(f"Рассчитываем коэффициенты трендовости для {len(all_words)} уникальных слов")
                word_trend_coefficients = await self.calculate_word_trend_coefficients(list(all_words))
                
                # Сохраняем коэффициенты трендовости для слов в keywords_count
                words_saved = await self.save_word_trend_coefficients(word_trend_coefficients)
                logger.info(f"Сохранены коэффициенты трендовости для {words_saved} слов")
            
            # Обновляем новости с коэффициентами трендовости
            updated_count = await self.update_news_with_trend_scores(news_batch)
            
            stats = {
                "processed": len(news_batch),
                "trend_scores_updated": updated_count,
                "words_analyzed": len(all_words),
                "words_saved": len(word_trend_coefficients)
            }
            
            logger.info(f"Обработан батч новостей для анализа трендов. Статистика: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при обработке батча новостей для анализа трендов: {e}")
            return {"processed": 0, "trend_scores_updated": 0}
    
    async def get_trending_news(self, limit: int = 100, min_trend_score: float = 0.5) -> List[Dict[str, Any]]:
        """
        Получение трендовых новостей
        
        Args:
            limit: Максимальное количество новостей
            min_trend_score: Минимальный коэффициент трендовости
            
        Returns:
            Список трендовых новостей
        """
        try:
            query = {
                "trend_analysis.trend_score": {"$gte": min_trend_score}
            }
            
            cursor = self.test_data_collection.find(query).sort("trend_analysis.trend_score", -1).limit(limit)
            documents = await cursor.to_list(length=limit)
            
            logger.info(f"Получено {len(documents)} трендовых новостей")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении трендовых новостей: {e}")
            return []
    
    async def process_all_words_trend_analysis(self, batch_size: int = 100) -> Dict[str, int]:
        """
        Обработка всех слов для расчета коэффициентов трендовости
        
        Args:
            batch_size: Размер батча для обработки
            
        Returns:
            Словарь со статистикой обработки
        """
        try:
            # Получаем все слова из keywords_count
            cursor = self.keywords_count_collection.find({}, {"word": 1, "_id": 0})
            all_words_docs = await cursor.to_list(length=None)
            all_words = [doc['word'] for doc in all_words_docs]
            
            if not all_words:
                logger.info("Нет слов в базе данных для анализа трендов")
                return {"words_processed": 0, "words_saved": 0}
            
            logger.info(f"Найдено {len(all_words)} слов для анализа трендов")
            
            # Обрабатываем слова батчами
            total_processed = 0
            total_saved = 0
            
            for i in range(0, len(all_words), batch_size):
                batch_words = all_words[i:i + batch_size]
                
                logger.info(f"Обрабатываем батч слов {i//batch_size + 1}: {len(batch_words)} слов")
                
                # Рассчитываем коэффициенты трендовости для батча слов
                word_trend_coefficients = await self.calculate_word_trend_coefficients(batch_words)
                
                # Сохраняем коэффициенты трендовости
                words_saved = await self.save_word_trend_coefficients(word_trend_coefficients)
                
                total_processed += len(batch_words)
                total_saved += words_saved
                
                logger.info(f"Обработан батч: {len(batch_words)} слов, сохранено: {words_saved}")
            
            stats = {
                "words_processed": total_processed,
                "words_saved": total_saved
            }
            
            logger.info(f"Обработка всех слов завершена. Статистика: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при обработке всех слов для анализа трендов: {e}")
            return {"words_processed": 0, "words_saved": 0}
    
    async def get_processing_stats(self) -> Dict[str, Any]:
        """
        Получение статистики обработки трендов
        
        Returns:
            Словарь со статистикой
        """
        try:
            # Общее количество новостей
            total_news = await self.test_data_collection.count_documents({})
            
            # Новости с анализом трендов
            news_with_trends = await self.test_data_collection.count_documents({
                "trend_analysis": {"$exists": True, "$ne": {}}
            })
            
            # Трендовые новости (коэффициент > 0.5)
            trending_news = await self.test_data_collection.count_documents({
                "trend_analysis.trend_score": {"$gte": 0.5}
            })
            
            # Новости готовые для анализа
            ready_for_analysis = await self.test_data_collection.count_documents({
                "$and": [
                    {"processing_status": "completed"},
                    {"processed_metadata.lemma_keydata": {"$exists": True, "$ne": []}},
                    {
                        "$or": [
                            {"trend_analysis": {"$exists": False}},
                            {"trend_analysis": None},
                            {"trend_analysis": {}}
                        ]
                    }
                ]
            })
            
            stats = {
                'total_news': total_news,
                'news_with_trends': news_with_trends,
                'trending_news': trending_news,
                'ready_for_analysis': ready_for_analysis,
                'progress_percent': round((news_with_trends / total_news * 100) if total_news > 0 else 0, 2)
            }
            
            logger.info(f"Статистика анализа трендов: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при получении статистики анализа трендов: {e}")
            return {'total_news': 0, 'news_with_trends': 0, 'trending_news': 0, 'ready_for_analysis': 0, 'progress_percent': 0}


# Функции для удобного использования
async def get_trend_coefficient_processor(connection_string: str = None) -> TrendCoefficientProcessor:
    """
    Получение процессора коэффициентов трендовости
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр TrendCoefficientProcessor
    """
    processor = TrendCoefficientProcessor(connection_string)
    await processor.connect()
    return processor


async def process_all_words_trend_analysis(connection_string: str = None, batch_size: int = 100) -> Dict[str, int]:
    """
    Обработка всех слов для расчета коэффициентов трендовости
    
    Args:
        connection_string: Строка подключения к MongoDB
        batch_size: Размер батча
        
    Returns:
        Общая статистика обработки
    """
    processor = await get_trend_coefficient_processor(connection_string)
    
    try:
        stats = await processor.process_all_words_trend_analysis(batch_size)
        return stats
        
    finally:
        await processor.disconnect()


async def process_all_news_trend_analysis(connection_string: str = None, batch_size: int = 100) -> Dict[str, int]:
    """
    Обработка всех новостей для анализа трендов
    
    Args:
        connection_string: Строка подключения к MongoDB
        batch_size: Размер батча
        
    Returns:
        Общая статистика обработки
    """
    processor = await get_trend_coefficient_processor(connection_string)
    
    try:
        total_stats = {"processed": 0, "trend_scores_updated": 0}
        
        while True:
            batch_stats = await processor.process_news_batch_trend_analysis(batch_size)
            
            if batch_stats["processed"] == 0:
                break
                
            total_stats["processed"] += batch_stats["processed"]
            total_stats["trend_scores_updated"] += batch_stats["trend_scores_updated"]
            
            logger.info(f"Обработано батчей. Общая статистика: {total_stats}")
        
        return total_stats
        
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
            processor = await get_trend_coefficient_processor()
            
            # Получаем статистику
            stats = await processor.get_processing_stats()
            print(f"Статистика анализа трендов: {stats}")
            
            # Обрабатываем батч новостей
            batch_stats = await processor.process_news_batch_trend_analysis(10)
            print(f"Статистика обработки батча: {batch_stats}")
            
            # Получаем трендовые новости
            trending_news = await processor.get_trending_news(limit=5)
            print(f"Трендовые новости: {len(trending_news)}")
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
        finally:
            await processor.disconnect()
    
    asyncio.run(main())
