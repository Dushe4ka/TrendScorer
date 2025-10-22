import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class TestDatabase:
    """Класс для работы с тестовой базой данных MongoDB"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация класса для работы с MongoDB
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.test_data_collection: Optional[AsyncIOMotorCollection] = None
        
    async def connect(self):
        """Подключение к MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            self.test_data_collection = self.db.test_data
            logger.info("Успешное подключение к MongoDB")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Отключение от MongoDB")
    
    async def get_unprocessed_news_batch(self, batch_size: int = 20) -> List[Dict[str, Any]]:
        """
        Получение батча необработанных новостей
        
        Args:
            batch_size: Размер батча
            
        Returns:
            Список документов для обработки
        """
        try:
            # Ищем документы, которые еще не обработаны
            query = {
                "$and": [
                    # Нет поля processed_metadata или оно пустое
                    {
                        "$or": [
                            {"processed_metadata": {"$exists": False}},
                            {"processed_metadata": None},
                            {"processed_metadata": {}}
                        ]
                    },
                    # Нет поля processing_status или оно не равно 'completed'
                    {
                        "$or": [
                            {"processing_status": {"$exists": False}},
                            {"processing_status": {"$ne": "completed"}},
                            {"processing_status": None}
                        ]
                    },
                    # Нет поля processing_error (исключаем документы с ошибками)
                    {"processing_error": {"$exists": False}}
                ]
            }
            
            cursor = self.test_data_collection.find(query).limit(batch_size)
            documents = await cursor.to_list(length=batch_size)
            
            logger.info(f"Получено {len(documents)} необработанных документов")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении данных: {e}")
            raise
    
    async def get_news_by_ids(self, ids: List[str]) -> List[Dict[str, Any]]:
        """
        Получение новостей по списку ID
        
        Args:
            ids: Список ID документов
            
        Returns:
            Список документов
        """
        try:
            from bson import ObjectId
            object_ids = [ObjectId(id_str) for id_str in ids]
            
            cursor = self.test_data_collection.find({"_id": {"$in": object_ids}})
            documents = await cursor.to_list(length=len(object_ids))
            
            logger.info(f"Получено {len(documents)} документов по ID")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении данных по ID: {e}")
            raise
    
    async def update_news_metadata(self, news_id: str, metadata: Dict[str, Any]) -> bool:
        """
        Обновление метаданных новости
        
        Args:
            news_id: ID новости
            metadata: Словарь с метаданными для обновления
            
        Returns:
            True если обновление прошло успешно
        """
        try:
            from bson import ObjectId
            
            # Добавляем время обработки
            metadata['processed_at'] = datetime.utcnow()
            
            # Определяем статус обработки
            processing_status = "completed" if not metadata.get('processing_error') else "error"
            
            result = await self.test_data_collection.update_one(
                {"_id": ObjectId(news_id)},
                {
                    "$set": {
                        "processed_metadata": metadata,
                        "processing_status": processing_status,
                        "last_updated": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                logger.info(f"Метаданные обновлены для новости {news_id} (статус: {processing_status})")
                return True
            else:
                logger.warning(f"Не удалось обновить метаданные для новости {news_id}")
                return False
                
        except OperationFailure as e:
            logger.error(f"Ошибка при обновлении метаданных для {news_id}: {e}")
            return False
    
    async def update_multiple_news_metadata(self, updates: List[Dict[str, Any]]) -> int:
        """
        Массовое обновление метаданных новостей
        
        Args:
            updates: Список словарей с id и metadata
            
        Returns:
            Количество успешно обновленных документов
        """
        try:
            from bson import ObjectId
            from pymongo import UpdateOne
            
            # Подготавливаем операции для bulk_write
            operations = []
            current_time = datetime.utcnow()
            
            for update in updates:
                news_id = update['id']
                metadata = update['metadata']
                
                # Убеждаемся что processed_at это строка, а не datetime объект
                if 'processed_at' in metadata and isinstance(metadata['processed_at'], datetime):
                    metadata['processed_at'] = metadata['processed_at'].isoformat()
                else:
                    metadata['processed_at'] = current_time.isoformat()
                
                # Определяем статус обработки
                processing_status = "completed" if not metadata.get('processing_error') else "error"
                
                operations.append(UpdateOne(
                    {"_id": ObjectId(news_id)},
                    {
                        "$set": {
                            "processed_metadata": metadata,
                            "processing_status": processing_status,
                            "last_updated": current_time
                        }
                    }
                ))
            
            if operations:
                result = await self.test_data_collection.bulk_write(operations)
                logger.info(f"Массово обновлено {result.modified_count} документов")
                return result.modified_count
            else:
                logger.warning("Нет операций для выполнения")
                return 0
                
        except OperationFailure as e:
            logger.error(f"Ошибка при массовом обновлении: {e}")
            return 0
    
    async def get_processing_stats(self) -> Dict[str, int]:
        """
        Получение статистики обработки
        
        Returns:
            Словарь со статистикой
        """
        try:
            total_count = await self.test_data_collection.count_documents({})
            
            # Успешно обработанные (статус completed)
            completed_count = await self.test_data_collection.count_documents({
                "processing_status": "completed"
            })
            
            # С ошибками обработки
            error_count = await self.test_data_collection.count_documents({
                "processing_status": "error"
            })
            
            # В процессе обработки
            processing_count = await self.test_data_collection.count_documents({
                "processing_status": "processing"
            })
            
            # Не обработанные
            unprocessed_count = await self.test_data_collection.count_documents({
                "$and": [
                    {
                        "$or": [
                            {"processing_status": {"$exists": False}},
                            {"processing_status": {"$ne": "completed"}},
                            {"processing_status": None}
                        ]
                    },
                    {"processing_error": {"$exists": False}}
                ]
            })
            
            stats = {
                'total': total_count,
                'completed': completed_count,
                'error': error_count,
                'processing': processing_count,
                'unprocessed': unprocessed_count,
                'progress_percent': round((completed_count / total_count * 100) if total_count > 0 else 0, 2)
            }
            
            logger.info(f"Статистика обработки: {stats}")
            return stats
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            return {'total': 0, 'completed': 0, 'error': 0, 'processing': 0, 'unprocessed': 0, 'progress_percent': 0}
    
    async def reset_processing_status(self) -> int:
        """
        Сброс статуса обработки для всех документов (для повторной обработки)
        
        Returns:
            Количество обновленных документов
        """
        try:
            result = await self.test_data_collection.update_many(
                {},
                {
                    "$unset": {
                        "processed_metadata": "",
                        "processing_status": "",
                        "processing_error": "",
                        "last_updated": ""
                    }
                }
            )
            
            logger.info(f"Сброшен статус обработки для {result.modified_count} документов")
            return result.modified_count
            
        except OperationFailure as e:
            logger.error(f"Ошибка при сбросе статуса обработки: {e}")
            return 0
    
    async def mark_as_processing(self, news_ids: List[str]) -> int:
        """
        Отметка новостей как находящихся в процессе обработки
        
        Args:
            news_ids: Список ID новостей
            
        Returns:
            Количество обновленных документов
        """
        try:
            from bson import ObjectId
            
            object_ids = [ObjectId(id_str) for id_str in news_ids]
            
            result = await self.test_data_collection.update_many(
                {"_id": {"$in": object_ids}},
                {
                    "$set": {
                        "processing_status": "processing",
                        "processing_started_at": datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"Отмечено как обрабатываемые {result.modified_count} документов")
            return result.modified_count
            
        except OperationFailure as e:
            logger.error(f"Ошибка при отметке статуса обработки: {e}")
            return 0
    
    async def validate_processing_results(self, news_id: str, metadata: Dict[str, Any]) -> bool:
        """
        Валидация результатов обработки
        
        Args:
            news_id: ID новости
            metadata: Метаданные для валидации
            
        Returns:
            True если результаты валидны
        """
        try:
            # Проверяем наличие обязательных полей
            required_fields = ['keywords', 'keyphrases', 'entities', 'lemma_keydata']
            
            for field in required_fields:
                if field not in metadata:
                    logger.warning(f"Отсутствует поле {field} в результатах для {news_id}")
                    return False
            
            # Проверяем что лемматизированные данные не пустые (если нет ошибки)
            if not metadata.get('processing_error') and not metadata.get('lemma_keydata'):
                logger.warning(f"Пустые лемматизированные данные для {news_id}")
                return False
            
            # Проверяем что есть хотя бы один тип данных
            has_data = any([
                metadata.get('keywords'),
                metadata.get('keyphrases'),
                metadata.get('entities'),
                metadata.get('lemma_keydata')
            ])
            
            if not has_data and not metadata.get('processing_error'):
                logger.warning(f"Нет данных для обработки в {news_id}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при валидации результатов для {news_id}: {e}")
            return False
    
    async def get_sample_news(self, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Получение примеров новостей для тестирования
        
        Args:
            limit: Количество примеров
            
        Returns:
            Список документов
        """
        try:
            cursor = self.test_data_collection.find({}).limit(limit)
            documents = await cursor.to_list(length=limit)
            
            logger.info(f"Получено {len(documents)} примеров новостей")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении примеров: {e}")
            return []


# Функции для удобного использования
async def get_db_connection(connection_string: str = None) -> TestDatabase:
    """
    Получение подключения к базе данных
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр TestDatabase
    """
    db = TestDatabase(connection_string)
    await db.connect()
    return db


async def process_news_batch(db: TestDatabase, batch_size: int = 20) -> List[Dict[str, Any]]:
    """
    Получение батча новостей для обработки
    
    Args:
        db: Экземпляр TestDatabase
        batch_size: Размер батча
        
    Returns:
        Список документов
    """
    return await db.get_unprocessed_news_batch(batch_size)


async def save_processing_results(db: TestDatabase, results: List[Dict[str, Any]]) -> int:
    """
    Сохранение результатов обработки
    
    Args:
        db: Экземпляр TestDatabase
        results: Список результатов обработки с id и metadata
        
    Returns:
        Количество сохраненных результатов
    """
    return await db.update_multiple_news_metadata(results)
