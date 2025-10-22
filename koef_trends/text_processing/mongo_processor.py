from pymongo import MongoClient
from datetime import datetime
from detect_lang import detect_lang, detect_lang_probability, full_detect_lang
from func_keybert import get_keywords, get_keyphrases
from func_spacy_entities import get_spacy_entities
from lemmatization import lemmatization_words, lemmatization_phrases, lemmatization_phrases_with_scores
from clean_data import full_clean_data, advanced_text_clean

class MongoNewsProcessor:
    def __init__(self, connection_string="mongodb://localhost:27017/", db_name="blackbox", collection_name="parsed_data"):
        self.client = MongoClient(connection_string)
        self.db = self.client[db_name]
        self.collection = self.db[collection_name]
    
    def get_recent_news(self, limit=5):
        """Получает последние новости из MongoDB"""
        try:
            # Сортируем по дате создания (новые сначала) и берем указанное количество
            news = list(self.collection.find(
                {"description": {"$exists": True, "$ne": ""}, "title": {"$exists": True, "$ne": ""}}
            ).sort("created_at", -1).limit(limit))
            
            print(f"Найдено {len(news)} новостей")
            return news
        except Exception as e:
            print(f"Ошибка при получении данных из MongoDB: {e}")
            return []
    
    def create_text_chunk(self, news_item):
        """Создает текстовый чанк из title и description"""
        title = news_item.get('title', '')
        description = news_item.get('description', '')
        
        # Объединяем title и description
        chunk = f"{title}. {description}".strip()
        return chunk
    
    def combine_lemmatized_data(self, lemmatized_keywords, lemmatized_keyphrases, lemmatized_entities):
        """Объединяет все лемматизированные данные в один уникальный список"""
        combined = []
        
        # Добавляем ключевые слова
        combined.extend(lemmatized_keywords)
        
        # Добавляем ключевые фразы (только текст, без скоров)
        combined.extend([phrase[0] for phrase in lemmatized_keyphrases])
        
        # Добавляем сущности
        combined.extend(lemmatized_entities)
        
        # Убираем дубликаты, сохраняя порядок
        seen = set()
        unique_combined = []
        for item in combined:
            if item not in seen and item.strip():  # Проверяем что не пустая строка
                seen.add(item)
                unique_combined.append(item)
        
        return unique_combined
    
    def process_news(self, limit=5):
        """Основной метод обработки новостей"""
        # Получаем новости из MongoDB
        news_items = self.get_recent_news(limit)
        
        if not news_items:
            print("Нет данных для обработки")
            return []
        
        results = []
        
        for i, news in enumerate(news_items):
            print(f"\n{'='*50}")
            print(f"НОВОСТЬ {i+1}/{len(news_items)}")
            print(f"ID: {news.get('_id')}")
            print(f"URL: {news.get('url', 'N/A')}")
            print(f"Категория: {news.get('category', 'N/A')}")
            print(f"Дата: {news.get('created_at', 'N/A')}")
            
            # Создаем текстовый чанк
            text_chunk = self.create_text_chunk(news)
            print(f"Текст для анализа ({len(text_chunk)} символов):")
            print(f"'{text_chunk[:200]}...'" if len(text_chunk) > 200 else f"'{text_chunk}'")
            
            # Определяем язык
            lang, lang_probability = full_detect_lang(text_chunk)
            print(f"Язык: {lang}, уверенность: {lang_probability}")

            text_chunk = full_clean_data(text_chunk, lang)
            
            # Извлекаем ключевые слова
            keywords = get_keywords(text_chunk)
            print(f"Ключевые слова: {keywords}")
            
            # Извлекаем ключевые фразы
            keyphrases = get_keyphrases(text_chunk)
            print(f"Ключевые фразы: {keyphrases}")
            
            # Извлекаем сущности
            spacy_entities = get_spacy_entities(text_chunk, lang)
            print(f"Сущности: {spacy_entities}")
            
            # Лемматизируем
            lemmatized_keywords = lemmatization_phrases([kw[0] for kw in keywords], lang)
            lemmatized_keyphrases = lemmatization_phrases_with_scores(keyphrases, lang)
            lemmatized_entities = lemmatization_phrases(spacy_entities, lang)
            
            # Объединяем все лемматизированные данные
            all_lemmatized = self.combine_lemmatized_data(lemmatized_keywords, lemmatized_keyphrases, lemmatized_entities)
            
            # Формируем результат
            result = {
                'mongo_id': str(news.get('_id')),
                'url': news.get('url'),
                'category': news.get('category'),
                'source_type': news.get('source_type'),
                'created_at': news.get('created_at'),
                'title': news.get('title'),
                'description': news.get('description'),
                'text_chunk': text_chunk,
                'lang': lang,
                'lang_confidence': lang_probability,
                'keywords': keywords,
                'keyphrases': keyphrases,
                'entities': spacy_entities,
                'lemmatized_keywords': lemmatized_keywords,
                'lemmatized_keyphrases': lemmatized_keyphrases,
                'lemmatized_entities': lemmatized_entities,
                'all_lemmatized': all_lemmatized,
                'processed_at': datetime.now().isoformat()
            }
            
            results.append(result)
            
            # Выводим лемматизированные результаты
            print(f"Лемматизированные ключевые слова: {lemmatized_keywords}")
            print(f"Лемматизированные ключевые фразы: {lemmatized_keyphrases}")
            print(f"Лемматизированные сущности: {lemmatized_entities}")
            print(f"Все лемматизированные данные (объединено): {all_lemmatized}")
            print(f"Всего уникальных лемм: {len(all_lemmatized)}")
        
        return results

# Функция для быстрого запуска
def process_mongo_news(limit=5, connection_string=None):
    """Упрощенная функция для обработки новостей из MongoDB"""
    if connection_string:
        processor = MongoNewsProcessor(connection_string=connection_string)
    else:
        processor = MongoNewsProcessor()
    
    try:
        results = processor.process_news(limit)
        return results
    finally:
        processor.client.close()

if __name__ == "__main__":
    # Пример использования
    print("Запуск обработки новостей из MongoDB...")
    
    # Если нужна специальная строка подключения, передайте ее:
    # results = process_mongo_news(limit=5, connection_string="mongodb://username:password@host:port/")
    
    results = process_mongo_news(limit=5)
    
    print(f"\nОбработано {len(results)} новостей")