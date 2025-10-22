#!/usr/bin/env python3
"""
Скрипт для присвоения коэффициентов трендовости новостям
Обновляет новости с рассчитанными коэффициентами трендовости
"""

import asyncio
import logging
import argparse
from datetime import datetime
import sys
import os

# Добавляем путь к модулям
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.trend_analysis.trend_coefficient_processor import TrendCoefficientProcessor

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('assign_trend_scores.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


async def assign_trend_scores_to_news(batch_size: int = 100):
    """
    Присвоение коэффициентов трендовости новостям
    
    Args:
        batch_size: Размер батча для обработки
    """
    logger.info(f"Запуск присвоения коэффициентов трендовости новостям (батч: {batch_size})")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        # Получаем статистику
        stats = await processor.get_processing_stats()
        print(f"Статистика перед обработкой: {stats}")
        
        # Обрабатываем батчи новостей
        total_processed = 0
        total_updated = 0
        
        while True:
            batch_stats = await processor.process_news_batch_trend_analysis(batch_size)
            
            if batch_stats["processed"] == 0:
                break
                
            total_processed += batch_stats["processed"]
            total_updated += batch_stats["trend_scores_updated"]
            
            print(f"Обработан батч: {batch_stats['processed']} новостей, {batch_stats['trend_scores_updated']} обновлено")
        
        # Финальная статистика
        final_stats = await processor.get_processing_stats()
        
        print(f"\n" + "="*60)
        print("РЕЗУЛЬТАТЫ ПРИСВОЕНИЯ КОЭФФИЦИЕНТОВ ТРЕНДОВОСТИ")
        print("="*60)
        print(f"Всего обработано новостей: {total_processed}")
        print(f"Обновлено коэффициентов: {total_updated}")
        print(f"Новостей с анализом трендов: {final_stats.get('news_with_trends', 0)}")
        print(f"Трендовых новостей: {final_stats.get('trending_news', 0)}")
        print(f"Прогресс: {final_stats.get('progress_percent', 0)}%")
        print("="*60)
        
        await processor.disconnect()
        
        return {
            "total_processed": total_processed,
            "total_updated": total_updated,
            "final_stats": final_stats
        }
        
    except Exception as e:
        logger.error(f"Ошибка при присвоении коэффициентов трендовости: {e}")
        return {"error": str(e)}


async def show_trending_news(limit: int = 10, min_trend_score: float = 0.5):
    """
    Показать трендовые новости
    
    Args:
        limit: Максимальное количество новостей
        min_trend_score: Минимальный коэффициент трендовости
    """
    logger.info(f"Получение трендовых новостей (лимит: {limit}, мин. коэффициент: {min_trend_score})")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        trending_news = await processor.get_trending_news(limit, min_trend_score)
        
        print("\n" + "="*80)
        print("ТРЕНДОВЫЕ НОВОСТИ")
        print("="*80)
        
        if not trending_news:
            print("Нет трендовых новостей с указанными критериями")
        else:
            for i, news in enumerate(trending_news, 1):
                trend_analysis = news.get('trend_analysis', {})
                trend_score = trend_analysis.get('trend_score', 0)
                trend_level = trend_analysis.get('trend_level', 'unknown')
                trending_words = trend_analysis.get('trending_words', [])
                
                print(f"\n{i}. Новость ID: {news.get('_id')}")
                print(f"   Коэффициент трендовости: {trend_score:.4f}")
                print(f"   Уровень: {trend_level}")
                print(f"   Трендовые слова: {len(trending_words)}")
                
                if trending_words:
                    top_words = [word['word'] for word in trending_words[:3]]
                    print(f"   Топ слова: {', '.join(top_words)}")
                
                # Показываем заголовок если есть
                title = news.get('title', '')
                if title:
                    print(f"   Заголовок: {title[:100]}...")
        
        print("="*80)
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при получении трендовых новостей: {e}")


async def analyze_trend_distribution():
    """Анализ распределения коэффициентов трендовости"""
    logger.info("Анализ распределения коэффициентов трендовости")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        # Получаем статистику
        stats = await processor.get_processing_stats()
        
        print("\n" + "="*60)
        print("АНАЛИЗ РАСПРЕДЕЛЕНИЯ КОЭФФИЦИЕНТОВ ТРЕНДОВОСТИ")
        print("="*60)
        
        print(f"Всего новостей: {stats.get('total_news', 0)}")
        print(f"Новостей с анализом трендов: {stats.get('news_with_trends', 0)}")
        print(f"Трендовых новостей (>0.5): {stats.get('trending_news', 0)}")
        print(f"Готово для анализа: {stats.get('ready_for_analysis', 0)}")
        
        # Получаем примеры трендовых новостей для анализа
        trending_news = await processor.get_trending_news(limit=100)
        
        if trending_news:
            trend_scores = [news.get('trend_analysis', {}).get('trend_score', 0) for news in trending_news]
            
            if trend_scores:
                avg_score = sum(trend_scores) / len(trend_scores)
                max_score = max(trend_scores)
                min_score = min(trend_scores)
                
                print(f"\nСтатистика коэффициентов трендовости:")
                print(f"  Средний коэффициент: {avg_score:.4f}")
                print(f"  Максимальный: {max_score:.4f}")
                print(f"  Минимальный: {min_score:.4f}")
                
                # Распределение по уровням
                levels = {}
                for news in trending_news:
                    level = news.get('trend_analysis', {}).get('trend_level', 'unknown')
                    levels[level] = levels.get(level, 0) + 1
                
                print(f"\nРаспределение по уровням:")
                for level, count in levels.items():
                    percentage = (count / len(trending_news)) * 100
                    print(f"  {level}: {count} ({percentage:.1f}%)")
        
        print("="*60)
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при анализе распределения: {e}")


async def reset_trend_analysis():
    """Сброс анализа трендов для повторной обработки"""
    logger.info("Сброс анализа трендов")
    
    try:
        processor = TrendCoefficientProcessor()
        await processor.connect()
        
        # Сбрасываем поле trend_analysis у всех новостей
        result = await processor.test_data_collection.update_many(
            {},
            {
                "$unset": {
                    "trend_analysis": "",
                    "trend_updated_at": ""
                }
            }
        )
        
        print(f"\nСброшен анализ трендов для {result.modified_count} новостей")
        
        await processor.disconnect()
        
    except Exception as e:
        logger.error(f"Ошибка при сбросе анализа трендов: {e}")


def main():
    """Главная функция с аргументами командной строки"""
    parser = argparse.ArgumentParser(description='Присвоение коэффициентов трендовости новостям')
    
    parser.add_argument('command', choices=[
        'assign', 'trending', 'analyze', 'reset'
    ], help='Команда для выполнения')
    
    parser.add_argument('--batch-size', type=int, default=100, 
                       help='Размер батча для обработки (по умолчанию: 100)')
    
    parser.add_argument('--limit', type=int, default=10,
                       help='Лимит трендовых новостей для показа (по умолчанию: 10)')
    
    parser.add_argument('--min-trend-score', type=float, default=0.5,
                       help='Минимальный коэффициент трендовости (по умолчанию: 0.5)')
    
    args = parser.parse_args()
    
    try:
        if args.command == 'assign':
            print("Запуск присвоения коэффициентов трендовости...")
            asyncio.run(assign_trend_scores_to_news(args.batch_size))
            
        elif args.command == 'trending':
            asyncio.run(show_trending_news(args.limit, args.min_trend_score))
            
        elif args.command == 'analyze':
            asyncio.run(analyze_trend_distribution())
            
        elif args.command == 'reset':
            asyncio.run(reset_trend_analysis())
            
    except KeyboardInterrupt:
        print("\nОстановка по запросу пользователя")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
