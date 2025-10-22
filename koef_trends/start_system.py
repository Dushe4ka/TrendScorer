#!/usr/bin/env python3
"""
Скрипт для запуска всей системы TrendScorer
"""

import subprocess
import sys
import time
import os
from pathlib import Path

def check_requirements():
    """Проверка установленных зависимостей"""
    print("🔍 Проверка зависимостей...")
    
    try:
        import fastapi
        import celery
        import redis
        import motor
        print("✅ Все зависимости установлены")
        return True
    except ImportError as e:
        print(f"❌ Отсутствует зависимость: {e}")
        print("💡 Установите зависимости: pip install -r requirements.txt")
        return False

def start_redis():
    """Запуск Redis (если доступен)"""
    print("🔴 Проверка Redis...")
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, db=0)
        r.ping()
        print("✅ Redis уже запущен")
        return True
    except:
        print("⚠️  Redis не запущен. Запустите Redis вручную:")
        print("   redis-server")
        return False

def start_mongodb():
    """Проверка MongoDB"""
    print("🍃 Проверка MongoDB...")
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        import asyncio
        
        async def check_mongo():
            client = AsyncIOMotorClient('mongodb://localhost:27017')
            await client.admin.command('ping')
            client.close()
            return True
        
        if asyncio.run(check_mongo()):
            print("✅ MongoDB доступен")
            return True
    except:
        print("⚠️  MongoDB не доступен. Запустите MongoDB:")
        print("   mongod")
        return False

def start_api():
    """Запуск FastAPI сервера"""
    print("🚀 Запуск FastAPI сервера...")
    try:
        subprocess.Popen([
            sys.executable, "run_api.py"
        ], cwd=Path(__file__).parent)
        print("✅ FastAPI сервер запущен на http://localhost:8000")
        return True
    except Exception as e:
        print(f"❌ Ошибка запуска API: {e}")
        return False

def start_celery():
    """Запуск Celery Worker"""
    print("⚡ Запуск Celery Worker...")
    try:
        subprocess.Popen([
            sys.executable, "run_celery.py"
        ], cwd=Path(__file__).parent)
        print("✅ Celery Worker запущен")
        return True
    except Exception as e:
        print(f"❌ Ошибка запуска Celery: {e}")
        return False

def start_flower():
    """Запуск Flower"""
    print("🌺 Запуск Flower...")
    try:
        subprocess.Popen([
            sys.executable, "run_flower.py"
        ], cwd=Path(__file__).parent)
        print("✅ Flower запущен на http://localhost:5555")
        return True
    except Exception as e:
        print(f"❌ Ошибка запуска Flower: {e}")
        return False

def main():
    """Главная функция запуска"""
    print("🚀 Запуск системы TrendScorer")
    print("=" * 50)
    
    # Проверка зависимостей
    if not check_requirements():
        sys.exit(1)
    
    # Проверка внешних сервисов
    redis_ok = start_redis()
    mongo_ok = start_mongodb()
    
    if not redis_ok or not mongo_ok:
        print("\n⚠️  Некоторые сервисы недоступны.")
        print("   Убедитесь, что Redis и MongoDB запущены.")
        print("   Продолжить? (y/n): ", end="")
        if input().lower() != 'y':
            sys.exit(1)
    
    # Запуск компонентов системы
    print("\n🔄 Запуск компонентов системы...")
    
    api_ok = start_api()
    celery_ok = start_celery()
    flower_ok = start_flower()
    
    if api_ok and celery_ok:
        print("\n✅ Система TrendScorer запущена!")
        print("\n📋 Доступные сервисы:")
        print("   🌐 API: http://localhost:8000")
        print("   📚 Документация: http://localhost:8000/docs")
        print("   🌺 Мониторинг: http://localhost:5555")
        print("   ❤️  Health: http://localhost:8000/health")
        
        print("\n🧪 Для тестирования запустите:")
        print("   python test_api.py")
        
        print("\n⏹️  Для остановки нажмите Ctrl+C")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Остановка системы...")
    else:
        print("\n❌ Ошибка запуска системы")
        sys.exit(1)

if __name__ == "__main__":
    main()
