# 📁 Структура проекта TrendScorer

## 🎯 Предлагаемая структура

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
│       ├── performance_optimizer.py
│       └── high_performance_processor.py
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

## 🔄 Миграция существующих файлов

### 1. **Text Processing** → `core/text_processing/`
- `text_processing/optimized_text_processor.py` → `core/text_processing/`
- `text_processing/functions/` → `core/text_processing/functions/`
- `text_processing/process_news_batch.py` → `scripts/text_processing/`

### 2. **Word Counting** → `core/word_counting/`
- `database/word_counter.py` → `core/word_counting/`
- `database/high_performance_word_counter.py` → `core/word_counting/`
- `database/incremental_processor.py` → `core/word_counting/`
- `database/run_word_counting.py` → `scripts/word_counting/`
- `database/run_high_performance.py` → `scripts/word_counting/`

### 3. **Trend Analysis** → `core/trend_analysis/`
- `database/trend_coefficient_processor.py` → `core/trend_analysis/`
- `database/trend_data_provider.py` → `core/trend_analysis/`
- `database/algorithm_data_adapter.py` → `core/trend_analysis/`
- `database/run_trend_analysis.py` → `scripts/trend_analysis/`
- `database/assign_trend_scores.py` → `scripts/trend_analysis/`

### 4. **Performance** → `core/performance/`
- `database/performance_optimizer.py` → `core/performance/`

### 5. **Algorithms** → `algorithms/`
- `algorithm_trends/` → `algorithms/`

### 6. **Database** → `database/`
- `database/test_db.py` → `database/`
- `database/connection.py` → `database/`

### 7. **Documentation** → `docs/`
- `DOCS/` → `docs/`
- `FINAL_DOCUMENTATION.md` → `docs/`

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
