#!/usr/bin/env python3
"""
Скрипт для запуска Celery Worker
"""

import os
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

if __name__ == "__main__":
    workers = int(os.getenv("CELERY_WORKERS", 4))
    
    print(f"🚀 Запуск Celery Worker с {workers} воркерами")
    
    os.system(f"celery -A api.core.celery_app worker --loglevel=info --concurrency={workers}")
