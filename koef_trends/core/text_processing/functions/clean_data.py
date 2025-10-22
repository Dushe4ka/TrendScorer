import re
from bs4 import BeautifulSoup
import spacy
from .config import LANGDETECT_TO_SPACY

def clean_rss_data(text):
    """Очистка от HTML тегов и RSS-мусора"""
    if not text or not isinstance(text, str):
        return ""
    
    # Удаляем HTML теги
    text = re.sub(r'<[^>]*>', '', text)
    
    # Используем BeautifulSoup для сложных случаев
    text = BeautifulSoup(text, 'html.parser').get_text()
    
    # Удаляем лишние пробелы
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def delete_stop_words(text, lang, nlp_model=None):
    """Удаление стоп-слов с возвратом строки (а не списка)"""
    if not text or not isinstance(text, str):
        return ""
    
    try:
        if nlp_model is None:
            nlp = spacy.load(LANGDETECT_TO_SPACY[lang])
        else:
            nlp = nlp_model
        
        doc = nlp(text)
        
        # Фильтруем стоп-слова и возвращаем строку
        filtered_tokens = [
            token.text for token in doc 
            if not token.is_stop 
            and not token.is_punct
            and not token.is_space
            and token.text.strip()
        ]
        
        return ' '.join(filtered_tokens)
    
    except Exception as e:
        print(f"Ошибка при удалении стоп-слов: {e}")
        return text

def lemmatize_text(text, lang, nlp_model=None):
    """Лемматизация текста с сохранением структуры"""
    if not text or not isinstance(text, str):
        return ""
    
    try:
        if nlp_model is None:
            nlp = spacy.load(LANGDETECT_TO_SPACY[lang])
        else:
            nlp = nlp_model
        
        doc = nlp(text)
        
        # Лемматизируем и фильтруем
        lemmas = [
            token.lemma_ for token in doc 
            if not token.is_stop 
            and not token.is_punct
            and not token.is_space
            and token.is_alpha
        ]
        
        return ' '.join(lemmas)
    
    except Exception as e:
        print(f"Ошибка при лемматизации: {e}")
        return text

def full_clean_data(text, lang, cleaning_level='medium', nlp_model=None):
    """
    Полная очистка текста
    
    Args:
        text: исходный текст
        lang: язык текста
        cleaning_level: 'light', 'medium', 'heavy'
        nlp_model: опциональная предзагруженная spacy модель
    """
    if not text or not isinstance(text, str):
        return ""
    
    # Базовая очистка (всегда применяется)
    text = clean_rss_data(text)
    
    if cleaning_level == 'light':
        return text
    
    elif cleaning_level == 'medium':
        # Удаляем стоп-слова
        text = delete_stop_words(text, lang, nlp_model)
        return text
    
    elif cleaning_level == 'heavy':
        # Лемматизация вместо удаления стоп-слов
        text = lemmatize_text(text, lang, nlp_model)
        return text
    
    return text

# Альтернативная версия с более агрессивной очисткой
def advanced_text_clean(text, lang):
    """Продвинутая очистка текста для NLP анализа"""
    if not text or not isinstance(text, str):
        return ""
    
    # 1. Очистка HTML
    text = clean_rss_data(text)
    
    # 2. Удаление специальных символов (кроме букв, цифр и пробелов)
    text = re.sub(r'[^\w\s]', ' ', text)
    
    # 3. Удаление лишних пробелов
    text = re.sub(r'\s+', ' ', text).strip()
    
    # 4. Удаление стоп-слов
    text = delete_stop_words(text, lang)
    
    # 5. Приведение к нижнему регистру
    text = text.lower()
    
    return text