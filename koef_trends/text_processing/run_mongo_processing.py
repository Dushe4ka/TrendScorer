from .mongo_processor import process_mongo_news

def main():
    print("🚀 Запуск обработки новостей из MongoDB")
    
    # Настройки
    NEWS_LIMIT = 10
    # Если нужно указать строку подключения:
    # CONNECTION_STRING = "mongodb://username:password@localhost:27017/"
    
    try:
        # Обрабатываем новости
        results = process_mongo_news(limit=NEWS_LIMIT)
        # или с кастомной строкой подключения:
        # results = process_mongo_news(limit=NEWS_LIMIT, connection_string=CONNECTION_STRING)
        
        if results:
            print(f"\n✅ Успешно обработано {len(results)} новостей")
            print(f"📊 Результаты сохранены в 'mongo_news_results.json'")
            
            # Краткая статистика
            total_keywords = sum(len(item['keywords']) for item in results)
            total_entities = sum(len(item['entities']) for item in results)
            print(f"📈 Всего извлечено: {total_keywords} ключевых слов, {total_entities} сущностей")
        else:
            print("❌ Не удалось обработать новости")
            
    except Exception as e:
        print(f"❌ Ошибка при обработке: {e}")

if __name__ == "__main__":
    main()