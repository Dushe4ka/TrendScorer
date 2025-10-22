import asyncio
import logging
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, OperationFailure
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mongo_transfer.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MongoTransfer:
    def __init__(self, connection_string: str = None):
        """
        Инициализация класса для переноса данных между MongoDB коллекциями
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.client = None
        self.db = None
        
    async def connect(self):
        """Подключение к MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            # Проверяем подключение
            await self.client.admin.command('ping')
            self.db = self.client.blackbox
            logger.info("Успешное подключение к MongoDB")
        except ConnectionFailure as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Отключение от MongoDB")
    
    async def get_latest_news(self, limit: int = 100):
        """
        Получение последних новостей из коллекции parsed_data
        
        Args:
            limit: Количество новостей для получения
            
        Returns:
            Список документов
        """
        try:
            collection = self.db.parsed_data
            
            # Получаем последние документы, сортируя по _id (который содержит timestamp)
            cursor = collection.find().sort('_id', -1).limit(limit)
            documents = await cursor.to_list(length=limit)
            
            logger.info(f"Получено {len(documents)} документов из коллекции parsed_data")
            return documents
            
        except OperationFailure as e:
            logger.error(f"Ошибка при получении данных: {e}")
            raise
    
    async def transfer_to_test_data(self, documents: list):
        """
        Перенос документов в коллекцию test_data
        
        Args:
            documents: Список документов для переноса
        """
        if not documents:
            logger.warning("Нет документов для переноса")
            return
        
        try:
            collection = self.db.test_data
            
            # Добавляем метаданные о переносе
            for doc in documents:
                doc['transferred_at'] = datetime.utcnow()
                doc['source_collection'] = 'parsed_data'
            
            # Вставляем документы
            result = await collection.insert_many(documents)
            
            logger.info(f"Успешно перенесено {len(result.inserted_ids)} документов в test_data")
            
        except OperationFailure as e:
            logger.error(f"Ошибка при переносе данных: {e}")
            raise
    
    async def clear_test_data(self):
        """Очистка коллекции test_data перед переносом"""
        try:
            collection = self.db.test_data
            result = await collection.delete_many({})
            logger.info(f"Очищено {result.deleted_count} документов из test_data")
        except OperationFailure as e:
            logger.error(f"Ошибка при очистке test_data: {e}")
            raise
    
    async def get_collection_stats(self):
        """Получение статистики по коллекциям"""
        try:
            parsed_count = await self.db.parsed_data.count_documents({})
            test_count = await self.db.test_data.count_documents({})
            
            logger.info(f"Количество документов в parsed_data: {parsed_count}")
            logger.info(f"Количество документов в test_data: {test_count}")
            
            return {
                'parsed_data': parsed_count,
                'test_data': test_count
            }
        except OperationFailure as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            raise


async def main():
    """Основная функция для выполнения переноса данных"""
    transfer = MongoTransfer()
    
    try:
        # Подключаемся к базе данных
        await transfer.connect()
        
        # Получаем статистику до переноса
        logger.info("Статистика до переноса:")
        await transfer.get_collection_stats()
        
        # Очищаем целевую коллекцию
        logger.info("Очистка коллекции test_data...")
        await transfer.clear_test_data()
        
        # Получаем последние 100 новостей
        logger.info("Получение последних 100 новостей...")
        documents = await transfer.get_latest_news(1000)
        
        if documents:
            # Переносим данные
            logger.info("Перенос данных в test_data...")
            await transfer.transfer_to_test_data(documents)
            
            # Получаем статистику после переноса
            logger.info("Статистика после переноса:")
            await transfer.get_collection_stats()
            
            logger.info("Перенос данных завершен успешно!")
        else:
            logger.warning("Не найдено документов для переноса")
    
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        raise
    
    finally:
        # Отключаемся от базы данных
        await transfer.disconnect()


if __name__ == "__main__":
    # Запускаем асинхронную функцию
    asyncio.run(main())