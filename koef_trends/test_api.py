#!/usr/bin/env python3
"""
Скрипт для тестирования API TrendScorer
"""

import requests
import json
import time
import sys

API_BASE_URL = "http://localhost:8000"

def test_health():
    """Тест проверки состояния системы"""
    print("🔍 Проверка состояния системы...")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Система работает")
            print(f"   Ответ: {response.json()}")
        else:
            print(f"❌ Ошибка: {response.status_code}")
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False
    return True

def test_text_processing():
    """Тест обработки текста"""
    print("\n📝 Тест обработки текста...")
    
    # Тест обработки одного текста
    data = {
        "text": "Это пример текста для обработки. В нем есть важные слова и фразы.",
        "extract_entities": True,
        "extract_keywords": True,
        "lemmatize": True
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/text-processing/process",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача обработки текста создана")
            print(f"   Task ID: {result['task_id']}")
            
            # Проверка статуса задачи
            task_id = result['task_id']
            print(f"   Проверка статуса задачи {task_id}...")
            
            for i in range(10):  # Проверяем до 10 раз
                time.sleep(2)
                status_response = requests.get(
                    f"{API_BASE_URL}/api/v1/text-processing/task/{task_id}"
                )
                
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    print(f"   Статус: {status_data['status']}")
                    
                    if status_data['status'] == 'success':
                        print("✅ Обработка текста завершена успешно")
                        if status_data.get('result'):
                            result_data = status_data['result']['result']
                            print(f"   Очищенный текст: {result_data['cleaned_text'][:100]}...")
                            print(f"   Язык: {result_data['language']}")
                            print(f"   Ключевые слова: {len(result_data['keywords'])}")
                        break
                    elif status_data['status'] == 'failure':
                        print(f"❌ Ошибка обработки: {status_data.get('error')}")
                        break
                else:
                    print(f"❌ Ошибка получения статуса: {status_response.status_code}")
                    break
        else:
            print(f"❌ Ошибка создания задачи: {response.status_code}")
            print(f"   Ответ: {response.text}")
            
    except Exception as e:
        print(f"❌ Ошибка теста обработки текста: {e}")

def test_word_counting():
    """Тест подсчета слов"""
    print("\n📊 Тест подсчета слов...")
    
    data = {
        "collection_name": "news",
        "batch_size": 10,
        "min_word_length": 3,
        "exclude_stopwords": True
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/word-counting/count",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача подсчета слов создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи подсчета: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста подсчета слов: {e}")

def test_trend_analysis():
    """Тест анализа трендов"""
    print("\n📈 Тест анализа трендов...")
    
    data = {
        "days_back": 7,
        "min_trend_score": 0.3,
        "algorithm": "ewma",
        "batch_size": 10
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/trend-analysis/analyze",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача анализа трендов создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи анализа: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста анализа трендов: {e}")

def test_incremental_processing():
    """Тест инкрементальной обработки"""
    print("\n🔄 Тест инкрементальной обработки...")
    
    # Тест умной обработки
    data = {
        "force_full": False
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/processing/smart-processing",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача умной обработки создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи умной обработки: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста умной обработки: {e}")
    
    # Тест подсчета слов
    data = {
        "batch_size": 10
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/processing/word-counting",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача инкрементального подсчета слов создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи инкрементального подсчета: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста инкрементального подсчета: {e}")
    
    # Тест анализа трендов
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/processing/trend-analysis",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача инкрементального анализа трендов создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи инкрементального анализа: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста инкрементального анализа: {e}")
    
    # Тест получения статуса
    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/processing/status/word-counting")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача получения статуса обработки создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи получения статуса: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста получения статуса: {e}")
    
    # Тест полного цикла обработки
    data = {
        "word_batch_size": 10,
        "trend_batch_size": 20
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/processing/full-cycle",
            json=data
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Задача полного цикла инкрементальной обработки создана")
            print(f"   Task ID: {result['task_id']}")
        else:
            print(f"❌ Ошибка создания задачи полного цикла: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка теста полного цикла: {e}")

def main():
    """Главная функция тестирования"""
    print("🚀 Запуск тестов API TrendScorer")
    print("=" * 50)
    
    # Проверка состояния системы
    if not test_health():
        print("\n❌ Система недоступна. Убедитесь, что API сервер запущен.")
        sys.exit(1)
    
    # Тесты API
    test_text_processing()
    test_word_counting()
    test_trend_analysis()
    test_incremental_processing()
    
    print("\n" + "=" * 50)
    print("✅ Тестирование завершено")
    print("\n📚 Документация API: http://localhost:8000/docs")
    print("🌺 Мониторинг Celery: http://localhost:5555")

if __name__ == "__main__":
    main()
