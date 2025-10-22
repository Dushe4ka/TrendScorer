#!/usr/bin/env python3
"""
Скрипт для запуска Celery Worker из корневой директории
"""

import sys
import os
from pathlib import Path

# Добавляем корневую директорию проекта в PYTHONPATH
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Устанавливаем рабочую директорию
os.chdir(project_root)

if __name__ == "__main__":
    from dotenv import load_dotenv
    
    # Загрузка переменных окружения
    load_dotenv()
    
    workers = int(os.getenv("CELERY_WORKERS", 1))
    
    print(f"🚀 Запуск Celery Worker с {workers} воркерами")
    print(f"📁 Рабочая директория: {project_root}")
    
    os.system(f"celery -A api.core.celery_app worker --loglevel=info --concurrency={workers}")
