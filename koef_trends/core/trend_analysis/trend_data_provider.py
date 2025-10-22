import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from bson import ObjectId
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class TrendDataProvider:
    """Класс для предоставления данных для алгоритмов анализа трендов"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация класса для работы с данными трендов
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.keywords_count_collection: Optional[AsyncIOMotorCollection] = None
        
    async def connect(self):
        """Подключение к MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.keywords_count_collection = self.db.keywords_count
            logger.info("Успешное подключение к MongoDB для TrendDataProvider")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Отключение от MongoDB")
    
    async def get_word_timeseries(self, word: str, days_back: int = 30, start_date: date = None, end_date: date = None) -> Tuple[List[date], List[int]]:
        """
        Получение временного ряда для слова
        
        Args:
            word: Слово для анализа
            days_back: Количество дней назад (если не указаны start_date/end_date)
            start_date: Начальная дата
            end_date: Конечная дата
            
        Returns:
            Кортеж (список дат, список значений)
        """
        try:
            # Определяем диапазон дат
            if start_date and end_date:
                date_range = (start_date, end_date)
            elif start_date:
                date_range = (start_date, start_date + timedelta(days=days_back))
            elif end_date:
                date_range = (end_date - timedelta(days=days_back), end_date)
            else:
                end_date = date.today()
                start_date = end_date - timedelta(days=days_back)
                date_range = (start_date, end_date)
            
            # Получаем данные слова
            word_doc = await self.keywords_count_collection.find_one({"word": word})
            
            if not word_doc or 'counts' not in word_doc:
                logger.warning(f"Нет данных для слова '{word}'")
                return [], []
            
            counts = word_doc['counts']
            
            # Создаем полный временной ряд
            dates = []
            values = []
            current_date = date_range[0]
            
            while current_date <= date_range[1]:
                date_str = current_date.isoformat()
                dates.append(current_date)
                values.append(counts.get(date_str, 0))
                current_date += timedelta(days=1)
            
            logger.info(f"Получен временной ряд для слова '{word}': {len(dates)} точек данных")
            return dates, values
            
        except Exception as e:
            logger.error(f"Ошибка при получении временного ряда для слова '{word}': {e}")
            return [], []
    
    async def get_word_counts_for_algorithm(self, word: str, days_back: int = 30, start_date: date = None, end_date: date = None) -> List[int]:
        """
        Получение счетчиков слова для алгоритмов анализа трендов
        
        Args:
            word: Слово для получения данных
            days_back: Количество дней назад (если не указаны start_date/end_date)
            start_date: Начальная дата
            end_date: Конечная дата
            
        Returns:
            Список счетчиков по датам в хронологическом порядке
        """
        try:
            dates, values = await self.get_word_timeseries(word, days_back, start_date, end_date)
            return values
            
        except Exception as e:
            logger.error(f"Ошибка при получении счетчиков для слова '{word}': {e}")
            return []
    
    async def get_multiple_words_timeseries(self, words: List[str], days_back: int = 30, start_date: date = None, end_date: date = None) -> Dict[str, Tuple[List[date], List[int]]]:
        """
        Получение временных рядов для нескольких слов
        
        Args:
            words: Список слов
            days_back: Количество дней назад
            start_date: Начальная дата
            end_date: Конечная дата
            
        Returns:
            Словарь {слово: (даты, значения)}
        """
        try:
            results = {}
            
            for word in words:
                dates, values = await self.get_word_timeseries(word, days_back, start_date, end_date)
                results[word] = (dates, values)
            
            logger.info(f"Получены временные ряды для {len(words)} слов")
            return results
            
        except Exception as e:
            logger.error(f"Ошибка при получении временных рядов для слов: {e}")
            return {}
    
    async def get_top_words_by_frequency(self, limit: int = 100, days_back: int = 30) -> List[Tuple[str, int]]:
        """
        Получение топ слов по частоте за период
        
        Args:
            limit: Количество слов
            days_back: Количество дней назад
            
        Returns:
            Список кортежей (слово, общая частота)
        """
        try:
            end_date = date.today()
            start_date = end_date - timedelta(days=days_back)
            
            # Получаем все слова
            cursor = self.keywords_count_collection.find({}, {"word": 1, "counts": 1})
            words_data = await cursor.to_list(length=None)
            
            word_frequencies = []
            
            for word_doc in words_data:
                word = word_doc['word']
                counts = word_doc.get('counts', {})
                
                # Считаем общую частоту за период
                total_frequency = 0
                current_date = start_date
                
                while current_date <= end_date:
                    date_str = current_date.isoformat()
                    total_frequency += counts.get(date_str, 0)
                    current_date += timedelta(days=1)
                
                if total_frequency > 0:
                    word_frequencies.append((word, total_frequency))
            
            # Сортируем по частоте и возвращаем топ
            word_frequencies.sort(key=lambda x: x[1], reverse=True)
            
            logger.info(f"Получено {len(word_frequencies)} слов с ненулевой частотой")
            return word_frequencies[:limit]
            
        except Exception as e:
            logger.error(f"Ошибка при получении топ слов: {e}")
            return []
    
    async def get_words_with_recent_activity(self, days_back: int = 7, min_activity: int = 1) -> List[str]:
        """
        Получение слов с недавней активностью
        
        Args:
            days_back: Количество дней назад для проверки
            min_activity: Минимальная активность
            
        Returns:
            Список слов с активностью
        """
        try:
            end_date = date.today()
            start_date = end_date - timedelta(days=days_back)
            
            # Получаем все слова
            cursor = self.keywords_count_collection.find({}, {"word": 1, "counts": 1})
            words_data = await cursor.to_list(length=None)
            
            active_words = []
            
            for word_doc in words_data:
                word = word_doc['word']
                counts = word_doc.get('counts', {})
                
                # Проверяем активность за период
                total_activity = 0
                current_date = start_date
                
                while current_date <= end_date:
                    date_str = current_date.isoformat()
                    total_activity += counts.get(date_str, 0)
                    current_date += timedelta(days=1)
                
                if total_activity >= min_activity:
                    active_words.append(word)
            
            logger.info(f"Найдено {len(active_words)} слов с активностью за последние {days_back} дней")
            return active_words
            
        except Exception as e:
            logger.error(f"Ошибка при получении активных слов: {e}")
            return []
    
    async def get_word_statistics(self, word: str, days_back: int = 30) -> Dict[str, Any]:
        """
        Получение статистики по слову
        
        Args:
            word: Слово для анализа
            days_back: Количество дней назад
            
        Returns:
            Словарь со статистикой
        """
        try:
            dates, values = await self.get_word_timeseries(word, days_back)
            
            if not values:
                return {
                    'word': word,
                    'total_count': 0,
                    'avg_daily': 0,
                    'max_daily': 0,
                    'min_daily': 0,
                    'days_with_activity': 0,
                    'total_days': 0
                }
            
            total_count = sum(values)
            avg_daily = total_count / len(values) if values else 0
            max_daily = max(values)
            min_daily = min(values)
            days_with_activity = sum(1 for v in values if v > 0)
            
            stats = {
                'word': word,
                'total_count': total_count,
                'avg_daily': round(avg_daily, 2),
                'max_daily': max_daily,
                'min_daily': min_daily,
                'days_with_activity': days_with_activity,
                'total_days': len(values),
                'activity_percentage': round((days_with_activity / len(values)) * 100, 2) if values else 0
            }
            
            logger.info(f"Статистика для слова '{word}': {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка при получении статистики для слова '{word}': {e}")
            return {'word': word, 'error': str(e)}
    
    async def get_all_words(self) -> List[str]:
        """
        Получение списка всех слов в коллекции keywords_count
        
        Returns:
            Список слов
        """
        try:
            cursor = self.keywords_count_collection.find({}, {"word": 1, "_id": 0})
            words = await cursor.to_list(length=None)
            word_list = [doc['word'] for doc in words]
            
            logger.info(f"Получено {len(word_list)} слов из базы данных")
            return word_list
            
        except Exception as e:
            logger.error(f"Ошибка при получении списка слов: {e}")
            return []
    
    async def get_data_quality_info(self) -> Dict[str, Any]:
        """
        Получение информации о качестве данных
        
        Returns:
            Словарь с информацией о качестве данных
        """
        try:
            # Общее количество слов
            total_words = await self.keywords_count_collection.count_documents({})
            
            # Слова с данными
            words_with_data = await self.keywords_count_collection.count_documents({
                "counts": {"$exists": True, "$ne": {}}
            })
            
            # Получаем примеры слов для анализа
            sample_words = await self.keywords_count_collection.find({}, {"word": 1, "counts": 1}).limit(10).to_list(length=10)
            
            # Анализируем диапазон дат
            all_dates = set()
            for word_doc in sample_words:
                if 'counts' in word_doc:
                    all_dates.update(word_doc['counts'].keys())
            
            date_range = {
                'earliest': min(all_dates) if all_dates else None,
                'latest': max(all_dates) if all_dates else None,
                'total_unique_dates': len(all_dates)
            }
            
            quality_info = {
                'total_words': total_words,
                'words_with_data': words_with_data,
                'data_coverage_percent': round((words_with_data / total_words * 100) if total_words > 0 else 0, 2),
                'date_range': date_range,
                'sample_words_analyzed': len(sample_words)
            }
            
            logger.info(f"Информация о качестве данных: {quality_info}")
            return quality_info
            
        except Exception as e:
            logger.error(f"Ошибка при получении информации о качестве данных: {e}")
            return {'error': str(e)}


# Функции для удобного использования
async def get_trend_data_provider(connection_string: str = None) -> TrendDataProvider:
    """
    Получение провайдера данных для трендов
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр TrendDataProvider
    """
    provider = TrendDataProvider(connection_string)
    await provider.connect()
    return provider


if __name__ == "__main__":
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Пример использования
    async def main():
        try:
            provider = await get_trend_data_provider()
            
            # Получаем топ слова
            top_words = await provider.get_top_words_by_frequency(limit=10)
            print(f"Топ 10 слов: {top_words}")
            
            # Получаем данные для первого слова
            if top_words:
                word = top_words[0][0]
                dates, values = await provider.get_word_timeseries(word, days_back=7)
                print(f"Данные для слова '{word}': {len(values)} точек")
                
                # Получаем статистику
                stats = await provider.get_word_statistics(word, days_back=7)
                print(f"Статистика для '{word}': {stats}")
            
            # Информация о качестве данных
            quality_info = await provider.get_data_quality_info()
            print(f"Качество данных: {quality_info}")
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
        finally:
            await provider.disconnect()
    
    asyncio.run(main())

