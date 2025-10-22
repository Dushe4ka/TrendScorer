"""
Конфигурация базы данных для TrendScorer
"""

from motor.motor_asyncio import AsyncIOMotorClient
from config.settings import MONGODB_URL, DATABASE_NAME

class DatabaseConfig:
    """Конфигурация подключения к базе данных"""
    
    def __init__(self, connection_string=None):
        self.connection_string = connection_string or MONGODB_URL
        self.database_name = DATABASE_NAME
        self.client = None
        self.db = None
    
    async def connect(self):
        """Подключение к базе данных"""
        self.client = AsyncIOMotorClient(self.connection_string)
        self.db = self.client[self.database_name]
        return self.db
    
    async def disconnect(self):
        """Отключение от базы данных"""
        if self.client:
            self.client.close()
    
    def get_collection(self, collection_name):
        """Получение коллекции"""
        if self.db:
            return self.db[collection_name]
        return None
