"""
Модели для обработки текста
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class TextProcessingRequest(BaseModel):
    """Запрос на обработку текста"""
    text: str = Field(..., description="Текст для обработки")
    language: Optional[str] = Field(None, description="Язык текста (автоопределение если не указан)")
    extract_entities: bool = Field(default=True, description="Извлекать именованные сущности")
    extract_keywords: bool = Field(default=True, description="Извлекать ключевые слова")
    lemmatize: bool = Field(default=True, description="Лемматизировать текст")

class TextProcessingResult(BaseModel):
    """Результат обработки текста"""
    original_text: str
    cleaned_text: str
    language: str
    entities: List[Dict[str, Any]] = []
    keywords: List[Dict[str, Any]] = []
    lemmatized_text: str
    processing_time: float

class BatchTextProcessingRequest(BaseModel):
    """Запрос на батчевую обработку текста"""
    texts: List[str] = Field(..., min_items=1, max_items=1000, description="Список текстов для обработки")
    batch_size: int = Field(default=100, ge=1, le=500, description="Размер батча")
    language: Optional[str] = Field(None, description="Язык текстов")
    extract_entities: bool = Field(default=True)
    extract_keywords: bool = Field(default=True)
    lemmatize: bool = Field(default=True)

class NewsProcessingRequest(BaseModel):
    """Запрос на обработку новостей"""
    collection_name: str = Field(..., description="Название коллекции новостей")
    batch_size: int = Field(default=100, ge=1, le=500)
    filters: Optional[Dict[str, Any]] = Field(None, description="Фильтры для выборки новостей")
    processing_options: Optional[Dict[str, Any]] = Field(None, description="Опции обработки")
