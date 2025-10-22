#!/usr/bin/env python3
"""
Главный скрипт для запуска системы TrendScorer
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.append(str(Path(__file__).parent))

from config.logging_config import setup_logging
from scripts.text_processing.process_news_batch import main as process_news_main
from scripts.word_counting.run_word_counting import run_initial_word_counting, show_processing_status
from scripts.trend_analysis.run_trend_analysis import run_words_trend_analysis, run_initial_trend_analysis, show_trend_analysis_status
from scripts.trend_analysis.assign_trend_scores import assign_trend_scores_to_news, show_trending_news

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='TrendScorer - Система анализа трендов новостей')
    
    parser.add_argument('command', choices=[
        'process', 'count', 'words', 'analyze', 'assign', 'full'
    ], help='Команда для выполнения')
    
    parser.add_argument('--batch-size', type=int, default=100,
                       help='Размер батча для обработки')
    
    parser.add_argument('--mode', type=str, default='all',
                       help='Режим обработки')
    
    args = parser.parse_args()
    
    # Настройка логирования
    setup_logging()
    
    try:
        if args.command == 'process':
            print("🚀 Запуск обработки новостей...")
            await process_news_main()
        elif args.command == 'count':
            print("🚀 Запуск подсчета слов...")
            await run_initial_word_counting(args.batch_size)
            
        elif args.command == 'words':
            print("🚀 Запуск анализа трендов для слов...")
            await run_words_trend_analysis(args.batch_size)
        elif args.command == 'analyze':
            print("🚀 Запуск анализа трендов...")
            await run_initial_trend_analysis(args.batch_size)
        elif args.command == 'assign':
            print("🚀 Запуск присвоения коэффициентов трендовости...")
            await assign_trend_scores_to_news(args.batch_size)
        elif args.command == 'full':
            print("🚀 Запуск полного цикла обработки...")
            await process_news_main()
            await run_initial_word_counting(args.batch_size)
            await run_initial_trend_analysis(args.batch_size)
            await assign_trend_scores_to_news(args.batch_size)
            print("✅ Полный цикл обработки завершен!")
            
    except KeyboardInterrupt:
        print("\n⚠ Остановка по запросу пользователя")
    except Exception as e:
        print(f"\n✗ Ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
