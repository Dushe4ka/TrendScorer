#!/usr/bin/env python3
"""
Скрипт для запуска подсчета слов по датам
Использует систему инкрементальной обработки для эффективного подсчета частоты слов
"""

import asyncio
import logging
import argparse
from datetime import datetime
import sys
import os

# Добавляем путь к модулям
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.word_counting.word_counter import WordCounter, process_all_news_for_word_counting
from core.word_counting.incremental_processor import IncrementalProcessor, run_incremental_processing
from core.trend_analysis.trend_data_provider import TrendDataProvider
from core.trend_analysis.algorithm_data_adapter import AlgorithmDataAdapter

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('word_counting.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


async def run_initial_word_counting(batch_size: int = 100):
    """
    Запуск первоначального подсчета слов для всех новостей
    
    Args:
        batch_size: Размер батча для обработки
    """
    logger.info("Запуск первоначального подсчета слов для всех новостей")
    
    try:
        stats = await process_all_news_for_word_counting(batch_size=batch_size)
        logger.info(f"Первоначальный подсчет завершен. Статистика: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Ошибка при первоначальном подсчете слов: {e}")
        return {"error": str(e)}


async def run_incremental_word_counting(batch_size: int = 50, sleep_interval: int = 300):
    """
    Запуск инкрементального подсчета слов для новых новостей
    
    Args:
        batch_size: Размер батча для обработки
        sleep_interval: Интервал между проверками в секундах
    """
    logger.info(f"Запуск инкрементального подсчета слов (батч: {batch_size}, интервал: {sleep_interval}с)")
    
    try:
        await run_incremental_processing(batch_size=batch_size, sleep_interval=sleep_interval)
        
    except KeyboardInterrupt:
        logger.info("Остановка инкрементального подсчета по запросу пользователя")
    except Exception as e:
        logger.error(f"Ошибка при инкрементальном подсчете: {e}")


async def show_processing_status():
    """Показать статус обработки"""
    logger.info("Получение статуса обработки")
    
    try:
        processor = IncrementalProcessor()
        await processor.connect()
        
        status = await processor.get_processing_status()
        
        print("\n" + "="*60)
        print("СТАТУС ОБРАБОТКИ ПОДСЧЕТА СЛОВ")
        print("="*60)
        
        # Статистика подсчета слов
        word_stats = status.get('word_counting', {})
        print(f"Всего новостей: {word_stats.get('total_news', 0)}")
        print(f"Обработано для подсчета слов: {word_stats.get('counted_news', 0)}")
        print(f"Готово для подсчета: {word_stats.get('ready_for_counting', 0)}")
        print(f"Уникальных слов: {word_stats.get('unique_words', 0)}")
        print(f"Прогресс: {word_stats.get('progress_percent', 0)}%")
        
        # Качество данных
        data_quality = status.get('data_quality', {})
        print(f"\nКачество данных:")
        print(f"  Покрытие данных: {data_quality.get('data_coverage_percent', 0)}%")
        print(f"  Уникальных дат: {data_quality.get('date_range', {}).get('total_unique_dates', 0)}")
        
        # Топ слова
        top_words = status.get('top_words', [])
        if top_words:
            print(f"\nТоп-5 слов по частоте:")
            for i, (word, count) in enumerate(top_words[:5], 1):
                print(f"  {i}. {word}: {count}")
        
        print("="*60)
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при получении статуса: {e}")


async def test_algorithm_data(word: str = None, days_back: int = 14):
    """
    Тестирование получения данных для алгоритмов
    
    Args:
        word: Слово для тестирования (если не указано, берется первое доступное)
        days_back: Количество дней назад
    """
    logger.info(f"Тестирование данных для алгоритмов (дней назад: {days_back})")
    
    try:
        adapter = AlgorithmDataAdapter()
        await adapter.connect()
        
        # Если слово не указано, получаем первое доступное
        if not word:
            ready_words = await adapter.get_algorithm_ready_words()
            if not ready_words:
                print("Нет слов, готовых для анализа алгоритмами")
                return
            word = ready_words[0]
            print(f"Используется слово: {word}")
        
        print(f"\nТестирование алгоритмов для слова '{word}':")
        print("-" * 50)
        
        # Z-Score
        z_score_data = await adapter.get_data_for_z_score(word, days_back=days_back)
        if z_score_data.get('success'):
            print(f"✓ Z-Score: {z_score_data.get('calculated_points', 0)} точек данных")
        else:
            print(f"✗ Z-Score: {z_score_data.get('error', 'Неизвестная ошибка')}")
        
        # EWMA
        ewma_data = await adapter.get_data_for_ewma(word, days_back=days_back)
        if ewma_data.get('success'):
            print(f"✓ EWMA: {ewma_data.get('total_data_points', 0)} точек данных")
        else:
            print(f"✗ EWMA: {ewma_data.get('error', 'Неизвестная ошибка')}")
        
        # Burst Detection
        burst_data = await adapter.get_data_for_burst_detection(word, days_back=days_back)
        if burst_data.get('success'):
            print(f"✓ Burst Detection: {burst_data.get('total_bursts', 0)} всплесков найдено")
        else:
            print(f"✗ Burst Detection: {burst_data.get('error', 'Неизвестная ошибка')}")
        
        # Trend Coefficient
        trend_data = await adapter.get_data_for_trend_coefficient(word, days_back=days_back)
        if trend_data.get('success'):
            print(f"✓ Trend Coefficient: наклон={trend_data.get('slope', 0):.4f}, R²={trend_data.get('r_squared', 0):.4f}")
        else:
            print(f"✗ Trend Coefficient: {trend_data.get('error', 'Неизвестная ошибка')}")
        
        await adapter.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при тестировании алгоритмов: {e}")


async def process_single_batch(batch_size: int = 50):
    """
    Обработка одного батча новостей
    
    Args:
        batch_size: Размер батча
    """
    logger.info(f"Обработка одного батча новостей (размер: {batch_size})")
    
    try:
        processor = IncrementalProcessor()
        await processor.connect()
        
        stats = await processor.process_new_news_batch(batch_size)
        
        print(f"\nОбработка батча завершена:")
        print(f"  Обработано новостей: {stats.get('processed', 0)}")
        print(f"  Обновлено записей слов: {stats.get('words_updated', 0)}")
        print(f"  Отмечено новостей: {stats.get('news_marked', 0)}")
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при обработке батча: {e}")


def main():
    """Главная функция с аргументами командной строки"""
    parser = argparse.ArgumentParser(description='Система подсчета слов по датам для анализа трендов')
    
    parser.add_argument('command', choices=[
        'initial', 'incremental', 'status', 'test', 'batch'
    ], help='Команда для выполнения')
    
    parser.add_argument('--batch-size', type=int, default=50, 
                       help='Размер батча для обработки (по умолчанию: 50)')
    
    parser.add_argument('--sleep-interval', type=int, default=300,
                       help='Интервал между проверками в секундах (по умолчанию: 300)')
    
    parser.add_argument('--word', type=str, default=None,
                       help='Слово для тестирования алгоритмов')
    
    parser.add_argument('--days-back', type=int, default=14,
                       help='Количество дней назад для анализа (по умолчанию: 14)')
    
    args = parser.parse_args()
    
    try:
        if args.command == 'initial':
            print("Запуск первоначального подсчета слов...")
            asyncio.run(run_initial_word_counting(args.batch_size))
            
        elif args.command == 'incremental':
            print("Запуск инкрементального подсчета слов...")
            asyncio.run(run_incremental_word_counting(args.batch_size, args.sleep_interval))
            
        elif args.command == 'status':
            asyncio.run(show_processing_status())
            
        elif args.command == 'test':
            asyncio.run(test_algorithm_data(args.word, args.days_back))
            
        elif args.command == 'batch':
            asyncio.run(process_single_batch(args.batch_size))
            
    except KeyboardInterrupt:
        print("\nОстановка по запросу пользователя")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

