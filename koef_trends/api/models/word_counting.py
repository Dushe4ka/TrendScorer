"""
Модели для подсчета слов
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class WordCountingRequest(BaseModel):
    """Запрос на подсчет слов"""
    collection_name: str = Field(..., description="Название коллекции")
    batch_size: int = Field(default=100, ge=1, le=500)
    filters: Optional[Dict[str, Any]] = Field(None, description="Фильтры для выборки")
    min_word_length: int = Field(default=3, ge=1, description="Минимальная длина слова")
    exclude_stopwords: bool = Field(default=True, description="Исключать стоп-слова")

class WordCountResult(BaseModel):
    """Результат подсчета слов"""
    word: str
    count: int
    frequency: float
    documents_count: int

class WordCountingStats(BaseModel):
    """Статистика подсчета слов"""
    total_words: int
    unique_words: int
    total_documents: int
    processing_time: float
    batch_size: int
    processed_batches: int

class WordCountingResponse(BaseModel):
    """Ответ на запрос подсчета слов"""
    success: bool
    message: str
    task_id: str
    stats: Optional[WordCountingStats] = None
    top_words: Optional[List[WordCountResult]] = None
    timestamp: datetime = Field(default_factory=datetime.now)
