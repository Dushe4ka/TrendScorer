#!/usr/bin/env python3
"""
Скрипт для запуска высокопроизводительной обработки слов
Оптимизирован для систем с миллионом новостей
"""

import asyncio
import logging
import argparse
from datetime import datetime
import sys
import os

# Добавляем путь к модулям
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.word_counting.high_performance_word_counter import HighPerformanceWordCounter, process_million_news
from core.performance.performance_optimizer import PerformanceOptimizer, optimize_system_for_million_news

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('high_performance_word_counting.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


async def run_optimization():
    """Запуск оптимизации системы для высокой производительности"""
    logger.info("Запуск оптимизации системы для высокой производительности")
    
    try:
        results = await optimize_system_for_million_news()
        
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ ОПТИМИЗАЦИИ СИСТЕМЫ")
        print("="*80)
        
        # Результаты оптимизации
        optimization = results.get("optimization", {})
        print(f"✓ Индексы созданы: {optimization.get('indexes_created', False)}")
        
        # Анализ производительности
        perf_analysis = optimization.get("performance_analysis", {})
        test_data = perf_analysis.get("test_data", {})
        system = perf_analysis.get("system", {})
        
        print(f"\nАнализ системы:")
        print(f"  Всего новостей: {test_data.get('total_documents', 0):,}")
        print(f"  Размер данных: {test_data.get('total_size_mb', 0):.2f} MB")
        print(f"  CPU ядер: {system.get('cpu_count', 0)}")
        print(f"  Память: {system.get('memory_total_gb', 0):.2f} GB")
        print(f"  Использование памяти: {system.get('memory_usage_percent', 0):.1f}%")
        
        # Рекомендации
        recommendations = optimization.get("recommendations", [])
        if recommendations:
            print(f"\nРекомендации:")
            for i, rec in enumerate(recommendations, 1):
                print(f"  {i}. {rec}")
        
        # Оценка производительности
        estimated_perf = optimization.get("estimated_performance", {})
        config_rec = estimated_perf.get("configuration_recommendations", {})
        scalability = estimated_perf.get("scalability_assessment", {})
        
        print(f"\nРекомендуемая конфигурация:")
        print(f"  Размер батча: {config_rec.get('batch_size', 1000)}")
        print(f"  Максимум воркеров: {config_rec.get('max_workers', 8)}")
        print(f"  Размер кэша: {config_rec.get('memory_cache_size', 100000)}")
        
        print(f"\nМасштабируемость:")
        print(f"  Может обработать миллион новостей: {scalability.get('can_handle_million_news', False)}")
        print(f"  Рекомендуемый подход: {scalability.get('recommended_approach', 'standard')}")
        
        # Результаты бенчмарка
        benchmark = results.get("benchmark", {})
        fetch_perf = benchmark.get("fetch_performance", {})
        update_perf = benchmark.get("update_performance", {})
        
        print(f"\nРезультаты бенчмарка:")
        print(f"  Получение данных: {fetch_perf.get('documents_per_second', 0):.0f} документов/сек")
        print(f"  Обновление данных: {update_perf.get('operations_per_second', 0):.0f} операций/сек")
        
        print("="*80)
        
        return results
        
    except Exception as e:
        logger.error(f"Ошибка при оптимизации: {e}")
        return {"error": str(e)}


async def run_high_performance_processing(batch_size: int = 1000, max_workers: int = None):
    """
    Запуск высокопроизводительной обработки
    
    Args:
        batch_size: Размер батча
        max_workers: Максимальное количество воркеров
    """
    logger.info(f"Запуск высокопроизводительной обработки (батч: {batch_size}, воркеры: {max_workers})")
    
    try:
        counter = HighPerformanceWordCounter(max_workers=max_workers)
        await counter.connect()
        
        # Получаем статистику производительности
        perf_stats = await counter.get_performance_stats()
        
        print("\n" + "="*60)
        print("ВЫСОКОПРОИЗВОДИТЕЛЬНАЯ ОБРАБОТКА")
        print("="*60)
        
        system_stats = perf_stats.get("system", {})
        print(f"Система:")
        print(f"  CPU ядер: {system_stats.get('cpu_count', 0)}")
        print(f"  Воркеров: {system_stats.get('max_workers', 0)}")
        print(f"  Память: {system_stats.get('available_memory_gb', 0):.2f} GB")
        
        # Запускаем обработку
        stats = await counter.process_all_news_high_performance()
        
        print(f"\nРезультаты обработки:")
        print(f"  Обработано новостей: {stats.get('processed', 0):,}")
        print(f"  Обновлено записей слов: {stats.get('words_updated', 0):,}")
        print(f"  Отмечено новостей: {stats.get('news_marked', 0):,}")
        print(f"  Время обработки: {stats.get('total_processing_time', 0):.2f} секунд")
        print(f"  Скорость: {stats.get('average_news_per_second', 0):.0f} новостей/сек")
        print(f"  Обработано батчей: {stats.get('batches_processed', 0)}")
        
        # Оценка времени для миллиона новостей
        if stats.get('average_news_per_second', 0) > 0:
            million_time_hours = 1000000 / stats['average_news_per_second'] / 3600
            print(f"\nОценка для миллиона новостей:")
            print(f"  Время обработки: {million_time_hours:.2f} часов")
        
        print("="*60)
        
        await counter.disconnect()
        return stats
        
    except Exception as e:
        logger.error(f"Ошибка при высокопроизводительной обработке: {e}")
        return {"error": str(e)}


async def run_single_batch_high_performance(batch_size: int = 1000, max_workers: int = None):
    """
    Обработка одного батча с высокой производительностью
    
    Args:
        batch_size: Размер батча
        max_workers: Максимальное количество воркеров
    """
    logger.info(f"Обработка одного батча (размер: {batch_size}, воркеры: {max_workers})")
    
    try:
        counter = HighPerformanceWordCounter(max_workers=max_workers)
        await counter.connect()
        
        start_time = datetime.now()
        stats = await counter.process_news_batch_parallel(batch_size)
        end_time = datetime.now()
        
        processing_time = (end_time - start_time).total_seconds()
        
        print(f"\nОбработка батча завершена:")
        print(f"  Обработано новостей: {stats.get('processed', 0)}")
        print(f"  Обновлено записей слов: {stats.get('words_updated', 0)}")
        print(f"  Отмечено новостей: {stats.get('news_marked', 0)}")
        print(f"  Время обработки: {processing_time:.2f} секунд")
        print(f"  Скорость: {stats.get('news_per_second', 0):.0f} новостей/сек")
        
        await counter.disconnect()
        return stats
        
    except Exception as e:
        logger.error(f"Ошибка при обработке батча: {e}")
        return {"error": str(e)}


async def show_performance_status():
    """Показать статус производительности системы"""
    logger.info("Получение статуса производительности")
    
    try:
        optimizer = PerformanceOptimizer()
        await optimizer.connect()
        
        # Анализ производительности
        perf_analysis = await optimizer.analyze_collection_performance()
        
        # Бенчмарк
        benchmark = await optimizer.benchmark_performance()
        
        print("\n" + "="*80)
        print("СТАТУС ПРОИЗВОДИТЕЛЬНОСТИ СИСТЕМЫ")
        print("="*80)
        
        # Системная информация
        system = perf_analysis.get("system", {})
        print(f"Система:")
        print(f"  CPU ядер: {system.get('cpu_count', 0)}")
        print(f"  Общая память: {system.get('memory_total_gb', 0):.2f} GB")
        print(f"  Доступная память: {system.get('memory_available_gb', 0):.2f} GB")
        print(f"  Использование памяти: {system.get('memory_usage_percent', 0):.1f}%")
        
        # Информация о данных
        test_data = perf_analysis.get("test_data", {})
        keywords_count = perf_analysis.get("keywords_count", {})
        
        print(f"\nДанные:")
        print(f"  Всего новостей: {test_data.get('total_documents', 0):,}")
        print(f"  Размер новостей: {test_data.get('total_size_mb', 0):.2f} MB")
        print(f"  Уникальных слов: {keywords_count.get('total_documents', 0):,}")
        print(f"  Размер слов: {keywords_count.get('total_size_mb', 0):.2f} MB")
        
        # Результаты бенчмарка
        fetch_perf = benchmark.get("fetch_performance", {})
        update_perf = benchmark.get("update_performance", {})
        overall = benchmark.get("overall_assessment", {})
        
        print(f"\nПроизводительность:")
        print(f"  Получение данных: {fetch_perf.get('documents_per_second', 0):.0f} документов/сек ({overall.get('fetch_rating', 'unknown')})")
        print(f"  Обновление данных: {update_perf.get('operations_per_second', 0):.0f} операций/сек ({overall.get('update_rating', 'unknown')})")
        
        # Оценка готовности к миллиону новостей
        total_news = test_data.get("total_documents", 0)
        memory_gb = system.get("memory_total_gb", 0)
        
        print(f"\nГотовность к высоким нагрузкам:")
        print(f"  Текущий объем: {total_news:,} новостей")
        print(f"  Готов к миллиону новостей: {'Да' if total_news < 1000000 or memory_gb > 16 else 'Нет'}")
        
        if total_news > 100000:
            print(f"  Рекомендация: Используйте высокопроизводительную обработку")
        
        print("="*80)
        
        await optimizer.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при получении статуса: {e}")


def main():
    """Главная функция с аргументами командной строки"""
    parser = argparse.ArgumentParser(description='Высокопроизводительная система подсчета слов для миллионов новостей')
    
    parser.add_argument('command', choices=[
        'optimize', 'process', 'batch', 'status'
    ], help='Команда для выполнения')
    
    parser.add_argument('--batch-size', type=int, default=1000, 
                       help='Размер батча для обработки (по умолчанию: 1000)')
    
    parser.add_argument('--max-workers', type=int, default=None,
                       help='Максимальное количество воркеров (по умолчанию: CPU * 2)')
    
    parser.add_argument('--total-batches', type=int, default=None,
                       help='Максимальное количество батчей для обработки')
    
    args = parser.parse_args()
    
    try:
        if args.command == 'optimize':
            print("Запуск оптимизации системы...")
            asyncio.run(run_optimization())
            
        elif args.command == 'process':
            print("Запуск высокопроизводительной обработки...")
            asyncio.run(run_high_performance_processing(args.batch_size, args.max_workers))
            
        elif args.command == 'batch':
            print("Обработка одного батча...")
            asyncio.run(run_single_batch_high_performance(args.batch_size, args.max_workers))
            
        elif args.command == 'status':
            asyncio.run(show_performance_status())
            
    except KeyboardInterrupt:
        print("\nОстановка по запросу пользователя")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

