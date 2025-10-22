"""
Быстрый запуск обработки новостей
"""
import asyncio
import sys
import os

# Добавляем путь к модулям проекта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.test_db import get_db_connection
from scripts.text_processing.process_news_batch import NewsProcessor


async def quick_process(batch_size=20, max_batches=None):
    """Быстрая обработка новостей"""
    print("🚀 Быстрый запуск обработки новостей")
    print("=" * 50)
    
    db = None
    try:
        # Подключаемся к базе данных
        print("📡 Подключение к базе данных...")
        db = await get_db_connection()
        
        # Показываем статистику
        stats = await db.get_processing_stats()
        print(f"📊 Статистика: {stats['completed']}/{stats['total']} обработано ({stats['progress_percent']}%)")
        
        if stats['unprocessed'] == 0:
            print("✅ Все новости уже обработаны!")
            return
        
        # Создаем процессор
        processor = NewsProcessor(db)
        
        # Обрабатываем новости
        print(f"⚙️  Начинаем обработку (батч: {batch_size}, макс. батчей: {max_batches or 'без ограничений'})")
        
        result = await processor.process_all_news(batch_size=batch_size, max_batches=max_batches)
        
        # Показываем результат
        print("\n" + "=" * 50)
        print("🎉 ОБРАБОТКА ЗАВЕРШЕНА!")
        print(f"📈 Обработано новостей: {result['total_processed']}")
        print(f"📦 Обработано батчей: {result['batches_processed']}")
        print(f"📊 Прогресс: {result['progress_percent']}%")
        print("=" * 50)
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        raise
    finally:
        if db:
            await db.disconnect()


async def show_status():
    """Показать статус обработки"""
    print("📊 Статус обработки новостей")
    print("=" * 30)
    
    db = None
    try:
        db = await get_db_connection()
        stats = await db.get_processing_stats()
        
        print(f"📰 Всего новостей: {stats['total']}")
        print(f"✅ Успешно обработано: {stats['completed']}")
        print(f"❌ С ошибками: {stats['error']}")
        print(f"⏳ В процессе: {stats['processing']}")
        print(f"⭕ Не обработано: {stats['unprocessed']}")
        print(f"📈 Прогресс: {stats['progress_percent']}%")
        
        # Показываем прогресс-бар
        progress_bar = "█" * int(stats['progress_percent'] / 2) + "░" * (50 - int(stats['progress_percent'] / 2))
        print(f"📊 [{progress_bar}] {stats['progress_percent']}%")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        if db:
            await db.disconnect()


async def reset_and_process():
    """Сброс и повторная обработка"""
    print("🔄 Сброс и повторная обработка")
    print("=" * 40)
    
    db = None
    try:
        db = await get_db_connection()
        
        # Показываем статистику до сброса
        stats_before = await db.get_processing_stats()
        print(f"📊 До сброса: {stats_before}")
        
        # Сбрасываем статус
        reset_count = await db.reset_processing_status()
        print(f"🔄 Сброшен статус для {reset_count} документов")
        
        # Обрабатываем заново
        processor = NewsProcessor(db)
        result = await processor.process_all_news(batch_size=20)
        
        print(f"🎉 Повторно обработано: {result['total_processed']} новостей")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        if db:
            await db.disconnect()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Быстрый запуск обработки новостей')
    parser.add_argument('--action', choices=['process', 'status', 'reset'], default='process',
                       help='Действие: process (обработка), status (статус), reset (сброс и обработка)')
    parser.add_argument('--batch-size', type=int, default=20,
                       help='Размер батча (по умолчанию: 20)')
    parser.add_argument('--max-batches', type=int, default=None,
                       help='Максимальное количество батчей')
    
    args = parser.parse_args()
    
    if args.action == 'process':
        asyncio.run(quick_process(args.batch_size, args.max_batches))
    elif args.action == 'status':
        asyncio.run(show_status())
    elif args.action == 'reset':
        asyncio.run(reset_and_process())
