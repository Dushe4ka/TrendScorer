"""
Конфигурация Celery для TrendScorer
"""

from celery import Celery
import os
from dotenv import load_dotenv

load_dotenv()

# Настройки Redis
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

# Создание Celery приложения
celery_app = Celery(
    'trendscorer',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        'api.tasks.text_processing_tasks',
        'api.tasks.word_counting_tasks', 
        'api.tasks.trend_analysis_tasks',
        'api.tasks.news_processing_tasks',
        'api.tasks.incremental_processing_tasks',
        'api.tasks.smart_processing_tasks'
    ]
)

# Конфигурация Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 минут
    task_soft_time_limit=25 * 60,  # 25 минут
    worker_prefetch_multiplier=1,
    result_expires=3600,  # 1 час
)

# Настройки для отложенных задач
celery_app.conf.task_routes = {
    'api.tasks.text_processing_tasks.*': {'queue': 'text_processing'},
    'api.tasks.word_counting_tasks.*': {'queue': 'word_counting'},
    'api.tasks.trend_analysis_tasks.*': {'queue': 'trend_analysis'},
    'api.tasks.news_processing_tasks.*': {'queue': 'news_processing'},
    'api.tasks.incremental_processing_tasks.*': {'queue': 'incremental_processing'},
    'api.tasks.smart_processing_tasks.*': {'queue': 'smart_processing'},
}
