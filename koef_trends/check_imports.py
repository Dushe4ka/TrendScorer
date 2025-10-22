#!/usr/bin/env python3
"""
Скрипт для проверки импортов
"""

import sys
from pathlib import Path

# Добавляем корневую директорию проекта в PYTHONPATH
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print(f"📁 Рабочая директория: {project_root}")
print(f"🐍 Python path: {sys.path[0]}")

try:
    print("\n🔍 Проверка импортов...")
    
    # Проверка основных модулей
    print("✅ Импорт FastAPI...")
    import fastapi
    
    print("✅ Импорт Celery...")
    import celery
    
    print("✅ Импорт Redis...")
    import redis
    
    print("✅ Импорт Motor...")
    import motor
    
    # Проверка наших модулей
    print("✅ Импорт API модулей...")
    from api.main import app
    from api.core.celery_app import celery_app
    from api.core.database import init_db
    
    print("✅ Импорт роутеров...")
    from api.routers import text_processing, word_counting, trend_analysis, news_processing
    
    print("✅ Импорт моделей...")
    from api.models.base import TaskResponse
    from api.models.text_processing import TextProcessingRequest
    
    print("✅ Импорт задач...")
    from api.tasks.text_processing_tasks import process_single_text
    
    print("\n🎉 Все импорты успешны!")
    print("✅ Система готова к запуску")
    
except ImportError as e:
    print(f"\n❌ Ошибка импорта: {e}")
    print("💡 Убедитесь, что все зависимости установлены:")
    print("   pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"\n❌ Неожиданная ошибка: {e}")
    sys.exit(1)
