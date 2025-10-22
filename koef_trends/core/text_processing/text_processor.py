from datetime import datetime
from .functions.detect_lang import full_detect_lang
from .functions.func_keybert import get_keywords, get_keyphrases
from .functions.func_spacy_entities import get_spacy_entities
from .functions.lemmatization import lemmatization_phrases, lemmatization_phrases_with_scores
from .functions.clean_data import full_clean_data

class TextProcessor:
    """Класс для обработки текстов без использования MongoDB"""
    
    def __init__(self):
        pass
    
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
    
    def process_text(self, text, verbose=True):
        """
        Обрабатывает один текст
        
        Args:
            text: текст для обработки
            verbose: выводить ли информацию в консоль
            
        Returns:
            dict с результатами обработки
        """
        if verbose:
            print(f"\n{'='*50}")
            print(f"Текст для анализа ({len(text)} символов):")
            print(f"'{text[:200]}...'" if len(text) > 200 else f"'{text}'")
        
        # Определяем язык
        lang, lang_probability = full_detect_lang(text)
        if verbose:
            print(f"Язык: {lang}, уверенность: {lang_probability}")
        
        # Очищаем текст
        cleaned_text = full_clean_data(text, lang)
        
        # Извлекаем ключевые слова
        keywords = get_keywords(cleaned_text)
        if verbose:
            print(f"Ключевые слова: {keywords}")
        
        # Извлекаем ключевые фразы
        keyphrases = get_keyphrases(cleaned_text)
        if verbose:
            print(f"Ключевые фразы: {keyphrases}")
        
        # Извлекаем сущности
        spacy_entities = get_spacy_entities(cleaned_text, lang)
        if verbose:
            print(f"Сущности: {spacy_entities}")
        
        # Лемматизируем
        lemmatized_keywords = lemmatization_phrases([kw[0] for kw in keywords], lang)
        lemmatized_keyphrases = lemmatization_phrases_with_scores(keyphrases, lang)
        lemmatized_entities = lemmatization_phrases(spacy_entities, lang)
        
        # Объединяем все лемматизированные данные
        all_lemmatized = self.combine_lemmatized_data(lemmatized_keywords, lemmatized_keyphrases, lemmatized_entities)
        
        if verbose:
            # Выводим лемматизированные результаты
            print(f"Лемматизированные ключевые слова: {lemmatized_keywords}")
            print(f"Лемматизированные ключевые фразы: {lemmatized_keyphrases}")
            print(f"Лемматизированные сущности: {lemmatized_entities}")
            print(f"Все лемматизированные данные (объединено): {all_lemmatized}")
            print(f"Всего уникальных лемм: {len(all_lemmatized)}")
        
        # Формируем результат
        result = {
            'original_text': text,
            'cleaned_text': cleaned_text,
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
        
        return result
    
    def process_texts(self, texts, verbose=True):
        """
        Обрабатывает список текстов
        
        Args:
            texts: список текстов для обработки
            verbose: выводить ли информацию в консоль
            
        Returns:
            список результатов обработки
        """
        if not texts:
            print("Нет данных для обработки")
            return []
        
        results = []
        
        for i, text in enumerate(texts):
            if verbose:
                print(f"\n{'='*50}")
                print(f"ТЕКСТ {i+1}/{len(texts)}")
            
            result = self.process_text(text, verbose=verbose)
            results.append(result)
        
        return results


# Функция для быстрого запуска
def process_text(text, verbose=True):
    """
    Упрощенная функция для обработки одного текста
    
    Args:
        text: текст для обработки
        verbose: выводить ли информацию в консоль
        
    Returns:
        dict с результатами обработки
    """
    processor = TextProcessor()
    return processor.process_text(text, verbose=verbose)


def process_texts(texts, verbose=True):
    """
    Упрощенная функция для обработки списка текстов
    
    Args:
        texts: список текстов для обработки
        verbose: выводить ли информацию в консоль
        
    Returns:
        список результатов обработки
    """
    processor = TextProcessor()
    return processor.process_texts(texts, verbose=verbose)


if __name__ == "__main__":
    # Пример использования
    print("Запуск обработки текста...")
    
    # Пример с одним текстом
    sample_text = "Президент России Владимир Путин встретился с главой Китая Си Цзиньпином в Москве. Лидеры обсудили вопросы экономического сотрудничества и развития торговых отношений между странами."
    
    result = process_text(sample_text)
    
    print(f"\n{'='*50}")
    print("Обработка завершена!")
    print(f"Найдено {len(result['all_lemmatized'])} уникальных лемм")
    
    # Пример с несколькими текстами
    # sample_texts = [
    #     "Первый текст для анализа...",
    #     "Второй текст для анализа...",
    # ]
    # results = process_texts(sample_texts)
    # print(f"\nОбработано {len(results)} текстов")


