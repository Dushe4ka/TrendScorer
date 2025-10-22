"""
Конфигурация логирования для TrendScorer
"""

import logging
import os
from datetime import datetime

def setup_logging(log_level='INFO', log_file=None):
    """
    Настройка логирования для системы
    
    Args:
        log_level: Уровень логирования
        log_file: Путь к файлу логов (опционально)
    """
    
    # Создаем директорию для логов
    log_dir = 'logs'
    os.makedirs(log_dir, exist_ok=True)
    
    # Настройка формата
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Настройка root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Очищаем существующие handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (если указан файл)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    return root_logger

def get_logger(name):
    """Получение логгера для модуля"""
    return logging.getLogger(name)
