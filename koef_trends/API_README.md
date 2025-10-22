# TrendScorer API

FastAPI сервер с архитектурой микросервисов для анализа трендов в новостях.

## Архитектура

### Компоненты системы:
- **FastAPI** - веб-сервер с REST API
- **Celery** - система отложенных задач
- **Redis** - брокер сообщений и кэш
- **MongoDB** - база данных
- **Flower** - мониторинг Celery

### Эндпоинты API:

#### 1. Обработка текста (`/api/v1/text-processing`)
- `POST /process` - обработка одного текста
- `POST /process-batch` - батчевая обработка текстов
- `POST /process-news` - обработка коллекции новостей
- `GET /task/{task_id}` - статус задачи
- `DELETE /task/{task_id}` - отмена задачи

#### 2. Подсчет слов (`/api/v1/word-counting`)
- `POST /count` - подсчет слов в коллекции
- `GET /task/{task_id}` - статус задачи подсчета
- `GET /stats/{collection_name}` - статистика подсчета

#### 3. Анализ трендов (`/api/v1/trend-analysis`)
- `POST /analyze` - анализ трендов слов
- `POST /assign-scores` - присвоение коэффициентов трендовости
- `GET /task/{task_id}` - статус задачи анализа
- `GET /trending-words` - получение трендовых слов

#### 4. Обработка новостей (`/api/v1/news`)
- `POST /process-pipeline` - полный пайплайн обработки
- `GET /task/{task_id}` - статус пайплайна
- `POST /status` - статус нескольких задач
- `GET /health` - проверка состояния системы

#### 5. Обработка данных (`/api/v1/processing`)
- `POST /smart-processing` - **умная обработка (рекомендуется)**
- `POST /word-counting` - подсчет слов для новых данных
- `POST /trend-analysis` - анализ трендов для новых данных
- `POST /full-cycle` - полный цикл: подсчет слов + анализ трендов
- `POST /process-specific-news` - обработка конкретных новостей по ID
- `GET /status/word-counting` - статус обработки подсчета слов
- `GET /status/trend-analysis` - статус анализа трендов
- `POST /trending-news` - получение трендовых новостей
- `GET /task/{task_id}` - статус задачи обработки
- `DELETE /task/{task_id}` - отмена задачи

## Установка и запуск

### 1. Локальная установка

```bash
# Установка зависимостей
pip install -r requirements.txt

# Настройка переменных окружения
cp .env.example .env
# Отредактируйте .env файл под ваши настройки

# Запуск Redis (если не установлен)
redis-server

# Запуск MongoDB (если не установлен)
mongod
```

### 2. Запуск компонентов

```bash
# Терминал 1: FastAPI сервер
python scripts/start_api.py

# Терминал 2: Celery Worker
python scripts/start_celery.py

# Терминал 3: Flower (опционально)
python scripts/start_flower.py
```

### 3. Docker Compose

```bash
# Запуск всех сервисов
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

## Использование API

### Примеры запросов:

#### 1. Обработка текста
```bash
curl -X POST "http://localhost:8000/api/v1/text-processing/process" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Пример текста для обработки",
    "extract_entities": true,
    "extract_keywords": true,
    "lemmatize": true
  }'
```

#### 2. Подсчет слов
```bash
curl -X POST "http://localhost:8000/api/v1/word-counting/count" \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "news",
    "batch_size": 100,
    "min_word_length": 3,
    "exclude_stopwords": true
  }'
```

#### 3. Анализ трендов
```bash
curl -X POST "http://localhost:8000/api/v1/trend-analysis/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "days_back": 30,
    "min_trend_score": 0.5,
    "algorithm": "ewma",
    "batch_size": 100
  }'
```

#### 4. Полный пайплайн
```bash
curl -X POST "http://localhost:8000/api/v1/news/process-pipeline" \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "news",
    "batch_size": 100
  }'
```

#### 5. Обработка данных
```bash
# Умная обработка (рекомендуется) - автоматически определяет что нужно делать
curl -X POST "http://localhost:8000/api/v1/processing/smart-processing" \
  -H "Content-Type: application/json" \
  -d '{
    "force_full": false
  }'

# Принудительная полная обработка всех данных
curl -X POST "http://localhost:8000/api/v1/processing/smart-processing" \
  -H "Content-Type: application/json" \
  -d '{
    "force_full": true
  }'

# Подсчет слов для новых данных
curl -X POST "http://localhost:8000/api/v1/processing/word-counting" \
  -H "Content-Type: application/json" \
  -d '{
    "batch_size": 50
  }'

# Анализ трендов для новых данных
curl -X POST "http://localhost:8000/api/v1/processing/trend-analysis" \
  -H "Content-Type: application/json" \
  -d '{
    "batch_size": 100
  }'

# Полный цикл обработки (подсчет слов + анализ трендов)
curl -X POST "http://localhost:8000/api/v1/processing/full-cycle" \
  -H "Content-Type: application/json" \
  -d '{
    "word_batch_size": 50,
    "trend_batch_size": 100
  }'

# Обработка конкретных новостей
curl -X POST "http://localhost:8000/api/v1/processing/process-specific-news" \
  -H "Content-Type: application/json" \
  -d '{
    "news_ids": ["64f1a2b3c4d5e6f7a8b9c0d1", "64f1a2b3c4d5e6f7a8b9c0d2"]
  }'

# Получение трендовых новостей
curl -X POST "http://localhost:8000/api/v1/processing/trending-news" \
  -H "Content-Type: application/json" \
  -d '{
    "limit": 50,
    "min_trend_score": 0.5
  }'
```

### Проверка статуса задач:
```bash
curl "http://localhost:8000/api/v1/text-processing/task/{task_id}"
```

## Мониторинг

- **API документация**: http://localhost:8000/docs
- **Flower (Celery)**: http://localhost:5555
- **Health check**: http://localhost:8000/health

## Конфигурация

Основные настройки в файле `.env`:

```env
# База данных
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=blackbox

# Redis
REDIS_URL=redis://localhost:6379/0

# API
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1

# Celery
CELERY_WORKERS=4
```

## Архитектурные особенности

1. **Асинхронная обработка**: Все тяжелые операции выполняются через Celery
2. **Масштабируемость**: Можно запускать несколько воркеров Celery
3. **Мониторинг**: Flower для отслеживания задач
4. **Отказоустойчивость**: Redis как надежный брокер сообщений
5. **API-first**: Полноценный REST API с документацией

## Разработка

### Структура проекта:
```
api/
├── main.py              # Главное приложение FastAPI
├── core/                # Основные компоненты
│   ├── celery_app.py    # Конфигурация Celery
│   └── database.py      # Подключение к БД
├── models/              # Pydantic модели
├── routers/             # API роутеры
├── tasks/               # Celery задачи
└── scripts/             # Скрипты запуска
```

### Добавление новых задач:
1. Создайте задачу в `api/tasks/`
2. Добавьте эндпоинт в соответствующий роутер
3. Обновите модели данных при необходимости
