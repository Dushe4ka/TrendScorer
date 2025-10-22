import logging
from typing import List, Dict, Any, Optional
import threading
from datetime import datetime
import spacy
from .functions.config import LANGDETECT_TO_SPACY
from .functions.detect_lang import full_detect_lang
from .functions.func_keybert import get_keywords, get_keyphrases
from .functions.func_spacy_entities import get_spacy_entities
from .functions.lemmatization import lemmatization_phrases, lemmatization_phrases_with_scores
from .functions.clean_data import full_clean_data

logger = logging.getLogger(__name__)


class OptimizedTextProcessor:
    """Оптимизированный класс для обработки текстов с глобальными моделями"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Синглтон для обеспечения единственного экземпляра процессора"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(OptimizedTextProcessor, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Инициализация процессора (выполняется только один раз)"""
        if self._initialized:
            return
            
        logger.info("Инициализация OptimizedTextProcessor...")
        self._initialized = True
        
        # Кэш для spacy моделей (KeyBERT использует глобальную модель из functions/)
        self._spacy_models = {}
        self._models_loaded = False
        self._model_lock = threading.Lock()
    
    def _ensure_models_loaded(self):
        """Инициализация системы кэширования моделей"""
        if not self._models_loaded:
            with self._model_lock:
                if not self._models_loaded:
                    logger.info("Инициализация системы кэширования моделей...")
                    self._models_loaded = True
                    logger.info("Система кэширования моделей готова")
    
    def _get_spacy_model(self, lang):
        """Получение кэшированной spacy модели с ленивой загрузкой"""
        self._ensure_models_loaded()
        
        # Проверяем, есть ли модель в кэше
        if lang in self._spacy_models:
            return self._spacy_models[lang]
        
        # Если модели нет в кэше, загружаем её
        with self._model_lock:
            # Двойная проверка (double-checked locking)
            if lang not in self._spacy_models:
                try:
                    if lang in LANGDETECT_TO_SPACY:
                        model_name = LANGDETECT_TO_SPACY[lang]
                        logger.info(f"Загрузка spacy модели для языка {lang}: {model_name}")
                        self._spacy_models[lang] = spacy.load(model_name)
                        logger.info(f"Spacy модель для {lang} успешно загружена")
                    else:
                        logger.warning(f"Язык {lang} не поддерживается, используем русский по умолчанию")
                        if 'ru' not in self._spacy_models:
                            self._spacy_models['ru'] = spacy.load(LANGDETECT_TO_SPACY['ru'])
                        return self._spacy_models['ru']
                except Exception as e:
                    logger.error(f"Ошибка загрузки spacy модели для {lang}: {e}")
                    # Fallback на русскую модель
                    if 'ru' not in self._spacy_models:
                        try:
                            self._spacy_models['ru'] = spacy.load(LANGDETECT_TO_SPACY['ru'])
                        except Exception as e2:
                            logger.error(f"Критическая ошибка загрузки русской модели: {e2}")
                            return None
                    return self._spacy_models['ru']
        
        return self._spacy_models.get(lang)
    
    def _full_detect_lang(self, text):
        """Полное определение языка с вероятностью"""
        return full_detect_lang(text)
    
    def _clean_data(self, text, lang):
        """Очистка текста с использованием кэшированной модели"""
        nlp_model = self._get_spacy_model(lang)
        return full_clean_data(text, lang, 'medium', nlp_model)
    
    
    def _get_keywords(self, text):
        """Извлечение ключевых слов с использованием кэшированной модели"""
        # Используем глобальную модель KeyBERT из functions/
        return get_keywords(text)
    
    def _get_keyphrases(self, text):
        """Извлечение ключевых фраз с использованием кэшированной модели"""
        # Используем глобальную модель KeyBERT из functions/
        return get_keyphrases(text)
    
    def _get_spacy_entities(self, text, lang):
        """Извлечение сущностей с использованием кэшированной модели"""
        nlp_model = self._get_spacy_model(lang)
        if not nlp_model:
            return []
        
        return get_spacy_entities(text, lang, nlp_model)
    
    def _lemmatization_phrases(self, phrases, lang):
        """Лемматизация фраз с использованием кэшированной модели"""
        nlp_model = self._get_spacy_model(lang)
        if not nlp_model:
            return phrases
        
        return lemmatization_phrases(phrases, lang, nlp_model)
    
    def _lemmatization_phrases_with_scores(self, phrases_with_scores, lang):
        """Лемматизация фраз с сохранением scores"""
        nlp_model = self._get_spacy_model(lang)
        if not nlp_model:
            return phrases_with_scores
        
        return lemmatization_phrases_with_scores(phrases_with_scores, lang, nlp_model)
    
    def get_loaded_models_info(self):
        """Получение информации о загруженных моделях"""
        self._ensure_models_loaded()
        
        info = {
            'spacy_models': list(self._spacy_models.keys()),
            'keybert_loaded': True,  # KeyBERT загружается глобально в functions/
            'total_spacy_models': len(self._spacy_models)
        }
        
        logger.info(f"Загруженные модели: {info}")
        return info
    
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
    
    def process_text(self, text: str, verbose: bool = False) -> Dict[str, Any]:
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
        
        # Убеждаемся что модели загружены
        self._ensure_models_loaded()
        
        # Определяем язык
        lang, lang_probability = self._full_detect_lang(text)
        if verbose:
            print(f"Язык: {lang}, уверенность: {lang_probability}")
        
        # Очищаем текст
        cleaned_text = self._clean_data(text, lang)
        
        # Извлекаем ключевые слова
        keywords = self._get_keywords(cleaned_text)
        if verbose:
            print(f"Ключевые слова: {keywords}")
        
        # Извлекаем ключевые фразы
        keyphrases = self._get_keyphrases(cleaned_text)
        if verbose:
            print(f"Ключевые фразы: {keyphrases}")
        
        # Извлекаем сущности
        spacy_entities = self._get_spacy_entities(cleaned_text, lang)
        if verbose:
            print(f"Сущности: {spacy_entities}")
        
        # Лемматизируем
        lemmatized_keywords = self._lemmatization_phrases([kw[0] for kw in keywords], lang)
        lemmatized_keyphrases = self._lemmatization_phrases_with_scores(keyphrases, lang)
        lemmatized_entities = self._lemmatization_phrases(spacy_entities, lang)
        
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
    
    def process_texts_batch(self, texts: List[str], verbose: bool = False) -> List[Dict[str, Any]]:
        """
        Обрабатывает список текстов батчем (оптимизированно)
        
        Args:
            texts: список текстов для обработки
            verbose: выводить ли информацию в консоль
            
        Returns:
            список результатов обработки
        """
        if not texts:
            logger.warning("Нет данных для обработки")
            return []
        
        logger.info(f"Начинаем батчевую обработку {len(texts)} текстов")
        
        # Убеждаемся что модели загружены
        self._ensure_models_loaded()
        
        results = []
        
        for i, text in enumerate(texts):
            if verbose:
                print(f"\n{'='*50}")
                print(f"ТЕКСТ {i+1}/{len(texts)}")
            
            try:
                result = self.process_text(text, verbose=verbose)
                results.append(result)
                
                if verbose:
                    print(f"Обработан текст {i+1}: язык={result['lang']}, лемм={len(result['all_lemmatized'])}")
                    
            except Exception as e:
                logger.error(f"Ошибка при обработке текста {i+1}: {e}")
                # Создаем результат с ошибкой
                error_result = {
                    'original_text': text,
                    'cleaned_text': '',
                    'lang': 'unknown',
                    'lang_confidence': 0.0,
                    'keywords': [],
                    'keyphrases': [],
                    'entities': [],
                    'lemmatized_keywords': [],
                    'lemmatized_keyphrases': [],
                    'lemmatized_entities': [],
                    'all_lemmatized': [],
                    'processed_at': datetime.now().isoformat(),
                    'processing_error': str(e)
                }
                results.append(error_result)
        
        logger.info(f"Батчевая обработка завершена: {len(results)} результатов")
        return results
    
    def process_texts(self, texts: List[str], verbose: bool = False) -> List[Dict[str, Any]]:
        """
        Обрабатывает список текстов (совместимость с оригинальным API)
        
        Args:
            texts: список текстов для обработки
            verbose: выводить ли информацию в консоль
            
        Returns:
            список результатов обработки
        """
        return self.process_texts_batch(texts, verbose)


# Глобальный экземпляр процессора
_global_processor = None
_processor_lock = threading.Lock()

def get_processor() -> OptimizedTextProcessor:
    """Получение глобального экземпляра процессора"""
    global _global_processor
    if _global_processor is None:
        with _processor_lock:
            if _global_processor is None:
                _global_processor = OptimizedTextProcessor()
    return _global_processor


# Функции для быстрого запуска (совместимость с оригинальным API)
def process_text(text: str, verbose: bool = True) -> Dict[str, Any]:
    """
    Упрощенная функция для обработки одного текста
    
    Args:
        text: текст для обработки
        verbose: выводить ли информацию в консоль
        
    Returns:
        dict с результатами обработки
    """
    processor = get_processor()
    return processor.process_text(text, verbose=verbose)


def process_texts(texts: List[str], verbose: bool = True) -> List[Dict[str, Any]]:
    """
    Упрощенная функция для обработки списка текстов
    
    Args:
        texts: список текстов для обработки
        verbose: выводить ли информацию в консоль
        
    Returns:
        список результатов обработки
    """
    processor = get_processor()
    return processor.process_texts_batch(texts, verbose=verbose)


def process_texts_batch(texts: List[str], verbose: bool = False) -> List[Dict[str, Any]]:
    """
    Оптимизированная функция для батчевой обработки текстов
    
    Args:
        texts: список текстов для обработки
        verbose: выводить ли информацию в консоль
        
    Returns:
        список результатов обработки
    """
    processor = get_processor()
    return processor.process_texts_batch(texts, verbose=verbose)


if __name__ == "__main__":
    print("Запуск оптимизированной обработки текста с ленивой загрузкой...")
    
    # Получаем процессор
    processor = get_processor()
    
    # Показываем начальное состояние моделей
    print("\nНачальное состояние моделей:")
    models_info = processor.get_loaded_models_info()
    print(f"Spacy модели: {models_info['spacy_models']}")
    print(f"KeyBERT загружен: {models_info['keybert_loaded']}")
    
    # Тестируем обработку русского текста
    print("\n" + "="*50)
    print("Обработка русского текста...")
    russian_text = "Президент России Владимир Путин встретился с главой Китая Си Цзиньпином в Москве. Лидеры обсудили вопросы экономического сотрудничества и развития торговых отношений между странами."
    
    result = processor.process_text(russian_text, verbose=True)
    print(f"Найдено {len(result['all_lemmatized'])} уникальных лемм")
    
    # Показываем состояние моделей после обработки русского текста
    print("\nСостояние моделей после обработки русского текста:")
    models_info = processor.get_loaded_models_info()
    print(f"Spacy модели: {models_info['spacy_models']}")
    print(f"KeyBERT загружен: {models_info['keybert_loaded']}")
    
    # Тестируем обработку английского текста
    print("\n" + "="*50)
    print("Обработка английского текста...")
    english_text = "The President of the United States Joe Biden met with Chinese leader Xi Jinping in San Francisco. The leaders discussed economic cooperation and trade relations between the countries."
    
    result2 = processor.process_text(english_text, verbose=True)
    print(f"Найдено {len(result2['all_lemmatized'])} уникальных лемм")
    
    # Показываем финальное состояние моделей
    print("\nФинальное состояние моделей:")
    models_info = processor.get_loaded_models_info()
    print(f"Spacy модели: {models_info['spacy_models']}")
    print(f"KeyBERT загружен: {models_info['keybert_loaded']}")
    
    # Тестируем батчевую обработку
    print("\n" + "="*50)
    print("Батчевая обработка...")
    sample_texts = [
        "Третий русский текст для анализа...",
        "Fourth English text for analysis...",
        "Пятый русский текст...",
    ]
    
    results = processor.process_texts_batch(sample_texts)
    print(f"Обработано {len(results)} текстов")
    
    print("\n" + "="*50)
    print("Тестирование завершено!")
    print("Модели загружались только по мере необходимости!")
