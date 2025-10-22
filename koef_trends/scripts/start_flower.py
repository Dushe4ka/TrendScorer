#!/usr/bin/env python3
"""
Скрипт для запуска Flower (мониторинг Celery)
"""

import os
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

if __name__ == "__main__":
    port = os.getenv("FLOWER_PORT", "5555")
    
    print(f"🚀 Запуск Flower на порту {port}")
    
    os.system(f"celery -A api.core.celery_app flower --port={port}")
