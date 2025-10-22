"""
Настройки системы TrendScorer
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Настройки базы данных
MONGODB_URL = os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
DATABASE_NAME = 'blackbox'

# Настройки обработки
DEFAULT_BATCH_SIZE = 100
DEFAULT_MAX_WORKERS = 8
DEFAULT_SLEEP_INTERVAL = 300

# Настройки производительности
HIGH_PERFORMANCE_BATCH_SIZE = 2000
HIGH_PERFORMANCE_MAX_WORKERS = 16
BULK_OPERATIONS_LIMIT = 10000
MEMORY_CACHE_SIZE = 100000

# Настройки анализа трендов
DEFAULT_DAYS_BACK = 30
MIN_TREND_SCORE = 0.5
TREND_THRESHOLD = 0.6

# Настройки логирования
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
