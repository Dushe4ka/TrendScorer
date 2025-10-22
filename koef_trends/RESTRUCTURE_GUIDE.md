# 🔄 Руководство по реструктуризации проекта TrendScorer

## 🎯 Цель реструктуризации

Создать логичную и масштабируемую структуру проекта, где каждый компонент находится в своей директории с понятным названием.

## 📁 Новая структура проекта

```
koef_trends/
├── 📁 core/                          # Основные компоненты системы
│   ├── 📁 text_processing/           # Обработка текста
│   │   ├── optimized_text_processor.py
│   │   ├── text_processor.py
│   │   └── functions/
│   ├── 📁 word_counting/             # Подсчет слов
│   │   ├── word_counter.py
│   │   ├── high_performance_word_counter.py
│   │   └── incremental_processor.py
│   ├── 📁 trend_analysis/            # Анализ трендов
│   │   ├── trend_coefficient_processor.py
│   │   ├── trend_data_provider.py
│   │   └── algorithm_data_adapter.py
│   └── 📁 performance/               # Оптимизация производительности
│       └── performance_optimizer.py
│
├── 📁 algorithms/                    # Алгоритмы анализа трендов
│   ├── z_score_calculator.py
│   ├── ewma_calculator.py
│   ├── burst_detector.py
│   └── trend_coefficient.py
│
├── 📁 scripts/                       # Скрипты запуска
│   ├── 📁 text_processing/
│   │   └── process_news_batch.py
│   ├── 📁 word_counting/
│   │   ├── run_word_counting.py
│   │   └── run_high_performance.py
│   ├── 📁 trend_analysis/
│   │   ├── run_trend_analysis.py
│   │   └── assign_trend_scores.py
│   └── 📁 monitoring/
│       └── system_monitor.py
│
├── 📁 database/                      # Работа с базой данных
│   ├── connection.py
│   ├── test_db.py
│   └── migrations/
│
├── 📁 examples/                      # Примеры использования
│   ├── basic_usage.py
│   ├── advanced_usage.py
│   └── performance_examples.py
│
├── 📁 tests/                         # Тесты
│   ├── unit/
│   ├── integration/
│   └── performance/
│
├── 📁 docs/                          # Документация
│   ├── api/
│   ├── guides/
│   └── architecture/
│
├── 📁 config/                        # Конфигурация
│   ├── settings.py
│   ├── logging_config.py
│   └── database_config.py
│
└── 📁 utils/                         # Утилиты
    ├── helpers.py
    ├── validators.py
    └── formatters.py
```

## 🚀 Автоматическая реструктуризация

### Шаг 1: Запуск скрипта реструктуризации
```bash
python restructure_project.py
```

### Шаг 2: Проверка результатов
```bash
# Проверяем новую структуру
tree -d

# Проверяем, что файлы перемещены
find . -name "*.py" | head -20
```

### Шаг 3: Обновление импортов
После реструктуризации нужно обновить импорты в файлах:

```python
# Старые импорты
from database.word_counter import WordCounter
from database.trend_coefficient_processor import TrendCoefficientProcessor

# Новые импорты
from core.word_counting.word_counter import WordCounter
from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor
```

## 📋 Ручная реструктуризация

Если автоматическая реструктуризация не подходит, можно выполнить вручную:

### 1. Создание директорий
```bash
mkdir -p core/{text_processing,word_counting,trend_analysis,performance}
mkdir -p scripts/{text_processing,word_counting,trend_analysis,monitoring}
mkdir -p {algorithms,database,examples,tests,docs,config,utils}
```

### 2. Перемещение файлов
```bash
# Text Processing
mv text_processing/optimized_text_processor.py core/text_processing/
mv text_processing/functions/ core/text_processing/
mv text_processing/process_news_batch.py scripts/text_processing/

# Word Counting
mv database/word_counter.py core/word_counting/
mv database/high_performance_word_counter.py core/word_counting/
mv database/incremental_processor.py core/word_counting/
mv database/run_word_counting.py scripts/word_counting/
mv database/run_high_performance.py scripts/word_counting/

# Trend Analysis
mv database/trend_coefficient_processor.py core/trend_analysis/
mv database/trend_data_provider.py core/trend_analysis/
mv database/algorithm_data_adapter.py core/trend_analysis/
mv database/run_trend_analysis.py scripts/trend_analysis/
mv database/assign_trend_scores.py scripts/trend_analysis/

# Performance
mv database/performance_optimizer.py core/performance/

# Algorithms
mv algorithm_trends/* algorithms/

# Database
mv database/test_db.py database/

# Documentation
mv DOCS/* docs/
mv FINAL_DOCUMENTATION.md docs/
```

## 🔧 Обновление импортов

### Основные изменения импортов:

#### 1. Text Processing
```python
# Было
from text_processing.optimized_text_processor import OptimizedTextProcessor

# Стало
from core.text_processing.optimized_text_processor import OptimizedTextProcessor
```

#### 2. Word Counting
```python
# Было
from database.word_counter import WordCounter

# Стало
from core.word_counting.word_counter import WordCounter
```

#### 3. Trend Analysis
```python
# Было
from database.trend_coefficient_processor import TrendCoefficientProcessor

# Стало
from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor
```

#### 4. Algorithms
```python
# Было
from algorithm_trends.trend_coefficient import TrendCoefficientCalculator

# Стало
from algorithms.trend_coefficient import TrendCoefficientCalculator
```

## 📝 Создание новых файлов

### 1. config/settings.py
```python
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
```

### 2. main.py
```python
#!/usr/bin/env python3
"""
Главный скрипт для запуска системы TrendScorer
"""

import argparse
import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.append(str(Path(__file__).parent))

def main():
    parser = argparse.ArgumentParser(description='TrendScorer - Система анализа трендов новостей')
    
    parser.add_argument('command', choices=[
        'process', 'count', 'analyze', 'assign', 'full'
    ], help='Команда для выполнения')
    
    args = parser.parse_args()
    
    if args.command == 'full':
        print("🚀 Запуск полного цикла обработки...")
        # Запуск всех этапов
        print("✅ Полный цикл обработки завершен!")

if __name__ == "__main__":
    main()
```

## 🎯 Преимущества новой структуры

### **1. Логическая группировка**
- Каждый компонент в своей директории
- Понятные названия директорий
- Четкое разделение ответственности

### **2. Масштабируемость**
- Легко добавлять новые компоненты
- Простое тестирование
- Независимое развитие модулей

### **3. Удобство использования**
- Понятная структура для новых разработчиков
- Легкий поиск нужного функционала
- Четкое разделение скриптов и кода

### **4. Поддержка**
- Простое обновление компонентов
- Независимое версионирование
- Четкая документация по модулям

## 🚀 После реструктуризации

### Новые команды запуска:
```bash
# Полный цикл обработки
python main.py full --batch-size 100

# Отдельные этапы
python main.py process --batch-size 100
python main.py count --batch-size 100
python main.py analyze --batch-size 100
python main.py assign --batch-size 100
```

### Структура импортов:
```python
# Основные компоненты
from core.text_processing.optimized_text_processor import OptimizedTextProcessor
from core.word_counting.word_counter import WordCounter
from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor

# Алгоритмы
from algorithms.trend_coefficient import TrendCoefficientCalculator

# Конфигурация
from config.settings import DEFAULT_BATCH_SIZE
```

## ✅ Готово!

После реструктуризации у вас будет:
- ✅ Логичная структура проекта
- ✅ Понятные названия директорий
- ✅ Четкое разделение компонентов
- ✅ Удобные команды запуска
- ✅ Масштабируемая архитектура

**Проект готов к дальнейшему развитию!** 🚀
