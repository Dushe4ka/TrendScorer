"""
Базовые модели данных
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    """Статусы задач"""
    PENDING = "pending"
    STARTED = "started"
    SUCCESS = "success"
    FAILURE = "failure"
    RETRY = "retry"
    REVOKED = "revoked"

class BaseResponse(BaseModel):
    """Базовая модель ответа"""
    success: bool = True
    message: str = "Операция выполнена успешно"
    timestamp: datetime = Field(default_factory=datetime.now)

class TaskResponse(BaseResponse):
    """Ответ с информацией о задаче"""
    task_id: str
    status: TaskStatus
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class BatchResponse(BaseResponse):
    """Ответ для батчевых операций"""
    total_items: int
    processed_items: int
    failed_items: int
    task_ids: List[str] = []

class PaginationParams(BaseModel):
    """Параметры пагинации"""
    page: int = Field(default=1, ge=1, description="Номер страницы")
    size: int = Field(default=10, ge=1, le=100, description="Размер страницы")
    
    @property
    def skip(self) -> int:
        return (self.page - 1) * self.size
