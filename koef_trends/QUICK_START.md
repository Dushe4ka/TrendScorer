# Быстрый запуск TrendScorer API

## 🚀 Запуск за 3 шага

### 1. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 2. Настройка окружения
```bash
cp .env.example .env
# Отредактируйте .env при необходимости
```

### 3. Запуск системы
```bash
# Автоматический запуск всех компонентов
python start_system.py

# Или запуск через Docker
docker-compose up -d
```

## 📋 Что запускается

- **FastAPI сервер** - http://localhost:8000
- **Celery Worker** - обработка задач
- **Flower** - мониторинг - http://localhost:5555
- **Redis** - брокер сообщений
- **MongoDB** - база данных

## 🧪 Тестирование

```bash
# Запуск тестов API
python test_api.py

# Проверка документации
open http://localhost:8000/docs
```

## 🔧 Ручной запуск компонентов

```bash
# Терминал 1: API сервер
python run_api.py

# Терминал 2: Celery Worker  
python run_celery.py

# Терминал 3: Flower (опционально)
python run_flower.py
```

## 📊 Мониторинг

- **API Health**: http://localhost:8000/health
- **API Docs**: http://localhost:8000/docs  
- **Flower**: http://localhost:5555

## 🐳 Docker

```bash
# Запуск всех сервисов
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

## ⚠️ Требования

- Python 3.11+
- Redis (для Celery)
- MongoDB (для данных)
- 4GB+ RAM (рекомендуется)

## 🆘 Проблемы

1. **Redis не запущен**: `redis-server`
2. **MongoDB не запущен**: `mongod`  
3. **Порт занят**: измените порты в `.env`
4. **Зависимости**: `pip install -r requirements.txt`
