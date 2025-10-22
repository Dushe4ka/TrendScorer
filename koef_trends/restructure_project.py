#!/usr/bin/env python3
"""
Скрипт для реструктуризации проекта TrendScorer
Автоматически создает новую структуру директорий и перемещает файлы
"""

import os
import shutil
from pathlib import Path

def create_directory_structure():
    """Создание новой структуры директорий"""
    
    # Основные директории
    directories = [
        "core/text_processing",
        "core/word_counting", 
        "core/trend_analysis",
        "core/performance",
        "algorithms",
        "scripts/text_processing",
        "scripts/word_counting",
        "scripts/trend_analysis",
        "scripts/monitoring",
        "database",
        "examples",
        "tests/unit",
        "tests/integration", 
        "tests/performance",
        "docs/api",
        "docs/guides",
        "docs/architecture",
        "config",
        "utils"
    ]
    
    print("📁 Создание структуры директорий...")
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        # Создаем __init__.py файлы
        init_file = os.path.join(directory, "__init__.py")
        if not os.path.exists(init_file):
            with open(init_file, 'w') as f:
                f.write(f'# {directory}\n')
        print(f"  ✓ Создана директория: {directory}")
    
    print("✅ Структура директорий создана!")

def move_files():
    """Перемещение файлов в новую структуру"""
    
    print("\n📦 Перемещение файлов...")
    
    # Словарь перемещений: старый_путь -> новый_путь
    file_moves = {
        # Text Processing
        "text_processing/optimized_text_processor.py": "core/text_processing/optimized_text_processor.py",
        "text_processing/text_processor.py": "core/text_processing/text_processor.py",
        "text_processing/functions/": "core/text_processing/functions/",
        "text_processing/process_news_batch.py": "scripts/text_processing/process_news_batch.py",
        
        # Word Counting
        "database/word_counter.py": "core/word_counting/word_counter.py",
        "database/high_performance_word_counter.py": "core/word_counting/high_performance_word_counter.py",
        "database/incremental_processor.py": "core/word_counting/incremental_processor.py",
        "database/run_word_counting.py": "scripts/word_counting/run_word_counting.py",
        "database/run_high_performance.py": "scripts/word_counting/run_high_performance.py",
        
        # Trend Analysis
        "database/trend_coefficient_processor.py": "core/trend_analysis/trend_coefficient_processor.py",
        "database/trend_data_provider.py": "core/trend_analysis/trend_data_provider.py",
        "database/algorithm_data_adapter.py": "core/trend_analysis/algorithm_data_adapter.py",
        "database/run_trend_analysis.py": "scripts/trend_analysis/run_trend_analysis.py",
        "database/assign_trend_scores.py": "scripts/trend_analysis/assign_trend_scores.py",
        
        # Performance
        "database/performance_optimizer.py": "core/performance/performance_optimizer.py",
        
        # Algorithms
        "algorithm_trends/": "algorithms/",
        
        # Database
        "database/test_db.py": "database/test_db.py",
        
        # Examples
        "examples/": "examples/",
        
        # Tests
        "tests/": "tests/",
        
        # Documentation
        "DOCS/": "docs/",
        "FINAL_DOCUMENTATION.md": "docs/FINAL_DOCUMENTATION.md",
        "PROJECT_STRUCTURE.md": "docs/PROJECT_STRUCTURE.md"
    }
    
    moved_count = 0
    
    for old_path, new_path in file_moves.items():
        if os.path.exists(old_path):
            try:
                # Создаем директорию назначения если не существует
                os.makedirs(os.path.dirname(new_path), exist_ok=True)
                
                if os.path.isdir(old_path):
                    # Перемещаем директорию
                    if os.path.exists(new_path):
                        shutil.rmtree(new_path)
                    shutil.move(old_path, new_path)
                else:
                    # Перемещаем файл
                    shutil.move(old_path, new_path)
                
                print(f"  ✓ Перемещен: {old_path} -> {new_path}")
                moved_count += 1
                
            except Exception as e:
                print(f"  ✗ Ошибка при перемещении {old_path}: {e}")
        else:
            print(f"  ⚠ Файл не найден: {old_path}")
    
    print(f"\n✅ Перемещено {moved_count} файлов/директорий!")

def create_config_files():
    """Создание конфигурационных файлов"""
    
    print("\n⚙️ Создание конфигурационных файлов...")
    
    # settings.py
    settings_content = '''"""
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
'''
    
    with open('config/settings.py', 'w', encoding='utf-8') as f:
        f.write(settings_content)
    print("  ✓ Создан config/settings.py")
    
    # logging_config.py
    logging_content = '''"""
Конфигурация логирования для TrendScorer
"""

import logging
import os
from datetime import datetime

def setup_logging(log_level='INFO', log_file=None):
    """
    Настройка логирования для системы
    
    Args:
        log_level: Уровень логирования
        log_file: Путь к файлу логов (опционально)
    """
    
    # Создаем директорию для логов
    log_dir = 'logs'
    os.makedirs(log_dir, exist_ok=True)
    
    # Настройка формата
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Настройка root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Очищаем существующие handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (если указан файл)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    return root_logger

def get_logger(name):
    """Получение логгера для модуля"""
    return logging.getLogger(name)
'''
    
    with open('config/logging_config.py', 'w', encoding='utf-8') as f:
        f.write(logging_content)
    print("  ✓ Создан config/logging_config.py")
    
    # database_config.py
    db_config_content = '''"""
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
'''
    
    with open('config/database_config.py', 'w', encoding='utf-8') as f:
        f.write(db_config_content)
    print("  ✓ Создан config/database_config.py")

def create_utils():
    """Создание утилит"""
    
    print("\n🔧 Создание утилит...")
    
    # helpers.py
    helpers_content = '''"""
Вспомогательные функции для TrendScorer
"""

import asyncio
from datetime import datetime, date
from typing import List, Dict, Any, Optional

def format_date(date_obj) -> str:
    """Форматирование даты в ISO строку"""
    if isinstance(date_obj, datetime):
        return date_obj.isoformat()
    elif isinstance(date_obj, date):
        return date_obj.isoformat()
    return str(date_obj)

def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Безопасное получение значения из словаря"""
    return data.get(key, default)

def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """Разделение списка на чанки"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

async def run_with_retry(func, max_retries: int = 3, delay: float = 1.0):
    """Выполнение функции с повторными попытками"""
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            await asyncio.sleep(delay * (2 ** attempt))
'''
    
    with open('utils/helpers.py', 'w', encoding='utf-8') as f:
        f.write(helpers_content)
    print("  ✓ Создан utils/helpers.py")
    
    # validators.py
    validators_content = '''"""
Валидаторы для TrendScorer
"""

from typing import List, Dict, Any, Optional

def validate_news_document(doc: Dict[str, Any]) -> bool:
    """Валидация документа новости"""
    required_fields = ['_id', 'url', 'title', 'content', 'date']
    return all(field in doc for field in required_fields)

def validate_processed_metadata(metadata: Dict[str, Any]) -> bool:
    """Валидация обработанных метаданных"""
    required_fields = ['keywords', 'entities', 'lemma_keydata', 'lang']
    return all(field in metadata for field in required_fields)

def validate_trend_analysis(analysis: Dict[str, Any]) -> bool:
    """Валидация анализа трендов"""
    required_fields = ['trend_score', 'trend_level', 'analysis_date']
    return all(field in analysis for field in required_fields)

def validate_word_counts(counts: Dict[str, int]) -> bool:
    """Валидация счетчиков слов"""
    return all(isinstance(count, int) and count >= 0 for count in counts.values())
'''
    
    with open('utils/validators.py', 'w', encoding='utf-8') as f:
        f.write(validators_content)
    print("  ✓ Создан utils/validators.py")

def create_main_scripts():
    """Создание основных скриптов"""
    
    print("\n🚀 Создание основных скриптов...")
    
    # main.py
    main_content = '''#!/usr/bin/env python3
"""
Главный скрипт для запуска системы TrendScorer
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.append(str(Path(__file__).parent))

from config.logging_config import setup_logging
from scripts.text_processing.process_news_batch import main as process_news
from scripts.word_counting.run_word_counting import main as count_words
from scripts.trend_analysis.run_trend_analysis import main as analyze_trends
from scripts.trend_analysis.assign_trend_scores import main as assign_scores

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='TrendScorer - Система анализа трендов новостей')
    
    parser.add_argument('command', choices=[
        'process', 'count', 'analyze', 'assign', 'full'
    ], help='Команда для выполнения')
    
    parser.add_argument('--batch-size', type=int, default=100,
                       help='Размер батча для обработки')
    
    parser.add_argument('--mode', type=str, default='all',
                       help='Режим обработки')
    
    args = parser.parse_args()
    
    # Настройка логирования
    setup_logging()
    
    try:
        if args.command == 'process':
            process_news()
        elif args.command == 'count':
            count_words()
        elif args.command == 'analyze':
            analyze_trends()
        elif args.command == 'assign':
            assign_scores()
        elif args.command == 'full':
            print("🚀 Запуск полного цикла обработки...")
            process_news()
            count_words()
            analyze_trends()
            assign_scores()
            print("✅ Полный цикл обработки завершен!")
            
    except KeyboardInterrupt:
        print("\\n⚠ Остановка по запросу пользователя")
    except Exception as e:
        print(f"\\n✗ Ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
'''
    
    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(main_content)
    print("  ✓ Создан main.py")
    
    # requirements.txt
    requirements_content = '''# Основные зависимости
motor==3.3.2
pymongo==4.6.0
python-dotenv==1.0.0
asyncio
logging

# NLP и обработка текста
spacy==3.7.2
pymorphy3==1.2.0
keybert==0.8.2
beautifulsoup4==4.12.2
langdetect==1.0.9

# Алгоритмы анализа трендов
numpy==1.24.3
scipy==1.11.1
pandas==2.0.3

# Производительность
psutil==5.9.5
concurrent-futures==3.1.1

# Тестирование
pytest==7.4.0
pytest-asyncio==0.21.1

# Документация
mkdocs==1.5.2
mkdocs-material==9.2.8
'''
    
    with open('requirements.txt', 'w', encoding='utf-8') as f:
        f.write(requirements_content)
    print("  ✓ Обновлен requirements.txt")

def create_readme():
    """Создание README для новой структуры"""
    
    print("\n📖 Создание README...")
    
    readme_content = '''# 🎯 TrendScorer - Система анализа трендов новостей

## 📁 Структура проекта

```
koef_trends/
├── 📁 core/                          # Основные компоненты системы
│   ├── 📁 text_processing/           # Обработка текста
│   ├── 📁 word_counting/             # Подсчет слов
│   ├── 📁 trend_analysis/            # Анализ трендов
│   └── 📁 performance/               # Оптимизация производительности
│
├── 📁 algorithms/                    # Алгоритмы анализа трендов
├── 📁 scripts/                       # Скрипты запуска
├── 📁 database/                      # Работа с базой данных
├── 📁 examples/                      # Примеры использования
├── 📁 tests/                         # Тесты
├── 📁 docs/                          # Документация
├── 📁 config/                        # Конфигурация
└── 📁 utils/                         # Утилиты
```

## 🚀 Быстрый старт

### Установка зависимостей
```bash
pip install -r requirements.txt
```

### Полный цикл обработки
```bash
python main.py full --batch-size 100
```

### Отдельные этапы
```bash
# 1. Обработка текста
python main.py process --batch-size 100

# 2. Подсчет слов
python main.py count --batch-size 100

# 3. Анализ трендов
python main.py analyze --batch-size 100

# 4. Присвоение коэффициентов
python main.py assign --batch-size 100
```

## 📊 Компоненты системы

### Text Processing
- **OptimizedTextProcessor**: Обработка и анализ текстов новостей
- **Функции**: Лемматизация, извлечение ключевых слов, определение языка

### Word Counting
- **WordCounter**: Подсчет частоты слов по датам
- **HighPerformanceWordCounter**: Высокопроизводительный подсчет
- **IncrementalProcessor**: Инкрементальная обработка

### Trend Analysis
- **TrendCoefficientProcessor**: Расчет коэффициентов трендовости
- **TrendDataProvider**: Предоставление данных для алгоритмов
- **AlgorithmDataAdapter**: Адаптер для алгоритмов

### Performance
- **PerformanceOptimizer**: Оптимизация системы
- **HighPerformanceProcessor**: Высокопроизводительная обработка

## 🔧 Конфигурация

Настройки находятся в `config/settings.py`:
- Настройки базы данных
- Параметры обработки
- Настройки производительности
- Параметры анализа трендов

## 📈 Результаты

Система обеспечивает полный цикл обработки новостей:
1. **Обработка текста** → извлечение ключевых слов
2. **Подсчет слов** → статистика частоты по датам
3. **Анализ трендов** → расчет коэффициентов трендовости
4. **Присвоение коэффициентов** → обновление новостей

## 🎯 Готово к использованию!

Система готова обрабатывать новости от сырых данных до готовых коэффициентов трендовости! 🚀
'''
    
    with open('README.md', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print("  ✓ Создан README.md")

def main():
    """Главная функция реструктуризации"""
    
    print("🎯 Начинаем реструктуризацию проекта TrendScorer...")
    
    try:
        # 1. Создание структуры директорий
        create_directory_structure()
        
        # 2. Перемещение файлов
        move_files()
        
        # 3. Создание конфигурационных файлов
        create_config_files()
        
        # 4. Создание утилит
        create_utils()
        
        # 5. Создание основных скриптов
        create_main_scripts()
        
        # 6. Создание README
        create_readme()
        
        print("\n🎉 Реструктуризация проекта завершена!")
        print("\n📋 Что было сделано:")
        print("  ✓ Создана новая структура директорий")
        print("  ✓ Перемещены файлы в соответствующие директории")
        print("  ✓ Созданы конфигурационные файлы")
        print("  ✓ Созданы утилиты")
        print("  ✓ Создан главный скрипт main.py")
        print("  ✓ Обновлен README.md")
        
        print("\n🚀 Теперь вы можете использовать:")
        print("  python main.py full --batch-size 100")
        
    except Exception as e:
        print(f"\n✗ Ошибка при реструктуризации: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()
