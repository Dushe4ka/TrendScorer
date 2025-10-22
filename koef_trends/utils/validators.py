"""
Валидаторы для TrendScorer
"""

from typing import List, Dict, Any, Optional

def validate_news_document(doc: Dict[str, Any]) -> bool:
    """Валидация документа новости"""
    required_fields = ['_id', 'url', 'title', 'content', 'date']
    return all(field in doc for field in required_fields)

def validate_processed_metadata(metadata: Dict[str, Any]) -> bool:
    """Валидация обработанных метаданных"""
    required_fields = ['keywords', 'entities', 'lemma_keydata', 'lang']
    return all(field in metadata for field in required_fields)

def validate_trend_analysis(analysis: Dict[str, Any]) -> bool:
    """Валидация анализа трендов"""
    required_fields = ['trend_score', 'trend_level', 'analysis_date']
    return all(field in analysis for field in required_fields)

def validate_word_counts(counts: Dict[str, int]) -> bool:
    """Валидация счетчиков слов"""
    return all(isinstance(count, int) and count >= 0 for count in counts.values())
