"""
Настройка подключения к базе данных
"""

from motor.motor_asyncio import AsyncIOMotorClient
from config.settings import MONGODB_URL, DATABASE_NAME
import logging

logger = logging.getLogger(__name__)

# Глобальная переменная для клиента MongoDB
client = None
database = None

async def init_db():
    """Инициализация подключения к базе данных"""
    global client, database
    
    try:
        client = AsyncIOMotorClient(MONGODB_URL)
        database = client[DATABASE_NAME]
        
        # Проверка подключения
        await client.admin.command('ping')
        logger.info(f"✅ Подключение к MongoDB установлено: {MONGODB_URL}")
        
    except Exception as e:
        logger.error(f"❌ Ошибка подключения к MongoDB: {e}")
        raise

def get_database():
    """Получение экземпляра базы данных"""
    if database is None:
        import asyncio
        asyncio.run(init_db())
    return database

async def close_db():
    """Закрытие подключения к базе данных"""
    global client
    if client:
        client.close()
        logger.info("🔌 Подключение к MongoDB закрыто")
