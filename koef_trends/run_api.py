#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI сервера из корневой директории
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
    import uvicorn
    from dotenv import load_dotenv
    
    # Загрузка переменных окружения
    load_dotenv()
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    workers = int(os.getenv("API_WORKERS", 1))
    
    print(f"🚀 Запуск FastAPI сервера на {host}:{port}")
    print(f"📊 Количество воркеров: {workers}")
    print(f"📁 Рабочая директория: {project_root}")
    
    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        workers=workers,
        reload=True,
        log_level="info"
    )
