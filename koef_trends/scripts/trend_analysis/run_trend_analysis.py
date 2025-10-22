#!/usr/bin/env python3
"""
Скрипт для запуска анализа трендов
Расчет коэффициентов трендовости слов и присвоение их новостям
"""

import asyncio
import logging
import argparse
from datetime import datetime
import sys
import os

# Добавляем путь к модулям
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor, process_all_news_trend_analysis, process_all_words_trend_analysis

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trend_analysis.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


async def run_words_trend_analysis(batch_size: int = 100):
    """
    Запуск анализа трендов для всех слов
    
    Args:
        batch_size: Размер батча для обработки
    """
    logger.info("Запуск анализа трендов для всех слов")
    
    try:
        stats = await process_all_words_trend_analysis(batch_size=batch_size)
        logger.info(f"Анализ трендов для слов завершен. Статистика: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Ошибка при анализе трендов для слов: {e}")
        return {"error": str(e)}


async def run_initial_trend_analysis(batch_size: int = 100):
    """
    Запуск первоначального анализа трендов для всех новостей
    
    Args:
        batch_size: Размер батча для обработки
    """
    logger.info("Запуск первоначального анализа трендов для всех новостей")
    
    try:
        stats = await process_all_news_trend_analysis(batch_size=batch_size)
        logger.info(f"Первоначальный анализ трендов завершен. Статистика: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Ошибка при первоначальном анализе трендов: {e}")
        return {"error": str(e)}


async def run_incremental_trend_analysis(batch_size: int = 50, sleep_interval: int = 300):
    """
    Запуск инкрементального анализа трендов для новых новостей
    
    Args:
        batch_size: Размер батча для обработки
        sleep_interval: Интервал между проверками в секундах
    """
    logger.info(f"Запуск инкрементального анализа трендов (батч: {batch_size}, интервал: {sleep_interval}с)")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        while True:
            try:
                # Обрабатываем новые новости
                stats = await processor.process_news_batch_trend_analysis(batch_size)
                
                if stats["processed"] > 0:
                    logger.info(f"Обработано {stats['processed']} новостей для анализа трендов")
                else:
                    logger.info("Нет новых новостей для анализа трендов")
                
                # Ждем перед следующей проверкой
                await asyncio.sleep(sleep_interval)
                
            except Exception as e:
                logger.error(f"Ошибка в цикле анализа трендов: {e}")
                await asyncio.sleep(sleep_interval)
                
    except KeyboardInterrupt:
        logger.info("Остановка инкрементального анализа трендов по запросу пользователя")
    except Exception as e:
        logger.error(f"Ошибка при инкрементальном анализе трендов: {e}")
    finally:
        await processor.disconnect()


async def show_trend_analysis_status():
    """Показать статус анализа трендов"""
    logger.info("Получение статуса анализа трендов")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        status = await processor.get_processing_stats()
        
        print("\n" + "="*60)
        print("СТАТУС АНАЛИЗА ТРЕНДОВ")
        print("="*60)
        
        print(f"Всего новостей: {status.get('total_news', 0)}")
        print(f"Новостей с анализом трендов: {status.get('news_with_trends', 0)}")
        print(f"Трендовых новостей: {status.get('trending_news', 0)}")
        print(f"Готово для анализа: {status.get('ready_for_analysis', 0)}")
        print(f"Прогресс: {status.get('progress_percent', 0)}%")
        
        # Получаем примеры трендовых новостей
        trending_news = await processor.get_trending_news(limit=5)
        if trending_news:
            print(f"\nТоп-5 трендовых новостей:")
            for i, news in enumerate(trending_news, 1):
                trend_score = news.get('trend_analysis', {}).get('trend_score', 0)
                trend_level = news.get('trend_analysis', {}).get('trend_level', 'unknown')
                print(f"  {i}. Коэффициент: {trend_score:.3f}, Уровень: {trend_level}")
        
        print("="*60)
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при получении статуса: {e}")


async def test_trend_analysis(word: str = None, days_back: int = 30):
    """
    Тестирование анализа трендов
    
    Args:
        word: Слово для тестирования (если не указано, берется первое доступное)
        days_back: Количество дней назад
    """
    logger.info(f"Тестирование анализа трендов (дней назад: {days_back})")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        # Если слово не указано, получаем первое доступное
        if not word:
            from core.trend_analysis.trend_data_provider import TrendDataProvider
            provider = TrendDataProvider()
            await provider.connect()
            
            all_words = await provider.get_all_words()
            if not all_words:
                print("Нет слов в базе данных для тестирования")
                return
            
            word = all_words[0]
            print(f"Используется слово: {word}")
            
            await provider.disconnect()
        
        print(f"\nТестирование анализа трендов для слова '{word}':")
        print("-" * 50)
        
        # Рассчитываем коэффициент трендовости
        word_trends = await processor.calculate_word_trend_coefficients([word], days_back)
        
        if word in word_trends:
            trend_data = word_trends[word]
            
            if 'error' in trend_data:
                print(f"✗ Ошибка: {trend_data['error']}")
            else:
                print(f"✓ Коэффициент трендовости: {trend_data.get('trend_coefficient', 0):.4f}")
                print(f"✓ Уровень: {trend_data.get('level', 'unknown')}")
                print(f"✓ Рекомендация: {trend_data.get('recommendation', 'unknown')}")
                print(f"✓ Точки данных: {trend_data.get('data_points', 0)}")
                
                components = trend_data.get('components', {})
                print(f"✓ Компоненты:")
                print(f"  - Z-Score: {components.get('z_score', 0):.4f}")
                print(f"  - EWMA: {components.get('ewma', 0):.4f}")
                print(f"  - Burst: {components.get('burst', 0):.4f}")
        else:
            print(f"✗ Не удалось получить данные для слова '{word}'")
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при тестировании анализа трендов: {e}")


async def process_single_batch_trend_analysis(batch_size: int = 50):
    """
    Обработка одного батча новостей для анализа трендов
    
    Args:
        batch_size: Размер батча
    """
    logger.info(f"Обработка одного батча новостей для анализа трендов (размер: {batch_size})")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        stats = await processor.process_news_batch_trend_analysis(batch_size)
        
        print(f"\nОбработка батча завершена:")
        print(f"  Обработано новостей: {stats.get('processed', 0)}")
        print(f"  Обновлено коэффициентов: {stats.get('trend_scores_updated', 0)}")
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при обработке батча: {e}")


def main():
    """Главная функция с аргументами командной строки"""
    parser = argparse.ArgumentParser(description='Система анализа трендов для новостей')
    
    parser.add_argument('command', choices=[
        'words', 'initial', 'incremental', 'status', 'test', 'batch'
    ], help='Команда для выполнения')
    
    parser.add_argument('--batch-size', type=int, default=50, 
                       help='Размер батча для обработки (по умолчанию: 50)')
    
    parser.add_argument('--sleep-interval', type=int, default=300,
                       help='Интервал между проверками в секундах (по умолчанию: 300)')
    
    parser.add_argument('--word', type=str, default=None,
                       help='Слово для тестирования анализа трендов')
    
    parser.add_argument('--days-back', type=int, default=30,
                       help='Количество дней назад для анализа (по умолчанию: 30)')
    
    args = parser.parse_args()
    
    try:
        if args.command == 'words':
            print("Запуск анализа трендов для всех слов...")
            asyncio.run(run_words_trend_analysis(args.batch_size))
            
        elif args.command == 'initial':
            print("Запуск первоначального анализа трендов...")
            asyncio.run(run_initial_trend_analysis(args.batch_size))
            
        elif args.command == 'incremental':
            print("Запуск инкрементального анализа трендов...")
            asyncio.run(run_incremental_trend_analysis(args.batch_size, args.sleep_interval))
            
        elif args.command == 'status':
            asyncio.run(show_trend_analysis_status())
            
        elif args.command == 'test':
            asyncio.run(test_trend_analysis(args.word, args.days_back))
            
        elif args.command == 'batch':
            asyncio.run(process_single_batch_trend_analysis(args.batch_size))
            
    except KeyboardInterrupt:
        print("\nОстановка по запросу пользователя")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
